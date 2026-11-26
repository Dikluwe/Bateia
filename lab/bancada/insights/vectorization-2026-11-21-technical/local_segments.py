"""Test replacement of exposed segments of p129-b007 callout lines."""
import argparse
import copy
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

from compare import (SCALE, bounds_slice, compare, proposal_view, render, stroke,
                     supports_candidate, svg, tag, topology)


WINDOWS = {
    "esquerda-1": (274, 135, 61, 29),
    "esquerda-2": (320, 241, 28, 16),
    "esquerda-3": (323, 289, 27, 19),
    "esquerda-4": (324, 384, 24, 16),
    "direita-1": (654, 243, 32, 21),
    "direita-2": (690, 359, 22, 15),
    "direita-3": (690, 451, 22, 15),
}


def overlaps(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx+bw and bx < ax+aw and ay < by+bh and by < ay+ah


def shortlist(proposals, reference, window, size):
    sample = svg(window)
    target = reference[bounds_slice(window)]
    seam = np.ones_like(target)
    seam[SCALE:-SCALE, SCALE:-SCALE] = False
    best, admitted = None, []
    for proposal in proposals:
        if not overlaps(window, proposal_view(proposal, *size, pad=0)):
            continue
        path = stroke(proposal)
        sample.append(path)
        candidate = render(sample, *window[2:], SCALE)
        sample.remove(path)
        fit = compare(target, candidate, SCALE)
        seam_matches = np.array_equal(target[seam], candidate[seam])
        if fit["max_distance_px"] is None:
            continue
        entry = {"proposal": proposal, "fit": fit, "seam_matches": seam_matches}
        if best is None or fit["iou"] > best["fit"]["iou"]:
            best = entry
        if (seam_matches and fit["iou"] >= .85 and fit["max_distance_px"] <= 1
                and topology(candidate) == topology(target) == {"components": 1, "holes": 0}):
            admitted.append(entry)
    return best, max(admitted, key=lambda x: x["fit"]["iou"], default=None)


def rectangle(view):
    return dict(zip(("x", "y", "width", "height"), map(str, view), strict=True))


def compose(root, selected, size):
    result = copy.deepcopy(root)
    group = result.find(tag("g"))
    result.remove(group)
    defs = ET.SubElement(result, tag("defs"))
    full_w, full_h = size
    remaining = [f"M0 0H{full_w}V{full_h}H0Z"]
    for index, (window, _) in enumerate(selected):
        clip = ET.SubElement(defs, tag("clipPath"), {"id":f"janela-{index+1}"})
        ET.SubElement(clip, tag("rect"), rectangle(window))
        x, y, w, h = window
        remaining.append(f"M{x} {y}h{w}v{h}h{-w}Z")
    clip = ET.SubElement(defs, tag("clipPath"), {"id":"contornos-preservados"})
    ET.SubElement(clip, tag("path"), {"d": "".join(remaining), "clip-rule": "evenodd"})
    wrapper = ET.SubElement(result, tag("g"), {"clip-path": "url(#contornos-preservados)"})
    wrapper.append(group)
    for index, (_, entry) in enumerate(selected):
        path = stroke(entry["proposal"])
        path.set("clip-path", f"url(#janela-{index+1})")
        path.set("id", f"trecho-editavel-{index+1}")
        result.append(path)
    return result


def main(folder, refined):
    root = ET.parse(folder/"potrace-grid4.svg").getroot()
    size = (780, 576)
    reference = {scale: render(root, *size, scale) for scale in (1, SCALE)}
    proposals = []
    for variant in ("original", "white-paper"):
        suffix = "-white-paper" if variant == "white-paper" else ""
        for kind in ("lines", "curves"):
            source = json.loads((folder/f"{kind}{suffix}.json").read_text())["proposals"]
            proposals.extend({"kind": kind, "input": variant, **p}
                             for p in source if supports_candidate(p))
    for source in refined:
        proposals.extend(p for p in json.loads(source.read_text()) if supports_candidate(p))
    results = {}
    selected = []
    for name, window in WINDOWS.items():
        best, winner = shortlist(proposals, reference[SCALE], window, size)
        results[name] = {"window": window, "best": best, "admitted": winner}
        if winner:
            selected.append((window, winner))

    candidate = compose(root, selected, size) if selected else root
    checks = {}
    for scale, expected in reference.items():
        measured = render(candidate, *size, scale)
        outside = np.ones_like(expected)
        for (x, y, w, h), _ in selected:
            outside[y*scale:(y+h)*scale, x*scale:(x+w)*scale] = False
        checks[str(scale)] = {"outside_unchanged": np.array_equal(expected[outside], measured[outside]),
                              "same_topology_counts": topology(expected) == topology(measured),
                              **compare(expected, measured, scale)}
    safe = all(m["outside_unchanged"] and m["same_topology_counts"]
               and m["max_distance_px"] <= 1 for m in checks.values())
    final = candidate if safe else root
    suffix = "-refined" if refined else ""
    ET.ElementTree(final).write(folder/f"hybrid-local{suffix}.svg", encoding="unicode")
    measurements = {"windows": results, "accepted": len(selected) if safe else 0,
                    "gate_pass": safe, "global": checks}
    (folder/f"local-metrics{suffix}.json").write_text(json.dumps(measurements, indent=2) + "\n")
    print("p129-b007", "local", measurements["accepted"], "accepted", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--refined", type=Path, action="append", default=[])
    args = parser.parse_args()
    main(args.folder, args.refined)
