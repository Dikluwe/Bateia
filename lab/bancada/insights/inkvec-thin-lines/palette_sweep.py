"""Vary only the palette cap while observing the first label map."""
import argparse
import json
import os
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image

from bench import TECH, probes, score, split_ink

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--instrumented",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
args=parser.parse_args()
source=TECH/"0020"/"source.png"
gray=np.asarray(Image.open(source).convert("L"))
cut=split_ink(gray)
region=np.s_[164:371,530:717]
ref=gray[region]
columns=[x-530 for x in (535,570,600,645,675,710)]
rows={}
for cap in (2,3,4,6,8,64):
    out=args.output/f"cap-{cap}"
    out.mkdir(parents=True,exist_ok=True)
    env=os.environ|{"INKVEC_THIN_STAGES":str(out.resolve()),"RAYON_NUM_THREADS":"2","INKVEC_PALDBG":"1"}
    result=subprocess.run([args.instrumented,source,"-o",out/"trace.svg","--mode","quality",
                           "--no-gradients","--colors",str(cap),"--sr","off","--restore","off"],
                           check=True,env=env,capture_output=True)
    (out/"diag.log").write_bytes(result.stderr)
    colors=np.asarray(Image.open(out/"01-labels.ppm"))
    projected=np.asarray(Image.fromarray(colors).convert("L"))
    palette=np.unique(colors.reshape(-1,3),axis=0)
    rows[cap]={"palette_rgb":palette.tolist(),"gray_values":np.unique(projected).tolist(),
               **score(ref,projected[region],cut), **probes(ref<=cut,projected[region]<=cut,columns)}
    print(cap, rows[cap]["gray_values"], rows[cap]["counts"],flush=True)
(args.output/"palette-sweep.json").write_text(json.dumps(rows,indent=2)+"\n")
