"""Reproduce the local experiment with the frozen Inkvec and Bateia inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image
from scipy import ndimage

from detect import detect, render, score, split_ink

HERE = Path(__file__).resolve().parent
PIN = "063398552190e9e8a1077338d6cbc4e902c387ed"
CORPUS = HERE.parent / "vectorization-2026-11-21-technical"
FILES = [
    "docs/theory/optimal.md", "docs/DESIGN.md", "crates/inkvec-cli/src/harmonize.rs",
    "crates/inkvec-cli/src/emit.rs", "docs/algorithm/08-boundary-solve.md",
]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def bateia_cards(args):
    ref = dict(owner="logolabs", repo="inkvec", commit=PIN)
    items = []
    for path in FILES:
        data = subprocess.check_output(["git", "-C", args.inkvec_repo, "show", f"{PIN}:{path}"])
        items.append(dict(kind="file", ref=ref, path=path,
                          content=data.decode(), content_hash=digest(data)))
    bundles = args.output / "bundles.json"
    bundles.write_text(json.dumps([dict(schema_version="1", repository=ref, items=items,
        complete=False, bytes_read=sum(len(i["content"].encode()) for i in items))]))
    subprocess.run([args.bateia, "idea", "insights", "explore", "--bundles", bundles,
        "--question", "Detect periodic lattice hatching stripes and dot motifs in image pixels before SVG emission and preserve topology",
        "--algorithm-ideas", "--output", args.output/"exploration.json"], check=True)


def synthetic():
    h, w, zoom = 117, 161, 4
    y, x = (np.indices((h*zoom, w*zoom))+.5)/zoom
    rng = np.random.default_rng(96)
    stripes = (x % 11.4) < 4.25
    hatches = ((x*.78+y*.625+2.4) % 8.7) < 2.8
    dots = ((x%13-6.5)**2+(y%11-5.5)**2) <= 2.9**2
    band = np.floor(x/11.4).astype(int)
    cases = [
        ("stripes", stripes, "stripes"),
        ("hatching", hatches, "hatching"),
        ("dots", dots, "dot-grid"),
        ("clipped", dots & (((x-80)/70)**2+((y-57)/44)**2 < 1), None),
        ("jitter", ((x+rng.uniform(-4,4,band.max()+1)[band])%11.4)<4.25, None),
        ("random", rng.random((h,w)).repeat(zoom,0).repeat(zoom,1)<.25, None),
    ]
    for name, ink, expected in cases:
        img = np.rint(255*(1-ink.reshape(h,zoom,w,zoom).mean(axis=(1,3)))).astype("uint8")
        yield f"synthetic-{name}", img, expected, {"generator": name, "oversample": zoom}


def real(args):
    technical = [
        ("0020", (530,165,717,371), "d36e977a1e2f2355e8d31d77ac57d2ed6292484ce06a5ea723d1c91a594bfe37"),
        ("p129-b007", None, "0f183986073e5b5e9685540dcc9f4c3ab34b105e3203986e07e129da5761e282"),
    ]
    for name, bounds, frozen_hash in technical:
        path = CORPUS/"results"/name/"source.png"
        original = digest(path.read_bytes())
        if original != frozen_hash:
            raise ValueError(f"{name} does not match the frozen Bateia raster")
        img = Image.open(path).convert("L")
        yield f"real-{name}-full", np.asarray(img), None, {"sha256": digest(path.read_bytes()), "source": str(path)}
        if bounds:
            yield f"real-{name}-hatch-window", np.asarray(img.crop(bounds)), "stripes", {
                "sha256": digest(path.read_bytes()), "source": str(path), "bounds": bounds}
    examples = [
        ("lucide/grip-horizontal", (9,36,135,108), "dot-grid"),
        ("material-icons/view_list", (54,42,114,114), "stripes"),
        ("simple-icons/polkadot", None, None),
    ]
    for asset, bounds, expected in examples:
        path = args.inkvec_repo/"bench"/"data"/"corpus_svg"/(asset+".svg")
        rendered = Image.fromarray(render(path, args.output/"icon.png", 6))
        data = {"sha256": digest(path.read_bytes()), "source": asset, "render_scale": 6, "bounds": bounds}
        name = "real-"+asset.split("/")[-1]
        yield name+"-full", np.asarray(rendered), expected if bounds else None, data | {"bounds": None}
        if bounds:
            yield name+"-window", np.asarray(rendered.crop(bounds)), expected, data


def scan_windows(gray, limit=8):
    """Rank generic overlapping windows by spectral concentration, without crop hints."""
    height, width = gray.shape
    sizes = [(48,48), (64,64), (96,96), (128,128), (72,120), (120,72)]
    proposals = []
    for h, w in sizes:
        if h > height or w > width:
            continue
        ys = sorted(set(range(0, height-h+1, h//3)) | {height-h})
        xs = sorted(set(range(0, width-w+1, w//3)) | {width-w})
        taper = np.outer(np.hanning(h), np.hanning(w))
        row = np.fft.fftfreq(h)*h
        col = np.fft.rfftfreq(w)*w
        midband = (np.hypot(row[:, None], col[None, :]) >= 2.65)
        for y in ys:
            for x in xs:
                patch = gray[y:y+h, x:x+w].astype(float)
                if patch.std() < 20:
                    continue
                power = abs(np.fft.rfft2((patch-patch.mean())*taper))**2
                strength = float(power[midband].max()/power.sum())
                proposals.append((strength, x, y, x+w, y+h))
    chosen = []
    for strength, *bounds in sorted(proposals, reverse=True):
        x0, y0, x1, y1 = bounds
        too_close = any(
            max(0,min(x1,u1)-max(x0,u0))*max(0,min(y1,v1)-max(y0,v0)) /
            min((x1-x0)*(y1-y0), (u1-u0)*(v1-v0)) > .85
            for u0,v0,u1,v1 in chosen
        )
        if not too_close:
            chosen.append(tuple(bounds))
            yield strength, tuple(bounds)
            if len(chosen) == limit:
                return


def component_windows(gray, limit=4):
    """Propose extents from repeated sizes in both marks and enclosed holes."""
    mask = gray <= split_ink(gray)
    proposals = []
    for layer in (mask, ~mask):
        labels, _ = ndimage.label(layer)
        groups = {}
        for y, x in ndimage.find_objects(labels):
            h, w = y.stop-y.start, x.stop-x.start
            if min(h,w) < 2 or y.start == 0 or x.start == 0 or y.stop == gray.shape[0] or x.stop == gray.shape[1]:
                continue
            groups.setdefault((h,w), []).append((x.start, y.start))

        for (h,w), origins in groups.items():
            if len(origins) < 3:
                continue
            bounds = []
            for axis, size in enumerate((w,h)):
                starts = np.unique([origin[axis] for origin in origins])
                steps = np.diff(starts)
                if steps.size == 0:
                    bounds.append((int(starts[0]), int(starts[0])+size))
                    continue
                period = int(steps[0])
                if not np.all(steps == period) or period <= size:
                    break
                pad = (period-size)//2
                bounds.append((max(0, int(starts[0])-pad),
                               min(gray.shape[1-axis], int(starts[-1])+period-pad)))
            if len(bounds) == 2:
                (x0,x1), (y0,y1) = bounds
                if min(x1-x0,y1-y0) >= 12:
                    proposals.append((len(origins), (x0,y0,x1,y1)))
    return [bounds for _, bounds in sorted(set(proposals), reverse=True)[:limit]]


def automatic_windows(cases, out):
    attempts = {}
    for name, gray, _, source in cases:
        if not name.startswith("real-") or not name.endswith("-full"):
            continue
        attempts[name] = []
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            proposals = [(None, bounds) for bounds in component_windows(gray)] + list(scan_windows(gray))
            seen = set()
            for i, (strength, bounds) in enumerate(proposals):
                if bounds in seen:
                    continue
                seen.add(bounds)
                x0, y0, x1, y1 = bounds
                patch = gray[y0:y1, x0:x1]
                _, candidate = detect(patch, Path(tmp))
                accepted = bool(candidate and candidate[0]["iou"] >= .94)
                attempts[name].append({"bounds": bounds, "rank": i+1, "strength": strength,
                                       "proposal": "components" if strength is None else "spectrum",
                                       "accepted": accepted, "best": candidate[0] if candidate else None})
                if accepted:
                    yield name.removesuffix("-full")+f"-auto-{i+1}", patch, None, (
                        source | {"bounds": bounds, "proposal_rank": i+1, "spectral_strength": strength}
                    )
    (out/"scan-attempts.json").write_text(json.dumps(attempts, indent=2)+"\n")


def run(args, cases):
    rows = {}
    for name, gray, expected, source in cases:
        folder = args.output/name
        folder.mkdir(exist_ok=True)
        raster, baseline = folder/"input.png", folder/"inkvec.svg"
        Image.fromarray(gray).save(raster)
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            cutoff, candidate = detect(gray, Path(tmp))
        subprocess.run([args.inkvec, raster, "-o", baseline, "--mode", "quality", "--colors", "2",
                        "--restore", "off", "--sr", "off"], check=True, capture_output=True)
        baseline_score = score(gray, render(baseline, folder/"inkvec.png"), cutoff)
        row = {"expectation": expected, "source": source, "input_sha256": digest(raster.read_bytes()),
               "size": list(gray.shape[::-1]), "cutoff": cutoff, "inkvec": baseline_score | {"bytes": baseline.stat().st_size},
               "best": None, "accepted": False}
        for filename in ("candidate.svg", "candidate.png"):
            (folder/filename).unlink(missing_ok=True)
        if candidate:
            metrics, svg = candidate
            # A hypothesis can be accurate enough to diagnose and still lose to the baseline.
            row["best"] = metrics
            row["accepted"] = metrics["iou"] >= .94
            row["would_replace"] = (row["accepted"] and metrics["iou"] >= baseline_score["iou"]-.005
                                    and metrics["mae"] <= baseline_score["mae"]+1
                                    and metrics["bytes"] < baseline.stat().st_size)
            (folder/"candidate.svg").write_text(svg)
            render(folder/"candidate.svg", folder/"candidate.png")
        rows[name] = row
        print(name, [round(baseline_score[k],3) for k in ("iou","mae")], row["best"], row["accepted"], flush=True)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ["inkvec", "inkvec-repo", "bateia", "output"]:
        parser.add_argument("--"+flag, type=Path, required=True)
    parser.add_argument("--scan", action="store_true", help="also locate windows without crop hints")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    bateia_cards(args)
    real_cases = list(real(args))
    rows = run(args, [*synthetic(), *real_cases])
    if args.scan:
        rows.update(run(args, automatic_windows(real_cases, args.output)))
    (args.output/"metrics.json").write_text(json.dumps(rows, indent=2)+"\n")
    failures = [name for name, row in rows.items() if name.startswith("synthetic-") and
                ((row["best"]["kind"] if row["accepted"] else None) != row["expectation"])]
    if failures:
        raise SystemExit(f"Synthetic regression: {failures}")
