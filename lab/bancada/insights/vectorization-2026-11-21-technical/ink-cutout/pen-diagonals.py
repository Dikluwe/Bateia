"""Smooth isolated diagonal coil runs while leaving the junctions and hatching intact."""
import copy
import json
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.optimize import least_squares

from features import HERE, SIZE, measure, render_gray, tag

# Endpoints near the axes of individual marks, in the original raster coordinates.
# The cuts stop before the original intersections or the previously smoothed turns.
SEEDS = {
    "superior-esquerda": (518, 368, 525, 366),
    "descida-esquerda": (522, 386.5, 539, 392),
    "subida-superior": (545, 374.5, 572, 366.5),
    "descida-superior-esquerda": (546, 380.4, 563, 385.4),
    "descida-superior-direita": (586, 369, 604, 374.5),
    "subida-superior-direita": (582, 386, 603, 380.5),
    "subida-junto-volta-direita": (624, 374.6, 635, 371.2),
    "diagonal-longa-direita": (606, 394, 639, 384.5),
    "subida-central-esquerda": (520, 403.7, 534, 399.2),
    "descida-central-esquerda": (521, 422.8, 541, 428),
    "subida-inferior-esquerda": (515, 440.7, 539, 434.8),
    "retorno-inferior-esquerda": (514, 455.4, 527, 452.2),
    "descida-central-direita": (632, 404.6, 636, 406.4),
    "subida-central-direita": (632, 424.4, 641, 422.3),
}
PAGE = (0, 0, *SIZE)
HATCHES = ((548,397,82,62), (489,459,184,29))
MOLA = (493,355,164,106)
SCALE = 4


def crop(array, bounds, scale):
    x,y,w,h = bounds
    return array[y*scale:(y+h)*scale, x*scale:(x+w)*scale]


def propose(reference, name, seed):
    x0,y0,x1,y1 = seed
    slope = (y1-y0)/(x1-x0)
    margin = 2.75
    low = int(np.floor(min(y0,y1)-margin))
    high = int(np.ceil(max(y0,y1)+margin))
    bounds = (x0,low,x1-x0,high-low)
    target = 1 - crop(reference,bounds,SCALE)/255
    yy,xx = np.indices(target.shape)
    x = (xx+.5)/SCALE
    y = low+(yy+.5)/SCALE
    include = abs(y - y0 - slope*x) < margin
    x,y,target = x[include],y[include],target[include]
    length = x1-x0

    def residual(args):
        left,right,radius = args
        direction = (right-left)/length
        distance = abs(y-left-direction*x)/np.hypot(1,direction)
        return np.clip(.5+(radius-distance)*SCALE,0,1)-target

    left,right,radius = least_squares(residual,[y0,y1,1.45],
        bounds=([y0-1.25,y1-1.25,.7],[y0+1.25,y1+1.25,2.2])).x
    direction = (right-left)/length
    line = ET.Element(tag("line"), {
        "id":f"mola-diagonal-{name}", "x1":str(x0-2), "x2":str(x1+2),
        "y1":f"{left-2*direction:.4f}", "y2":f"{right+2*direction:.4f}",
        "stroke":"#000000", "stroke-width":f"{radius*2:.4f}", "stroke-linecap":"round",
        "fill":"none"})
    contour = f"M{x0} {y0-margin}L{x1} {y1-margin}L{x1} {y1+margin}L{x0} {y0+margin}Z"
    return (bounds, contour, line)


def compose(previous, proposals):
    root = copy.deepcopy(previous)
    defs = ET.SubElement(root, tag("defs"))
    for i,(_, contour,_) in enumerate(proposals):
        clip = ET.SubElement(defs,tag("clipPath"),{"id":f"diagonal-clip-{i}"})
        ET.SubElement(clip,tag("path"),{"d":contour})
    preserved = root.find(f".//{tag('clipPath')}[@id='preserved']/{tag('path')}")
    if preserved is None:
        raise ValueError("Expected the previous drawing's preserved Potrace layer")
    preserved.set("d", preserved.get("d") + "".join(p[1] for p in proposals))
    for i,(_,_,line) in enumerate(proposals):
        group = ET.SubElement(root,tag("g"),{"clip-path":f"url(#diagonal-clip-{i})"})
        group.append(copy.deepcopy(line))
    return root


def check(previous, proposals, references):
    result = compose(previous,proposals)
    checks = {}
    for scale,before in references.items():
        after = render_gray(result,PAGE,scale)
        outside = np.ones_like(before,dtype=bool)
        for bounds,_,_ in proposals:
            crop(outside,bounds,scale)[:] = False
        checks[str(scale)] = {
            "outside_exact": bool(np.array_equal(before[outside],after[outside])),
            "hatch_pixels_changed": sum(np.count_nonzero(crop(before,box,scale)!=crop(after,box,scale))
                                        for box in HATCHES),
            **measure(before<128,after<128,scale)
        }
    return result,checks


def passes(checks):
    return all(row["outside_exact"] and row["hatch_pixels_changed"] == 0
               and row["ink"]["one_to_one"] and row["holes"]["one_to_one"]
               and row["max_distance_px"] <= 1.5 for row in checks.values())


def preview(before, after, folder, proposals):
    sheet = Image.new("RGB",(866,359),"#f2f5f8")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans.ttf",16)
    for left,title,art in zip((18,439),("Versão anterior","Diagonais suavizadas"),(before,after),strict=True):
        draw.text((left,14),title,font=font,fill="#17334b")
        panel = Image.fromarray(crop(art,MOLA,SCALE)).resize((409,264),Image.Resampling.LANCZOS)
        sheet.paste(panel,(left,44))
    draw.text((18,327),f"{len(proposals)} diagonais com largura editável · hachuras preservadas",
              font=font,fill="#17334b")
    sheet.save(folder/"spring-diagonals-preview.png",optimize=True)


def run():
    folder = HERE/"results/p129-b007"
    base = ET.parse(folder/"hybrid-pen-callouts-spring.svg").getroot()
    references = {s:render_gray(base,PAGE,s) for s in (1,4)}
    selected, evidence = [], {}
    for name,seed in SEEDS.items():
        proposal = propose(references[SCALE],name,seed)
        _, metrics = check(base,[*selected,proposal],references)
        accepted = passes(metrics)
        evidence[name] = {"accepted":accepted, "bounds":proposal[0],
                          "axis":proposal[2].attrib,"comparison_with_prior_selections":metrics}
        if accepted:
            selected.append(proposal)
        print(name,accepted,[round(v["max_distance_px"],3) for v in metrics.values()],flush=True)
    if not selected:
        raise ValueError("No diagonal passed the preservation checks")
    result, final = check(base,selected,references)
    assert passes(final), final
    potrace = ET.parse(HERE.parent/"results/p129-b007/potrace-grid4.svg").getroot()
    original_checks = {}
    for scale in references:
        original = render_gray(potrace,PAGE,scale)
        exported = render_gray(result,PAGE,scale)
        metrics = measure(original<128,exported<128,scale)
        hatch_delta = sum(np.count_nonzero(crop(original,box,scale) != crop(exported,box,scale))
                          for box in HATCHES)
        assert metrics["ink"]["one_to_one"] and metrics["holes"]["one_to_one"] and hatch_delta == 0
        original_checks[str(scale)] = {**metrics,"hatch_pixels_changed":hatch_delta}
    before = render_gray(result,PAGE,1)
    probes = {}
    for bounds,_,line in selected:
        sid = line.get("id")
        node = result.find(f".//*[@id='{sid}']")
        width = node.get("stroke-width")
        node.set("stroke-width",str(float(width)+1))
        delta = render_gray(result,PAGE,1)!=before
        node.set("stroke-width",width)
        assert 0 < delta.sum() == crop(delta,bounds,1).sum()
        probes[sid] = int(delta.sum())

    ET.ElementTree(result).write(folder/"hybrid-pen-spring-diagonals.svg",encoding="unicode")
    (folder/"spring-diagonals-metrics.json").write_text(json.dumps(
        {"parts":evidence,"assembled":final,"potrace_comparison":original_checks,
         "width_probe_plus_1px":probes},indent=2)+"\n")
    preview(references[4],render_gray(result,PAGE,4),folder,selected)


if __name__ == "__main__":
    run()
