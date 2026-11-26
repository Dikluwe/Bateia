"""Exploratory sensitivity to the contour weight, over the same frozen candidates."""
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image

from experiment import ROOT, evaluate, scorer

binary, bench = (Path(arg).resolve() for arg in sys.argv[1:])
sys.path.insert(0, str(bench))
from inkvec_bench import geomatch as geom

geom.CACHE_DIR = None
rows = json.loads((ROOT / "results.json").read_text())
results = []
for row in rows:
    image, master = Path(row["input"]), Path(row["master"])
    mae = row["mae"]["scores"]
    edge = row["edges"]["scores"]
    audited = {row[k]["selected"]: {m: row[k][m] for m in ("geom", "geom_far")} for k in ("mae", "edges")}
    for weight in (16, 64):
        scores = {k: mae[k] + (edge[k] - mae[k]) * (weight / 4) for k in mae}
        selected = min(scores, key=scores.get)
        if selected not in audited:
            with tempfile.TemporaryDirectory() as temp:
                out = Path(temp)
                def weighted(source):
                    score = scorer(source)
                    return lambda candidate: score(candidate) * (weight / 4)
                run = evaluate(binary, image, True, out, scorer=weighted)
                assert run["selected"] == selected
                with Image.open(image) as raster:
                    size = max(raster.size)
                    opaque = raster.convert("RGBA").getchannel("A").getextrema() == (255, 255)
                audited[selected] = geom.geomatch((out / f"{selected}.svg").read_text(), master.read_text(), size, opaque)
        results.append({"input": str(image), "group": row["group"], "weight": weight, "selected": selected,
                        "mae_choice": row["mae"]["selected"], "mae_geom": row["mae"]["geom"], **audited[selected]})
(ROOT / "sensitivity-results.json").write_text(json.dumps(results, indent=2) + "\n")
