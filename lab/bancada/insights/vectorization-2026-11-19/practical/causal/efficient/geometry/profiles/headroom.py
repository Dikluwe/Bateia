"""Audit whether the available alternatives contain better geometry at all."""
from functools import lru_cache
import json
from pathlib import Path
import sys
from statistics import median
import tempfile

from PIL import Image

from study import ROOT, evaluate, scorer

binary, bench = (Path(arg).resolve() for arg in sys.argv[1:])
sys.path.insert(0, str(bench))
from inkvec_bench import geomatch as geom

geom.CACHE_DIR = None
geom.artist_side = lru_cache(maxsize=1)(geom.artist_side)
rows = json.loads((ROOT.parent / "results.json").read_text())
out = []


def stressed(source):
    compare = scorer(source)
    return lambda candidate: 16 * compare(candidate)


for row in rows:
    image, master = Path(row["input"]), Path(row["master"])
    baseline = row["mae"]
    measurements = {baseline["selected"]: baseline["geom"]}
    stress = None
    if len(set(baseline["hashes"].values())) > 1:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            sample = evaluate(binary, image, True, path, scorer=stressed, all_candidates=True)
            stress = sample["selected"]
            assert sample["hashes"] == baseline["hashes"]
            measured = {baseline["hashes"][baseline["selected"]]: baseline["geom"]}
            with Image.open(image) as raster:
                opaque = raster.convert("RGBA").getchannel("A").getextrema() == (255, 255)
                size = max(raster.size)
            for name, digest in sample["hashes"].items():
                if digest not in measured:
                    measured[digest] = geom.geomatch((path / f"{name}.svg").read_text(), master.read_text(), size, opaque)["geom"]
                measurements[name] = measured[digest]
    out.append({"input": str(image), "group": row["group"], "mae_choice": baseline["selected"],
                "mae_geom": baseline["geom"], "best_geom": min(measurements.values()),
                "geometry_by_candidate": measurements,
                "stress_choice": stress or baseline["selected"],
                "stress_geom": measurements[stress or baseline["selected"]]})
    if row["group"] == "inkvec":
        timing = {"mae": [], "stress": []}
        for repeat in range(3):
            order = ("mae", "stress") if (len(out) + repeat) % 2 == 0 else ("stress", "mae")
            for mode in order:
                result = evaluate(binary, image, True, scorer=stressed if mode == "stress" else None, skip_identical_score=True)
                expected = out[-1]["stress_choice"] if mode == "stress" else baseline["selected"]
                assert result["hashes"][result["selected"]] == baseline["hashes"][expected]
                timing[mode].append(result["ms"])
        out[-1]["stress_median_ms"] = {mode: median(times) for mode, times in timing.items()}
    print(image.name, baseline["geom"], min(measurements.values()), flush=True)
    (ROOT / "headroom-results.json").write_text(json.dumps(out, indent=2) + "\n")
