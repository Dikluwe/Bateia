"""Partition touching ink using the direction and ownership of visible stroke axes."""
import copy
import json
import runpy
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree

from features import HERE, measure, render_gray, tag

separated = runpy.run_path(str(HERE/"pen-spring-separated.py"))
PAGE = separated["PAGE"]
window, runs_path, triangle_mask = (separated[name] for name in
                                   ("window", "runs_path", "triangle_mask"))
SPRING = "mola"
HATCH = "triangulo-hachurado"
CONTACT = "encontros-mola-triangulo"


def ownership(domain, roles_path):
    """Leave a distinct class around shared or unresolved junctions."""
    roles = json.loads(roles_path.read_text())
    y, x = np.nonzero(domain)
    coords = np.column_stack((x+.5,y+.5))
    spring, hatch = [cKDTree(np.concatenate(roles[kind])).query(coords)[0]
                     for kind in ("mola","triangulo")]
    on_spring = (spring + .65 < hatch) & (spring < 3.5)
    on_hatch = (hatch + .65 < spring) & (hatch < 3.5)
    assignments = {}
    for name, owned in ((SPRING, on_spring), (HATCH, on_hatch),
                        (CONTACT, ~(on_spring | on_hatch))):
        mask = np.zeros_like(domain)
        mask[y[owned],x[owned]] = True
        assignments[name] = mask
    assert np.array_equal(np.sum(list(assignments.values()),axis=0),domain)
    return assignments


def layers(root, masks):
    defs = root.find(tag("defs"))
    triangle = root.find(f"./{tag('g')}[@id='{HATCH}']")
    smooth = root.find(f"./{tag('g')}[@id='mola-tracos-continuos']")
    original_clip = defs.find(f"./{tag('clipPath')}[@id='recorte-triangulo']/{tag('path')}")
    original_clip.set("d",runs_path(masks[HATCH]))
    triangle.set("aria-label","Hachuras e bordas visíveis do triângulo")

    def source_fragment(name, layer_id):
        clip = ET.SubElement(defs,tag("clipPath"),{"id":f"recorte-{name}"})
        ET.SubElement(clip,tag("path"),{"d":runs_path(masks[name])})
        group = ET.Element(tag("g"), {"id":layer_id,"clip-path":f"url(#recorte-{name})"})
        group.append(copy.deepcopy(triangle[0]))
        return group

    contact = source_fragment(CONTACT, CONTACT)
    contact.set("aria-label","Tinta compartilhada nos cruzamentos")
    restored = source_fragment(SPRING,"mola-trechos-originais")
    spring = ET.Element(tag("g"),{"id":SPRING,"aria-label":"Mola com traços editáveis e trechos preservados"})
    position = list(root).index(smooth)
    root.remove(smooth)
    spring.extend((smooth,restored))
    root.insert(position,spring)
    root.insert(list(root).index(triangle)+1,contact)


def isolated(root, layer):
    sample = copy.deepcopy(root)
    for element in list(sample):
        if element.tag == tag("g") and element.get("id") != layer:
            sample.remove(element)
    return sample


def preview(root, folder):
    sheet = Image.new("RGB",(844,593),"#f2f5f8")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans.ttf",16)
    names = (("Mola isolada",SPRING),("Triângulo isolado",HATCH),
             ("Encontros compartilhados",CONTACT),("Composição final",None))
    for index,(label,layer) in enumerate(names):
        left,top = 15+419*(index%2),10+290*(index//2)
        draw.text((left,top),label,font=font,fill="#17334b")
        shown = isolated(root,layer) if layer else root
        sample = render_gray(shown,PAGE,4)
        panel = Image.fromarray(window(sample,(495,355,162,109),4))
        sheet.paste(panel.resize((384,258),Image.Resampling.LANCZOS),(left,top+25))
    sheet.save(folder/"spring-triangle-ownership-preview.png",optimize=True)


def run():
    folder = HERE/"results/p129-b007"
    source = folder/"hybrid-spring-triangle-separated.svg"
    previous, root = (ET.parse(source).getroot() for _ in range(2))
    potrace = ET.parse(HERE.parent/"results/p129-b007/potrace-grid4.svg").getroot()
    mask = triangle_mask()
    assigned = ownership(mask,HERE/"spring-triangle-axis-roles.json")
    layers(root,assigned)
    checks = {}
    for scale in (1,4):
        before, after = [render_gray(scene,PAGE,scale) for scene in (previous,root)]
        diff = abs(before.astype(int)-after)
        reference = render_gray(potrace,PAGE,scale)
        comparison = measure(reference<128,after<128,scale)
        base = separated["BASE"]
        hatch_area = mask.repeat(scale,0).repeat(scale,1)
        assert np.array_equal(reference[hatch_area]<128,after[hatch_area]<128)
        assert np.array_equal(window(reference,base,scale),window(after,base,scale))
        assert comparison["holes"]["one_to_one"] and comparison["ink"]["one_to_one"], comparison
        assert np.array_equal(before<128,after<128)
        assert diff.max()<=1, int(diff.max())
        checks[str(scale)] = {"max_gray_delta":int(diff.max()),
             "gray_pixels_changed":int(np.count_nonzero(diff)),
             "ink_pixels_changed":int(np.count_nonzero((before<128)!=(after<128))),
             "matching_potrace_holes":comparison["holes"]["reference"],
             "triangle_region_matches_potrace_ink_mask":True,
             "base_matches_potrace_render":True}
    layer_ink = {}
    for name, mask in assigned.items():
        displayed = render_gray(isolated(root,name),PAGE,1)<128
        if name!=SPRING:
            assert not displayed[~mask].any()
        layer_ink[name] = int((displayed & mask).sum())
        assert layer_ink[name]>0
    hidden = copy.deepcopy(root)
    hidden.find(f"./{tag('g')}[@id='{SPRING}']").set("display","none")
    spring_mask = render_gray(isolated(root,SPRING),PAGE,1) < 128
    assert not (spring_mask & (render_gray(hidden,PAGE,1)<128)).any()
    strokes = root.findall(f".//{tag('g')}[@id='mola-tracos-continuos']/{tag('path')}")
    assert strokes and all(stroke.get("stroke-width") for stroke in strokes)
    preview(root,folder)
    ET.ElementTree(root).write(folder/"hybrid-spring-triangle-corrected.svg",encoding="unicode")
    with (folder/"spring-triangle-ownership-metrics.json").open("w") as out:
        json.dump({"comparison":checks,"ink_redistribution_1x":layer_ink,
                   "editable_width_strokes":len(strokes)},out,indent=2)
        out.write("\n")


if __name__=="__main__":
    run()
