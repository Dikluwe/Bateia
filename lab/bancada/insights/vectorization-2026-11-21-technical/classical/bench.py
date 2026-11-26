"""Measure candidate rasters and SVG structure against the frozen Potrace 4×."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from compare import CROSS, SQUARE, compare, hatch_probes, otsu

CASES = {
    "p129-b007": (
        "0f183986073e5b5e9685540dcc9f4c3ab34b105e3203986e07e129da5761e282",
        "8f766b9e12cc6cc7b4adc7b0102116be4973bd69266a3c2e47b49e6ffb5816b8",
    ),
    "0020": (
        "d36e977a1e2f2355e8d31d77ac57d2ed6292484ce06a5ea723d1c91a594bfe37",
        "8b5e0bdb0a09650b43c2e8dc129ce673c9132864da04dfeb8c2697f1ad42545d",
    ),
}

AREAS = {
    "p129-b007": {
        "left_section": (95, 95, 324, 508),
        "right_section": (458, 220, 693, 511),
        "spring": (498, 359, 652, 457),
    },
    "0020": {"central_hatches": (530, 165, 717, 371)},
}

TOKEN = re.compile(r"[AaCcHhLlMmQqSsTtVvZz]|[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?")
ARITY = {"a": 7, "c": 6, "h": 1, "l": 2, "m": 2, "q": 4, "s": 4, "t": 2, "v": 1}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def geometry(data):
    counts = Counter()
    command = None
    params = 0
    for token in TOKEN.findall(data):
        if token.isalpha():
            command = token.lower()
            params = 0
            if command == "z":
                counts["close"] += 1
        else:
            params += 1
            if params == ARITY[command]:
                counts["moves" if command == "m" else "segments"] += 1
                command = "l" if command == "m" else command
                params = 0
    return counts


def structure(path):
    types = Counter()
    points = Counter()
    native = []
    strokes = 0
    def visit(node, attrs):
        nonlocal strokes
        attrs = attrs | node.attrib
        name = node.tag.rsplit("}", 1)[-1]
        if name in {"defs", "metadata", "title", "desc", "clipPath"}:
            return
        fill = attrs.get("fill", "black").lower()
        light = fill in {"white", "none"}
        if re.fullmatch(r"#[0-9a-f]{3}(?:[0-9a-f]{3})?", fill):
            color = fill[1:] if len(fill) == 7 else "".join(c*2 for c in fill[1:])
            r, g, b = [int(color[i:i+2], 16) for i in (0, 2, 4)]
            light = 299*r + 587*g + 114*b >= 128000
        if name == "g":
            types["groups"] += 1
        if name in {"path", "rect", "circle", "ellipse", "polygon", "polyline", "line"}:
            types[f'{"light" if light else "ink"}_{name}'] += 1
            if attrs.get("stroke", "none") != "none" and "stroke-width" in attrs:
                strokes += 1
            if not light:
                if name == "path":
                    points.update(geometry(node.get("d", "")))
                else:
                    native.append({"element": name, "fill": fill, **node.attrib})
        for child in node:
            visit(child, attrs)
    visit(ET.parse(path).getroot(), {})
    return {"elements": dict(types), "ink_path_commands": dict(points),
            "explicit_width_strokes": strokes, "ink_native_shapes": native}


def render(path, size, scale):
    width, height = size
    png = subprocess.check_output(["rsvg-convert", "-b", "white", "-w", str(width*scale),
                                  "-h", str(height*scale), str(path)])
    return Image.open(io.BytesIO(png)).convert("L")


def labels(mask, holes):
    if not holes:
        return ndi.label(mask, CROSS)[0]
    labeled = ndi.label(np.pad(~mask, 1, constant_values=True), SQUARE)[0]
    outside = labeled[0, 0]
    cropped = labeled[1:-1, 1:-1].copy()
    cropped[cropped == outside] = 0
    cropped[cropped > outside] -= 1
    return cropped


def topology_match(reference, candidate, holes):
    a, b = labels(reference, holes), labels(candidate, holes)
    na, nb = int(a.max()), int(b.max())
    common = (a > 0) & (b > 0)
    pairs = np.unique(a[common].astype(np.int64) * (nb+1) + b[common])
    left = np.bincount(pairs // (nb+1), minlength=na+1)[1:]
    right = np.bincount(pairs % (nb+1), minlength=nb+1)[1:]
    return {"reference": na, "candidate": nb,
            "no_candidate_overlap": int((left == 0).sum()),
            "no_reference_overlap": int((right == 0).sum()),
            "reference_divided": int((left > 1).sum()),
            "candidate_merged": int((right > 1).sum()),
            "one_to_one": bool((left == 1).all() and (right == 1).all())}


def measure(reference, candidate, scale):
    if np.array_equal(reference, candidate):
        ink = int(ndi.label(reference, CROSS)[1])
        holes = int(labels(reference, True).max())
        exact = {"no_candidate_overlap": 0, "no_reference_overlap": 0,
                 "reference_divided": 0, "candidate_merged": 0, "one_to_one": True}
        return {"iou": 1.0, "added": 0, "removed": 0, "max_distance_px": 0.0,
                "ink": {"reference": ink, "candidate": ink, **exact},
                "holes": {"reference": holes, "candidate": holes, **exact}}
    return {**compare(reference, candidate, scale),
            "ink": topology_match(reference, candidate, False),
            "holes": topology_match(reference, candidate, True)}


def profiles(grid4):
    strict = ["--colors", "2", "--detail", "1", "--smoothness", "0", "--tolerance", "0.1"]
    faithful = ["--preset", "bw", "--filter-speckle", "0", "--optimize", "0"]
    if grid4:
        return {
            "vtracer-grid4-polygon": ("vtracer", 4, [*faithful, "--mode", "polygon"]),
            "vtracer-grid4-spline": ("vtracer", 4, [*faithful, "--mode", "spline"]),
            "open-grid4-logo": ("open", 4, [*strict, "--mode", "logo"]),
        }
    return {
        "vtracer-bw": ("vtracer", False, ["--preset", "bw"]),
        "vtracer-cutout": ("vtracer", False, ["--preset", "poster", "--hierarchical", "cutout",
                                            "--max-colors", "4", "--filter-speckle", "0"]),
        "vtracer-pixel": ("vtracer", True, [*faithful, "--mode", "pixel"]),
        "vtracer-spline": ("vtracer", True, [*faithful, "--mode", "spline"]),
        "open-auto": ("open", False, []),
        "open-logo": ("open", True, [*strict, "--mode", "logo"]),
        "open-pixel": ("open", True, [*strict, "--mode", "pixel"]),
    }


def run(case, binaries, grid4=False):
    reference_dir = HERE.parent / "results" / case
    source, potrace = (reference_dir / n for n in ("source.png", "potrace-grid4.svg"))
    assert tuple(map(digest, (source, potrace))) == CASES[case]
    folder = HERE / "results" / case
    folder.mkdir(parents=True, exist_ok=True)
    original = Image.open(source).convert("L")
    gray = np.asarray(original)
    cutoff = otsu(gray)
    input_mask = folder / "input-otsu.png"
    binary = Image.fromarray(np.where(gray <= cutoff, 0, 255).astype(np.uint8))
    if grid4:
        binary = binary.resize((binary.width*4, binary.height*4), Image.Resampling.NEAREST)
        input_mask = folder / "input-otsu-grid4.png"
    binary.save(input_mask)
    standard = {scale: np.asarray(render(potrace, original.size, scale)) < 128 for scale in (1, 4)}
    assert np.array_equal(standard[1], gray <= cutoff)
    findings = {"reference": {"sha256": digest(potrace), "structure": structure(potrace)},
                "source": {"sha256": digest(source), "size": original.size, "otsu": cutoff},
                "profiles": {}}
    metrics_path = folder / "metrics.json"
    if grid4:
        findings = json.loads(metrics_path.read_text())
    for name, (engine, binary_input, flags) in profiles(grid4).items():
        raster = input_mask if binary_input else source
        output = folder / f"{name}.svg"
        file_args = [str(raster), str(output)] if engine == "vtracer" else [str(raster), "-o", str(output)]
        subprocess.run([str(binaries[engine]), *file_args, *flags], check=True, capture_output=True)
        scales = {}
        hatch = {}
        for scale in (1, 4):
            photo = render(output, original.size, scale)
            mask = np.asarray(photo) < 128
            whole = measure(standard[scale], mask, scale)
            local = {}
            for area, (x0, y0, x1, y1) in AREAS[case].items():
                bounds = np.s_[y0*scale:y1*scale, x0*scale:x1*scale]
                local[area] = measure(standard[scale][bounds], mask[bounds], scale)
            scales[str(scale)] = {"whole": whole, "regions": local}
            if case == "0020" and scale == 1:
                expected, actual = hatch_probes(standard[scale]), hatch_probes(mask)
                hatch = {col: {"reference": expected[col], "candidate": actual[col],
                               "same_limits": expected[col] == actual[col]} for col in expected}
        first, fourth = [scales[s]["whole"] for s in ("1", "4")]
        passes = (first["iou"] == 1 and fourth["ink"]["one_to_one"]
                  and fourth["holes"]["one_to_one"] and fourth["max_distance_px"] <= 1
                  and all(row["same_limits"] for row in hatch.values()))
        findings["profiles"][name] = {"input": "otsu-grid4" if grid4 else "otsu" if binary_input else "original",
                                      "flags": flags, "sha256": digest(output),
                                      "structure": structure(output), "comparison": scales,
                                      "whole_pass": passes, "hatches_1x": hatch}
        print(case, name, f"IoU {first['iou']:.5f}", "pass" if passes else "fail", flush=True)
        metrics_path.write_text(json.dumps(findings, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vtracer", type=Path)
    parser.add_argument("open_vectorizer", type=Path)
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--grid4", action="store_true")
    args = parser.parse_args()
    for case in [args.case] if args.case else CASES:
        run(case, {"vtracer": args.vtracer, "open": args.open_vectorizer}, args.grid4)


if __name__ == "__main__":
    main()
