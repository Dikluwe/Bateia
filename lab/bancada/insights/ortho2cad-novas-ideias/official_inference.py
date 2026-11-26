"""Run the authors' SFT checkpoint with its native visual encoder and no weight quantization."""
import argparse
import json
from pathlib import Path
from threading import Thread
import time

from PIL import Image
import torch
from transformers import AutoProcessor, Qwen3VLForConditionalGeneration, LogitsProcessor, LogitsProcessorList, TextIteratorStreamer

from local_inference import CASES, PROMPT, sha


def move(value, device):
    if isinstance(value,torch.Tensor):
        return value.to(device)
    if isinstance(value,tuple):
        return tuple(move(x,device) for x in value)
    if isinstance(value,list):
        return [move(x,device) for x in value]
    if isinstance(value,dict):
        return {k:move(v,device) for k,v in value.items()}
    # Transformers maintains each layer's cache tensors on that layer's device.
    return value


def place_layers(model, gpu_layers):
    if not gpu_layers:
        return []
    layers=model.model.language_model.layers
    end=len(layers)-1
    start=end-gpu_layers
    if start<4:
        raise ValueError("keep visual injection and output layers on CPU")
    indices=list(range(start,end))
    for i in indices:
        layer=layers[i].to("cuda")
        layer.register_forward_pre_hook(
            lambda _,args,kw:(move(args,"cuda"),move(kw,"cuda")),with_kwargs=True)
    layers[end-1].register_forward_hook(lambda _,args,out:move(out,"cpu"))
    return indices


def run(model,processor,name,imagepath,out):
    image=Image.open(imagepath).convert("RGB")
    messages=[{"role":"user","content":[{"type":"image","image":image},{"type":"text","text":PROMPT}]}]
    inputs=processor.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,
                                         return_dict=True,return_tensors="pt")
    limit=880 if name=="controle" else 1100
    print(name,"input_tokens",inputs["input_ids"].shape[1],flush=True)
    streamer=TextIteratorStreamer(processor.tokenizer,skip_prompt=True,skip_special_tokens=True,timeout=180)
    status={}
    def generate():
        try:
            with torch.inference_mode():
                ids=model.generate(**inputs,max_new_tokens=limit,do_sample=False,streamer=streamer)
            status["generated_tokens"]=ids.shape[1]-inputs["input_ids"].shape[1]
            status["finish_reason"]="length" if status["generated_tokens"]==limit else "stop"
        except Exception as e:
            status["error"]=f"{type(e).__name__}: {e}"
            streamer.end()
    worker=Thread(target=generate)
    started=time.monotonic()
    worker.start()
    with (out/f"{name}.txt").open("w") as f:
        for part in streamer:
            f.write(part)
            f.flush()
    worker.join()
    status.update(image_sha256=sha(imagepath),elapsed_seconds=time.monotonic()-started,
                  input_tokens=int(inputs["input_ids"].shape[1]),token_limit=limit)
    (out/f"{name}.json").write_text(json.dumps(status,indent=2)+"\n")
    print(name,status,flush=True)


def run_batch(model,processor,cases,paths,out):
    processor.tokenizer.padding_side="left"
    batches=[]
    for name in cases:
        image=Image.open(paths[name]).convert("RGB")
        batches.append([{"role":"user","content":[{"type":"image","image":image},{"type":"text","text":PROMPT}]}])
    inputs=processor.apply_chat_template(batches,tokenize=True,add_generation_prompt=True,
                                         return_dict=True,return_tensors="pt",padding=True)
    width=inputs["input_ids"].shape[1]
    lengths=[int(x) for x in inputs["attention_mask"].sum(dim=1)]
    limits=[880 if name=="controle" else 1100 for name in cases]
    eos=model.generation_config.eos_token_id
    endings={eos} if isinstance(eos,int) else set(eos)
    stop_token=min(endings)
    tokenizer=processor.tokenizer
    print("batch",list(zip(cases,lengths)),flush=True)
    started=time.monotonic()

    class StopAtCaseLimit(LogitsProcessor):
        def __call__(self,ids,scores):
            step=ids.shape[1]-width
            for i,lim in enumerate(limits):
                if step>=lim:
                    scores[i].fill_(-torch.inf)
                    scores[i,stop_token]=0
            return scores

    class Journal:
        def __init__(self):
            self.buffer=[[] for _ in cases]
            self.prompt=True
            self.steps=0
        def write(self):
            for name,ids in zip(cases,self.buffer,strict=True):
                (out/f"{name}.txt").write_text(tokenizer.decode(ids,skip_special_tokens=True))
        def put(self,tokens):
            if self.prompt:
                self.prompt=False
                return
            for out_ids,token in zip(self.buffer,tokens.reshape(-1).tolist(),strict=True):
                if not out_ids or out_ids[-1] not in endings:
                    out_ids.append(token)
            self.steps+=1
            if self.steps%24==0:
                self.write()
                print("decode",self.steps,round(time.monotonic()-started,1),flush=True)
        def end(self):
            self.write()

    journal=Journal()
    with torch.inference_mode():
        output=model.generate(**inputs,max_new_tokens=max(limits),do_sample=False,streamer=journal,
                              logits_processor=LogitsProcessorList([StopAtCaseLimit()]))
    for name,ids,limit,length in zip(cases,output[:,width:].tolist(),limits,lengths,strict=True):
        first=next((i for i,t in enumerate(ids) if t in endings),len(ids))
        actual=min(limit,first)
        (out/f"{name}.txt").write_text(tokenizer.decode(ids[:actual],skip_special_tokens=True))
        status={"image_sha256":sha(paths[name]),"elapsed_seconds":time.monotonic()-started,
                "input_tokens":length,"token_limit":limit,"generated_tokens":actual,
                "finish_reason":"length" if actual==limit else "stop","batch_size":len(cases)}
        (out/f"{name}.json").write_text(json.dumps(status,indent=2)+"\n")
        print(name,status,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("weights","drawings","control","output"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--batch",action="store_true")
    p.add_argument("--gpu-layers",type=int,default=0)
    p.add_argument("--case",choices=["controle",*CASES],action="append")
    a=p.parse_args()
    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    a.output.mkdir(parents=True,exist_ok=True)
    processor=AutoProcessor.from_pretrained(a.weights,local_files_only=True)
    print("loading official weights",flush=True)
    model=Qwen3VLForConditionalGeneration.from_pretrained(
        a.weights,local_files_only=True,dtype="auto",low_cpu_mem_usage=True,
        attn_implementation="sdpa").eval()
    print("dtype",model.dtype,"GPU layers",place_layers(model,a.gpu_layers),flush=True)
    paths={"controle":a.control}|{name:a.drawings/f"{name}.png" for name in CASES}
    cases=list(a.case or paths)
    for name in cases:
        if name in CASES and sha(paths[name])!=CASES[name]:
            raise ValueError(f"unexpected input pixels for {name}")
    if a.batch:
        run_batch(model,processor,cases,paths,a.output)
    else:
        for name in cases:
            run(model,processor,name,paths[name],a.output)


if __name__=="__main__":
    main()
