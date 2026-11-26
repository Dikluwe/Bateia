"""Collect Inkvec stage evidence and ablations on real raster input."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"inkvec-patterns"))
from detect import render, score, split_ink
from track_hatches import EXTRA, FROZEN, TECH, runs

PIN = "063398552190e9e8a1077338d6cbc4e902c387ed"
FILES = (
    "crates/inkvec-trace/src/lib.rs", "crates/inkvec-trace/src/color.rs",
    "crates/inkvec-trace/src/regions.rs", "crates/inkvec-trace/src/gradient/bands.rs",
    "crates/inkvec-trace/src/gradient/carve.rs", "crates/inkvec-cli/src/pipeline.rs",
    "docs/algorithm/05-gradients.md",
)
MODES = {
    "gray-2":({},[],False),
    "gray-auto":({},[],False),
    "gray-3":({},["--colors","3"],False),
    "no-gradients":({},["--no-gradients"],False),
    "no-absorb":({"INKVEC_NO_ABSORB":"1"},[],False),
    "no-carve":({"INKVEC_NO_CARVE":"1"},[],False),
    "no-boundary":({"INKVEC_BOPT":"0"},[],False),
    "otsu-2":({},[],True),
}
STAGES = ("01-labels","02-despeckle","03-blends","04-gradient-merge","05-carve")
HASH = lambda data: hashlib.sha256(data).hexdigest()


def evidence(args):
    ref = dict(owner="logolabs",repo="inkvec",commit=PIN)
    items = []
    for path in FILES:
        data = subprocess.check_output(["git","-C",args.repo,"show",f"{PIN}:{path}"])
        items.append(dict(kind="file",ref=ref,path=path,content=data.decode(),content_hash=HASH(data)))
    bundle = args.output/"bundles.json"
    bundle.write_text(json.dumps([dict(schema_version="1",repository=ref,items=items,complete=False)]))
    subprocess.run([args.bateia,"idea","insights","explore","--bundles",bundle,
        "--question","Thin lines lost labels palette classify despeckle blend absorption merge gradient residual carve edge geometry",
        "--algorithm-ideas","--output",args.output/"exploration.json"],check=True)


def probes(ref, cur, columns):
    reference, actual = [runs(ref[:,x]) for x in columns], [runs(cur[:,x]) for x in columns]
    missing = merged = splits = 0
    for expected, observed in zip(reference,actual,strict=True):
        correspondence = [[m<b and a<n for m,n in observed] for a,b in expected]
        missing += sum(not any(row) for row in correspondence)
        splits += sum(sum(row)>1 for row in correspondence)
        merged += sum(sum(col)>1 for col in zip(*correspondence))
    return dict(reference_counts=[len(x) for x in reference], counts=[len(x) for x in actual],
                missing=missing, merged=merged, split=splits,
                exact_columns=sum(a==b for a,b in zip(reference,actual,strict=True)))


def evaluate(args, case, mode):
    name,bounds,sha,source = case
    assert HASH(source.read_bytes())==sha, source
    gray = np.asarray(Image.open(source).convert("L"))
    x0,y0,x1,y1 = bounds
    region = np.s_[y0:y1,x0:x1]
    cut = split_ink(gray if name=="0020" else gray[region])
    mask = gray<=cut
    cols = ([x-x0 for x in (535,570,600,645,675,710)] if name=="0020" else
            list(map(int,np.linspace((x1-x0)*.2,(x1-x0)*.8,6))))
    work = args.output/name/mode
    work.mkdir(parents=True,exist_ok=True)
    environment,flags,binary = MODES[mode]
    src = source
    if binary:
        src = work/"otsu.png"
        Image.fromarray(np.where(mask,0,255).astype("uint8")).save(src)
    output = work/"out.svg"
    env = os.environ | environment | {"INKVEC_THIN_STAGES":str(work),"INKVEC_DIAG":"1","RAYON_NUM_THREADS":"2"}
    command = [src,"-o",output,"--mode","quality","--restore","off","--sr","off",*flags]
    if mode not in ("gray-auto","gray-3"):
        command.extend(["--colors","2"])
    receipt = subprocess.run([args.instrumented,*command],env=env,check=True,capture_output=True)
    (work/"diag.log").write_bytes(receipt.stderr)
    report = dict(source_sha256=sha,bounds=bounds,threshold=cut,columns=[x+x0 for x in cols],
                  svg_sha256=HASH(output.read_bytes()), stages={})
    if mode=="gray-2":
        command[2] = work/"original.svg"
        subprocess.run([args.inkvec,*command],env=os.environ|{"RAYON_NUM_THREADS":"2"},check=True,capture_output=True)
        report["byte_identical_to_original"] = output.read_bytes()==command[2].read_bytes()
        assert report["byte_identical_to_original"],name

    prior = None
    for stage in (*STAGES,"svg"):
        # PPMs are diagnostic colour projections on the label grid, not renders of SVG geometry.
        if stage=="svg":
            values = render(output,work/"out.png")
        else:
            dump = work/f"{stage}.ppm"
            if not dump.exists():
                raise RuntimeError(f"unexpected route: no {dump}")
            values = np.asarray(Image.open(dump).convert("L"))
        assert values.shape==gray.shape
        part = values[region]
        probe = probes(mask[region],part<=cut,cols)
        entry = score(gray[region],part,cut) | probe
        if stage!="svg":
            tags = np.fromfile(work/f"{stage}.u16",dtype="<u2").reshape(gray.shape)
            if prior is not None:
                entry["label_pixels_changed"] = int(np.count_nonzero(tags[region]!=prior))
            prior = tags[region]
        if name=="0020":
            entry["counts_at_thresholds"] = {str(c):[len(runs(part[:,x]<=c)) for x in cols]
                                             for c in (96,132,160)}
        report["stages"][stage] = entry
    print(name,mode,[(k,round(m["iou"],3),m["missing"],m["counts"]) for k,m in report["stages"].items()],flush=True)
    return name,mode,report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("output","decalque-technical","repo","bateia","inkvec","instrumented"):
        parser.add_argument("--"+key,type=Path,required=True)
    parser.add_argument("--workers",type=int,default=4)
    parser.add_argument("--only-three",action="store_true",help="run only the three-color control on 0020")
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True,exist_ok=True)
    evidence(args)
    cases = [(name,box,sha,TECH/name/"source.png") for name,box,sha in FROZEN]
    cases += [(name,box,sha,args.decalque_technical/f"{name}.png") for name,box,sha in EXTRA[:2]]
    tasks = [(case,mode) for case in cases for mode in MODES
             if case[0]=="0020" or mode in ("gray-2","gray-auto","no-gradients","otsu-2")]
    if args.only_three:
        tasks = [(cases[0],"gray-3")]
    results = {}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for name,mode,record in pool.map(lambda task:evaluate(args,*task),tasks):
            results.setdefault(name,{})[mode] = record
    (args.output/"metrics.json").write_text(json.dumps(results,indent=2)+"\n")


if __name__=="__main__":
    main()
