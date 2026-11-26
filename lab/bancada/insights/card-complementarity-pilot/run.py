"""Compare three local window policies on the same Tandoor and conc labels."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

LAB = Path(__file__).resolve().parent
INTERVAL = LAB.parent / "card-interval-selection-pilot"
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("interval_pilot", INTERVAL / "run.py")
interval = importlib.util.module_from_spec(spec)
spec.loader.exec_module(interval)
quota, prior, common = interval.quota, interval.prior, interval.common
require, read_json, sha = common.require, common.read_json, common.sha
ARMS = ("greedy", "intervals", "complement")
PINS = {
    INTERVAL / "results.json": "8aa37ae232ef5a90c6613e472256784201b781af294f61f6677c94868be5924a",
    INTERVAL / "intervals.go.tmpl": "32aa22dc4a5a087f211b23e1f7102b4b5cd94daaa878ec2bd3a5129653832a6d",
    INTERVAL / "run.py": "c6572617241de03710c92f6dbe108fc088b3701066a0c3c280fcf525b3708b7d",
    LAB / "protocol.md": "0928bdc0bc50e8b0be4c05caf1a814b5c05cc6d2e0e4819fbab7e8f09f42207c",
}


def test_source():
    inherited = interval.test_source()
    begin = inherited.index("func redistributeIntervalCards(")
    end = inherited.index("// Objective for a compatible set of windows.", begin)
    third = inherited[begin:end]
    third = interval.replace_once(third, "func redistributeIntervalCards(", "func redistributeComplementCards(")
    third = interval.replace_once(third, "intervalShortlist(files, perFile)", "complementShortlist(files, perFile)")
    inherited = interval.replace_once(
        inherited, "{redistributeCards, redistributeIntervalCards}",
        "{redistributeCards, redistributeIntervalCards, redistributeComplementCards}",
    )
    return inherited.replace("[2][]", "[3][]") + third + (LAB / "complement.go.tmpl").read_text()


def run_selectors(bundles, queries, source_text):
    with tempfile.TemporaryDirectory(prefix="bateia-card-complementarity-") as directory:
        tmp = Path(directory)
        virtual = common.SELECTOR.with_name("zz_lab_card_complementarity_test.go")
        require(not virtual.exists(), f"overlay path already in use: {virtual}")
        source = tmp / "complement_test.go"
        source.write_text(source_text)
        subprocess.run(["gofmt", "-w", str(source)], check=True)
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
                        "-run=^TestCard(ComplementObjective|IntervalObjective|IntervalSelectionPilot)$",
                        "./01_core/usecase"], cwd=prior.ROOT, env=env, check=True)
        return read_json(tmp / "output.json")


def check_archive(rows, archive):
    for row, previous in zip(rows, archive["queries"], strict=True):
        require(row["query"] == previous["query"], "query identity")
        for arm in ARMS[:2]:
            for key in ("cards", "local_hits", "final_hits", "shortlist_windows"):
                require(row["arms"][arm][key] == previous["arms"][arm][key],
                        f"historical control: {row['query']['id']} {arm} {key}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tandoor-checkout", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    pins = prior.PINS | quota.PINS | interval.PINS | PINS
    for path, digest in pins.items():
        require(sha(path.read_bytes()) == digest, f"input pin changed: {path}")
    bundles, queries, _ = prior.get_inputs(args.tandoor_checkout)
    source = test_source()
    measurement = run_selectors(bundles, queries, source)
    interval.ARMS = ARMS
    rows = interval.evaluate(queries, bundles, measurement, read_json(interval.QUOTA / "results.json"))
    check_archive(rows, read_json(INTERVAL / "results.json"))
    totals = interval.aggregate(rows)
    for scope, summary in totals.items():
        pair = [(set(row["arms"]["intervals"]["final_hits"]), set(row["arms"]["complement"]["final_hits"]))
                for row in rows if quota.in_scope(scope, row["query"])]
        summary["complement"]["gains_vs_sum"] = sum(len(new-old) for old, new in pair)
        summary["complement"]["losses_vs_sum"] = sum(len(old-new) for old, new in pair)
    cpuinfo = Path("/proc/cpuinfo")
    cpu = next((line.split(":", 1)[1].strip() for line in cpuinfo.read_text().splitlines()
                if line.startswith("model name")), "") if cpuinfo.exists() else ""
    common.write_json(args.output, {
        "bateia_head": common.command("git", "rev-parse", "HEAD").decode().strip(),
        "input_sha256": {str(path.relative_to(prior.ROOT)): digest for path, digest in pins.items()},
        "harness_sha256": sha(source.encode()),
        "go_version": common.command("go", "version").decode().strip(), "cpu": cpu, "gomaxprocs": 1,
        "max_passages": 16, "per_file": 3, "aggregate_control": "greedy",
        "aggregates": totals, "queries": rows,
    })
    print(json.dumps({scope: totals[scope] for scope in ("tandoor", "conc", "all")}, indent=2))


if __name__ == "__main__":
    main()
