"""Compare native Deep Vectorization proposals with Potrace on frozen inputs."""
import argparse
from collections import Counter
import copy
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
SCALE = 4
CROSS = ndi.generate_binary_structure(2, 1)
SQUARE = ndi.generate_binary_structure(2, 2)


def tag(name):
    return f"{{{NS}}}{name}"


def otsu(gray):
    histogram = np.bincount(gray.ravel(), minlength=256).astype(float)
    weight = histogram.cumsum()
    moment = (histogram * np.arange(256)).cumsum()
    score = (weight * moment[-1] - moment * weight[-1]) ** 2
    score /= np.maximum(weight * (weight[-1] - weight), 1)
    return int(score.argmax())


def svg(view):
    x, y, width, height = view
    return ET.Element(tag("svg"), {"width": str(width), "height": str(height),
                                   "viewBox": f"{x} {y} {width} {height}"})


def render(root, width, height, scale=1):
    png = subprocess.run(
        ["rsvg-convert", "-w", str(width * scale), "-h", str(height * scale)],
        input=ET.tostring(root), check=True, capture_output=True,
    ).stdout
    rgba = Image.open(io.BytesIO(png)).convert("RGBA")
    return np.asarray(rgba)[..., 3] >= 128


def topology(mask):
    background = np.pad(~mask, 1, constant_values=True)
    return {"components": ndi.label(mask, CROSS)[1],
            "holes": ndi.label(background, SQUARE)[1] - 1}


def hole_changes(before, after):
    def enclosed(mask):
        labels, _ = ndi.label(np.pad(~mask, 1, constant_values=True), SQUARE)
        interior = labels[1:-1, 1:-1].copy()
        interior[interior == labels[0, 0]] = 0
        return interior

    def without_overlap(left, right, ink):
        matched = set(np.unique(left[right > 0]))
        changes = []
        for identifier in set(np.unique(left)) - matched - {0}:
            y, x = np.where(left == identifier)
            changes.append({"bbox_xyxy": [int(x.min()), int(y.min()),
                                          int(x.max()), int(y.max())],
                            "area_px": len(x), "overlap_with_ink_px": int(ink[y, x].sum())})
        return sorted(changes, key=lambda row: row["bbox_xyxy"])

    old, new = enclosed(before), enclosed(after)
    return {"source_holes_without_overlap": without_overlap(old, new, after),
            "traced_holes_without_overlap": without_overlap(new, old, before)}


def compare(a, b, scale=1):
    shared = np.count_nonzero(a & b)
    added = b & ~a
    removed = a & ~b
    if not shared:
        distance = None
    elif not (added.any() or removed.any()):
        distance = 0.0
    else:
        distance = max(ndi.distance_transform_edt(~a)[added].max(initial=0),
                       ndi.distance_transform_edt(~b)[removed].max(initial=0)) / scale
    return {"iou": shared / max(np.count_nonzero(a | b), 1),
            "added": int(added.sum()), "removed": int(removed.sum()),
            "max_distance_px": distance}


def supports_candidate(proposal):
    coords = np.array(proposal["coordinates"]).reshape(-1, 2)
    return .3 <= proposal["width"] <= 16 and np.linalg.norm(coords[-1]-coords[0]) >= 5


def stroke(proposal):
    coords = [f"{value:.4f}" for value in proposal["coordinates"]]
    command = "L" if len(coords) == 4 else "Q"
    data = f"M{' '.join(coords[:2])}{command}{' '.join(coords[2:])}"
    return ET.Element(tag("path"), {"d": data, "stroke": "black", "fill": "none",
                                    "stroke-width": f'{proposal["width"]:.4f}',
                                    "stroke-linecap": "round"})


def proposal_view(proposal, width, height, pad=5):
    x, y = np.array(proposal["coordinates"]).reshape(-1, 2).T
    margin = proposal["width"] / 2 + pad
    left = max(0, int(np.floor(x.min() - margin)))
    top = max(0, int(np.floor(y.min() - margin)))
    right = min(width, int(np.ceil(x.max() + margin)))
    bottom = min(height, int(np.ceil(y.max() + margin)))
    return left, top, right - left, bottom - top


def bounds_slice(view):
    x, y, w, h = view
    return np.s_[y*SCALE:(y+h)*SCALE, x*SCALE:(x+w)*SCALE]


def identify_paths(group, height, labels, target_ids):
    # The first M of each simple Potrace path supplies a stable point on its
    # boundary. Search within two pixels, then require unique ownership.
    factor = float(re.search(r"scale\(([\d.]+),", group.get("transform"))[1])
    paths_by_label = {}
    for path_index, path in enumerate(group):
        data = path.get("d", "")
        if not data or len(re.findall("[Mm]", data)) != 1:
            continue
        first = re.match(r"M(-?\d+)\s+(-?\d+)", data)
        if first is None:
            continue
        x, y = [int(v)*factor for v in first.groups()]
        row, col = round((height-y)*SCALE), round(x*SCALE)
        nearby = labels[max(0,row-8):row+9, max(0,col-8):col+9]
        owners = set(np.unique(nearby)) - {0}
        if len(owners) == 1:
            label, = owners
            if label in target_ids:
                paths_by_label.setdefault(int(label), []).append(path_index)
    return {label: indices[0] for label, indices in paths_by_label.items()
            if len(indices) == 1}


def select(proposals, root, baseline, width, height):
    labels, _ = ndi.label(baseline, CROSS)
    boxes = ndi.find_objects(labels)
    best = {}
    reasons = Counter()
    for index, proposal in enumerate(proposals):
        view = proposal_view(proposal, width, height)
        if min(view[2:]) <= 0:
            reasons["outside"] += 1
            continue
        region = bounds_slice(view)
        sample = svg(view)
        sample.append(stroke(proposal))
        painted = render(sample, *view[2:], SCALE)
        neighborhood = labels[region]
        overlap = np.bincount(neighborhood[painted])
        if len(overlap) < 2:
            reasons["no_overlap"] += 1
            continue
        owner = int(overlap[1:].argmax() + 1)
        target = neighborhood == owner
        box = boxes[owner-1]
        x, y, w, h = view
        if (box[0].start < y*SCALE or box[0].stop > (y+h)*SCALE
                or box[1].start < x*SCALE or box[1].stop > (x+w)*SCALE):
            reasons["incomplete_component"] += 1
            continue
        # Account for neighbors beyond the candidate crop as well.
        def clearance(px):
            y0 = max(0, px[0].start-2*SCALE)
            y1 = min(labels.shape[0], px[0].stop+2*SCALE)
            x0 = max(0, px[1].start-2*SCALE)
            x1 = min(labels.shape[1], px[1].stop+2*SCALE)
            return labels[y0:y1, x0:x1]

        candidate_box = ndi.find_objects(painted.astype(np.uint8))[0]
        absolute_box = (slice(y*SCALE + candidate_box[0].start, y*SCALE + candidate_box[0].stop),
                        slice(x*SCALE + candidate_box[1].start, x*SCALE + candidate_box[1].stop))
        if any(np.any((nearby > 0) & (nearby != owner))
               for nearby in (clearance(box), clearance(absolute_box))):
            reasons["near_neighbor"] += 1
            continue
        if topology(target) != {"components": 1, "holes": 0} or topology(painted) != topology(target):
            reasons["not_simple"] += 1
            continue
        fit = compare(target, painted, SCALE)
        if fit["iou"] < .85 or fit["max_distance_px"] > 1:
            reasons["profile"] += 1
            continue
        if owner in best and best[owner]["fit"]["iou"] >= fit["iou"]:
            reasons["duplicate"] += 1
            continue
        if owner in best:
            reasons["duplicate"] += 1
        best[owner] = {"proposal": proposal, "proposal_index": index, "fit": fit,
                       "view": view}

    group = root.find(tag("g"))
    indices = identify_paths(group, height, labels, best)
    selected = []
    for owner, entry in best.items():
        if owner not in indices:
            reasons["ambiguous_path"] += 1
            continue
        view = entry["view"]
        check = svg(view)
        path_group = ET.SubElement(check, tag("g"), group.attrib)
        path_group.append(copy.deepcopy(group[indices[owner]]))
        if not np.array_equal(render(check, *view[2:], SCALE),
                              labels[bounds_slice(view)] == owner):
            reasons["path_mismatch"] += 1
            continue
        entry["potrace_path_index"] = indices[owner]
        selected.append(entry)
    return selected, dict(sorted(reasons.items()))


def compose(root, selected):
    result = copy.deepcopy(root)
    group = result.find(tag("g"))
    paths = list(group)
    for index, entry in enumerate(selected):
        group.remove(paths[entry["potrace_path_index"]])
        path = stroke(entry["proposal"])
        path.set("id", f"editable-{index+1}")
        result.append(path)
    return result


def trace(potrace, output, mask, sampling=1):
    with tempfile.TemporaryDirectory() as temp:
        pbm = Path(temp) / "input.pbm"
        binary = Image.fromarray(np.where(mask, 0, 255).astype("uint8")).convert("1")
        binary = binary.resize((binary.width*sampling, binary.height*sampling), Image.Resampling.NEAREST)
        binary.save(pbm)
        subprocess.run([potrace, "-s", "-t", "0", "-r", str(72*sampling),
                        "-o", str(output), str(pbm)], check=True)
    return ET.parse(output).getroot()


def hatch_probes(mask):
    # Columns inside the flat center of the drawing, away from posts/labels.
    probes = {}
    for x in (535, 570, 600, 645, 675, 710):
        stripe = np.pad(mask[164:371, x].astype(int), 1)
        edges = np.flatnonzero(np.diff(stripe))
        probes[str(x)] = [[int(top+164), int(bottom+164)]
                          for top, bottom in zip(edges[::2], edges[1::2], strict=True)]
    return probes


def run(folder, potrace, refined=()):
    gray = np.asarray(Image.open(folder / "source.png").convert("L"))
    height, width = gray.shape
    threshold = otsu(gray)
    mask = gray <= threshold
    root = trace(potrace, folder/"potrace.svg", mask)
    sensitivity = trace(potrace, folder/"potrace-grid4.svg", mask, sampling=4)
    grid4 = render(sensitivity, width, height)
    proposed = svg((0, 0, width, height))
    proposals = []
    counts = {}
    if refined:
        sources = {path.stem: json.loads(path.read_text()) for path in refined}
    else:
        sources = {kind: [{"kind": kind, **p} for p in json.loads(
            (folder/f"{kind}.json").read_text())["proposals"]] for kind in ("lines", "curves")}
    for name, raw in sources.items():
        usable = [p for p in raw if supports_candidate(p)]
        counts[name] = {"input_count" if refined else "confidence_pass": len(raw),
                        "size_pass": len(usable)}
        proposals.extend(usable)
        for proposal in usable:
            proposed.append(stroke(proposal))
    suffix = "-refined" if refined else ""
    ET.ElementTree(proposed).write(folder/f"deep-proposals{suffix}.svg", encoding="unicode")
    original1 = render(root, width, height)
    # Use the denser Potrace baseline only when it reproduces the source
    # bitmap exactly at native size. Keep the original trace as a comparator.
    baseline = sensitivity if np.array_equal(grid4, mask) else root
    baseline1 = grid4 if baseline is sensitivity else original1
    baseline4 = render(baseline, width, height, SCALE)
    selected, rejected = select(proposals, baseline, baseline4, width, height)
    locked = folder.name == "0020"
    attempted = compose(baseline, selected)
    attempt1 = render(attempted, width, height)
    attempt4 = render(attempted, width, height, SCALE)
    diff4 = compare(baseline4, attempt4, SCALE)
    safe = (topology(baseline1) == topology(attempt1)
            and topology(baseline4) == topology(attempt4)
            and diff4["max_distance_px"] <= 1)
    applied = not locked and safe
    result = attempted if applied else baseline
    ET.ElementTree(result).write(folder/f"hybrid{suffix}.svg", encoding="unicode")
    deep = render(proposed, width, height)
    hybrid1 = attempt1 if applied else baseline1
    hybrid4 = attempt4 if applied else baseline4
    measurements = {"threshold": threshold, "proposals": counts, "rejected": rejected,
            "selected_locally": selected,
            "applied": dict(Counter(row["proposal"]["kind"] for row in selected)) if applied else {},
            "control_locked": locked, "global_gate_pass": safe,
            "hybrid_baseline": "potrace-grid4.svg" if baseline is sensitivity else "potrace.svg",
            "baseline_1x_topology": topology(baseline1), "baseline_4x_topology": topology(baseline4),
            "hybrid_1x_topology": topology(hybrid1), "hybrid_4x_topology": topology(hybrid4),
            "attempt_4x_vs_potrace": diff4, "hybrid_4x_vs_potrace": compare(baseline4, hybrid4, SCALE),
            "source_1x_topology": topology(mask), "deep_1x_topology": topology(deep),
            "potrace_native_1x_topology": topology(original1),
            "potrace_native_1x_hole_changes": hole_changes(mask, original1),
            "potrace_1x_vs_source": compare(mask, original1),
            "hybrid_1x_vs_baseline": compare(baseline1, hybrid1),
            "deep_1x_vs_source": compare(mask, deep),
            "hybrid_1x_vs_source": compare(mask, hybrid1),
            "potrace_grid4_1x_topology": topology(grid4),
            "potrace_grid4_1x_vs_source": compare(mask, grid4)}
    if locked:
        measurements["hatch_probes_y_start_end"] = {
            name: hatch_probes(mask) for name, mask in (
                ("source", mask), ("potrace", original1), ("potrace_grid4", grid4),
                ("deep", deep), ("hybrid", hybrid1), ("attempt", attempt1))
        }
    return measurements


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("potrace")
    parser.add_argument("results", type=Path)
    parser.add_argument("--refined", type=Path, action="append", default=[])
    args = parser.parse_args()
    for folder in sorted(args.results.glob("*/")):
        if args.refined and folder.name != "p129-b007":
            continue
        suffix = "-refined" if args.refined else ""
        measurements = run(folder, args.potrace, args.refined)
        (folder/f"metrics{suffix}.json").write_text(json.dumps(measurements, indent=2) + "\n")
        print(folder.name, measurements["applied"], len(measurements["selected_locally"]),
              measurements["global_gate_pass"], flush=True)


if __name__ == "__main__":
    main()
