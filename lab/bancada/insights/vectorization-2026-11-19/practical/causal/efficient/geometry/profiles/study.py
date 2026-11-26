"""Study signed edge profiles and freeze the weight before evaluating the last 24 cases."""
import json
from pathlib import Path
from statistics import mean, median
import sys
import tempfile

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from experiment import corpus, evaluate

WEIGHTS = (0, 0.5, 1, 2, 4, 8, 16)


def profiles(image):
    rgba = np.asarray(image, dtype=np.float32) / 255
    rgba[:, :, :3] *= rgba[:, :, 3:]
    fields = []
    for sigma in (0.65, 1.5):
        smooth = gaussian_filter(rgba, (sigma, sigma, 0))
        fields.extend((np.diff(smooth, axis=0), np.diff(smooth, axis=1)))
    return fields


def scorer(source):
    reference = profiles(source)
    scale = [max(float(np.abs(field).sum()), 1.0) for field in reference]

    def score(candidate):
        return mean(float(np.abs(a - b).sum()) / denom
                    for a, b, denom in zip(reference, profiles(candidate), scale))

    return score


def run_case(binary, geom, image, master, weights):
    with tempfile.TemporaryDirectory() as td:
        path = Path(td)
        penalties = []

        def collect(source):
            score = scorer(source)
            def record(candidate):
                penalties.append(score(candidate))
                return 0.0
            return record

        run = evaluate(binary, image, True, path, scorer=collect, all_candidates=True, skip_identical_score=True)
        unique = list(dict.fromkeys(run["hashes"].values()))
        penalty = dict(zip(unique, penalties or [0.0]))
        assert len(unique) == len(penalty)
        base = run["scores"]
        choices = {str(w): min(base, key=lambda n: base[n] + w * penalty[run["hashes"][n]]) for w in weights}
        audited = {}
        with Image.open(image) as raster:
            size = max(raster.size)
            opaque = raster.convert("RGBA").getchannel("A").getextrema() == (255, 255)
        artist = master.read_text()
        for name in dict.fromkeys(choices.values()):
            key = run["hashes"][name]
            if key not in audited:
                audited[key] = geom.geomatch((path / f"{name}.svg").read_text(), artist, size, opaque)
        return {"choices": choices, "audit": audited, "hashes": run["hashes"],
                "base_scores": base, "edge_penalties": penalty}


def main(binary, bench):
    sys.path.insert(0, str(bench))
    from inkvec_bench import geomatch as geom

    geom.CACHE_DIR = None
    cases = list(corpus(bench))
    rows = []
    weight = None
    for group, image, master in cases:
        if group == "inkvec" and weight is None:
            def average(w):
                return mean(r["audit"][r["hashes"][r["choices"][str(w)]]]["geom"] for r in rows)
            weight = min(WEIGHTS, key=average)
            print("frozen_weight", weight, {w: average(w) for w in WEIGHTS}, flush=True)
        row = run_case(binary, geom, image, master, WEIGHTS if weight is None else tuple(dict.fromkeys((0, weight))))
        row.update(group=group, input=str(image), master=str(master), frozen_weight=weight)
        if weight is not None:
            def weighted(source):
                compare = scorer(source)
                return lambda candidate: weight * compare(candidate)

            timings = {"mae": [], "profiles": []}
            for repeat in range(3):
                order = ("mae", "profiles") if (len(rows) + repeat) % 2 == 0 else ("profiles", "mae")
                for name in order:
                    result = evaluate(binary, image, True, scorer=weighted if name == "profiles" and weight else None, skip_identical_score=True)
                    assert result["hashes"] == row["hashes"]
                    chosen = row["choices"][str(weight if name == "profiles" else 0)]
                    assert result["hashes"][result["selected"]] == row["hashes"][chosen]
                    timings[name].append(result["ms"])
            row["median_ms"] = {name: median(times) for name, times in timings.items()}
        rows.append(row)
        print(group, image.name, row["choices"], flush=True)
        (ROOT / "results.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
