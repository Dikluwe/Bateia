"""Compare independent conversions with shared tracing and exact pruning."""
import hashlib
import io
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter

from PIL import Image

ROOT = Path(__file__).resolve().parent
PRACTICAL = ROOT.parents[1]
sys.path.insert(0, str(PRACTICAL))
from benchmark import metrics

COLOR = "INKVEC_EXPERIMENT_COLOR_SPECKLE"
COMPARE = "INKVEC_EXPERIMENT_COMPARE_SPECKLE"
OUTLINE = "INKVEC_EXPERIMENT_OUTLINE_SVG"
ORDER = ("original", "color", "outline")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def case_paths():
    corpus = json.loads((PRACTICAL / "corpus.json").read_text())
    yield from (("anterior", PRACTICAL / "inputs" / case["input"]) for case in corpus)
    holdout = PRACTICAL / "causal" / "holdout" / "inputs"
    yield from (("lucide", path) for path in sorted(holdout.glob("*.png")))
    yield from (("multicolor", path) for path in sorted((ROOT / "inputs").glob("*.png")))


def evaluate(binary, path, efficient, save_directory=None, scorer=None, *,
             all_candidates=False, skip_identical_score=False, replace_score=False):
    start = perf_counter()
    source = Image.open(path).convert("RGBA")
    width, height = source.size
    scale = max(1, min(8, 1024 // max(width, height)))
    result = {}
    events = []
    conversions = renders = 0
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        def trace(name, compare=False):
            nonlocal conversions
            output = tmp / f"{name}.svg"
            env = {key: value for key, value in os.environ.items() if not key.startswith("INKVEC_")}
            if name != "original":
                env[COLOR] = "1"
            if compare:
                env.update({COMPARE: "1", OUTLINE: str(tmp / "shared.svg")})
            args = [binary, path, "-o", output, "--mode", "quality", "--restore", "off", "--sr", "off"]
            if name == "outline":
                args.append("--no-detect-strokes")
            run = subprocess.run(args, env=env, capture_output=True, check=True, timeout=90)
            conversions += 1
            events.extend(line for line in run.stderr.decode().splitlines() if line.startswith("inkvec-bench "))
            result[name] = output.read_bytes()

        if efficient:
            trace("color", compare=True)
            speckle = [line for line in events if line.startswith("inkvec-bench speckle ")]
            if speckle and all(line in ("inkvec-bench speckle same", "inkvec-bench speckle native") for line in speckle):
                result["original"] = result["color"]
            else:
                trace("original")
            outline = [line for line in events if line.startswith("inkvec-bench outline ")]
            if outline == ["inkvec-bench outline same"]:
                result["outline"] = result["color"]
            elif outline == ["inkvec-bench outline written", "inkvec-bench outline ready"]:
                result["outline"] = (tmp / "shared.svg").read_bytes()
            else:
                trace("outline")
        else:
            for name in ORDER:
                trace(name)

        skip_score = skip_identical_score and len(set(result.values())) == 1
        score_image = None if scorer is None or skip_score else scorer(source)
        scores = {}
        candidate_hashes = {}
        rendered = {}
        for name in ORDER:
            svg = result[name]
            key = digest(svg)
            candidate_hashes[name] = key
            if key not in rendered or not efficient:
                png = subprocess.run(
                    ["rsvg-convert", "-w", str(width * scale), "-h", str(height * scale)],
                    input=svg, capture_output=True, check=True, timeout=30,
                ).stdout
                image = Image.open(io.BytesIO(png)).convert("RGBA").resize(source.size, Image.Resampling.LANCZOS)
                if replace_score and score_image is not None:
                    rendered[key] = score_image(image)
                else:
                    value = metrics(source, image)
                    rendered[key] = (value["mae_white_255"] + value["mae_black_255"]) / 2
                    if score_image is not None:
                        rendered[key] += score_image(image)
                renders += 1
            scores[name] = rendered[key]

    selected = min(ORDER, key=scores.get)
    if save_directory is not None:
        save_directory.mkdir(parents=True, exist_ok=True)
        variants = ORDER if all_candidates else ("original", selected)
        for variant in variants:
            (save_directory / f"{variant}.svg").write_bytes(result[variant])
    return dict(conversions=conversions, renders=renders, scores=scores, hashes=candidate_hashes,
                selected=selected, events=events, ms=1000 * (perf_counter() - start))


def main(binary):
    rows = []
    for index, (group, path) in enumerate(case_paths()):
        runs = {False: [], True: []}
        for repeat in range(3):
            for efficient in ([False, True] if (index + repeat) % 2 == 0 else [True, False]):
                runs[efficient].append(evaluate(binary, path, efficient))
        ref, optimized = runs[False][0], runs[True][0]
        same = all(
            (run["hashes"], run["scores"], run["selected"]) ==
            (ref["hashes"], ref["scores"], ref["selected"])
            for run in runs[False] + runs[True]
        )
        row = dict(group=group, case=path.name, input_sha256=digest(path.read_bytes()), same=same,
                   reference=ref, efficient=optimized)
        for efficient, name in [(False, "reference"), (True, "efficient")]:
            row[name]["samples_ms"] = [run["ms"] for run in runs[efficient]]
            row[name]["median_ms"] = statistics.median(row[name]["samples_ms"])
        rows.append(row)
        print(group, path.name, same, optimized["conversions"], optimized["renders"], flush=True)
        (ROOT / "results.json").write_text(json.dumps({"binary_sha256": digest(binary.read_bytes()), "cases": rows}, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
