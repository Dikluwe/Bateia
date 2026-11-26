"""Separate the visible triangular piece before rebuilding the spring strokes."""
import copy
import json
import runpy

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation, distance_transform_edt

from features import HERE, SIZE, measure, render_gray, tag, ET

coil = runpy.run_path(str(HERE/"pen-spring-continuous.py"))
PAGE = coil["PAGE"]
window, runs_path, compose = (coil[k] for k in ("window","runs_path","compose"))
TRIANGLE = [
    [(568,400),(582,399),(590,404),(598,421),(552,434),(548,428),(561,408)],
    [(528,458),(543,446),(573,437),(607,429),(615,440),(620,452),(615,459)],
]
CORE = (500, 364, 153, 92)
CONTACT = (643, 374, 10, 8)
BASE = (489, 459, 184, 29)


def triangle_mask():
    mask = Image.new("1", SIZE)
    draw = ImageDraw.Draw(mask)
    for visible_part in TRIANGLE:
        draw.polygon(visible_part, fill=1)
    result = binary_dilation(np.asarray(mask), iterations=2)
    result[459:] = False
    return result


def separate_background(root, triangle):
    defs = root.find(tag("defs"))
    original = root.find(f"./{tag('g')}[@clip-path='url(#preserved)']")
    geometry, = list(original)
    original.remove(geometry)
    source_id = "geometria-potrace-preservada"
    geometry.set("id", source_id)
    defs.append(geometry)

    def reference(group):
        ET.SubElement(group,tag("use"),{"href":f"#{source_id}"})

    reference(original)
    border = runs_path(triangle)
    kept = defs.find(f"./{tag('clipPath')}[@id='preserved']/{tag('path')}")
    kept.set("d", kept.get("d")+border)
    path = ET.SubElement(defs,tag("clipPath"), {"id":"recorte-triangulo"})
    ET.SubElement(path,tag("path"),{"d":border})
    background = ET.Element(tag("g"), {"id":"triangulo-hachurado",
        "aria-label":"Área triangular hachurada ao fundo",
        "clip-path":"url(#recorte-triangulo)"})
    reference(background)
    root.insert(list(root).index(original)+1, background)
    return background


def only(root, identifier):
    subset = copy.deepcopy(root)
    for child in list(subset):
        if child.tag == tag("g") and child.get("id") != identifier:
            subset.remove(child)
    return subset


def preview(folder, frames):
    sheet = Image.new("RGB",(1178,308),"#f2f5f8")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans.ttf",16)
    labels = ("Triângulo hachurado", "Traços editáveis da mola", "Composição final")
    for index,(title,frame) in enumerate(zip(labels,frames,strict=True)):
        left = 15 + index*387
        draw.text((left,13),title,font=font,fill="#17334b")
        image = Image.fromarray(window(frame,(495,355,162,109),4))
        sheet.paste(image.resize((374,252),Image.Resampling.LANCZOS),(left,41))
    sheet.save(folder/"spring-triangle-preview.png", optimize=True)


def run():
    folder = HERE/"results/p129-b007"
    original = ET.parse(HERE.parent/"results/p129-b007/potrace-grid4.svg").getroot()
    earlier = ET.parse(folder/"hybrid-spring-continuous.svg").getroot()
    root = ET.parse(folder/"hybrid-pen-callouts-spring.svg").getroot()
    triangle = triangle_mask()
    replace = np.zeros(SIZE[::-1],dtype=bool)
    window(replace,CORE)[:] = True
    window(replace,CONTACT)[:] = False
    replace[triangle] = False
    distance = distance_transform_edt(render_gray(original,PAGE,2)<128)/2
    spring = compose(root,replace,distance)
    separate_background(root,triangle)

    checks, final = {}, {}
    for scale in (1,4):
        ref, previous, observed = [render_gray(a,PAGE,scale) for a in (original,earlier,root)]
        final[scale] = observed
        section = triangle.repeat(scale,0).repeat(scale,1)
        triangle_image = render_gray(only(root,"triangulo-hachurado"),PAGE,scale)
        triangle_gray_delta = abs(ref[section].astype(int)-observed[section])
        protected_delta = np.count_nonzero(triangle_gray_delta)
        max_gray_delta = int(triangle_gray_delta.max(initial=0))
        triangle_mask_exact = bool(np.array_equal(ref[section]<128, observed[section]<128))
        base_delta = np.count_nonzero(window(ref,BASE,scale)!=window(observed,BASE,scale))
        outside_diff = np.count_nonzero(triangle_image[~section]!=255)
        metrics = measure(ref<128,observed<128,scale)
        checks[str(scale)] = {"triangle_gray_pixels_changed":protected_delta,
             "triangle_gray_max_delta":max_gray_delta, "triangle_ink_mask_exact":triangle_mask_exact,
             "base_changed_pixels":base_delta,
             "triangle_ink_outside_layer":outside_diff,
             "pixels_changed_from_previous":int(np.count_nonzero(observed!=previous)),**metrics}
        # The SVG keeps the Potrace paths. Clip tessellation can shift rounding by one gray level.
        assert triangle_mask_exact and max_gray_delta<=1 and not (base_delta or outside_diff), checks
        assert metrics["ink"]["one_to_one"] and metrics["holes"]["one_to_one"], checks

    layer_probes = {}
    for identifier in ("triangulo-hachurado","mola-tracos-continuos"):
        hidden = copy.deepcopy(root)
        hidden.find(f"./{tag('g')}[@id='{identifier}']").set("display","none")
        changed = render_gray(hidden,PAGE,1)!=final[1]
        allowed = triangle if identifier=="triangulo-hachurado" else replace
        assert changed.any() and not changed[~allowed].any()
        layer_probes[identifier] = int(changed.sum())
    widths = {}
    for axis in spring:
        width = axis.get("stroke-width")
        axis.set("stroke-width",str(float(width)+1))
        delta = render_gray(root,PAGE,1)!=final[1]
        axis.set("stroke-width",width)
        assert not delta[~replace].any()
        widths[axis.get("id")] = int(delta.sum())
    preview(folder,[render_gray(only(root,"triangulo-hachurado"),PAGE,4),
                    render_gray(only(root,"mola-tracos-continuos"),PAGE,4),final[4]])
    ET.ElementTree(root).write(folder/"hybrid-spring-triangle-separated.svg",encoding="unicode")
    print(json.dumps({"comparison":checks,"hide_layer_probe":layer_probes,"width_probe":widths},
                     indent=2), file=(folder/"spring-triangle-metrics.json").open("w"))


if __name__=="__main__":
    run()
