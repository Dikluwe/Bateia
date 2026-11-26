"""Compare selectors at equal candidate generation cost and audit against held-out SVGs."""
import hashlib
import json
import os
from pathlib import Path
from statistics import median
import sys
import tempfile

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from compare import PRACTICAL, case_paths, evaluate

MODES = {"independent": (False, None), "mae": (True, None), "edges": (True, "edges")}


def edge_strength(image):
    rgba = np.asarray(image, dtype=np.float32) / 255
    rgba[:, :, :3] *= rgba[:, :, 3:]
    smooth = gaussian_filter(rgba, (0.6, 0.6, 0.0))
    gx = np.diff(smooth, axis=1, append=smooth[:, -1:])
    gy = np.diff(smooth, axis=0, append=smooth[-1:])
    strength = np.sqrt(np.max(gx * gx + gy * gy, axis=2))
    return np.where(strength >= 6 / 255, strength, 0)


def distance_field(edges):
    if not edges.any():
        return np.full(edges.shape, 3.0)
    return np.minimum(distance_transform_edt(edges == 0), 3.0)


def scorer(source):
    source_edges = edge_strength(source)
    source_distance = distance_field(source_edges)
    source_sum = source_edges.sum()

    def penalty(candidate):
        candidate_edges = edge_strength(candidate)
        candidate_distance = distance_field(candidate_edges)
        missing = np.sum(source_edges * candidate_distance) / max(source_sum, 1e-8)
        extra = np.sum(candidate_edges * source_distance) / max(candidate_edges.sum(), 1e-8)
        return float(2 * (missing + extra))

    return penalty


def corpus(bench):
    original = {c["input"]: c["master"] for c in json.loads((PRACTICAL / "corpus.json").read_text())}
    for group, image in case_paths():
        if group == "anterior":
            master = PRACTICAL / "masters" / original[image.name]
        elif group == "lucide":
            master = PRACTICAL / "causal/holdout/masters" / (image.stem.rsplit("-", 2)[0] + ".svg")
        else:
            master = ROOT.parent / "masters" / (image.stem.rsplit("-", 2)[0] + ".svg")
        yield group, image, master
    for family in ("lucide", "material-icons", "noto-emoji", "openmoji", "simple-icons", "twemoji"):
        masters = bench / "data/corpus_svg" / family
        raster = bench / "data/corpus_raster" / family
        eligible = [p for p in masters.glob("*.svg")
                    if (raster / "128" / (p.stem + ".png")).is_file()
                    and (raster / "web" / (p.stem + ".jpg")).is_file()]
        eligible.sort(key=lambda p: hashlib.sha256(f"edge-audit-v1/{family}/{p.stem}".encode()).digest())
        assert len(eligible) >= 4, family
        for index, master in enumerate(eligible[:4]):
            tier, ext = ("128", ".png") if index < 2 else ("web", ".jpg")
            yield "inkvec", raster / tier / (master.stem + ext), master


def main(binary, bench):
    # Only the offline audit imports the upstream reference evaluator.
    sys.path.insert(0, str(bench))
    from inkvec_bench import geomatch as geom
    geom.CACHE_DIR = None
    rows = []
    for index, (group, image, master) in enumerate(corpus(bench)):
        row = {"group": group, "input": str(image), "master": str(master), "runs": {}}
        for repeat in range(3):
            for name in np.roll(list(MODES), (index + repeat) % 3):
                efficient, edge = MODES[name]
                run = evaluate(binary, image, efficient, scorer=scorer if edge else None)
                row["runs"].setdefault(name, []).append(run)
        assert row["runs"]["independent"][0]["hashes"] == row["runs"]["edges"][0]["hashes"]
        assert row["runs"]["independent"][0]["selected"] == row["runs"]["mae"][0]["selected"]
        for name, runs in row["runs"].items():
            assert all(r["selected"] == runs[0]["selected"] and r["hashes"] == runs[0]["hashes"] for r in runs)
            row[name] = dict(runs[0], median_ms=median(r["ms"] for r in runs))
        with Image.open(image) as source:
            size = max(source.size)
            opaque = source.convert("RGBA").getchannel("A").getextrema() == (255, 255)
        with tempfile.TemporaryDirectory() as td:
            for name in ("mae", "edges"):
                output = Path(td) / name
                run = evaluate(binary, image, True, output, scorer=scorer if name == "edges" else None)
                assert run["selected"] == row[name]["selected"]
                svg = (output / f"{run['selected']}.svg").read_text()
                row[name].update(geom.geomatch(svg, master.read_text(), size, opaque))
        del row["runs"]
        rows.append(row)
        print(group, image.name, row["mae"]["selected"], row["edges"]["selected"], flush=True)
        (ROOT / "results.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
