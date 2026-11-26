"""Summarize paired selector changes and timing by corpus."""
import json
from pathlib import Path
from statistics import mean, median

root = Path(__file__).resolve().parent
rows = json.loads((root / "results.json").read_text())
assert len(rows) == 65, len(rows)
summary = {}
for group in ("all", "previous", "inkvec"):
    group_rows = [r for r in rows if group == "all" or (r["group"] == "inkvec") == (group == "inkvec")]
    changed = [r for r in group_rows if r["mae"]["selected"] != r["edges"]["selected"]]
    times = {k: [r[k]["median_ms"] for r in group_rows] for k in ("independent", "mae", "edges")}
    differences = [r["edges"]["geom"] - r["mae"]["geom"] for r in changed]
    summary[group] = {
        "cases": len(group_rows),
        "medians_ms": {k: median(v) for k, v in times.items()},
        "median_paired_extra_ms_edges_vs_mae": median(b-a for a,b in zip(times["mae"],times["edges"])),
        "total_time_reduction_pct": {
            k: 100 * (1 - sum(times[k]) / sum(times["independent"])) for k in ("mae", "edges")
        },
        "mean_geom_px": {k: mean(r[k]["geom"] for r in group_rows) for k in ("mae", "edges")},
        "mean_geom_far_px": {k: mean(r[k]["geom_far"] for r in group_rows) for k in ("mae", "edges")},
        "changed": len(changed),
        "improved": sum(d < -1e-9 for d in differences),
        "worsened": sum(d > 1e-9 for d in differences),
        "changed_cases": [{k: r[k] if k == "input" else [r[k]["selected"],r[k]["geom"],r[k]["geom_far"]]
                           for k in ("input","mae","edges")} for r in changed],
    }
(root / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
