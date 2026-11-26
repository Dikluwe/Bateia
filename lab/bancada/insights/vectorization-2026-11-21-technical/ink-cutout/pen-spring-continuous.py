"""Rebuild visible coil runs from uninterrupted editable spline centerlines."""
import json
import re
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import splprep, splev
from scipy.ndimage import distance_transform_edt

from features import HERE, SIZE, measure, render_gray, tag

PAGE = (0, 0, *SIZE)
CORE = (500, 364, 153, 94)
PROTECTED = ((548, 397, 82, 61), (643, 374, 10, 8),
             (500, 449, 48, 9), (630, 450, 23, 8))
HATCHES = ((548, 397, 82, 62), (489, 459, 184, 29))


def window(image, box, scale=1):
    x, y, w, h = box
    return image[y*scale:(y+h)*scale, x*scale:(x+w)*scale]


def box_path(x, y, w, h):
    return f"M{x} {y}h{w}v{h}h{-w}Z"


def runs_path(mask):
    """Serialize the union of pixel-aligned rectangles without nested clipping."""
    active = {}
    parts = []
    for y, row in enumerate(np.vstack((mask, np.zeros_like(mask[:1])))):
        runs = {tuple(pair) for pair in
                np.flatnonzero(np.diff(np.pad(row.astype(np.int8), 1))).reshape(-1, 2)}
        for left, right in sorted(active.keys() - runs):
            start = active.pop((left, right))
            parts.append(box_path(left, start, right-left, y-start))
        for span in runs:
            active.setdefault(span, y)
    return "".join(parts)


def spline(name, points, distance, smoothing=.10):
    tck, _ = splprep(points.T, s=smoothing*len(points), k=3)
    breaks = np.unique(tck[0])
    fmt = lambda p: " ".join(f"{v:.3f}" for v in p)
    path = ["M"+fmt(splev(0, tck))]
    for start, stop in zip(breaks[:-1], breaks[1:], strict=True):
        p, q = (np.asarray(splev(t,tck)) for t in (start,stop))
        dp, dq = (np.asarray(splev(t,tck,der=1))*(stop-start)/3 for t in (start,stop))
        path.append(f"C{fmt(p+dp)} {fmt(q-dq)} {fmt(q)}")
    sample = (points*2).astype(int)
    width = (2*np.median(distance[sample[:,1],sample[:,0]])-.38)*1.13
    return ET.Element(tag("path"), {"id":f"eixo-mola-{name}", "d":" ".join(path),
        "stroke-width":f"{width:.3f}", "fill":"none", "stroke":"#000000",
        "stroke-linecap":"round", "stroke-linejoin":"round"})


def compose(root, replacement, distance):
    defs = root.find(tag("defs"))
    removed = replacement.copy()
    for clip in list(defs):
        identifier = clip.get("id")
        if not re.fullmatch(r"view-\d+", identifier):
            continue
        # Previous callout/turn clips are single rectangles.
        rect = clip.find(tag("rect"))
        box = tuple(int(rect.get(key)) for key in ("x","y","width","height"))
        window(removed,box)[:] = True
        keep = np.zeros_like(replacement)
        window(keep,box)[:] = ~window(replacement,box)
        if np.all(window(keep,box)):
            continue
        if not keep.any():
            for group in root.findall(tag("g")):
                if group.get("clip-path") == f"url(#{identifier})":
                    root.remove(group)
            defs.remove(clip)
            continue
        clip.remove(rect)
        ET.SubElement(clip,tag("path"),{"d":runs_path(keep)})
    preserved = defs.find(f"./{tag('clipPath')}[@id='preserved']/{tag('path')}")
    preserved.set("d",box_path(*PAGE)+runs_path(removed))
    coil_clip = ET.SubElement(defs,tag("clipPath"),{"id":"mola-reconstruida"})
    ET.SubElement(coil_clip,tag("path"),{"d":runs_path(replacement)})
    group = ET.SubElement(root,tag("g"),{"id":"mola-tracos-continuos","clip-path":"url(#mola-reconstruida)"})
    supports = json.loads((HERE/"spring-axis-support.json").read_text())
    for name, points in supports.items():
        group.append(spline(name,np.asarray(points),distance))
    return group


def preview(images, folder):
    sheet = Image.new("RGB",(1016,394),"#f2f5f8")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans.ttf",16)
    for x,label,image in zip((16,516),("Trechos separados","Eixos contínuos com largura editável"),images,strict=True):
        draw.text((x,13),label,font=font,fill="#17334b")
        region = Image.fromarray(window(image,(495,355,162,109),4))
        sheet.paste(region.resize((484,326), Image.Resampling.LANCZOS),(x,43))
    sheet.save(folder/"spring-continuous-preview.png",optimize=True)


def run():
    folder = HERE/"results/p129-b007"
    master = ET.parse(HERE.parent/"results/p129-b007/potrace-grid4.svg").getroot()
    root = ET.parse(folder/"hybrid-pen-callouts-spring.svg").getroot()
    old = {s:render_gray(root,PAGE,s) for s in (1,4)}
    replacement = np.zeros(SIZE[::-1],dtype=bool)
    window(replacement,CORE)[:] = True
    for box in PROTECTED:
        window(replacement,box)[:] = False
    distance = distance_transform_edt(render_gray(master,PAGE,2)<128)/2
    group = compose(root,replacement,distance)
    checks = {}
    images = {}
    for scale in old:
        original = render_gray(master,PAGE,scale)
        after = render_gray(root,PAGE,scale)
        images[scale] = after
        outside = ~replacement.repeat(scale,0).repeat(scale,1)
        outside_before, outside_after = old[scale][outside], after[outside]
        exact = bool(np.array_equal(outside_before<128, outside_after<128))
        gray_difference = np.abs(outside_before.astype(int)-outside_after.astype(int))
        hatch = sum(np.count_nonzero(window(original,b,scale)!=window(after,b,scale)) for b in HATCHES)
        metrics = measure(original<128,after<128,scale)
        checks[str(scale)] = {"outside_mask_exact":exact,
                              "outside_gray_pixels_changed":int(np.count_nonzero(gray_difference)),
                              "outside_gray_max_delta":int(gray_difference.max(initial=0)),
                              "hatch_pixels_changed":hatch,**metrics}
        assert exact and gray_difference.max(initial=0)<=1 and hatch == 0
        assert metrics["ink"]["one_to_one"] and metrics["holes"]["one_to_one"], checks

    visible = {}
    for shape in list(group):
        width = shape.get("stroke-width")
        shape.set("stroke-width",str(float(width)+1))
        changed = images[1] != render_gray(root,PAGE,1)
        assert not changed[~replacement].any()
        shape.set("stroke-width",width)
        if changed.any():
            visible[shape.get("id")] = int(changed.sum())
        else:
            group.remove(shape)
    assert np.array_equal(images[4],render_gray(root,PAGE,4))
    ET.ElementTree(root).write(folder/"hybrid-spring-continuous.svg",encoding="unicode")
    record = {"replacement":CORE,"protected":PROTECTED,"comparison":checks,"width_probe":visible}
    (folder/"spring-continuous-metrics.json").write_text(json.dumps(record,indent=2)+"\n")
    split = ET.parse(folder/"hybrid-pen-spring-diagonals.svg").getroot()
    preview((render_gray(split,PAGE,4),images[4]),folder)
    print(json.dumps(record,indent=2))


if __name__ == "__main__":
    run()
