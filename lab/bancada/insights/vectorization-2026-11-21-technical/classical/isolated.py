"""Check editable native replacements and segment reductions on isolated shapes."""
from collections import Counter
import copy
import json
import math
import re
import xml.etree.ElementTree as ET

import numpy as np
from scipy import ndimage as ndi

from bench import CASES, HERE, geometry, measure, render as render_gray
from compare import CROSS, render, svg, tag

TRANSFORM = re.compile(r"translate\(([-\d.]+) ([-\d.]+)\) rotate\(([-\d.]+)\)")


def candidate_box(shape, width, height):
    if shape.tag in {tag("circle"), tag("ellipse")}:
        cx, cy = [float(shape.get(k)) for k in ("cx", "cy")]
        if shape.tag == tag("circle"):
            rx = ry = float(shape.get("r"))
        else:
            rx, ry = [float(shape.get(k)) for k in ("rx", "ry")]
    else:
        x, y, w, h = [float(shape.get(k)) for k in ("x", "y", "width", "height")]
        cx, cy, rx, ry = x + w/2, y + h/2, w/2, h/2
    if shape.get("transform"):
        dx, dy, turn = map(float, TRANSFORM.fullmatch(shape.get("transform")).groups())
        angle = math.radians(turn)
        cx, cy = dx + math.cos(angle)*cx - math.sin(angle)*cy, dy + math.sin(angle)*cx + math.cos(angle)*cy
        rx = ry = math.hypot(rx, ry)
    x0, y0 = max(0, math.floor(cx-rx-3)), max(0, math.floor(cy-ry-3))
    x1, y1 = min(width, math.ceil(cx+rx+3)), min(height, math.ceil(cy+ry+3))
    return (x0, y0, x1-x0, y1-y0)


def crop_label(label_image, view, scale):
    x, y, w, h = view
    return label_image[y*scale:(y+h)*scale, x*scale:(x+w)*scale]


def render_shape(node, view, scale):
    root = svg(view)
    root.append(copy.deepcopy(node))
    return render(root, *view[2:], scale)


def native_replacements(reference, source, destination, width, height, input_scale=1):
    base = ET.parse(reference).getroot()
    group = base.find(tag("g"))
    master = {s: render(base, width, height, s) for s in (1, 4)}
    labels4, _ = ndi.label(master[4], CROSS)
    area = np.bincount(labels4.ravel())
    candidate_tree = ET.parse(source).getroot()
    retries = Counter()
    selections = []
    for colors in candidate_tree.findall(tag("g")):
        if colors.get("fill") != "#000000":
            continue
        for node in colors:
            if node.tag not in {tag("circle"), tag("ellipse"), tag("rect")}:
                continue
            x, y, w, h = candidate_box(node, width*input_scale, height*input_scale)
            left, top = x//input_scale, y//input_scale
            view = (left, top, math.ceil((x+w)/input_scale)-left, math.ceil((y+h)/input_scale)-top)
            if input_scale != 1:
                node = copy.deepcopy(node)
                transform = f"scale({1/input_scale}) " + node.get("transform", "")
                node.set("transform", transform.strip())
            crop4 = crop_label(labels4, view, 4)
            painted4 = render_shape(node, view, 4)
            hit = np.bincount(crop4[painted4])
            if len(hit) < 2:
                retries["no_ink_overlap"] += 1
                continue
            owner = hit[1:].argmax() + 1
            target = crop4 == owner
            if area[owner] != target.sum() or (hit[1:] > 0).sum() != 1:
                retries["touches_partial_or_multiple_components"] += 1
                continue
            if not np.array_equal(painted4, target):
                if np.array_equal(render_shape(node, view, 1), crop_label(master[1], view, 1)):
                    retries["same_at_1x_but_differs_at_4x"] += 1
                else:
                    retries["differs_at_1x_or_neighbors_present"] += 1
                continue
            matching = []
            for path in group:
                data = path.get("d", "")
                found = re.match(r"M(-?\d+)\s+(-?\d+)", data)
                if found is None:
                    continue
                mx, my = int(found[1])*.025, height-int(found[2])*.025
                x, y, w, h = view
                if x <= mx < x+w and y <= my < y+h:
                    holder = ET.Element(tag("g"), group.attrib)
                    holder.append(copy.deepcopy(path))
                    if np.array_equal(render_shape(holder, view, 4), target) and np.array_equal(
                            render_shape(holder, view, 1), render_shape(node, view, 1)):
                        matching.append(path)
            if len(matching) != 1 or matching[0] in [old for old, _ in selections]:
                retries["ambiguous_potrace_path"] += 1
                continue
            selections.append((matching[0], node))

    replaced = []
    for path, node in selections:
        group.remove(path)
        shape = copy.deepcopy(node)
        shape.set("id", f"native-{len(replaced)+1}")
        base.append(shape)
        replaced.append({"element": shape.tag.rsplit("}", 1)[-1], **shape.attrib})
    same = all(np.array_equal(render(base, width, height, s), master[s]) for s in master)
    if not same:
        replaced = []
        base = ET.parse(reference).getroot()
    ET.ElementTree(base).write(destination, encoding="unicode")
    return {"approved": replaced, "rejected": dict(retries), "global_masks_match": same}


def top_paths(source, is_reference, limit=5):
    root = ET.parse(source).getroot()
    group = root.find(tag("g")) if is_reference else root
    paths = sorted(group.findall(tag("path")),
                   key=lambda p: geometry(p.get("d", ""))["segments"], reverse=True)[:limit]
    for path in paths:
        holder = ET.Element(tag("g"), group.attrib if is_reference else {})
        holder.append(copy.deepcopy(path))
        yield holder, geometry(path.get("d", ""))["segments"]


def reductions(reference, source, width, height):
    view = (0, 0, width, height)
    candidates = [(path, count, render_shape(path, view, 1))
                  for path, count in top_paths(source, False)]
    rows = []
    for shape, ref_edges in top_paths(reference, True):
        base = render_shape(shape, view, 1)
        matches = [t for t in candidates if np.array_equal(t[2], base)]
        if not matches:
            continue
        path, edges, _ = min(matches, key=lambda item: item[1])
        base4, new4 = [render_shape(item, view, 4) for item in (shape, path)]
        y, x = np.nonzero(base)
        bounds = [int(x.min()), int(y.min()), int(x.max()), int(y.max())]
        rows.append({"bbox_xyxy": bounds, "potrace_segments": ref_edges,
                     "candidate_segments": edges, "comparison_4x": measure(base4, new4, 4)})
    return rows



def edit_probe(reference, candidate, size, approved):
    comparisons = {}
    for scale in (1, 4):
        a, b = [np.asarray(render_gray(path, size, scale)) for path in (reference, candidate)]
        comparisons[str(scale)] = {"grayscale_changed_pixels": int((a != b).sum()),
                                   "binary_changed_pixels": int(((a < 128) != (b < 128)).sum())}
        assert comparisons[str(scale)]["binary_changed_pixels"] == 0
    if not approved:
        return {"reference_comparison": comparisons}
    root = ET.parse(candidate).getroot()
    rect = root.find(f"./{tag('rect')}[@id='{approved[0]['id']}']")
    scaling = .25 if rect.get("transform") == "scale(0.25)" else 1
    x, y, w, h = [float(rect.get(k))*scaling for k in ("x", "y", "width", "height")]
    before = render(root, *size, 1)
    rect.set("width", str((w+1)/scaling))
    after = render(root, *size, 1)
    expected = np.zeros_like(before)
    expected[int(y):int(y+h), int(x+w):int(x+w+1)] = True
    observed = before != after
    assert observed.any() and np.count_nonzero(observed & ~expected) == 0
    return {"reference_comparison": comparisons,
            "width_edit": {"id": rect.get("id"), "from_px": w, "to_px": w+1,
                           "affected_pixels": int(observed.sum()),
                           "outside_expected_column_pixels": int((observed & ~expected).sum())}}

def main():
    for case in CASES:
        folder = HERE / "results" / case
        reference = HERE.parent / "results" / case / "potrace-grid4.svg"
        metrics = json.loads((folder / "metrics.json").read_text())
        width, height = metrics["source"]["size"]
        result = {
            "open_logo_native_replacements": native_replacements(
                reference, folder / "open-logo.svg", folder / "hybrid-open-native.svg", width, height),
            "open_grid4_logo_native_replacements": native_replacements(
                reference, folder / "open-grid4-logo.svg", folder / "hybrid-open-grid4-native.svg",
                width, height, input_scale=4),
            "vtracer_pixel_reductions": reductions(reference, folder / "vtracer-pixel.svg", width, height),
        }
        result["hybrid_check_grid4"] = edit_probe(
            reference, folder / "hybrid-open-grid4-native.svg", (width, height),
            result["open_grid4_logo_native_replacements"]["approved"])
        (folder / "isolated.json").write_text(json.dumps(result, indent=2) + "\n")
        print(case, "native accepted:", len(result["open_logo_native_replacements"]["approved"]),
              len(result["open_grid4_logo_native_replacements"]["approved"]),
              "largest paths identical at 1x:", len(result["vtracer_pixel_reductions"]), flush=True)


if __name__ == "__main__":
    main()
