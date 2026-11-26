"""Slice a synthetic hollow spacer mesh and compare its SVG to raster tracing."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw

PIN = "063398552190e9e8a1077338d6cbc4e902c387ed"
FILES = ("docs/DESIGN.md", "docs/algorithm/05-gradients.md",
         "docs/algorithm/13-emit.md", "docs/theory/optimal.md")


def bateia(repo, binary, out):
    ref = dict(owner="logolabs", repo="inkvec", commit=PIN)
    items = []
    for file in FILES:
        data = subprocess.check_output(["git","-C",repo,"show",f"{PIN}:{file}"])
        items.append(dict(kind="file",ref=ref,path=file,content=data.decode(),
                          content_hash=hashlib.sha256(data).hexdigest()))
    bundle = out/"bundles.json"
    bundle.write_text(json.dumps([dict(schema_version="1",repository=ref,items=items,complete=False)]))
    subprocess.run([binary,"idea","insights","explore","--bundles",bundle,
                    "--question","SVG raster vectorization editable boundaries repeated hatching compared to a geometric section",
                    "--algorithm-ideas","--output",out/"exploration.json"],check=True)


def make_mesh():
    count = 96
    # Arbitrary illustration coordinates for a generic spacer.
    rings = [(105, 0), (105, 118), (48, 118), (48, 0)]
    theta = (np.arange(count)+.5)*2*np.pi/count
    vertices = np.array([(r*np.cos(t), r*np.sin(t), z) for r,z in rings for t in theta])
    faces = [(k*count+i,k*count+(i+1)%count,((k+1)%4)*count+(i+1)%count,((k+1)%4)*count+i)
             for k in range(4) for i in range(count)]
    return vertices, faces


def section(vertices, faces):
    neighbors = {}
    for face in faces:
        hits = []
        for a,b in zip(face,face[1:]+face[:1],strict=True):
            u,v = vertices[a],vertices[b]
            if (u[1]<0)==(v[1]<0):
                continue
            q=u+(v-u)*(-u[1]/(v[1]-u[1]))
            hits.append(tuple(round(float(q[k]),6) for k in (0,2)))
        if hits:
            a,b = hits
            neighbors.setdefault(a,[]).append(b)
            neighbors.setdefault(b,[]).append(a)
    assert neighbors and all(len(v)==2 for v in neighbors.values())
    contours = []
    while neighbors:
        first = min(neighbors)
        contour = [first]
        last, point = first,neighbors[first][0]
        while point!=first:
            contour.append(point)
            nxt, = (q for q in neighbors[point] if q!=last)
            last,point=point,nxt
        for q in contour:
            del neighbors[q]
        contours.append(contour)
    assert len(contours)==2 and all(len(c)==4 for c in contours)
    return contours


def svg(contours):
    paths = ["M"+" ".join(f"{180+x:.3f},{152-z:.3f}" for x,z in c)+"Z" for c in contours]
    pattern = ('<pattern id="hachura" width="8" height="8" patternUnits="userSpaceOnUse" '
               'patternTransform="rotate(40)"><path d="M4 0V8" stroke="#222" stroke-width="2"/></pattern>')
    elements = "".join(f'<path id="face-{i}" d="{d}" fill="url(#hachura)" stroke="#222" stroke-width="2"/>'
                       for i,d in enumerate(paths,1))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="360" height="188" viewBox="0 0 360 188">'
            f'<defs>{pattern}</defs>{elements}</svg>\n')


def raster(file, dest):
    subprocess.run(["rsvg-convert","-b","white","-o",dest,file],check=True)
    return np.asarray(Image.open(dest).convert("L"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("output","repo","bateia","inkvec"):
        p.add_argument("--"+name,type=Path,required=True)
    a = p.parse_args()
    out=a.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    bateia(a.repo,a.bateia,out)
    vertices,faces=make_mesh()
    (out/"bucha.obj").write_text("".join("v "+" ".join(f"{x:.8f}" for x in p)+"\n" for p in vertices)
        +"".join("f "+" ".join(str(i+1) for i in f)+"\n" for f in faces))
    contours=section(vertices,faces)
    source=out/"corte.svg"
    source.write_text(svg(contours))
    ref=raster(source,out/"raster.png")
    traced=out/"inkvec.svg"
    subprocess.run([a.inkvec,out/"raster.png","-o",traced,"--mode","quality",
                    "--restore","off","--sr","off"],env=os.environ|{"RAYON_NUM_THREADS":"2"},
                   check=True,capture_output=True)
    approx=raster(traced,out/"inkvec.png")
    overlap=int(((ref<128)&(approx<128)).sum())/int(((ref<128)|(approx<128)).sum())
    results={"model_vertices":len(vertices),"section_regions":len(contours),"cad_bytes":source.stat().st_size,
             "inkvec_bytes":traced.stat().st_size,"inkvec_iou":overlap,
             "inkvec_grayscale_mae":float(np.abs(ref.astype(float)-approx).mean()),
             "inkvec_paths":traced.read_text().count("<path"),
             "inkvec_patterns":traced.read_text().count("<pattern")}
    (out/"metrics.json").write_text(json.dumps(results,indent=2)+"\n")
    panel=Image.new("RGB",(744,225),"#eaf0f6")
    draw=ImageDraw.Draw(panel)
    for i,(label,image) in enumerate([("Corte gerado do modelo 3D",ref),("Inkvec sobre o raster desse corte",approx)]):
        x=8+i*368
        draw.text((x,6),label,fill="#172a40",font_size=14)
        panel.paste(Image.fromarray(image).convert("RGB"),(x,28))
    panel.save(out/"comparacao.png")
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    main()
