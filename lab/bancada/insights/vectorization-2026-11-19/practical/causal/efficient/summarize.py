"""Summarize paired timings and verify previously published candidate hashes."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
CAUSAL = ROOT.parent
PRACTICAL = CAUSAL.parent

rows = json.loads((ROOT / "results.json").read_text())["cases"]
assert len(rows) == 41
assert all(row["same"] for row in rows), [row["case"] for row in rows if not row["same"]]
folders = {
    "anterior": {
        "original": PRACTICAL / "outputs" / "inkvec",
        "color": CAUSAL / "full-corpus" / "color_aware",
        "outline": CAUSAL / "full-corpus" / "color_no_strokes",
    },
    "lucide": {
        "original": CAUSAL / "holdout" / "outputs" / "baseline",
        "color": CAUSAL / "holdout" / "outputs" / "color_aware",
        "outline": CAUSAL / "holdout" / "outputs" / "color_no_strokes",
    },
}
verified = 0
for row in rows:
    for variant, folder in folders.get(row["group"], {}).items():
        frozen = folder / Path(row["case"]).with_suffix(".svg")
        assert hashlib.sha256(frozen.read_bytes()).hexdigest() == row["efficient"]["hashes"][variant], frozen
        verified += 1

summary = {"frozen_hashes_verified": verified}
for group in ["todos", "anterior", "lucide", "multicolor"]:
    cases = rows if group == "todos" else [row for row in rows if row["group"] == group]
    ref = [row["reference"]["median_ms"] for row in cases]
    opt = [row["efficient"]["median_ms"] for row in cases]
    summary[group] = {
        "cases": len(cases),
        "conversions": dict(sorted(Counter(row["efficient"]["conversions"] for row in cases).items())),
        "renders": dict(sorted(Counter(row["efficient"]["renders"] for row in cases).items())),
        "reference_median_ms": median(ref),
        "efficient_median_ms": median(opt),
        "paired_median_speedup": median(a / b for a, b in zip(ref, opt)),
        "total_reduction_pct": 100 * (1 - sum(opt) / sum(ref)),
        "slower_cases": [row["case"] for row, a, b in zip(cases, ref, opt) if b > a],
    }
(ROOT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
