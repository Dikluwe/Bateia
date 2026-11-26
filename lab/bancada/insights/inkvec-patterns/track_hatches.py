"""Test whether a repetition cue can group raster ink into independent editable bands."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image
from scipy import ndimage, signal

from detect import line_candidates, render, score, split_ink

HERE = Path(__file__).resolve().parent
TECH = HERE.parent / "vectorization-2026-11-21-technical" / "results"
EXTRA = (
    ("p111-b011", (340,110,415,264), "99709b04224e4c4aa3b4c4b42e1164259426c85daeb14fa5ccf6063b23935527"),
    ("p201-b005", (84,213,198,264), "6c9cac8532ad48b64ff6c519c8ccffb2aec0c655dc6e4156c3ca0e0a0ce6ac42"),
    ("p194-b011", (121,52,209,145), "a36a7c49e767aff3a55e3fc788e19182486d3fb6ddc4c57c7af67e0bb7b965d5"),
)
FROZEN = (
    ("0020", (530,164,717,371), "d36e977a1e2f2355e8d31d77ac57d2ed6292484ce06a5ea723d1c91a594bfe37"),
    ("p129-b007", (165,445,257,483), "0f183986073e5b5e9685540dcc9f4c3ab34b105e3203986e07e129da5761e282"),
)


def runs(column):
    edges = np.flatnonzero(np.diff(np.r_[False, column, False]))
    return list(zip(map(int, edges[::2]), map(int, edges[1::2]), strict=True))


def track(mask, period, angle):
    # Orient the traversal so every line has slope at most one in this frame.
    radians = np.deg2rad(angle)
    u, v = np.cos(radians), np.sin(radians)
    transposed = bool(abs(u) > abs(v))
    if transposed:
        mask, u, v = mask.T, v, u
    slope = -u/v
    spacing = period/abs(v)
    h, w = mask.shape

    normal0 = min(0., -slope*w)-2
    normal1 = h + max(0., -slope*w)+2
    bins = np.arange(normal0, normal1, .5)
    centers = np.zeros(len(bins)-1)
    available = np.zeros_like(centers)
    marks = []
    for x in range(w):
        projection = slope*(x+.5)
        lo, hi = np.searchsorted(bins[:-1], [-projection, h-projection])
        available[lo:hi] += 1
        for top, bottom in runs(mask[:,x]):
            if bottom-top > .65*spacing:
                continue
            center = (top+bottom)/2-projection
            index = np.searchsorted(bins, center)-1
            centers[index] += 1
            marks.append((x, top, bottom, center))

    strength = ndimage.gaussian_filter1d(centers, 1.25)
    coverage = np.maximum(available, max(8,w*.12))
    relative = strength/coverage
    peaks, _ = signal.find_peaks(relative, height=.075, prominence=.055,
                                 distance=max(2, round(spacing*.56/.5)))
    seeds = bins[peaks] + .25
    if len(seeds) < 3:
        return None
    distances = np.diff(seeds)
    adjacent = (distances >= .62*spacing) & (distances <= 1.42*spacing)
    # Keep only peaks that are part of a sequence of at least three plausible neighbors.
    keep = np.zeros(len(seeds), dtype=bool)
    for i in np.flatnonzero(adjacent[:-1] & adjacent[1:]):
        keep[i:i+3] = True
    seeds = seeds[keep]
    if len(seeds) < 3:
        return None

    bands = [dict() for _ in seeds]
    for x, top, bottom, center in marks:
        i = int(np.abs(seeds-center).argmin())
        distance = abs(seeds[i]-center)
        if distance <= .34*spacing:
            previous = bands[i].get(x)
            if previous is None or distance < previous[2]:
                bands[i][x] = (top, bottom, distance)

    retained = [(seed, band) for seed, band in zip(seeds, bands)
                if len(band) >= max(6, .13*w)]
    if len(retained) < 3:
        return None
    covered = np.zeros_like(mask)
    for _, band in retained:
        for x, (top, bottom, _) in band.items():
            covered[top:bottom,x] = True
    fit = np.polyval(np.polyfit(np.arange(len(seeds)), seeds, 1), np.arange(len(seeds)))
    return {
        "period_normal": period, "normal_degrees": angle, "spacing_across_pixel_columns": spacing,
        "transposed": transposed, "max_seed_residual_px": float(np.max(abs(seeds-fit))),
        "ink_share": float(covered.sum()/mask.sum()),
        "bands": retained, "covered": covered, "residual": mask & ~covered,
    }


def rectangles(columns):
    """Coalesce identical vertical runs in consecutive columns."""
    active = {}
    boxes = []
    for x, intervals in enumerate([*columns, ()]):
        current = set(intervals)
        for key in sorted(active.keys()-current):
            top, bottom = key
            left = active.pop(key)
            boxes.append((left, top, x-left, bottom-top))
        for key in sorted(current-active.keys()):
            active[key] = x
    return boxes


def path_for(boxes):
    return "".join(f"M{x} {y}h{w}v{h}H{x}z" for x,y,w,h in boxes)


def svg(shape, model, include_residual, moved=None):
    h,w = shape
    transform = ' transform="matrix(0 1 1 0 0 0)"' if model["transposed"] else ""
    columns = h if model["transposed"] else w
    paths = []
    for i, (_, band) in enumerate(model["bands"]):
        boxes = rectangles([[band[x][:2]] if x in band else [] for x in range(columns)])
        shift = ' transform="translate(0 1)"' if moved == i else ""
        paths.append(f'<path id="faixa-{i+1}"{shift} d="{path_for(boxes)}"/>')
    if include_residual:
        remainder = rectangles([runs(col) for col in model["residual"].T])
        paths.append(f'<path id="tinta-sem-atribuicao" d="{path_for(remainder)}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">'
            f'<g{transform}>' + "".join(paths) + "</g></svg>")


def compare(args, name, path, bounds, expected_hash):
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha != expected_hash:
        raise ValueError(f"unexpected raster hash: {path}")
    folder = args.output/name
    folder.mkdir(parents=True, exist_ok=True)
    original = Image.open(path).convert("L")
    gray = np.asarray(original.crop(bounds))
    cutoff = split_ink(np.asarray(original) if name == "0020" else gray)
    mask = gray <= cutoff
    raw = folder/"input.png"
    binary = folder/"otsu.png"
    Image.fromarray(gray).save(raw)
    Image.fromarray(np.where(mask,0,255).astype("uint8")).save(binary)
    fg,bg = (int(np.median(gray[mask])), int(np.median(gray[~mask])))
    models = list(line_candidates(mask, gray, fg, bg))
    proposals = [track(mask, c.geometry["period"], c.geometry["normal_degrees"]) for c in models]
    candidate = max((p for p in proposals if p), key=lambda p:p["ink_share"], default=None)
    row = {"sha256": sha, "bounds": bounds, "cutoff": cutoff,
           "input_ink": int(mask.sum()), "model": None, "rendered": {}}
    for item, src in (("inkvec-gray", raw), ("inkvec-otsu", binary)):
        subprocess.run([args.inkvec, src, "-o", folder/f"{item}.svg", "--mode", "quality", "--colors", "2",
                        "--restore", "off", "--sr", "off"], check=True, capture_output=True)
    variants = ["inkvec-gray", "inkvec-otsu"]
    # Compare with a rigid periodic fill under the same crop and cutoff.
    rigid = []
    for model in models:
        content = model.svg(gray.shape, fg, bg)
        vec = folder/"periodico.svg"
        vec.write_text(content)
        image = render(vec, folder/"periodico.png")
        rigid.append((score(gray, image, cutoff)["iou"], content))
    if rigid:
        (folder/"periodico.svg").write_text(max(rigid, key=lambda pair:pair[0])[1])
        variants.append("periodico")
    if candidate:
        row["model"] = {k:v for k,v in candidate.items() if k not in ("bands","covered","residual")}
        row["model"]["bands"] = len(candidate["bands"])
        row["model"]["residual_pixels"] = int(candidate["residual"].sum())
        row["model"]["supported_columns"] = [len(band) for _, band in candidate["bands"]]
        row["model"]["independent_seed_centers"] = [float(seed) for seed, _ in candidate["bands"]]
        for item, include in (("faixas", False), ("faixas-e-resto", True)):
            (folder/f"{item}.svg").write_text(svg(gray.shape, candidate, include))
            variants.append(item)
    probes = [535,570,600,645,675,710] if name == "0020" else []
    probe = lambda m: {str(x): runs(m[:,x-bounds[0]]) for x in probes}
    reference = probe(mask)
    for item in variants:
        vec = folder/f"{item}.svg"
        image = render(vec, folder/f"{item}.png")
        classified = image <= cutoff
        row["rendered"][item] = score(gray, image, cutoff) | {"bytes": vec.stat().st_size}
        if probes:
            measured = probe(classified)
            row["rendered"][item]["probe_counts"] = [len(v) for v in measured.values()]
            row["rendered"][item]["probe_exact"] = sum(measured[x] == reference[x] for x in measured)
        if item == "faixas-e-resto":
            assert np.array_equal(classified, mask), "binary transport changed the reference"
    if name == "0020":
        assert row["model"]["bands"] == 26
        assert row["rendered"]["faixas"]["probe_exact"] == 6
        assert row["rendered"]["faixas"]["iou"] > row["rendered"]["periodico"]["iou"]
    if candidate:
        # Edit only one selected SVG object and verify the raster is unaffected outside
        # the object's old and new support, including at its crossing with residual ink.
        i = len(candidate["bands"])//2
        moved = folder/"faixa-deslocada.svg"
        moved.write_text(svg(gray.shape, candidate, True, moved=i))
        a = np.asarray(Image.open(folder/"faixas-e-resto.png").convert("L"))
        b = render(moved, folder/"faixa-deslocada.png")
        support = np.zeros_like(candidate["covered"])
        for x,(top,bottom,_) in candidate["bands"][i][1].items():
            support[top:min(top+1,support.shape[0]),x] = True
            support[bottom:min(bottom+1,support.shape[0]),x] = True
        if candidate["transposed"]:
            support = support.T
        assert np.any(a != b) and not np.any((a!=b) & ~support)
        row["model"]["moved_one_band_changed_pixels"] = int(np.count_nonzero(a!=b))
    print(name, row["model"], row["rendered"], flush=True)
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("inkvec", "decalque-technical", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    rows = {name: compare(args,name,TECH/name/"source.png",box,digest) for name,box,digest in FROZEN}
    rows.update({name: compare(args,name,args.decalque_technical/f"{name}.png",box,digest)
                 for name,box,digest in EXTRA})
    (args.output/"metrics.json").write_text(json.dumps(rows,indent=2)+"\n")
