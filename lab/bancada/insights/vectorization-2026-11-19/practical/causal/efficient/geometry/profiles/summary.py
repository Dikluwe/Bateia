"""Summarize paired latency and the offline geometric ceiling."""
import json
from pathlib import Path
from statistics import mean, median

root = Path(__file__).resolve().parent
rows = json.loads((root / "headroom-results.json").read_text())
study = json.loads((root / "results.json").read_text())
assert len(rows) == len(study) == 65
assert all(r["choices"]["0"] == row["mae_choice"] for r, row in zip(study, rows))

result = {}
for group in ("all", "inkvec"):
    cases = [r for r in rows if group == "all" or r["group"] == group]
    improved = [r for r in cases if r["stress_geom"] < r["mae_geom"] - 1e-9]
    regressed = [r for r in cases if r["stress_geom"] > r["mae_geom"] + 1e-9]
    headroom = [r for r in cases if r["best_geom"] < r["mae_geom"] - 1e-9]
    result[group] = {
        "cases": len(cases),
        "distinct_options": sum(len(r["geometry_by_candidate"]) > 1 for r in cases),
        "mean_geom_px": {name: mean(r[f"{name}_geom"] for r in cases) for name in ("mae", "stress", "best")},
        "stress_changed": sum(r["mae_choice"] != r["stress_choice"] for r in cases),
        "stress_improved": [Path(r["input"]).name for r in improved],
        "stress_regressed": [Path(r["input"]).name for r in regressed],
        "headroom": [{"case": Path(r["input"]).name, "mae": r["mae_geom"], "best": r["best_geom"]}
                     for r in sorted(headroom, key=lambda r: r["best_geom"] - r["mae_geom"])],
    }
result["timing_inkvec"] = {
    mode: median(r["stress_median_ms"][mode] for r in rows if r["group"] == "inkvec")
    for mode in ("mae", "stress")
}
result["timing_inkvec"]["paired_extra_ms"] = median(
    r["stress_median_ms"]["stress"] - r["stress_median_ms"]["mae"]
    for r in rows if r["group"] == "inkvec"
)
(root / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
