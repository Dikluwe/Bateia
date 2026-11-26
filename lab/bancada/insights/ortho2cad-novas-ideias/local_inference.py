"""Run the Ortho2CAD quantized variant against two benign book illustrations."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import urllib.request

from PIL import Image, ImageDraw, ImageFont

CASES = {
    "p201-b005": "6c9cac8532ad48b64ff6c519c8ccffb2aec0c655dc6e4156c3ca0e0a0ce6ac42",
    "p214-b006": "cd07b7d489299d56c54020f8424b7d97f8fc79b5314a1e24db70de96c93e6369",
}
PROMPT = (
    "Generate editable CadQuery Python code to represent the geometry shown. "
    "Use result as the final Workplane or Solid. Do not export files. "
    "Use arbitrary units for sketches with no readable scale; identify which geometry "
    "is visible and which geometry you assume. Treat hatching as a drawing convention. "
    "Do not turn labels or callout lines into geometry."
)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def control(path):
    # Orthographic views of a 50 x 30 x 12 rectangular plate with a centered through hole.
    image = Image.new("RGB",(594,456),"white")
    draw = ImageDraw.Draw(image)
    label=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",17)
    for text,point in (("TOP",(36,50)),("FRONT",(36,287)),("RIGHT",(382,287))):
        draw.text(point,text,font=label,fill="black")
    draw.rectangle((36,80,336,260),outline="black",width=3)
    draw.ellipse((144,128,228,212),outline="black",width=3)
    draw.rectangle((36,316,336,388),outline="black",width=3)
    draw.rectangle((382,316,562,388),outline="black",width=3)
    for x in (144,228,430,514):
        for y in range(319,386,10):
            draw.line((x,y,x,y+5),fill="black",width=2)
    image.save(path)


def run_case(url, name, path, out, tokens):
    encoded = base64.b64encode(path.read_bytes()).decode()
    message = {"role":"user","content":[
        {"type":"image_url","image_url":{"url":"data:image/png;base64,"+encoded}},
        {"type":"text","text":PROMPT},
    ]}
    request = urllib.request.Request(url+"/v1/chat/completions",
        data=json.dumps({"messages":[message],"max_tokens":tokens,"temperature":0,"seed":42}).encode(),
        headers={"Content-Type":"application/json"})
    # This runner accepts only the local endpoint configured below.
    with urllib.request.urlopen(request,timeout=900) as response:
        body=json.load(response)
    (out/f"{name}.json").write_text(json.dumps(body,indent=2,ensure_ascii=False)+"\n")
    message=body["choices"][0]["message"]
    (out/f"{name}.txt").write_text(message.get("content") or "")
    print(name, body["choices"][0].get("finish_reason"),body.get("usage",{}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--drawings",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--max-tokens",type=int,default=880)
    p.add_argument("--port",type=int,default=18743)
    p.add_argument("--case",choices=["controle",*CASES],action="append")
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    control_image=a.output/"controle.png"
    control(control_image)
    paths={"controle":control_image}
    paths.update({name:a.drawings/f"{name}.png" for name in CASES})
    for name in a.case or paths:
        if name in CASES and sha(paths[name])!=CASES[name]:
            raise ValueError(f"Unexpected image for {name}")
        run_case(f"http://127.0.0.1:{a.port}",name,paths[name],a.output,a.max_tokens)


if __name__=="__main__":
    main()
