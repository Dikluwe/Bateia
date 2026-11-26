"""Redraw callout ends and unobstructed spring turns as editable pen strokes."""
import json
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.optimize import least_squares

from features import FEATURES, HERE, SIZE, arrange, measure, render_gray, tag
from pen import fit_stroke

# Windows at the silhouette of the coil. Keep the central hatched areas,
# crossings, leader attachment at the top right, and base outside the clips.
TURNS = {
    "esquerda-superior": ((501, 365, 16, 22), [(527,366),(496,370),(499,382),(524,386)]),
    "esquerda-central": ((501, 402, 14, 20), [(524,401),(498,405),(498,416),(523,423)]),
    "esquerda-inferior": ((501, 440, 11, 15), [(523,438),(498,443),(499,453),(515,458)]),
    "direita-superior-entrada": ((640, 368, 12, 7), [(636,368),(644,370),(648,371),(648,376)]),
    "direita-superior-saida": ((640, 379, 12, 7), [(648,377),(649,381),(643,384),(635,385)]),
    "direita-central": ((642, 410, 10, 12), [(641,408),(652,410),(650,417),(638,422)]),
    "direita-inferior": ((638, 444, 15, 15), [(633,444),(654,446),(652,454),(641,460)]),
}
PAGE = (0, 0, *SIZE)
HATCH_REGIONS = ((548, 397, 82, 62), (489, 459, 184, 29))


def crop(image, view, scale):
    x, y, w, h = view
    return image[y*scale:(y+h)*scale, x*scale:(x+w)*scale]


def stroke_attrs(name, width):
    return {"id": name, "stroke-width": f"{width:.4f}", "stroke": "#000000",
            "fill": "none", "stroke-linecap": "round", "stroke-linejoin": "round"}


def turn(gray, name, view, controls):
    scale = 4
    x, y, _, _ = view
    patch = 1 - crop(gray, view, scale)/255
    yy, xx = np.indices(patch.shape)
    pixels = np.column_stack((x+(xx.ravel()+.5)/scale, y+(yy.ravel()+.5)/scale))
    t = np.linspace(0, 1, 49)
    basis = np.column_stack(((1-t)**3, 3*t*(1-t)**2, 3*t*t*(1-t), t**3))
    start = np.r_[np.asarray(controls).ravel(), 1.4]
    slack = np.array([3.5]*8+[.65])

    def residual(params):
        sample = basis @ params[:8].reshape(4,2)
        start_points, delta = sample[:-1], np.diff(sample, axis=0)
        extra = pixels[:, None, :] - start_points
        along = np.clip(np.sum(extra*delta, axis=2)/np.sum(delta*delta, axis=1), 0, 1)
        distance = np.sqrt(np.min(np.sum((extra-along[..., None]*delta)**2,axis=2),axis=1))
        coverage = np.clip(.5 + (params[8]-distance)*scale, 0, 1)
        return coverage - patch.ravel()

    params = least_squares(residual, start, bounds=(start-slack,start+slack),
                           diff_step=.001, max_nfev=24).x
    values = [f"{v:.4f}" for v in params[:8]]
    path = f"M{values[0]} {values[1]} C{' '.join(values[2:])}"
    return ET.Element(tag("path"), {"d": path, **stroke_attrs(f"mola-{name}", 2*params[8])})


def check(master, placements, reference):
    assembled = arrange(master, placements)
    metrics = {}
    for scale, before in reference.items():
        after = render_gray(assembled, PAGE, scale)
        outside = np.ones_like(before, dtype=bool)
        for view, _ in placements:
            crop(outside, view, scale)[:] = False
        metrics[str(scale)] = {
            "outside_gray_exact": bool(np.array_equal(before[outside], after[outside])),
            **measure(before<128, after<128, scale),
        }
    return assembled, metrics


def passes(metrics):
    return all(row["outside_gray_exact"] and row["ink"]["one_to_one"]
               and row["holes"]["one_to_one"] and row["max_distance_px"] <= 2
               for row in metrics.values())


def preview(reference, result, directory):
    overview, spring = (92,99,640,425), (493,355,164,106)
    sheet = Image.new("RGB", (848, 601), "#f2f5f8")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans.ttf",15)
    for left, title, gray in zip((16,432),("Potrace 4×","Chamadas e curvas de caneta"),
                                 (reference,result),strict=True):
        draw.text((left,14),title,font=font,fill="#17334b")
        sheet.paste(Image.fromarray(crop(gray,overview,4)).resize((400,266), Image.Resampling.LANCZOS),
                    (left,38))
        draw.text((left,316),"Mola ampliada",font=font,fill="#17334b")
        sheet.paste(Image.fromarray(crop(gray,spring,4)).resize((380,246), Image.Resampling.LANCZOS),
                    (left+10,341))
    sheet.save(directory/"callouts-spring-preview.png",optimize=True)


def run():
    master = ET.parse(HERE.parent/"results/p129-b007/potrace-grid4.svg").getroot()
    folder = HERE/"results/p129-b007"
    reference = {scale:render_gray(master,PAGE,scale) for scale in (1,4)}
    proposals = {}
    for name,(x,y,w,h) in FEATURES.items():
        if name == "mola":
            continue
        view = (x+1,y+1,w-2,h-2)
        params = fit_stroke(reference[4],view,4)
        line = {key:f"{params[key]:.4f}" for key in ("x1","y1","x2","y2")}
        proposals[name] = view, ET.Element(tag("line"), {**line,
            **stroke_attrs(f"chamada-{name}",params["stroke-width"])})
    for name,(view,controls) in TURNS.items():
        proposals[f"mola-{name}"] = view, turn(reference[4],name,view,controls)

    selected, evidence = [], {}
    for name,(view,node) in proposals.items():
        _, metrics = check(master,[(view,node)],reference)
        accepted = passes(metrics)
        evidence[name] = {"accepted":accepted, "view":view, "geometry":node.attrib, "metrics":metrics}
        if accepted:
            selected.append((view,node))
        print(name, accepted, [row["max_distance_px"] for row in metrics.values()], flush=True)
    result, metrics = check(master,selected,reference)
    assert passes(metrics), metrics
    hatch_check = {}
    for scale, before in reference.items():
        after = render_gray(result,PAGE,scale)
        hatch_check[str(scale)] = sum(np.count_nonzero(crop(before,r,scale) != crop(after,r,scale))
                                      for r in HATCH_REGIONS)
    assert not any(hatch_check.values()), hatch_check

    probe = {}
    baseline = render_gray(result,PAGE,1)
    for view,node in selected:
        sid = node.get("id")
        edited = result.find(f".//*[@id='{sid}']")
        value = edited.get("stroke-width")
        edited.set("stroke-width",str(float(value)+1))
        moved = render_gray(result,PAGE,1) != baseline
        edited.set("stroke-width",value)
        assert 0 < moved.sum() == crop(moved,view,1).sum()
        probe[sid] = int(moved.sum())
    ET.ElementTree(result).write(folder/"hybrid-pen-callouts-spring.svg",encoding="unicode")
    (folder/"callouts-spring-metrics.json").write_text(json.dumps({
        "parts":evidence,"assembled":metrics,"hatch_changed_pixels":hatch_check,
        "hatch_regions":HATCH_REGIONS,"width_probe_plus_1px":probe},indent=2)+"\n")
    preview(reference[4],render_gray(result,PAGE,4),folder)


if __name__ == "__main__":
    run()
