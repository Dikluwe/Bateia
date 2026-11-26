"""Reproduce the Tandoor trigram experiment from a local Git clone."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess
import tempfile

LAB = Path(__file__).resolve().parent
ROOT = LAB.parents[3]
SELECTOR = ROOT / "01_core/usecase/insight_passages.go"
SELECTOR_HASH = "fa52dc0d6a2debd99b6b6bc5fe3c8bbe547b35613e1592645b5b078df050479a"
ARMS = ("current", "trigram")
GROUPS = ("clean", "typo")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def command(*args, cwd=ROOT, env=None):
    return subprocess.check_output(args, cwd=cwd, env=env)


def corpus_items(checkout, corpus):
    ref = corpus["repository"]
    items = []
    for item in corpus["items"]:
        content = command("git", "cat-file", "blob", f"{ref['commit']}:{item['path']}", cwd=checkout)
        require(sha(content) == item["content_hash"], f"source hash: {item['path']}")
        items.append({**item, "ref": ref, "content": content.decode("utf-8")})
    return items


def source_lines(content):
    return content.removesuffix("\n").split("\n") if content else []


def reachable(lines, first, last):
    lines = lines[:1024]
    for start in range(0, len(lines), 8):
        left, right = start, min(start + 16, len(lines))
        while left < right and not lines[left].strip():
            left += 1
        while right > left and (not lines[right - 1].strip()
                                 or len("\n".join(lines[left:right]).encode()) > 2048):
            right -= 1
        if left + 1 <= first <= last <= right:
            return True
    return False


def generate_test():
    source = SELECTOR.read_bytes()
    require(sha(source) == SELECTOR_HASH, f"selector hash changed: {SELECTOR}")
    start = source.index(b"func selectInsightPassages(")
    end = source.index(b"func explorationScoreGreater(", start)
    variant = source[start:end].decode()
    edits = [
        ("func selectInsightPassages(", "func selectPilotTrigramPassages(", 1),
        ("candidates := []domain.InsightReadingCard{}",
         "candidates := []domain.InsightReadingCard{}\n\tscorer := newPilotLexicalScorer(terms)\n\t"
         "candidateScores := make(map[string]int)", 1),
        ("best := domain.InsightReadingCard{}", "best := domain.InsightReadingCard{}\n\t\t\tbestScore := 0", 2),
        ("if best.ID == \"\" || explorationScoreGreater(",
         "score := scorer.score(words)\n\t\t\t\tif best.ID == \"\" || explorationScoreGreater(", 1),
        ("if best.ID != \"\" && !explorationScoreGreater(",
         "score := scorer.score(words)\n\t\t\t\t\t\tif best.ID != \"\" && !explorationScoreGreater(", 1),
        ("[5]int{len(card.MatchedQuestionTerms), -len(card.FamiliarSubstringMatches), card.DistinctExcerptWords}",
         "[5]int{score, -len(card.FamiliarSubstringMatches), card.DistinctExcerptWords}", 2),
        ("[5]int{len(best.MatchedQuestionTerms), -len(best.FamiliarSubstringMatches), best.DistinctExcerptWords}",
         "[5]int{bestScore, -len(best.FamiliarSubstringMatches), best.DistinctExcerptWords}", 2),
        ("best = card", "best = card\n\t\t\t\t\tbestScore = score", 2),
        ("candidates = append(candidates, best)",
         "candidates = append(candidates, best)\n\t\t\t\tcandidateScores[best.ID] = bestScore", 1),
        ("[5]int{0, 0, len(card.MatchedQuestionTerms),",
         "[5]int{0, 0, candidateScores[card.ID],", 1),
    ]
    for old, new, count in edits:
        require(variant.count(old) == count, f"unexpected edit count: {old}")
        variant = variant.replace(old, new)
    harness = (LAB / "selector_test.go.tmpl").read_text()
    return harness.replace('"reflect"', '"reflect"\n\t"strings"') + "\n" + variant


def run_selectors(input_data):
    with tempfile.TemporaryDirectory(prefix="bateia-trigram-") as tmp:
        tmp = Path(tmp)
        source = tmp / "pilot_test.go"
        source.write_text(generate_test())
        (tmp / "input.json").write_text(json.dumps(input_data))
        virtual = SELECTOR.with_name("zz_lab_tandoor_trigram_test.go")
        require(not virtual.exists(), f"overlay path already in use: {virtual}")
        write_json(tmp / "overlay.json", {"Replace": {str(virtual): str(source)}})
        env = {**os.environ, "GOMAXPROCS": "1",
               "BATEIA_TRIGRAM_INPUT": str(tmp / "input.json"),
               "BATEIA_TRIGRAM_OUTPUT": str(tmp / "output.json")}
        subprocess.run(["go", "test", "-count=1", f"-overlay={tmp / 'overlay.json'}",
                        "-run=^TestTandoorTrigramPilot$", "./01_core/usecase"],
                       cwd=ROOT, env=env, check=True)
        return read_json(tmp / "output.json")


def latency(samples):
    ordered = sorted(samples)
    require(bool(ordered) and ordered[0] > 0, "invalid timing")
    return {
        "n": len(ordered),
        "median_ms": round(statistics.median(ordered) / 1_000_000, 4),
        "p95_ms": round(ordered[math.ceil(len(ordered) * 0.95) - 1] / 1_000_000, 4),
    }


def evaluate(raw, questions, items, corpus):
    require(len(raw["results"]) == len(questions) * len(GROUPS), "unexpected query count")
    by_path = {item["path"]: item for item in items}
    group_rows = {group: {arm: [] for arm in ARMS} for group in (*GROUPS, "all")}
    rows = []
    for index, (case, group) in enumerate((case, group) for case in questions for group in GROUPS):
        result = raw["results"][index]
        query = result["query"]
        require(query == {"id": case["id"], "group": group, "question": case[group]}, "query mismatch")
        row = {"query": query, "arms": {}}
        for arm, cards, times in zip(ARMS, result["cards"], result["nanoseconds"], strict=True):
            require(len(cards) == corpus["max_passages"] and len(times) == 40, "bad counts")
            hits = set()
            locators = []
            for card in cards:
                ref = card["reference"]
                path, first, last = ref["path"], ref["start_line"], ref["end_line"]
                item = by_path[path]
                lines = source_lines(item["content"])
                expected_source = corpus["repository"]
                require(card["source"] == {
                    "repository": f"{expected_source['owner']}/{expected_source['repo']}",
                    "commit": expected_source["commit"],
                } and card["kind"] == item["kind"], f"card origin: {path}")
                require(1 <= first <= last <= min(len(lines), 1024) and last - first < 16,
                        f"card coordinates: {path}")
                excerpt = "\n".join(lines[first-1:last])
                require(ref["content_hash"] == f"sha256:{item['content_hash']}" and ref["excerpt"] == excerpt
                        and len(excerpt.encode()) <= 2048, f"card bytes: {path}")
                covered = [number for number, target in enumerate(case["targets"], start=1)
                           if path == target[0] and first <= target[1] <= target[2] <= last]
                hits.update(covered)
                locators.append({"path": path, "start_line": first, "end_line": last, "targets": covered})
            arm_row = {"targets_found": sorted(hits), "targets_available": len(case["targets"]),
                       "relevant_cards": sum(bool(card["targets"]) for card in locators),
                       "latency": latency(times), "nanoseconds": times, "cards": locators}
            row["arms"][arm] = arm_row
            for scope in group, "all":
                group_rows[scope][arm].append(arm_row)
        rows.append(row)
    aggregates = {}
    for scope, arms in group_rows.items():
        aggregates[scope] = {}
        for arm, arm_results in arms.items():
            aggregates[scope][arm] = {
                "targets_found": sum(len(row["targets_found"]) for row in arm_results),
                "targets_available": sum(row["targets_available"] for row in arm_results),
                "relevant_cards": sum(row["relevant_cards"] for row in arm_results),
                "cards": sum(len(row["cards"]) for row in arm_results),
                "latency": latency([sample for row in arm_results for sample in row["nanoseconds"]]),
            }
    return rows, aggregates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", required=True, type=Path, help="local Git clone of Tandoor")
    parser.add_argument("--reference-report", type=Path, help="compare control IDs with original study")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    corpus = read_json(LAB / "corpus.json")
    questions = read_json(LAB / "questions.json")
    items = corpus_items(args.checkout, corpus)
    lines_by_path = {item["path"]: source_lines(item["content"]) for item in items}
    for case in questions:
        for path, start, end, _ in case["targets"]:
            require(reachable(lines_by_path[path], start, end), f"unreachable target {case['id']}: {path}:{start}-{end}")
    raw = run_selectors({
        "request": {
            "schema_version": "1", "review_alternatives": corpus["review_alternatives"],
            "max_passages": corpus["max_passages"],
            "bundles": [{"schema_version": "1", "complete": False,
                         "repository": corpus["repository"], "items": items}],
        },
        "control": corpus["control_question"],
        "queries": [{"id": case["id"], "group": group, "question": case[group]}
                    for case in questions for group in GROUPS],
    })
    if args.reference_report:
        reference = args.reference_report.read_bytes()
        require(sha(reference) == corpus["original_exploration_sha256"], "reference report hash")
        original_cards = json.loads(reference)["exploration"]["cards"]
        require([card["id"] for card in original_cards] == raw["control_card_ids"], "original selector control")
    rows, aggregates = evaluate(raw, questions, items, corpus)
    cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")), "") if Path("/proc/cpuinfo").exists() else ""
    write_json(args.output, {
        "bateia_head": command("git", "rev-parse", "HEAD").decode().strip(),
        "selector_sha256": SELECTOR_HASH,
        "corpus_manifest_sha256": sha((LAB / "corpus.json").read_bytes()),
        "questions_sha256": sha((LAB / "questions.json").read_bytes()),
        "protocol_sha256": sha((LAB / "protocol.md").read_bytes()),
        "go_version": command("go", "version").decode().strip(),
        "platform": platform.platform(), "cpu": cpu, "gomaxprocs": 1,
        "max_passages": corpus["max_passages"], "review_alternatives": corpus["review_alternatives"],
        "control_matches_explore_insights": True,
        "control_matches_original_study": bool(args.reference_report),
        "control_card_ids": raw["control_card_ids"], "aggregates": aggregates, "queries": rows,
    })
    print(json.dumps(aggregates, indent=2))


if __name__ == "__main__":
    main()
