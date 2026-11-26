"""Test whether a selectable SVG element can safely replace a feature's ink."""
import copy
import io
import json
import re
import subprocess
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

from run import FEATURES, HERE, PROFILES
from bench import geometry, measure
from compare import svg, tag
from local_segments import rectangle

SIZE = (780, 576)


def render_gray(root, view, scale):
    _, _, w, h = view
    args = ["rsvg-convert", "-b", "white", "-w", str(w*scale), "-h", str(h*scale)]
    png = subprocess.run(args, input=ET.tostring(root), check=True, capture_output=True).stdout
    return np.asarray(Image.open(io.BytesIO(png)).convert("L"))


def placed(root, area):
    output = copy.deepcopy(root)
    x,y,w,h = area
    if "viewBox" not in output.attrib:
        get_size = lambda k: float(re.match(r"[\d.]+", output.attrib[k])[0])
        output.set("viewBox", f"0 0 {get_size('width')} {get_size('height')}")
    output.attrib.update(rectangle((x,y,w,h)))
    return output


def arrange(base, placements):
    output = copy.deepcopy(base)
    group = output.find(tag("g"))
    output.remove(group)
    defs = ET.SubElement(output, tag("defs"))
    width,height = SIZE
    remaining = [f"M0 0H{width}V{height}H0Z"]
    for index, (view, _) in enumerate(placements):
        clip = ET.SubElement(defs, tag("clipPath"), {"id": f"view-{index}"})
        ET.SubElement(clip, tag("rect"), rectangle(view))
        x,y,w,h = view
        remaining.append(f"M{x} {y}h{w}v{h}h{-w}Z")
    clip = ET.SubElement(defs, tag("clipPath"), {"id": "preserved"})
    ET.SubElement(clip, tag("path"), {"d": "".join(remaining), "clip-rule": "evenodd"})
    wrapper = ET.SubElement(output, tag("g"), {"clip-path": "url(#preserved)"})
    wrapper.append(group)
    for index, (_, shape) in enumerate(placements):
        wrapper = ET.SubElement(output, tag("g"), {"clip-path": f"url(#view-{index})",
                                                   "id": f"candidate-{index+1}"})
        wrapper.append(copy.deepcopy(shape))
    return output


def dark(value):
    value = value.lower()
    if value == "black":
        return True
    if re.fullmatch(r"#[0-9a-f]{3}(?:[0-9a-f]{3})?", value):
        color = value[1:] if len(value) == 7 else "".join(c*2 for c in value[1:])
        red, green, blue = [int(color[i:i+2],16) for i in (0,2,4)]
        return 299*red+587*green+114*blue < 128000
    return False


def elements(root):
    """Keep ancestor transforms and presentation while isolating a geometry node."""
    def scan(parent, attrs, ancestors):
        for node in parent:
            name = node.tag.rsplit("}",1)[-1]
            effective = attrs | node.attrib
            if name == "g":
                yield from scan(node, effective, [*ancestors, node])
            elif name in {"path", "line", "rect", "circle", "ellipse", "polyline", "polygon"}:
                stroked = dark(effective.get("stroke","none")) and "stroke-width" in effective
                if not stroked and not dark(effective.get("fill","black")):
                    continue
                stats = geometry(node.get("d",""))
                yield node, ancestors, {"tag": name, "stroke_width": effective.get("stroke-width")
                                        if stroked else None, "subpaths": stats["moves"],
                                        "segments": stats["segments"],
                                        "closed": bool(stats["close"])}

    for node, ancestors, description in scan(root, root.attrib, []):
        piece = ET.Element(root.tag, {k:v for k,v in root.attrib.items() if k != "id"})
        parent = piece
        for ancestor in ancestors:
            parent = ET.SubElement(parent, ancestor.tag, {k:v for k,v in ancestor.attrib.items() if k != "id"})
        child = copy.deepcopy(node)
        # IDs in a complete SVG are only relevant to its reference definitions.
        child.attrib.pop("id", None)
        parent.append(child)
        yield piece, description


def focus_render(nested, view, scale):
    root = svg(view)
    root.append(copy.deepcopy(nested))
    return render_gray(root, view, scale) < 128


def fit(target, candidate):
    return float(np.count_nonzero(target & candidate) / max(np.count_nonzero(target | candidate), 1))



def guarded_callout(folder, master, viewport, reference, crop_info):
    name = "esquerda-1"
    x, y, w, h = FEATURES[name]
    inner = (x+1, y+1, w-2, h-2)
    x0, y0, x1, y1 = crop_info[name]["context"]
    area = (x0,y0,x1-x0,y1-y0)
    root = ET.parse(folder / f"trazor-{name}-local.svg").getroot()
    shapes = [(placed(shape, area), description) for shape, description in elements(root)
              if description["tag"] == "path" and description["subpaths"] == 1]
    if len(shapes) != 1:
        return {"accepted": False, "candidate_count": len(shapes)}
    shape, info = shapes[0]
    assembled = arrange(master, [(inner, shape)])
    tests = {}
    for scale, original in reference.items():
        observed = render_gray(assembled, viewport, scale)
        left, top, width, height = inner
        outside = np.ones_like(original, dtype=bool)
        outside[top*scale:(top+height)*scale, left*scale:(left+width)*scale] = False
        result = measure(original<128, observed<128, scale)
        tests[str(scale)] = {"outside_gray_exact": bool(np.array_equal(original[outside],observed[outside])),
                             **result}
    passed = (tests["1"]["iou"] == 1 and tests["4"]["max_distance_px"] <= .25
              and all(t["outside_gray_exact"] and t["ink"]["one_to_one"] and t["holes"]["one_to_one"]
                      for t in tests.values()))
    record = {"accepted": passed, "name": name, "clip": inner, "structure": info, "comparison": tests}
    if passed:
        wrapper = assembled.find(f"./{tag('g')}[@id='candidate-1']")
        wrapper.set("id", "chamada-esquerda-1-trecho")
        wrapper.set("aria-label", "Trecho editável da primeira chamada à esquerda")
        ET.ElementTree(assembled).write(folder/"hybrid-trazor-callout.svg", encoding="unicode")
        before = render_gray(assembled, viewport, 1)
        wrapper[0].set("y", str(area[1]+2))
        after = render_gray(assembled, viewport, 1)
        changed = before != after
        left, top, width, height = inner
        count = int(changed.sum())
        confined = int(changed[top:top+height,left:left+width].sum())
        assert 0 < count == confined
        record["edit_probe"] = {"move_down_px": 2, "changed_pixels": count, "outside_changed": count-confined}
    return record


def run():
    folder = HERE / "results/p129-b007"
    master = ET.parse(HERE.parent / "results/p129-b007/potrace-grid4.svg").getroot()
    viewport = (0,0,*SIZE)
    reference = {s: render_gray(master, viewport, s) for s in (1,4)}
    full = []
    crops = {}
    for engine, profiles in PROFILES.items():
        for profile, *_ in profiles:
            path = folder / f"{profile}.svg"
            root = ET.parse(path).getroot()
            full.extend((profile, placed(e, viewport), d, False)
                        for e,d in elements(root))
        crops[engine] = json.loads((folder / f"{engine}-focus.json").read_text())

    records = {}
    selected = []
    for name, view in FEATURES.items():
        x,y,w,h = view
        zone = {s: reference[s][y*s:(y+h)*s, x*s:(x+w)*s] < 128 for s in reference}
        near = []
        local_details = {}
        for engine in PROFILES:
            x0,y0,x1,y1 = crops[engine][name]["context"]
            area = (x0,y0,x1-x0,y1-y0)
            path = folder / f"{engine}-{name}-local.svg"
            root = ET.parse(path).getroot()
            candidate = placed(root, area)
            local_details[engine] = {
                "comparison": {str(s): measure(zone[s], focus_render(candidate,view,s), s) for s in zone},
                "ink_elements": [],
            }
            for element, description in elements(root):
                near.append((f"{engine}-local", placed(element, area), description, True))
                local_details[engine]["ink_elements"].append(description)

        best = {}
        best_shapes = {}
        exact = []
        for profile, shape, description, is_local in [*near, *full]:
            mask4 = focus_render(shape, view, 4)
            score4 = fit(zone[4], mask4)
            if not score4:
                continue
            key = profile + ("-stroke" if description["stroke_width"] is not None else "-fill")
            record = {"iou_4x": score4, **description}
            if score4 > best.get(key, {}).get("iou_4x", 0):
                best[key] = {**record, "comparison_4x": measure(zone[4], mask4, 4)}
                best_shapes[key] = shape
            if (is_local and name != "mola" and description["subpaths"] <= 1
                    and score4 == 1 and np.array_equal(zone[1], focus_render(shape,view,1))):
                exact.append((profile, record, shape))
        for key, shape in best_shapes.items():
            rendered_shape = focus_render(shape, viewport, 1)
            rows, cols = np.nonzero(rendered_shape)
            best[key]["ink_pixels_outside_window_1x"] = int(rendered_shape.sum() -
                                                            rendered_shape[y:y+h,x:x+w].sum())
            best[key]["ink_bbox_1x"] = [int(cols.min()),int(rows.min()),int(cols.max()),int(rows.max())] if len(rows) else None
            best[key]["comparison_1x"] = measure(zone[1], rendered_shape[y:y+h,x:x+w], 1)
        records[name] = {"window": view, "local": local_details, "best_selectable": best,
                         "exact_candidates": [{"profile": p, **d} for p,d,_ in exact]}
        if exact:
            source, details, shape = max(exact, key=lambda row: row[1]["stroke_width"] is not None)
            records[name]["selected"] = {"source":source, **details}
            # Retain only the localized donor element, clipped to the same measured window.
            selected.append((view, shape))

    candidate = arrange(master, selected) if selected else master
    difference = {}
    for s, original in reference.items():
        after = render_gray(candidate, viewport, s)
        difference[str(s)] = {"gray_changed": int((original != after).sum()),
                              "mask_changed": int(((original<128) != (after<128)).sum())}
        assert difference[str(s)]["mask_changed"] == 0
    ET.ElementTree(candidate).write(folder / "hybrid-features.svg", encoding="unicode")
    guarded = guarded_callout(folder, master, viewport, reference, crops["trazor"])
    (folder / "features.json").write_text(json.dumps({"features": records, "full_composition": difference,
                                                      "admitted": len(selected), "guarded_callout": guarded},
                                                     indent=2)+"\n")
    print(f"{len(selected)} accepted callout segments.")


if __name__ == "__main__":
    run()
