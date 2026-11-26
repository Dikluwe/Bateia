"""Evaluate a fixed low-pass color metric on untouched JPEG designs."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
import tempfile

import numpy as np
from PIL import Image, ImageFilter

from study import ROOT, corpus, evaluate

FAMILIES = ("lucide", "material-icons", "noto-emoji", "openmoji", "simple-icons", "twemoji")


def lowpass(source):
    # This branch is evaluated only on opaque JPEG rasters. A filter is applied
    # to both images so the comparison uses the same frequency band.
    reference = np.asarray(source.convert("RGB").filter(ImageFilter.GaussianBlur(2)), dtype=np.int16)

    def score(candidate):
        black = Image.new("RGBA", candidate.size, "black")
        white = Image.new("RGBA", candidate.size, "white")
        colors = [Image.alpha_composite(background, candidate).convert("RGB") for background in (black, white)]
        filtered = sum(float(np.abs(reference - np.asarray(color.filter(ImageFilter.GaussianBlur(2)),
                                                          dtype=np.int16)).mean()) for color in colors) / 2
        return filtered

    return score


def main(binary, bench):
    sys.path.insert(0, str(bench))
    from inkvec_bench import geomatch as geom

    geom.CACHE_DIR = None
    geom.artist_side = lru_cache(maxsize=1)(geom.artist_side)
    previous = {p for _, _, p in corpus(bench)}
    rows = []
    for family in FAMILIES:
        raster = bench / "data/corpus_raster" / family / "web"
        masters = bench / "data/corpus_svg" / family
        candidates = [p for p in raster.glob("*.jpg")
                      if (masters / (p.stem + ".svg")).is_file() and (masters / (p.stem + ".svg")) not in previous]
        candidates.sort(key=lambda p: hashlib.sha256(f"jpeg-lowpass-v1/{family}/{p.stem}".encode()).digest())
        for image in candidates[:2]:
            master = masters / (image.stem + ".svg")
            row = {"family": family, "input": str(image), "master": str(master), "modes": {}}
            timings = {"mae": [], "lowpass": []}
            with tempfile.TemporaryDirectory() as temp:
                output = Path(temp)
                for repeat in range(3):
                    order = ("mae", "lowpass") if (repeat + len(rows)) % 2 == 0 else ("lowpass", "mae")
                    for mode in order:
                        run = evaluate(binary, image, True, output if repeat == 0 else None,
                                       scorer=lowpass if mode == "lowpass" else None,
                                       all_candidates=True, skip_identical_score=True, replace_score=mode == "lowpass")
                        timings[mode].append(run["ms"])
                        if repeat == 0:
                            row["modes"][mode] = run
                        else:
                            assert run["selected"] == row["modes"][mode]["selected"]
                with Image.open(image) as raster_image:
                    size = max(raster_image.size)
                assert row["modes"]["mae"]["hashes"] == row["modes"]["lowpass"]["hashes"]
                audited = {}
                for mode, run in row["modes"].items():
                    variant = run["selected"]
                    key = run["hashes"][variant]
                    if key not in audited:
                        svg = (output / f"{variant}.svg").read_text()
                        audited[key] = geom.geomatch(svg, master.read_text(), size, True)
                    run.update(audited[key], median_ms=median(timings[mode]))
            rows.append(row)
            print(family, image.name, [(m, r["selected"], r["geom"]) for m, r in row["modes"].items()], flush=True)
            (ROOT / "jpeg-results.json").write_text(json.dumps(rows, indent=2) + "\n")
    assert len(rows) == 12


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
