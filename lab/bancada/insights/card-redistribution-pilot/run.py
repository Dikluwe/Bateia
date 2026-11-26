"""Measure three card selectors on the Tandoor and conc evidence bundles."""
import argparse
import ast
import collections
import importlib.util
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile

LAB = Path(__file__).resolve().parent
TRIGRAM = LAB.parent / "tandoor-trigram-pilot"
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("trigram_pilot", TRIGRAM / "run.py")
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)
ROOT = common.ROOT
ARMS = ("current", "redistribution", "redistribution_ranked")
SCOPES = ("tandoor-clean", "tandoor-typo", "tandoor", "conc", "all")
CONC = LAB.parent / "0136/exploration-bundles.json"
PINS = {
    common.SELECTOR: common.SELECTOR_HASH,
    CONC: "9748defc3135ed35bd124195840f8bb3ea6e89cf5c7efbbba69b15fb1867b8c4",
    TRIGRAM / "corpus.json": "4c2062d11635b84f93c1dd5e9642dd4252b32ddf58b60acd15f131e997e3eac8",
    TRIGRAM / "questions.json": "a43c444635e8eec7f2c52a6eccab6d183cfc967c86f8defa1d0a91b19a18b584",
    LAB / "conc-questions.json": "5e9a9508f39ad5cde94470b1723dc6f6fb29fce3340a411c96a2cc88c8293a9d",
    LAB / "protocol.md": "a93e6f8f04e279e4d5fc60610297d3512f55a903f2ac2cb40379a899d9f2b2b9",
}
require, sha, read_json = common.require, common.sha, common.read_json


def historical_conc_targets():
    old = []
    for path in (
        LAB.parent / "text-splitter-pilot/evaluate.py",
        LAB.parent / "text-splitter-new-targets/targets.py",
        LAB.parent / "local-selection-pilot/targets.py",
    ):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Dict):
                fields = {
                    k.value: v.value
                    for k, v in zip(node.keys, node.values, strict=True)
                    if isinstance(k, ast.Constant) and isinstance(v, ast.Constant)
                }
                if fields.get("corpus") == "0136" and fields.get("bundle") == 0:
                    old.append(fields)
    require(bool(old), "no historical labels")
    return old


def get_inputs(checkout):
    for path, expected in PINS.items():
        require(sha(path.read_bytes()) == expected, f"input pin changed: {path}")

    tandoor = read_json(TRIGRAM / "corpus.json")
    tandoor_bundle = {
        "schema_version": "1", "repository": tandoor["repository"], "complete": False,
        "items": common.corpus_items(checkout, tandoor),
    }
    conc = next(b for b in read_json(CONC) if b["repository"]["repo"] == "conc")
    for item in conc["items"]:
        require(sha(item["content"].encode()) == item["content_hash"].removeprefix("sha256:"),
                f"conc item changed: {item['path']}")
    conc_bundle = {key: conc[key] for key in ("schema_version", "repository", "complete", "items")}
    bundles = {"tandoor": tandoor_bundle, "conc": conc_bundle}
    tandoor_questions = read_json(TRIGRAM / "questions.json")
    conc_questions = read_json(LAB / "conc-questions.json")
    old = historical_conc_targets()
    for case in conc_questions:
        require(case["question"] not in {entry["question"] for entry in old}, "repeated conc question")
        for path, start, end, _ in case["targets"]:
            require(not any(
                path == entry["path"] and start <= entry["end_line"] and end >= entry["start_line"]
                for entry in old
            ), f"overlap with earlier conc label: {path}:{start}-{end}")
    queries = [
        ({"id": case["id"], "question": case[group], "corpus": "tandoor", "group": group}, case["targets"])
        for case in tandoor_questions for group in ("clean", "typo")
    ] + [
        ({"id": case["id"], "question": case["question"], "corpus": "conc", "group": "new"}, case["targets"])
        for case in conc_questions
    ]
    return bundles, queries, len(old)


def run_selectors(bundles, queries):
    with tempfile.TemporaryDirectory(prefix="bateia-card-redistribution-") as directory:
        tmp = Path(directory)
        virtual = common.SELECTOR.with_name("zz_lab_card_redistribution_test.go")
        require(not virtual.exists(), f"overlay path already in use: {virtual}")
        common.write_json(tmp / "overlay.json", {
            "Replace": {str(virtual): str(LAB / "selector_test.go.tmpl")},
        })
        common.write_json(tmp / "input.json", {
            "requests": {
                name: {"schema_version": "1", "review_alternatives": True, "max_passages": 16,
                       "bundles": [bundle]}
                for name, bundle in bundles.items()
            },
            "queries": [query for query, _ in queries],
        })
        env = {**os.environ, "GOMAXPROCS": "1",
               "BATEIA_REDISTRIBUTION_INPUT": str(tmp / "input.json"),
               "BATEIA_REDISTRIBUTION_OUTPUT": str(tmp / "output.json")}
        subprocess.run(["go", "test", "-count=1", f"-overlay={tmp / 'overlay.json'}",
                        "-run=^TestCardRedistributionPilot$", "./01_core/usecase"],
                       cwd=ROOT, env=env, check=True)
        return read_json(tmp / "output.json")


def covering(span, targets):
    return [
        i for i, (path, start, end, _) in enumerate(targets, 1)
        if span["path"] == path and span["start_line"] <= start <= end <= span["end_line"]
    ]


def checked_cards(cards, items, ref):
    spans = []
    for card in cards:
        locator = card["reference"]
        path, start, end = (locator[key] for key in ("path", "start_line", "end_line"))
        item = items[path]
        lines = common.source_lines(item["content"])
        require(1 <= start <= end <= min(len(lines), 1024) and end-start < 16, f"range: {path}")
        excerpt = "\n".join(lines[start-1:end])
        require(locator["content_hash"] == "sha256:" + sha(item["content"].encode())
                and locator["excerpt"] == excerpt and len(excerpt.encode()) <= 2048, f"bytes: {path}")
        require(card["source"] == {"repository": f"{ref['owner']}/{ref['repo']}", "commit": ref["commit"]}
                and card["kind"] == item["kind"], f"card origin: {path}")
        spans.append({"path": path, "start_line": start, "end_line": end})
    require(len(cards) == 16 and len({c["reference"]["excerpt"] for c in cards}) == 16, "card cap or dedup")
    return spans


def check_shortlist(spans, per_file):
    by_path = collections.defaultdict(list)
    for span in spans:
        by_path[span["path"]].append((span["start_line"], span["end_line"]))
    for path, intervals in by_path.items():
        intervals.sort()
        require(len(intervals) <= per_file, f"file quota: {path}")
        for left, right in zip(intervals, intervals[1:]):
            require(left[1] < right[0], f"overlapping passages: {path}")


def evaluate(queries, bundles, raw):
    items = {name: {item["path"]: item for item in bundle["items"]} for name, bundle in bundles.items()}
    rows = []
    archived = {
        (row["query"]["id"], row["query"]["group"]): row["arms"]["current"]["cards"]
        for row in read_json(TRIGRAM / "results.json")["queries"]
    }
    for (query, targets), row in zip(queries, raw, strict=True):
        require(query == row["query"], "query mismatch")
        out = {"query": query, "target_count": len(targets), "arms": {}}
        for arm, cards, shortlist, elapsed in zip(
            ARMS, row["cards"], row["shortlists"], row["nanoseconds"], strict=True
        ):
            spans = checked_cards(cards, items[query["corpus"]], bundles[query["corpus"]]["repository"])
            require(len(elapsed) == 30, "sample count")
            check_shortlist(shortlist, 1 if arm == "current" else 3)
            require(all(span in shortlist for span in spans), "final span missing from shortlist")
            if query["corpus"] == "tandoor" and arm == "current":
                expected = [{k: card[k] for k in ("path", "start_line", "end_line")}
                            for card in archived[(query["id"], query["group"])]]
                require(spans == expected, "Tandoor archive baseline changed")
            local = {target for span in shortlist for target in covering(span, targets)}
            final = {target for span in spans for target in covering(span, targets)}
            out["arms"][arm] = {
                "shortlist_windows": len(shortlist), "local_hits": sorted(local), "final_hits": sorted(final),
                "relevant_cards": sum(bool(covering(span, targets)) for span in spans),
                "distinct_files": len({span["path"] for span in spans}),
                "cards": [{**span, "targets": covering(span, targets)} for span in spans],
                "nanoseconds": elapsed, "latency": common.latency(elapsed),
            }
        rows.append(out)
    return rows


def aggregate(rows):
    out = {}
    for scope in SCOPES:
        subset = [row for row in rows if scope in (
            row["query"]["corpus"], f"tandoor-{row['query']['group']}", "all"
        )]
        arms = {}
        for arm in ARMS:
            selected = [row["arms"][arm] for row in subset]
            targets = sum(row["target_count"] for row in subset)
            local = sum(len(s["local_hits"]) for s in selected)
            final = sum(len(s["final_hits"]) for s in selected)
            arms[arm] = {
                "targets": targets, "queries": len(selected), "local": local, "final": final,
                "lost_locally": targets-local, "lost_globally": local-final,
                "relevant_cards": sum(s["relevant_cards"] for s in selected),
                "mean_files": round(statistics.mean(s["distinct_files"] for s in selected), 3),
                "latency": common.latency([elapsed for s in selected for elapsed in s["nanoseconds"]]),
            }
        out[scope] = arms
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tandoor-checkout", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    bundles, queries, old_labels = get_inputs(args.tandoor_checkout)
    contents = {
        name: {item["path"]: common.source_lines(item["content"]) for item in bundle["items"]}
        for name, bundle in bundles.items()
    }
    for query, targets in queries:
        for path, start, end, _ in targets:
            require(common.reachable(contents[query["corpus"]][path], start, end),
                    f"unreachable target: {query['id']} {path}:{start}-{end}")

    rows = evaluate(queries, bundles, run_selectors(bundles, queries))
    totals = aggregate(rows)
    cpuinfo = Path("/proc/cpuinfo")
    cpu = next((line.split(":", 1)[1].strip() for line in cpuinfo.read_text().splitlines()
                if line.startswith("model name")), "") if cpuinfo.exists() else ""
    common.write_json(args.output, {
        "bateia_head": common.command("git", "rev-parse", "HEAD").decode().strip(),
        "input_sha256": {str(path.relative_to(ROOT)): digest for path, digest in PINS.items()},
        "harness_sha256": sha((LAB / "selector_test.go.tmpl").read_bytes()),
        "go_version": common.command("go", "version").decode().strip(),
        "platform": platform.platform(), "cpu": cpu, "gomaxprocs": 1, "max_passages": 16,
        "review_alternatives": True, "historical_conc_labels_checked": old_labels,
        "current_isomorphism_control": True, "tandoor_archive_control": True,
        "aggregates": totals, "queries": rows,
    })
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
