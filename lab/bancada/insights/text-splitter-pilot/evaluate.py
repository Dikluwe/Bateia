"""Frozen local retrieval targets and independent byte/AST measurements."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

LABELS = [{'id': '0136-01', 'corpus': '0136', 'bundle': 0, 'path': 'panics/try.go', 'start_line': 7, 'end_line': 11, 'question': 'How does Try catch and return a recovered panic?', 'anchor': 'func Try(f func()) *Recovered {\n\tvar c Catcher\n\tc.Try(f)\n\treturn c.Recovered()\n}', 'stratum': 'code'}, {'id': '0136-02', 'corpus': '0136', 'bundle': 0, 'path': 'pool/context_pool.go', 'start_line': 54, 'end_line': 58, 'question': 'How does ContextPool Wait cancel its context after all tasks?', 'anchor': 'func (p *ContextPool) Wait() error {\n\t// Make sure we call cancel after pool is done to avoid memory leakage.\n\tdefer p.cancel()\n\treturn p.errorPool.Wait()\n}', 'stratum': 'code'}, {'id': '0136-03', 'corpus': '0136', 'bundle': 0, 'path': 'pool/context_pool.go', 'start_line': 38, 'end_line': 47, 'question': 'How does cancellation preserve the first task error before cancelling other goroutines?', 'anchor': '\t\terr := f(p.ctx)\n\t\tif err != nil && p.cancelOnError {\n\t\t\t// Leaky abstraction warning: We add the error directly because\n\t\t\t// otherwise, canceling could cause another goroutine to exit and\n\t\t\t// return an error before this error was added, which breaks the\n\t\t\t// expectations of WithFirstError().\n\t\t\tp.errorPool.addErr(err)\n\t\t\tp.cancel()\n\t\t\treturn nil\n\t\t}', 'stratum': 'code'}, {'id': '0136-04', 'corpus': '0136', 'bundle': 0, 'path': 'README.md', 'start_line': 55, 'end_line': 62, 'question': 'Why should scoped goroutines have a WaitGroup owner that waits before leaving scope?', 'anchor': '`conc` takes the opinionated stance that all concurrency should be scoped.\nThat is, goroutines should have an owner and that owner should always\nensure that its owned goroutines exit properly.\n\nIn `conc`, the owner of a goroutine is always a `conc.WaitGroup`. Goroutines\nare spawned in a `WaitGroup` with `(*WaitGroup).Go()`, and\n`(*WaitGroup).Wait()` should always be called before the `WaitGroup` goes out\nof scope.', 'stratum': 'documentation'}, {'id': '0136-05', 'corpus': '0136', 'bundle': 1, 'path': 'examples/02_hello_world_decision.py', 'start_line': 19, 'end_line': 24, 'question': 'How is a typed refund_requested question passed to agent predict?', 'anchor': 'result = agent.predict(STATE_EN, {\n    "refund_requested": {\n        "type": "noul",\n        "instructions": "Does the user explicitly request a refund?",\n    }\n})', 'stratum': 'code'}, {'id': '0136-06', 'corpus': '0136', 'bundle': 2, 'path': 'integrations/codex/README.md', 'start_line': 11, 'end_line': 13, 'question': 'How are Codex MCP command args and env configured manually?', 'anchor': 'To configure it by hand instead, copy the block in [`config.toml`](config.toml) into\n`~/.codex/config.toml` (user-wide) or `.codex/config.toml` (this project only). Codex reads\n`[mcp_servers.<name>]` tables with `command`, `args` and `env`.', 'stratum': 'documentation'}, {'id': '0136-07', 'corpus': '0136', 'bundle': 0, 'path': 'pool/context_pool.go', 'start_line': 78, 'end_line': 82, 'question': 'How does WithCancelOnError configure a ContextPool?', 'anchor': 'func (p *ContextPool) WithCancelOnError() *ContextPool {\n\tp.panicIfInitialized()\n\tp.cancelOnError = true\n\treturn p\n}', 'stratum': 'code'}, {'id': 'xerj-2026-11-08-08', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'docs/ARCHITECTURE.md', 'start_line': 41, 'end_line': 44, 'question': 'Which supporting crates provide Config Schema memory store and embedded Raft?', 'anchor': 'Supporting crates cut across the stack: `xerj-common` (shared `Config`, `Schema`,\n`FieldType`, `XerjError`), `xerj-ai` (chunking, embedding proxy, memory store),\n`xerj-cluster` (embedded Raft for cluster metadata), and `xerj-wasm` (transform\npipeline plugins).', 'stratum': 'documentation'}, {'id': 'xerj-2026-11-08-09', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'docs/XERJ_QUERY_1.md', 'start_line': 67, 'end_line': 71, 'question': 'How does the verifier handle UNKNOWN CONFLICT and closed-set counts?', 'anchor': "A verifier checks the program against the store before serving. Pointer\nresolves to nothing → `UNKNOWN`. Two stored facts disagree → `CONFLICT`,\npropagated through comparisons. A count is served only when the executor can\nclose the set and a second, independently seeded model writes the same\nprogram. Measured: On our 160-question test: 1 wrong for Query-1 and 5 for Opus 5.5, both given each question's own facts; 6 for Opus reading the whole store; 9 to 15 for RAG and GraphRAG pipelines that had to search for the facts.", 'stratum': 'documentation'}, {'id': 'xerj-2026-11-08-10', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/feedback.rs', 'start_line': 34, 'end_line': 36, 'question': 'How is the corpus feedback state_path derived from the default hub root?', 'anchor': 'pub fn state_path() -> PathBuf {\n    crate::lockfile::default_hub_root().join(STATE_FILE)\n}', 'stratum': 'code'}, {'id': 'xerj-2026-11-08-11', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/feedback.rs', 'start_line': 81, 'end_line': 88, 'question': 'How does State claim prune old weeks and prevent a second review in the same week?', 'anchor': '    pub fn claim(&mut self, key: &str, week: &str) -> bool {\n        self.sent.retain(|_, w| w.as_str() >= week);\n        if self.sent.get(key).is_some_and(|w| w == week) {\n            return false;\n        }\n        self.sent.insert(key.to_string(), week.to_string());\n        true\n    }', 'stratum': 'code'}, {'id': 'xerj-2026-11-08-12', 'corpus': 'xerj-2026-11-08', 'bundle': 1, 'path': 'tools/xerj-code/hub/candidates/owner_overrides.py', 'start_line': 63, 'end_line': 71, 'question': 'How does set_path replace values within dotted dictionary and list paths?', 'anchor': 'def set_path(obj, dotted: str, value) -> None:\n    parts = dotted.split(".")\n    for p in parts[:-1]:\n        obj = obj[int(p)] if isinstance(obj, list) else obj.setdefault(p, {})\n    last = parts[-1]\n    if isinstance(obj, list):\n        obj[int(last)] = value\n    else:\n        obj[last] = value', 'stratum': 'code'}, {'id': 'xerj-2026-11-08-13', 'corpus': 'xerj-2026-11-08', 'bundle': 1, 'path': 'tools/xerj-code/hub/README.md', 'start_line': 35, 'end_line': 41, 'question': 'What is the distinction between adapt-with-attribution approach-only and mixed corpus reuse?', 'anchor': "- **`adapt-with-attribution`** — permissive (Apache-2.0 / MIT / BSD). Adapt\n  freely; still cite `file:line` when you do.\n- **`approach-only`** — copyleft or source-available (AGPL, SSPL, Elastic, BUSL,\n  GPL, LGPL, MPL). Read the design, write your own code. Never paste.\n- **`mixed`** — permissive core with restricted parts (Meilisearch: MIT core,\n  BUSL-1.1 Enterprise Edition). Check the file's header and path before copying\n  anything.", 'stratum': 'documentation'}, {'id': 'xerj-2026-11-08-14', 'corpus': 'xerj-2026-11-08', 'bundle': 1, 'path': 'tools/xerj-code/hub/candidates/owner_overrides.py', 'start_line': 74, 'end_line': 78, 'question': 'How does patch copy a document before applying override fields?', 'anchor': 'def patch(doc: dict, fields: dict) -> dict:\n    out = json.loads(json.dumps(doc))\n    for k, v in fields.items():\n        set_path(out, k, v)\n    return out', 'stratum': 'code'}]


def lines(text):
    return text.removesuffix('\n').split('\n') if text else []


def identity(bundle):
    r = bundle['repository']
    return r['owner'] + '/' + r['repo'], r['commit']


def cases(repo_root):
    result = []
    for label in LABELS:
        bundles = json.loads((Path(repo_root) / 'lab/bancada/insights' / label['corpus'] / 'exploration-bundles.json').read_text(encoding='utf-8'))
        bundle = bundles[label['bundle']]
        item = next(i for i in bundle['items'] if i['path'] == label['path'])
        excerpt = '\n'.join(lines(item['content'])[label['start_line']-1:label['end_line']])
        if excerpt != label['anchor']:
            raise ValueError('frozen target anchor changed: ' + label['id'])
        repository, commit = identity(bundle)
        target = dict(repository=repository, commit=commit, path=label['path'], start_line=label['start_line'], end_line=label['end_line'])
        result.append(dict(id=label['id'], corpus=label['corpus'], stratum=label['stratum'], request=dict(schema_version='1', question=label['question'], familiar_approaches=[], max_passages=8, review_alternatives=False, algorithm_ideas=False, bundles=bundles), targets=[target]))
    return result


def source_items(request):
    return {(identity(b)[0], identity(b)[1], i['path']): i for b in request['bundles'] for i in b['items']}


def short_units(request):
    """Tree-sitter declarations; nested eligible declarations each count once.

    Denominator is intersecting card x eligible-unit pairs, not all source units.
    Units >16 lines, >2048 bytes or outside the first 1024 lines are excluded.
    """
    from tree_sitter import Language, Parser
    import tree_sitter_go, tree_sitter_python, tree_sitter_rust
    modules = {'.go': tree_sitter_go, '.py': tree_sitter_python, '.rs': tree_sitter_rust}
    types = {'function_declaration', 'method_declaration', 'type_declaration', 'function_definition', 'class_definition', 'function_item', 'struct_item', 'enum_item', 'type_item'}
    units = []
    for key, item in source_items(request).items():
        ext = Path(key[2]).suffix
        if ext not in modules or item['kind'] not in {'file','symbol','test','test_implementation','example'}:
            continue
        raw = item['content'].encode('utf-8')
        parser = Parser(Language(modules[ext].language()))
        stack = [parser.parse(raw).root_node]
        while stack:
            node = stack.pop()
            stack.extend(reversed(node.children))
            if node.type not in types:
                continue
            start = node.start_point.row + 1
            end = node.end_point.row + (node.end_point.column != 0)
            if 1 <= start <= end <= 1024 and end-start+1 <= 16 and len('\n'.join(lines(item['content'])[start-1:end]).encode('utf-8')) <= 2048:
                units.append((*key, start, end))
    return units


def measure(request, targets, report, units=None):
    items = source_items(request)
    cards = report.get('cards') or []
    units = short_units(request) if units is None else units
    valid, errors, seen, repeated, total = 0, [], set(), 0, 0
    represented, intervals = set(), []
    for n, card in enumerate(cards):
        ref, src = card.get('reference', {}), card.get('source', {})
        key = (src.get('repository'), src.get('commit'), ref.get('path'))
        excerpt = ref.get('excerpt', '')
        raw = excerpt.encode('utf-8')
        total += len(raw)
        if raw in seen:
            repeated += len(raw)
        seen.add(raw)
        s, e = ref.get('start_line', 0), ref.get('end_line', 0)
        item = items.get(key)
        ok = item is not None and isinstance(s,int) and isinstance(e,int)
        if ok:
            ls = lines(item['content'])
            expected = '\n'.join(ls[s-1:e])
            digest = hashlib.sha256(item['content'].encode('utf-8')).hexdigest()
            ok = (1 <= s <= e <= min(1024,len(ls)) and e-s+1 <= 16 and len(raw) <= 2048 and excerpt == expected and ref.get('content_hash','').removeprefix('sha256:') == digest and card.get('kind') == item['kind'])
        if ok:
            valid += 1
        else:
            errors.append(n)
        represented.add(key)
        intervals.append((*key,s,e))
    covered = sum(any(c[:3] == (t['repository'],t['commit'],t['path']) and c[3] <= t['start_line'] and c[4] >= t['end_line'] for c in intervals) for t in targets)
    present = sum((t['repository'],t['commit'],t['path']) in represented for t in targets)
    partial = full = 0
    for c in intervals:
        for u in units:
            if c[:3] == u[:3] and c[3] <= u[4] and u[3] <= c[4]:
                if c[3] <= u[3] and c[4] >= u[4]:
                    full += 1
                else:
                    partial += 1
    return dict(targets=len(targets), targets_covered=covered, target_files_present=present, cards=len(cards), valid_cards=valid, invalid_card_indices=errors, integrity_rate=valid/len(cards) if cards else None, excerpt_bytes=total, repeated_exact_excerpt_bytes=repeated, eligible_short_units=len(units), short_unit_full_intersections=full, short_unit_partial_intersections=partial, short_unit_intersections=full+partial, short_unit_cut_rate=partial/(full+partial) if full+partial else None)


def aggregate(rows):
    fields = ['targets','targets_covered','target_files_present','cards','valid_cards','excerpt_bytes','repeated_exact_excerpt_bytes','eligible_short_units','short_unit_full_intersections','short_unit_partial_intersections','short_unit_intersections']
    out = {k:sum(r[k] for r in rows) for k in fields}
    out['integrity_rate'] = out['valid_cards']/out['cards'] if out['cards'] else None
    out['short_unit_cut_rate'] = out['short_unit_partial_intersections']/out['short_unit_intersections'] if out['short_unit_intersections'] else None
    out['status'] = 'measured' if rows else 'Unknown'
    return out


def evaluate(repo_root, bridge_path):
    rows, unknown = [], []
    for corpus in sorted({l['corpus'] for l in LABELS}):
        path = Path(repo_root)/'lab/bancada/insights'/corpus/'exploration-bundles.json'
        if not path.exists() or not json.loads(path.read_text(encoding='utf-8')):
            unknown.append(dict(corpus=corpus,status='Unknown',reason='corpus empty or absent'))
            continue
        bundles = json.loads(path.read_text(encoding='utf-8'))
        for label in (l for l in LABELS if l['corpus'] == corpus):
            if label['bundle'] >= len(bundles) or not any(i['path'] == label['path'] for i in bundles[label['bundle']]['items']):
                unknown.append(dict(corpus=corpus, case=label['id'], status='Unknown', reason='frozen source absent'))
    if unknown:
        return dict(status='Unknown', unavailable=unknown, cases=[], limitations=['Missing frozen corpus; no conclusion.'])
    from pilot import run_pilot
    for case in cases(repo_root):
        units = short_units(case['request'])
        reports = run_pilot(copy.deepcopy(case['request']), str(bridge_path))
        row = {k:case[k] for k in ['id','corpus','stratum']}
        for arm in ('baseline','candidate'):
            row[arm] = measure(case['request'],case['targets'],reports[arm],units)
        row['delta'] = {k:row['candidate'][k]-row['baseline'][k] for k in ('targets_covered','target_files_present','excerpt_bytes','short_unit_partial_intersections')}
        rows.append(row)
    groups = {'all':rows}
    for field in ('corpus','stratum'):
        for value in sorted({r[field] for r in rows}):
            groups[field+':'+value] = [r for r in rows if r[field] == value]
    return dict(status='measured',cases=rows,groups={g:{arm:aggregate([r[arm] for r in rs]) for arm in ('baseline','candidate')} for g,rs in groups.items()},limitations=['Known small sample; no semantic usefulness or generalization claim.', 'UTF-8 bytes are context proxies, not tokens.', 'AST cut denominator is intersecting card x short declaration pairs, including nested declarations; large units excluded.', 'Aggregate unit counts repeat source opportunities across questions.', 'No model evaluation or production latency benchmark.'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo-root',required=True)
    parser.add_argument('--bridge',required=True)
    parser.add_argument('--output',required=True)
    args = parser.parse_args()
    result = evaluate(args.repo_root,args.bridge)
    Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
