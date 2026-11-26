"""Run the pinned engines on the frozen full pages and on feature windows."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "classical"))
from bench import AREAS, CASES, digest, measure, render, structure
from compare import hatch_probes, otsu
from local_segments import WINDOWS

FEATURES = {**WINDOWS, "mola": (498, 359, 154, 98)}
PROFILES = {
    "inkvec": [("inkvec-original", False, True), ("inkvec-otsu", True, True),
               ("inkvec-sem-tracos", True, False)],
    "trazor": [("trazor-cutout-original", False, True), ("trazor-cutout-otsu", True, True)],
}


def vectorize(engine, binary, image_path, output, fixed_palette, use_strokes, work):
    if engine == "inkvec":
        args = [str(binary), str(image_path), "-o", str(output), "--mode", "quality", "--colors",
                "2", "--restore", "off", "--sr", "off"]
        if not use_strokes:
            args.append("--no-detect-strokes")
        receipt = subprocess.run(args, check=True, capture_output=True, text=True)
        return {"options": args[4:], "stderr": receipt.stderr}
    rgba = Image.open(image_path).convert("RGBA")
    raw = work / "input.rgba"
    raw.write_bytes(rgba.tobytes())
    args = ["node", "--import", "tsx", str(binary / "bateia-runner.ts"), str(raw),
            str(output), str(rgba.width), str(rgba.height), str(2 if fixed_palette else 16)]
    receipt = subprocess.run(args, cwd=binary, check=True, capture_output=True, text=True)
    return json.loads(receipt.stdout)


def compare_image(result, case, size, baseline):
    report = {}
    for scale in (1, 4):
        actual = np.asarray(render(result, size, scale)) < 128
        reference = baseline[scale]
        bounds = {**AREAS[case]}
        if case == "p129-b007":
            bounds.update({k: (x, y, x+w, y+h) for k, (x,y,w,h) in WINDOWS.items()})
        local = {}
        for name, (x0,y0,x1,y1) in bounds.items():
            region = np.s_[y0*scale:y1*scale, x0*scale:x1*scale]
            local[name] = measure(reference[region], actual[region], scale)
        report[str(scale)] = {"whole": measure(reference, actual, scale), "regions": local}
        if case == "0020" and scale == 1:
            before, after = hatch_probes(reference), hatch_probes(actual)
            report["hatches"] = {key: {"reference": before[key], "candidate": after[key],
                                       "exact": before[key] == after[key]} for key in before}
    return report


def run_case(case, engine, binary):
    source_dir = HERE.parent / "results" / case
    src, base = [source_dir/k for k in ("source.png", "potrace-grid4.svg")]
    assert (digest(src), digest(base)) == CASES[case]
    destination = HERE / "results" / case
    destination.mkdir(parents=True, exist_ok=True)
    gray = Image.open(src).convert("L")
    values = np.asarray(gray)
    cutoff = otsu(values)
    mask = Image.fromarray(np.where(values <= cutoff, 0, 255).astype(np.uint8))
    baseline = {s: np.asarray(render(base, gray.size, s)) < 128 for s in (1,4)}
    assert np.array_equal(baseline[1], values <= cutoff)
    full = {}
    focus = {}
    with tempfile.TemporaryDirectory() as scratch:
        temporary = Path(scratch)
        mask_file = temporary / "otsu.png"
        mask.save(mask_file)
        for variant, binary_input, strokes in PROFILES[engine]:
            output = destination / f"{variant}.svg"
            settings = vectorize(engine, binary, mask_file if binary_input else src,
                                 output, binary_input, strokes, temporary)
            full[variant] = {"sha256": digest(output), "settings": settings,
                             "structure": structure(output),
                             "comparison": compare_image(output, case, gray.size, baseline)}
            scores = full[variant]["comparison"]
            print(case, variant, [round(scores[str(s)]["whole"]["iou"],5) for s in (1,4)], flush=True)
            (destination / f"{engine}-metrics.json").write_text(json.dumps(full, indent=2) + "\n")

        if case == "p129-b007":
            for name, (x,y,w,h) in FEATURES.items():
                pad = 6
                area = (x-pad,y-pad,x+w+pad,y+h+pad)
                crop = mask.crop(area)
                crop = crop.resize((crop.width*4, crop.height*4), Image.Resampling.NEAREST)
                crop.save(mask_file)
                output = destination / f"{engine}-{name}-local.svg"
                settings = vectorize(engine, binary, mask_file, output, True, True, temporary)
                focus[name] = {"window": [x,y,w,h], "context": list(area), "sha256": digest(output),
                               "settings": settings}
            (destination / f"{engine}-focus.json").write_text(json.dumps(focus, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=PROFILES)
    parser.add_argument("binary", type=Path, help="Inkvec binary or Trazor workspace root")
    args = parser.parse_args()
    for case in CASES:
        run_case(case, args.engine, args.binary.resolve())
