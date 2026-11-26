"""Validate proposal shape and literal C1 vectors, without implementing the API.

Run from the repository root. Requires the installed jsonschema package.
Fixtures are authored examples, not results from DeepenInsightContext.
"""
import copy
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
SCHEMA_PATH = HERE / "schema.json"


def c1(value):
    # Reference encoding for these bounded, integer-only authored fixtures.
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def digest(value):
    return hashlib.sha256(c1(value).encode()).hexdigest()


def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def main():
    schema = json.loads(SCHEMA_PATH.read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    content = "package sample\nfunc Reserve(n int) bool {\n\treturn n > 0\n}\nfunc worker() {}\n"
    file_hash = hashlib.sha256(content.encode()).hexdigest()
    repository = {"owner": "example", "repo": "sample", "commit": "a" * 40}
    source = {"repository": repository, "files": [
        {"path": "sample.go", "content": content, "content_sha256": file_hash}]}
    limits = {"total_bytes": 32768, "total_excerpts": 64, "total_scopes": 16, "rounds": 8}
    budget = {"additional_bytes": 8192, "new_excerpts": 8,
              "parse_bytes": 1048576, "ast_nodes": 50000}
    intent = {"question": "How does Reserve decide whether to accept work?",
              "focus_question": "What does the supplied body return?",
              "gap": "The return expression has not been delivered.",
              "completion_condition": "Deliver all physical lines of the supplied body."}
    target = {"kind": "range", "path": "sample.go", "start_line": 2, "end_line": 4}
    start = {"schema_version": "insight-directed-request-v1", "policy_id": "offline-go-whole-gaps-v1",
             "operation": "start", "intent": intent, "source": source, "seed": None,
             "previous": None, "session_limits": limits, "targets": [target], "budget": budget}
    manifest = [{"path": "sample.go", "content_sha256": file_hash, "size_bytes": len(content.encode())}]
    source_id = "dsource_" + digest({"repository": repository, "source_manifest": manifest})
    header = {"policy_id": start["policy_id"], "repository": repository, "source_manifest": manifest,
              "source_id": source_id, "root_question": intent["question"], "session_limits": limits, "seed": None}
    scope = {"kind": "RANGE", "path": "sample.go", "content_sha256": file_hash,
             "start_line": 2, "end_line": 4, "name": None, "receiver": None, "method": "EXPLICIT_RANGE"}
    scope["id"] = "dscope_" + digest({"source_id": source_id, **scope})
    excerpt = {"path": "sample.go", "content_sha256": file_hash, "start_line": 2, "end_line": 4}
    excerpt["id"] = "dex_" + digest({"source_id": source_id, **excerpt})
    excerpt.update(text="func Reserve(n int) bool {\n\treturn n > 0\n}\n", origin_id=None)
    request_hash = digest({"header": header, "previous_context_id": None, "operation": "start",
                           "intent": intent, "targets": [target], "budget": budget})
    usage = {"new_excerpt_bytes": len(excerpt["text"].encode()), "total_excerpt_bytes": len(excerpt["text"].encode()),
             "new_excerpts": 1, "total_excerpts": 1, "new_scopes": 1, "total_scopes": 1}
    result = {"target_index": 0, "status": "COMPLETE", "scope_id": scope["id"],
              "excerpt_ids": [excerpt["id"]], "candidates": [], "candidates_truncated": False,
              "reason": "TARGETS_PROCESSED"}
    round_one = {"index": 1, "parent_context_id": None, "request_sha256": request_hash,
                 "operation": "start", "intent": intent, "targets": [target], "budget": budget,
                 "scopes_added": [scope], "excerpts_added": [excerpt], "usage": usage,
                 "target_results": [result], "execution_state": "COMPLETED", "stop_reason": "TARGETS_PROCESSED"}
    context = {"schema_version": "insight-directed-context-v1", "header": header, "rounds": [round_one]}
    context["id"] = "dctx_" + digest(context)
    report = {"schema_version": "insight-directed-report-v1", "request_sha256": request_hash,
              "previous_context_id": None, "round_index": 1, "execution_state": "COMPLETED",
              "stop_reason": "TARGETS_PROCESSED", "context": context,
              "scope_coverage": [{"scope_id": scope["id"], "state": "COMPLETE", "missing": []}],
              "target_results": [result], "costs": {**usage, "source_bytes_validated": len(content.encode()),
                                                   "parse_bytes": 0, "ast_nodes": 0},
              "semantic_state": "NOT_ASSESSED", "effect_state": "UNVERIFIED"}
    read = copy.deepcopy(start)
    read.update(operation="read", previous=context, targets=[{"kind": "scope", "scope_id": scope["id"]}])
    relative = copy.deepcopy(read)
    relative["targets"] = [{"kind": "relative", "scope_id": scope["id"], "anchor_excerpt_id": excerpt["id"],
                            "anchor_text": "return n > 0", "anchor_line": 3, "side": "before"}]
    extend = copy.deepcopy(read)
    extend.update(operation="extend", targets=[{"kind": "symbol", "path": "sample.go", "name": "worker", "receiver": None}])
    seed = copy.deepcopy(start)
    seed["seed"] = {"origin": {"label": "Supplied context", "reference": "authored-example"},
                    "scopes": [{"path": "sample.go", "start_line": 2, "end_line": 4}],
                    "excerpts": [{k: v for k, v in excerpt.items() if k != "id"}]}
    seed["seed"]["excerpts"][0]["origin_id"] = "external-excerpt-1"
    positives = {"start-range": start, "start-seed": seed, "read-scope": read,
                 "read-relative": relative, "extend-symbol": extend, "report-complete": report}
    checks = []
    for name, value in positives.items():
        assert validator.is_valid(value), (name, list(validator.iter_errors(value)))
        save("example-" + name + ".json", value)
        checks.append({"case": name, "expected_shape": "valid", "passed": True})

    negatives = []
    def bad(name, base, mutate):
        value = copy.deepcopy(base)
        mutate(value)
        negatives.append((name, value))

    bad("missing-budget", start, lambda x: x.pop("budget"))
    bad("zero-additional-bytes", start, lambda x: x["budget"].update(additional_bytes=0))
    bad("additional-bytes-plus-one", start, lambda x: x["budget"].update(additional_bytes=32769))
    bad("fractional-budget", start, lambda x: x["budget"].update(additional_bytes=1.5))
    bad("unknown-root-key", start, lambda x: x.update(output="overwrite.json"))
    bad("unknown-nested-key", start, lambda x: x["budget"].update(tokens=20))
    bad("invalid-commit", start, lambda x: x["source"]["repository"].update(commit="HEAD"))
    bad("prefixed-new-hash", start, lambda x: x["source"]["files"][0].update(content_sha256="sha256:" + file_hash))
    bad("read-without-context", read, lambda x: x.update(previous=None))
    bad("start-with-context", start, lambda x: x.update(previous=context))
    bad("read-symbol-expansion", read, lambda x: x.update(targets=extend["targets"]))
    bad("extend-relative", extend, lambda x: x.update(targets=relative["targets"]))
    bad("extend-seed", extend, lambda x: x.update(seed=seed["seed"]))
    bad("too-many-targets", start, lambda x: x.update(targets=[target] * 9))
    bad("too-many-files", start, lambda x: x["source"].update(files=source["files"] * 5))
    bad("semantic-promotion", report, lambda x: x.update(semantic_state="SUFFICIENT"))
    bad("effect-promotion", report, lambda x: x.update(effect_state="VERIFIED"))
    bad("scope-method-mismatch", report, lambda x: x["context"]["rounds"][0]["scopes_added"][0].update(method="GO_AST"))
    for name, value in negatives:
        assert not validator.is_valid(value), name
        checks.append({"case": name, "expected_shape": "invalid", "passed": True})

    # Deliberate witnesses: JSON Schema does not validate these semantic rules.
    witnesses = []
    wrong_hash = copy.deepcopy(start)
    wrong_hash["source"]["files"][0]["content_sha256"] = "0" * 64
    multibyte = copy.deepcopy(start)
    multibyte["intent"]["question"] = "é" * 1000
    reversed_range = copy.deepcopy(start)
    reversed_range["targets"][0].update(start_line=4, end_line=2)
    for name, value in [("wrong-content-hash", wrong_hash), ("2000-byte-question", multibyte),
                        ("reversed-range", reversed_range)]:
        assert validator.is_valid(value), name
        witnesses.append({"case": name, "shape_accepts": True, "requires_future_semantic_rejection": True})
    vectors = [
        ({"z": 1, "a": "<>&é"}, '{"a":"<>&é","z":1}'),
        ({"x": "\n\t\u0001\u2028\u2029"}, '{"x":"\\n\\t\\u0001\\u2028\\u2029"}'),
        ({"b": [2, 1], "a": None}, '{"a":null,"b":[2,1]}'),
        ({"é": "e\u0301", "a": "é"}, '{"a":"é","é":"é"}'),
    ]
    encoded = []
    for value, expected in vectors:
        assert c1(value) == expected
        encoded.append({"input": value, "expected_utf8": expected,
                        "sha256": hashlib.sha256(expected.encode()).hexdigest()})
    save("canonical-vectors.json", encoded)
    save("schema-checks.json", {"scope": "schema-shape-and-authored-vectors-only",
                               "schema_meta_valid": True, "checks": checks,
                               "semantic_witnesses": witnesses, "canonical_vectors": len(encoded),
                               "functional_api_implemented_or_tested": False})
    print(f"Schema valid; {len(positives)} positive and {len(negatives)} negative shape cases; "
          f"{len(witnesses)} semantic witnesses; {len(encoded)} C1 vectors. No API execution.")


if __name__ == "__main__":
    main()
