"""Compare the opt-in Inkvec palette experiment against the same binary without it."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"inkvec-thin-lines"))
from bench import FROZEN, TECH, PIN, probes, render, score, split_ink
from track_hatches import EXTRA

RULE="INKVEC_EXPERIMENT_DARK_INK"
DUMP="INKVEC_THIN_STAGES"
SOURCES=["crates/inkvec-trace/src/color/mdl.rs","crates/inkvec-trace/src/color.rs",
         "crates/inkvec-trace/src/lib.rs","crates/inkvec-cli/src/pipeline.rs",
         "docs/algorithm/03-palette.md","docs/algorithm/04-regions.md","bench/ci_gate.py"]

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def evidence(args):
    ref=dict(owner="logolabs",repo="inkvec",commit=PIN)
    items=[]
    for f in SOURCES:
        b=subprocess.check_output(["git","-C",args.repo,"show",f"{PIN}:{f}"])
        items.append(dict(kind="file",ref=ref,path=f,content=b.decode(),content_hash=hashlib.sha256(b).hexdigest()))
    file=args.output/"bundles.json"
    file.write_text(json.dumps([dict(schema_version="1",repository=ref,items=items,complete=False)]))
    subprocess.run([args.bateia,"idea","insights","explore","--bundles",file,
        "--question","Tight two ink palette rank frequency capped preserve dark ink tonal range protect existing logo colors regression screen",
        "--algorithm-ideas","--output",args.output/"exploration.json"],check=True)

def execute(args, src, svg, on, stages=None, original=False, timeout=None):
    env=os.environ.copy()
    for key in (RULE,DUMP):
        env.pop(key,None)
    env["RAYON_NUM_THREADS"]="1"
    if on: env[RULE]="1"
    if stages is not None: env[DUMP]=str(stages)
    subprocess.run([args.original if original else args.inkvec,src,"-o",svg,"--mode","quality",
        "--colors","2","--restore","off","--sr","off"],check=True,env=env,capture_output=True,timeout=timeout)

def compare(args, name, src, folder, bounds=None, expected=None, layout=False):
    if expected is not None and sha(src)!=expected:
        raise ValueError(f"unexpected input hash: {src}")
    folder.mkdir(parents=True,exist_ok=True)
    a,b=folder/"base.svg",folder/"candidate.svg"
    keep_stages=name=="0020"
    for svg,on in ((a,False),(b,True)):
        stage_dir=folder/svg.stem if keep_stages else None
        if stage_dir: stage_dir.mkdir(exist_ok=True)
        execute(args, src, svg,on,stage_dir,timeout=args.artwork_timeout if layout else None)
    result={"input_sha256":sha(src),"same_svg":a.read_bytes()==b.read_bytes(),
            "base_sha256":sha(a),"candidate_sha256":sha(b),"bytes":[a.stat().st_size,b.stat().st_size]}
    if name=="0020":
        old=folder/"original.svg"
        execute(args,src,old,False,original=True)
        result["same_baseline_as_original"]=a.read_bytes()==old.read_bytes()
        assert result["same_baseline_as_original"]
    if bounds is not None or not result["same_svg"]:
        gray=np.asarray(Image.open(src).convert("L"))
        x0,y0,x1,y1=bounds or (0,0,gray.shape[1],gray.shape[0])
        r=np.s_[y0:y1,x0:x1]
        cut=split_ink(gray if name=="0020" or bounds is None else gray[r])
        result["cutoff"]=cut
        if name=="0020":
            cols=[x-x0 for x in (535,570,600,645,675,710)]
        else:
            cols=list(map(int,np.linspace((x1-x0)*.2,(x1-x0)*.8,6)))
        for svg in (a,b):
            dest=folder/f"{svg.stem}.png"
            emitted=render(svg,dest)
            result[svg.stem]={"whole":score(gray,emitted,cut),"window":score(gray[r],emitted[r],cut),
                              "probes":probes(gray[r]<=cut,emitted[r]<=cut,cols)}
            if keep_stages:
                labels=np.asarray(Image.open(folder/svg.stem/"01-labels.ppm").convert("L"))
                result[svg.stem]["initial_palette_levels"]=np.unique(labels).tolist()
                result[svg.stem]["initial_probes"]=probes(gray[r]<=cut,labels[r]<=cut,cols)
            if layout:
                original=Image.open(src).convert("RGBA")
                original=Image.alpha_composite(Image.new("RGBA",original.size,"white"),original).convert("RGB")
                colors=np.asarray(Image.open(dest).convert("RGB"))
                if colors.shape!=np.asarray(original).shape:
                    raise ValueError(f"changed SVG dimensions for {name}")
                result[svg.stem]["rgb_mae"]=float(np.abs(np.asarray(original,dtype=float)-colors).mean())
    return result

def technical(args):
    tests=[(name, TECH/name/"source.png", bounds, expected) for name,bounds,expected in FROZEN]
    tests.extend((name,args.decalque_technical/f"{name}.png",bounds,expected)
                 for name,bounds,expected in EXTRA)
    for name in ("p122-b005","p124-b004","p184-b005","p199-b001","p214-b009"):
        path=args.decalque_technical/f"{name}.png"
        w,h=Image.open(path).size
        tests.append((name,path,(0,0,w,h),None))
    rows={}
    with ThreadPoolExecutor(max_workers=min(args.workers,5)) as pool:
        jobs={pool.submit(compare,args,name,src,args.output/"technical"/name,bounds,digest):name
              for name,src,bounds,digest in tests}
        for job in as_completed(jobs):
            name=jobs[job]
            rows[name]=job.result()
            print("drawing",name,rows[name]["same_svg"],
                  [round(rows[name][k]["whole"]["mae"],3) for k in ("base","candidate")],flush=True)
    target=rows["0020"]
    assert target["base"]["initial_probes"]["missing"]==156, "baseline no longer reproduces the loss"
    assert target["candidate"]["initial_probes"]["counts"]==[26]*6
    assert target["candidate"]["initial_probes"]["merged"]==0
    assert target["candidate"]["probes"]["missing"]==0
    assert target["candidate"]["probes"]["counts"]==[26]*6
    assert target["candidate"]["probes"]["merged"]==0
    assert target["candidate"]["whole"]["mae"] < target["base"]["whole"]["mae"]
    return dict(sorted(rows.items()))

def artwork(args):
    corpus=args.repo/"bench/data/corpus_raster"
    jpeg=sorted(corpus.glob("*/web/*.jpg"))
    assert len(jpeg)==246
    png=[p.parent.parent/"128ss"/(p.stem+".png") for p in jpeg]
    logos=sorted((args.repo/"web/samples").glob("*.png"))
    cases=[(str(p.relative_to(args.repo)),p) for p in png+jpeg+logos]
    def job(name,src):
        with tempfile.TemporaryDirectory(dir=args.output) as scratch:
            folder=Path(scratch)
            try:
                r=compare(args,name,src,folder,layout=True)
            except subprocess.TimeoutExpired:
                phase = "candidate" if (folder/"base.svg").exists() else "base"
                return name, {"input_sha256":sha(src),"status":"timeout","phase":phase,
                              "seconds":args.artwork_timeout}
            if not r["same_svg"]:
                dest=args.output/"changed"/name
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copytree(folder,dest,dirs_exist_ok=True)
            return name,r
    rows={}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        fs=[pool.submit(job,name,src) for name,src in cases]
        with (args.output/"artwork-progress.jsonl").open("w") as journal:
            for i,f in enumerate(as_completed(fs),1):
                name,res=f.result()
                rows[name]=res
                journal.write(json.dumps({name:res})+"\n")
                journal.flush()
                if i%50==0 or not res.get("same_svg"):
                    print("artwork",i,len(cases),name,res.get("same_svg",res.get("status")),flush=True)
    return dict(sorted(rows.items()))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("inkvec","original","repo","bateia","decalque-technical","output"):
        parser.add_argument("--"+key,type=Path,required=True)
    parser.add_argument("--artwork-timeout",type=int,default=90,help="seconds per artwork trace")
    parser.add_argument("--workers",type=int,default=10)
    parser.add_argument("--group",choices=("technical","artwork","both"),default="both")
    args=parser.parse_args()
    args.output=args.output.resolve()
    args.output.mkdir(parents=True,exist_ok=True)
    evidence(args)
    for group,fn in (("technical",technical),("artwork",artwork)):
        if args.group in (group,"both"):
            (args.output/f"{group}.json").write_text(json.dumps(fn(args),indent=2)+"\n")

if __name__=="__main__":
    main()
