"""Compare greedy and weighted non-overlapping interval selection in the Lab."""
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
QUOTA = LAB.parent / "card-window-quota-pilot"
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("quota_pilot", QUOTA / "run.py")
quota = importlib.util.module_from_spec(spec)
spec.loader.exec_module(quota)
prior, common = quota.prior, quota.common
require, read_json, sha = common.require, common.read_json, common.sha
ARMS = ("greedy", "intervals")
PINS = {
    QUOTA / "quota_test.go.tmpl": "ce611b34307fb8dd5f3ad57c59aa35ff67c08eda667575f25328e076ce835703",
    QUOTA / "results.json": "4e907b5e45485807133c09fceb91ad3f8dcd3d65353f29ac07479c935b9496f1",
    LAB / "protocol.md": "f314f3715780dbb93fe3309bf8d241b56395c55d385c9ed2f344a14d4139fcbb",
}


def replace_once(source, old, new):
    require(source.count(old) == 1, f"unexpected prototype boundary: {old}")
    return source.replace(old, new)


def test_source():
    inherited = (quota.PRIOR / "selector_test.go.tmpl").read_text()
    prefix, _ = inherited.split("type redistributionResult struct {")
    info = prefix.index("type redistributionQuery struct {")
    begin = prefix.index("func redistributeCards(")
    alternative = prefix[begin:info]
    alternative = replace_once(alternative, "func redistributeCards(", "func redistributeIntervalCards(")
    alternative = replace_once(alternative, "redistributionShortlist(files, perFile)", "intervalShortlist(files, perFile)")
    driver = (QUOTA / "quota_test.go.tmpl").read_text()
    driver = driver[:driver.index("type quotaWindow struct {")] + driver[driver.index("func TestCardWindowQuotaPilot"):]
    driver = "\n".join(line for line in driver.split("\n") if "OrderedFiles" not in line or "json:" not in line)
    start = driver.index("\tfor i := range results {\n\t\tfiles, err :=")
    driver = driver[:start] + driver[driver.index("\tout, err := os.Create", start):]
    driver = driver.replace("[3][]", "[2][]").replace("TestCardWindowQuotaPilot", "TestCardIntervalSelectionPilot")
    driver = replace_once(driver, "quotas := [...]int{3, 5, 8}", "selectors := [...]func(context.Context, domain.InsightExplorationRequest, []string, int, bool) ([]domain.InsightReadingCard, []redistributionCandidate, error){redistributeCards, redistributeIntervalCards}")
    driver = driver.replace("range quotas", "range selectors").replace("len(quotas)", "len(selectors)")
    driver = replace_once(driver, "redistributeCards(ctx, requests[i], terms[i], quotas[arm], true)", "selectors[arm](ctx, requests[i], terms[i], 3, true)")
    driver = driver.replace("quota %d", "arm %d").replace("quotas[arm]", "arm")
    return prefix + alternative + (LAB / "intervals.go.tmpl").read_text() + driver


def run_selectors(bundles, queries):
    with tempfile.TemporaryDirectory(prefix="bateia-interval-selection-") as directory:
        tmp = Path(directory)
        virtual = common.SELECTOR.with_name("zz_lab_card_interval_selection_test.go")
        require(not virtual.exists(), f"overlay path already in use: {virtual}")
        source = tmp / "interval_test.go"
        source.write_text(test_source())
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
                        "-run=^TestCardInterval(Objective|SelectionPilot)$", "./01_core/usecase"],
                       cwd=prior.ROOT, env=env, check=True)
        return read_json(tmp / "output.json")


def query_key(query):
    return query["corpus"], query["id"], query["group"]


def evaluate(queries, bundles, measurement, historical):
    files = {name: {item["path"]: item for item in bundle["items"]} for name, bundle in bundles.items()}
    blocked = collections.defaultdict(set)
    for loss in historical["lost_at_3"]:
        if loss["loss_at_3"] == "overlap":
            blocked[query_key(loss["query"])].add(loss["target"])
    require(sum(map(len, blocked.values())) == 29, "expected 29 historical overlap losses")
    rows = []
    for (query, targets), observed, archive in zip(queries, measurement, historical["queries"], strict=True):
        require(query == observed["query"] == archive["query"], "query identity")
        corpus = query["corpus"]
        overlap = blocked[query_key(query)]
        row = {"query": query, "targets": len(targets), "overlap_targets": sorted(overlap), "arms": {}}
        for arm, cards, shortlist, durations in zip(
            ARMS, observed["cards"], observed["shortlists"], observed["nanoseconds"], strict=True
        ):
            spans = prior.checked_cards(cards, files[corpus], bundles[corpus]["repository"])
            prior.check_shortlist(shortlist, 3)
            require(len(durations) == 30 and all(s in shortlist for s in spans), "invalid samples or candidates")
            local = {i for span in shortlist for i in prior.covering(span, targets)}
            selected = [{**span, "targets": prior.covering(span, targets)} for span in spans]
            final = {i for span in selected for i in span["targets"]}
            counts = collections.Counter(span["path"] for span in spans)
            details = {
                "shortlist_windows": len(shortlist), "local_hits": sorted(local), "final_hits": sorted(final),
                "overlap_local": sorted(overlap & local), "overlap_final": sorted(overlap & final),
                "distinct_files": len(counts), "distinct_kinds": len({card["kind"] for card in cards}),
                "max_cards_from_one_file": max(counts.values()), "cards": selected,
                "nanoseconds": durations, "latency": common.latency(durations),
            }
            if arm == "greedy":
                for key in ("cards", "local_hits", "final_hits", "shortlist_windows"):
                    require(details[key] == archive["arms"]["3"][key], f"historical control: {query['id']} {key}")
            row["arms"][arm] = details
        rows.append(row)
    return rows


def aggregate(rows):
    totals = {}
    for scope in prior.SCOPES:
        subset = [row for row in rows if quota.in_scope(scope, row["query"])]
        summaries = {}
        for arm in ARMS:
            current = [row["arms"][arm] for row in subset]
            opportunities = sum(row["targets"] for row in subset)
            local = sum(len(row["local_hits"]) for row in current)
            final = sum(len(row["final_hits"]) for row in current)
            paired = [(set(row["arms"]["greedy"]["final_hits"]), set(row["arms"][arm]["final_hits"]))
                      for row in subset]
            summaries[arm] = {
                "targets": opportunities, "local": local, "final": final,
                "lost_locally": opportunities-local, "lost_globally": local-final,
                "gains_vs_greedy": sum(len(right-left) for left, right in paired),
                "losses_vs_greedy": sum(len(left-right) for left, right in paired),
                "overlap_targets": sum(len(row["overlap_targets"]) for row in subset),
                "overlap_local": sum(len(row["overlap_local"]) for row in current),
                "overlap_final": sum(len(row["overlap_final"]) for row in current),
                **{f"mean_{key}": round(statistics.mean(row[key] for row in current), 3)
                   for key in ("distinct_files", "distinct_kinds", "max_cards_from_one_file")},
                "latency": common.latency([sample for row in current for sample in row["nanoseconds"]]),
            }
        totals[scope] = summaries
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tandoor-checkout", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    for path, digest in (quota.PINS | PINS).items():
        require(sha(path.read_bytes()) == digest, f"input pin changed: {path}")
    bundles, queries, _ = prior.get_inputs(args.tandoor_checkout)
    raw = run_selectors(bundles, queries)
    rows = evaluate(queries, bundles, raw, read_json(QUOTA / "results.json"))
    totals = aggregate(rows)
    cpuinfo = Path("/proc/cpuinfo")
    cpu = next((line.split(":", 1)[1].strip() for line in cpuinfo.read_text().splitlines()
                if line.startswith("model name")), "") if cpuinfo.exists() else ""
    common.write_json(args.output, {
        "bateia_head": common.command("git", "rev-parse", "HEAD").decode().strip(),
        "input_sha256": {str(path.relative_to(prior.ROOT)): digest
                         for path, digest in (prior.PINS | quota.PINS | PINS).items()},
        "harness_sha256": sha(test_source().encode()),
        "go_version": common.command("go", "version").decode().strip(), "cpu": cpu, "gomaxprocs": 1,
        "max_passages": 16, "per_file": 3, "aggregates": totals, "queries": rows,
    })
    print(json.dumps({scope: totals[scope] for scope in ("tandoor", "conc", "all")}, indent=2))


if __name__ == "__main__":
    main()
