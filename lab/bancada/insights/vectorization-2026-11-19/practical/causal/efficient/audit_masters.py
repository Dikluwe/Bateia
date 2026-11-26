"""Evaluate the new SVG masters after selection without using them to choose."""
import io
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image
from compare import ROOT, case_paths, evaluate, metrics


def render(svg):
    output = subprocess.check_output(["rsvg-convert", "-w", "1024", "-h", "1024", svg])
    return Image.open(io.BytesIO(output)).convert("RGBA")


binary = Path(sys.argv[1]).resolve()
results = []
for group, path in case_paths():
    if group != "multicolor":
        continue
    output = ROOT / "new-outputs" / path.stem
    master_name = path.stem.rsplit("-", 2)[0]
    master = render(ROOT / "masters" / f"{master_name}.svg")
    run = evaluate(binary, path, True, output)
    results.append({
        "case": path.name, "selected": run["selected"], "scores": run["scores"],
        "master_original": metrics(master, render(output / "original.svg")),
        "master_selected": metrics(master, render(output / f"{run['selected']}.svg")),
    })
(ROOT / "new-masters-results.json").write_text(json.dumps(results, indent=2) + "\n")
