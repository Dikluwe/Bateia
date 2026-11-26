"""Fit a continuous pen stroke to the exposed end of the first left callout."""
import json
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.optimize import least_squares

from features import FEATURES, HERE, SIZE, arrange, measure, render_gray, tag


def fit_stroke(gray, view, scale):
    x, y, w, h = view
    target = 1 - gray[y*scale:(y+h)*scale, x*scale:(x+w)*scale]/255
    yy, xx = np.indices(target.shape, dtype=float)
    xx = x+(xx+.5)/scale
    yy = y+(yy+.5)/scale
    mass = target.sum(axis=0)
    active = mass > .25
    occupied = xx[0, active]
    center = (yy[:, active]*target[:, active]).sum(axis=0)/mass[active]
    slope, intercept = np.polyfit(occupied, center, 1, w=np.sqrt(mass[active]))
    radius = np.median(mass[active])/scale/2/np.sqrt(1+slope*slope)

    def residual(params):
        seam_y, slope, tip, radius = params
        start_x = x-2
        start_y = seam_y-2*slope
        length = tip-start_x
        proj = np.clip((xx-start_x+(yy-start_y)*slope)/(1+slope*slope), 0, length)
        distance = np.hypot(xx-start_x-proj, yy-start_y-proj*slope)
        predicted = np.clip(.5+(radius-distance)*scale, 0, 1)
        return (predicted-target).ravel()

    guess = [intercept+slope*x, slope, occupied[-1]-radius, radius]
    seam, slope, tip, radius = least_squares(residual, guess, diff_step=.001).x
    return {"x1": x-2, "y1": seam-2*slope,
            "x2": tip, "y2": seam+(tip-x)*slope,
            "stroke-width": radius*2}


def preview(master, result, destination):
    region = (255, 130, 85, 41)
    x,y,w,h = region
    panels = []
    for root in (master, result):
        image = render_gray(root, (0,0,*SIZE), 8)
        panels.append(Image.fromarray(image[y*8:(y+h)*8, x*8:(x+w)*8])
                      .resize((340,164), Image.Resampling.LANCZOS))
    sheet = Image.new("RGB", (724,226), "#f2f5f8")
    artist = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans.ttf", 16)
    for left, label, panel in zip((16,368), ("Potrace 4×", "Traço contínuo com ponta redonda"), panels, strict=True):
        artist.text((left,16), label, font=font, fill="#17334b")
        sheet.paste(panel, (left,44))
    sheet.save(destination/"callout-pen-preview.png", optimize=True)


def run():
    folder = HERE/"results/p129-b007"
    master = ET.parse(HERE.parent/"results/p129-b007/potrace-grid4.svg").getroot()
    page = (0,0,*SIZE)
    reference = {scale: render_gray(master,page,scale) for scale in (1,4)}
    x,y,w,h = FEATURES["esquerda-1"]
    view = (x+1,y+1,w-2,h-2)
    params = fit_stroke(reference[4], view, 4)
    line = ET.Element(tag("line"), {key:f"{value:.4f}" for key,value in params.items()})
    line.attrib.update({"id":"traco-primeira-chamada", "stroke":"#000000",
                        "stroke-linecap":"round", "fill":"none",
                        "aria-label":"Traço da primeira chamada à esquerda"})
    result = arrange(master, [(view,line)])
    checks = {}
    left,top,width,height = view
    for scale, a in reference.items():
        b = render_gray(result,page,scale)
        outside = np.ones_like(a,dtype=bool)
        outside[top*scale:(top+height)*scale,left*scale:(left+width)*scale] = False
        metrics = measure(a<128,b<128,scale)
        checks[str(scale)] = {"outside_gray_exact":bool(np.array_equal(a[outside],b[outside])), **metrics}
    assert all(c["outside_gray_exact"] and c["ink"]["one_to_one"] and c["holes"]["one_to_one"]
               and c["max_distance_px"] <= 1.25 for c in checks.values()), checks
    before = render_gray(result,page,1)
    stroke_width = line.get("stroke-width")
    editable = result.find(f".//{tag('line')}[@id='traco-primeira-chamada']")
    editable.set("stroke-width",str(float(stroke_width)+1))
    after = render_gray(result,page,1)
    changed = before != after
    assert 0 < changed.sum() == changed[top:top+height,left:left+width].sum()
    editable.set("stroke-width",stroke_width)
    ET.ElementTree(result).write(folder/"hybrid-pen-callout.svg",encoding="unicode")
    data = {"stroke":params,"clip":view,"comparison":checks,
            "width_probe":{"width_increase_px":1,"changed_pixels":int(changed.sum()),"outside_changed":0}}
    (folder/"pen-metrics.json").write_text(json.dumps(data,indent=2)+"\n")
    preview(master,result,folder)
    print(data)


if __name__ == "__main__":
    run()
