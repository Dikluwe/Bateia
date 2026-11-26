"""Measure ranked per-file quotas and trace the 42 prior local misses."""
import argparse
import collections
import importlib.util
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

LAB = Path(__file__).resolve().parent
PRIOR = LAB.parent / "card-redistribution-pilot"
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("redistribution_pilot", PRIOR / "run.py")
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
common = prior.common
require, read_json, sha = common.require, common.read_json, common.sha
QUOTAS = (3, 5, 8)
SAMPLES = 30
PINS = {
    PRIOR / "selector_test.go.tmpl": "0946dcd9002995d383d47c0cc4900e32816aa1f1009768c2504d762131fbf980",
    PRIOR / "results.json": "242d54a1de99d4d0da891e42dc9535586f3f454d056ab2123c00fa8f33d2eb30",
    LAB / "protocol.md": "a21b5d6a7b3a69cbea5cad677a2e87f252cd9886568cb135ec28551daed8196b",
}


def run_selectors(bundles, queries):
    with tempfile.TemporaryDirectory(prefix="bateia-window-quota-") as directory:
        tmp = Path(directory)
        inherited = (PRIOR / "selector_test.go.tmpl").read_text()
        marker = "type redistributionResult struct {"
        require(inherited.count(marker) == 1, "prototype boundary")
        prototype, _ = inherited.split(marker)
        source = tmp / "quota_test.go"
        source.write_text(prototype + (LAB / "quota_test.go.tmpl").read_text())
        virtual = common.SELECTOR.with_name("zz_lab_card_window_quota_test.go")
        require(not virtual.exists(), f"overlay path already in use: {virtual}")
        common.write_json(tmp / "overlay.json", {"Replace": {str(virtual): str(source)}})
        common.write_json(tmp / "input.json", {
            "requests": {
                name: {"schema_version": "1", "review_alternatives": True, "max_passages": 16,
                       "bundles": [bundle]}
                for name, bundle in bundles.items()
            },
            "queries": [query for query, _ in queries],
        })
        env = {**os.environ, "GOMAXPROCS": "1", "BATEIA_QUOTA_INPUT": str(tmp / "input.json"),
               "BATEIA_QUOTA_OUTPUT": str(tmp / "output.json")}
        subprocess.run(["go", "test", "-count=1", f"-overlay={tmp / 'overlay.json'}",
                        "-run=^TestCardWindowQuotaPilot$", "./01_core/usecase"],
                       cwd=prior.ROOT, env=env, check=True)
        return read_json(tmp / "output.json")


def span_key(span):
    return span["path"], span["start_line"], span["end_line"]


def replay_file(ordered):
    """Replay the greedy admission without a per-file cap; record first blockers."""
    kept, rejected = [], []
    path = ordered[0]["path"]
    for window in ordered:
        require(window["path"] == path, "mixed source path")
        start, end = window["start_line"], window["end_line"]
        blocker = next((earlier for earlier in kept
                        if start <= earlier["end_line"] and earlier["start_line"] <= end), None)
        if blocker:
            rejected.append({**window, "first_blocker": blocker})
        else:
            kept.append({**window, "position": len(kept) + 1})
    return kept, rejected


def diagnose(query, index, target, replay, arms):
    path, first, last, description = target
    kept, rejected = replay[path]

    def contains(window):
        return window["start_line"] <= first <= last <= window["end_line"]

    available = [w for w in kept if contains(w)]
    blocked = [w for w in rejected if contains(w)]
    require(bool(available or blocked), f"target lacks a raw window: {query['id']} {index}")
    position = min((w["position"] for w in available), default=None)
    require(position is None or position > QUOTAS[0], "target was already in quota 3")
    return {
        "query": query, "target": index, "path": path, "start_line": first, "end_line": last,
        "description": description, "first_admissible_position": position,
        "admitted_windows_without_quota": available, "overlapping_windows": blocked,
        "loss_at_3": "overlap" if position is None else "quota",
        "status": {
            str(cap): "final" if index in arms[str(cap)]["final_hits"]
            else "local_only" if index in arms[str(cap)]["local_hits"] else "absent"
            for cap in QUOTAS
        },
    }


def evaluate(queries, bundles, raw):
    items = {name: {item["path"]: item for item in bundle["items"]} for name, bundle in bundles.items()}
    archive = read_json(PRIOR / "results.json")["queries"]
    rows, losses = [], []
    for (query, targets), row, previous in zip(queries, raw, archive, strict=True):
        require(query == row["query"] == previous["query"], "query identity")
        corpus = query["corpus"]
        replay = {windows[0]["path"]: replay_file(windows) for windows in row["ordered_files"]}
        require(len(replay) == len(row["ordered_files"]), "duplicate source path")
        arms = {}
        for cap, cards, shortlist, elapsed in zip(
            QUOTAS, row["cards"], row["shortlists"], row["nanoseconds"], strict=True
        ):
            spans = prior.checked_cards(cards, items[corpus], bundles[corpus]["repository"])
            prior.check_shortlist(shortlist, cap)
            require(len(elapsed) == SAMPLES, "sample count")
            expected = {span_key(window) for kept, _ in replay.values() for window in kept[:cap]}
            require(expected == set(map(span_key, shortlist)), "greedy replay differs from Go")
            require(all(span in shortlist for span in spans), "final span missing from shortlist")
            with_targets = [{**span, "targets": prior.covering(span, targets)} for span in spans]
            file_counts = collections.Counter(span["path"] for span in spans)
            arms[str(cap)] = {
                "shortlist_windows": len(shortlist),
                "local_hits": sorted({hit for span in shortlist for hit in prior.covering(span, targets)}),
                "final_hits": sorted({hit for span in with_targets for hit in span["targets"]}),
                "relevant_cards": sum(bool(span["targets"]) for span in with_targets),
                "distinct_files": len(file_counts),
                "distinct_kinds": len({card["kind"] for card in cards}),
                "max_cards_from_one_file": max(file_counts.values()),
                "cards": with_targets, "nanoseconds": elapsed, "latency": common.latency(elapsed),
            }
        for key in ("cards", "local_hits", "final_hits", "shortlist_windows"):
            require(arms["3"][key] == previous["arms"]["redistribution_ranked"][key],
                    f"quota 3 historical mismatch: {query['id']} {key}")
        require(arms["3"]["local_hits"] == arms["3"]["final_hits"], "unexpected historical global loss")
        for index, target in enumerate(targets, 1):
            if index not in arms["3"]["local_hits"]:
                losses.append(diagnose(query, index, target, replay, arms))
        rows.append({"query": query, "target_count": len(targets), "arms": arms})
    require(len(losses) == 42, f"baseline lost {len(losses)} targets instead of 42")
    return rows, losses


def in_scope(scope, query):
    return scope in (query["corpus"], f"tandoor-{query['group']}", "all")


def aggregate(rows, losses):
    totals = {}
    for scope in prior.SCOPES:
        subset = [row for row in rows if in_scope(scope, row["query"])]
        diagnostics = [loss for loss in losses if in_scope(scope, loss["query"])]
        targets = sum(row["target_count"] for row in subset)
        arms = {}
        for cap in map(str, QUOTAS):
            comparable = [(row["arms"][cap], set(row["arms"]["3"]["final_hits"])) for row in subset]
            final = sum(len(a["final_hits"]) for a, _ in comparable)
            local = sum(len(a["local_hits"]) for a, _ in comparable)
            arms[cap] = {
                "queries": len(subset), "targets": targets, "local": local, "final": final,
                "lost_locally": targets-local, "lost_globally": local-final,
                "gains_vs_3": sum(len(set(a["final_hits"]) - baseline) for a, baseline in comparable),
                "losses_vs_3": sum(len(baseline - set(a["final_hits"])) for a, baseline in comparable),
                "relevant_cards": sum(a["relevant_cards"] for a, _ in comparable),
                **{
                    f"mean_{key}": round(statistics.mean(a[key] for a, _ in comparable), 3)
                    for key in ("distinct_files", "distinct_kinds", "max_cards_from_one_file", "shortlist_windows")
                },
                "latency": common.latency([n for a, _ in comparable for n in a["nanoseconds"]]),
            }
        positions = collections.Counter(loss["first_admissible_position"] for loss in diagnostics)
        totals[scope] = {
            "arms": arms,
            "baseline_loss_diagnosis": {
                "overlap_even_without_quota": positions[None],
                "first_position_4_to_5": sum(positions[i] for i in (4, 5)),
                "first_position_6_to_8": sum(positions[i] for i in (6, 7, 8)),
                "first_position_after_8": sum(n for pos, n in positions.items() if pos and pos > 8),
                "all_blockers_in_first_3": sum(
                    loss["first_admissible_position"] is None
                    and all(w["first_blocker"]["position"] <= 3 for w in loss["overlapping_windows"])
                    for loss in diagnostics
                ),
            },
        }
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tandoor-checkout", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    for path, digest in PINS.items():
        require(sha(path.read_bytes()) == digest, f"input pin changed: {path}")
    bundles, queries, _ = prior.get_inputs(args.tandoor_checkout)
    rows, losses = evaluate(queries, bundles, run_selectors(bundles, queries))
    totals = aggregate(rows, losses)
    cpuinfo = Path("/proc/cpuinfo")
    cpu = next((line.split(":", 1)[1].strip() for line in cpuinfo.read_text().splitlines()
                if line.startswith("model name")), "") if cpuinfo.exists() else ""
    common.write_json(args.output, {
        "bateia_head": common.command("git", "rev-parse", "HEAD").decode().strip(),
        "input_sha256": {str(path.relative_to(prior.ROOT)): digest for path, digest in (prior.PINS | PINS).items()},
        "harness_sha256": sha((LAB / "quota_test.go.tmpl").read_bytes()),
        "go_version": common.command("go", "version").decode().strip(), "cpu": cpu,
        "gomaxprocs": 1, "max_passages": 16, "review_alternatives": True,
        "aggregates": totals, "lost_at_3": losses, "queries": rows,
    })
    print(json.dumps({key: totals[key] for key in ("tandoor", "conc", "all")}, indent=2))


if __name__ == "__main__":
    main()
