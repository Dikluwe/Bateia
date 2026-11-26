"""Manually frozen new targets on the two known historical corpora."""
import copy
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
KINDS = {'file', 'symbol', 'documentation', 'test', 'test_implementation', 'example'}
LABELS = [{'id': 'new-0136-01', 'corpus': '0136', 'bundle': 0, 'path': 'waitgroup.go', 'start_line': 28, 'end_line': 34, 'question': 'How does a spawned WaitGroup task signal completion even when it panics?', 'anchor': 'func (h *WaitGroup) Go(f func()) {\n\th.wg.Add(1)\n\tgo func() {\n\t\tdefer h.wg.Done()\n\t\th.pc.Try(f)\n\t}()\n}', 'stratum': 'code'}, {'id': 'new-0136-02', 'corpus': '0136', 'bundle': 0, 'path': 'iter/iter.go', 'start_line': 65, 'end_line': 78, 'question': 'How does the parallel iterator distribute input indices without creating more workers than inputs?', 'anchor': '\tnumInput := len(input)\n\tif iter.MaxGoroutines > numInput {\n\t\t// No more concurrent tasks than the number of input items.\n\t\titer.MaxGoroutines = numInput\n\t}\n\n\tvar idx atomic.Int64\n\t// Create the task outside the loop to avoid extra closure allocations.\n\ttask := func() {\n\t\ti := int(idx.Add(1) - 1)\n\t\tfor ; i < numInput; i = int(idx.Add(1) - 1) {\n\t\t\tf(i, &input[i])\n\t\t}\n\t}', 'stratum': 'code'}, {'id': 'new-0136-03', 'corpus': '0136', 'bundle': 0, 'path': 'iter/map.go', 'start_line': 26, 'end_line': 32, 'question': 'How does concurrent mapping keep results in the input order?', 'anchor': 'func (m Mapper[T, R]) Map(input []T, f func(*T) R) []R {\n\tres := make([]R, len(input))\n\tIterator[T](m).ForEachIdx(input, func(i int, t *T) {\n\t\tres[i] = f(t)\n\t})\n\treturn res\n}', 'stratum': 'code'}, {'id': 'new-0136-04', 'corpus': '0136', 'bundle': 0, 'path': 'pool/error_pool.go', 'start_line': 35, 'end_line': 48, 'question': 'What happens to collected task errors when ErrorPool Wait returns?', 'anchor': 'func (p *ErrorPool) Wait() error {\n\tp.pool.Wait()\n\n\terrs := p.errs\n\tp.errs = nil // reset errs\n\n\tif len(errs) == 0 {\n\t\treturn nil\n\t} else if p.onlyFirstError {\n\t\treturn errs[0]\n\t} else {\n\t\treturn errors.Join(errs...)\n\t}\n}', 'stratum': 'code'}, {'id': 'new-0136-05', 'corpus': '0136', 'bundle': 0, 'path': 'pool/result_pool.go', 'start_line': 41, 'end_line': 46, 'question': 'How is a result pool reset for reuse after waiting?', 'anchor': 'func (p *ResultPool[T]) Wait() []T {\n\tp.pool.Wait()\n\tresults := p.agg.collect(true)\n\tp.agg = resultAggregator[T]{} // reset for reuse\n\treturn results\n}', 'stratum': 'code'}, {'id': 'new-0136-06', 'corpus': '0136', 'bundle': 0, 'path': 'pool/result_error_pool.go', 'start_line': 24, 'end_line': 31, 'question': 'How are a task result and its error recorded together?', 'anchor': 'func (p *ResultErrorPool[T]) Go(f func() (T, error)) {\n\tidx := p.agg.nextIndex()\n\tp.errorPool.Go(func() error {\n\t\tres, err := f()\n\t\tp.agg.save(idx, res, err != nil)\n\t\treturn err\n\t})\n}', 'stratum': 'code'}, {'id': 'new-0136-07', 'corpus': '0136', 'bundle': 0, 'path': 'panics/panics.go', 'start_line': 26, 'end_line': 31, 'question': 'How is only the first recovered panic retained under concurrent calls?', 'anchor': 'func (p *Catcher) tryRecover() {\n\tif val := recover(); val != nil {\n\t\trp := NewRecovered(1, val)\n\t\tp.recovered.CompareAndSwap(nil, &rp)\n\t}\n}', 'stratum': 'code'}, {'id': 'new-0136-08', 'corpus': '0136', 'bundle': 0, 'path': 'pool/pool.go', 'start_line': 91, 'end_line': 98, 'question': 'How does pool configuration reject an invalid worker limit?', 'anchor': 'func (p *Pool) WithMaxGoroutines(n int) *Pool {\n\tp.panicIfInitialized()\n\tif n < 1 {\n\t\tpanic("max goroutines in a pool must be greater than zero")\n\t}\n\tp.limiter = make(limiter, n)\n\treturn p\n}', 'stratum': 'code'}, {'id': 'new-0136-09', 'corpus': '0136', 'bundle': 1, 'path': 'examples/README.md', 'start_line': 3, 'end_line': 8, 'question': 'Where do the runnable examples load their checkpoints from?', 'anchor': '41 runnable scripts arranged as eight stages. Each stage assumes the one before it and adds one\nidea, so you can stop wherever you already have what you need. Every script runs against the real\ncheckpoints and prints real output — nothing here is a mock, and the numbers you see come from the\nmodel on your machine. `_common.py` prefers `../models` when a local copy is there and otherwise\nloads the same checkpoints from the Hub (`convaiinnovations/laya`) on first use, so these run after\na plain `pip install laya`.', 'stratum': 'documentation'}, {'id': 'new-0136-10', 'corpus': '0136', 'bundle': 1, 'path': 'examples/hooks/README.md', 'start_line': 5, 'end_line': 10, 'question': 'Which prediction hook examples avoid inference or remove personal data from state?', 'anchor': '- [`audit.py`](audit.py): log every decision and optionally ship it to an external service.\n- [`redact.py`](redact.py): strip emails/phones from the state before inference.\n- [`cache.py`](cache.py): cache decisions and skip the forward pass on a hit.\n- [`otel.py`](otel.py): counters and a latency histogram per decision.\n\nEach example loads a real checkpoint, so the first run downloads it.', 'stratum': 'documentation'}, {'id': 'new-0136-11', 'corpus': '0136', 'bundle': 2, 'path': 'engines/README.md', 'start_line': 19, 'end_line': 25, 'question': 'What infrastructure does an engine receive in exchange for keeping rows opaque?', 'anchor': 'Both serve the same three checkpoints under the same names and route identically; what differs\nis the arithmetic underneath and, therefore, the equivalence table each one owes.\n\nRows are whatever that engine needs; nothing outside it looks inside one. In exchange the engine\ngets the worker thread per checkpoint, cross-request batching, the queue cap, the warm-up and\n`/v1/systemone` for free. Expose a module-level `from_env()` that builds it from the\nenvironment, and `ARBITER_ENGINE=<package>` selects it (default `laya`).', 'stratum': 'documentation'}, {'id': 'new-0136-12', 'corpus': '0136', 'bundle': 2, 'path': 'integrations/generic/README.md', 'start_line': 10, 'end_line': 15, 'question': 'How can a generic MCP client select the server, authentication, checkpoint and timeout?', 'anchor': '| Variable | Default | What it does |\n|---|---|---|\n| `ARBITER_URL` | `http://localhost:8010` | where the arbiter server is |\n| `ARBITER_API_KEY` | unset | sent as `Authorization: Bearer …` when the server requires a key |\n| `ARBITER_MODEL` | `auto` | pin a checkpoint: `laya-english`, `laya-multilingual`, `laya-typed-decisions` |\n| `ARBITER_TIMEOUT` | `30` | seconds to wait for a response |', 'stratum': 'documentation'}, {'id': 'new-xerj-2026-11-08-13', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-common/src/hub.rs', 'start_line': 51, 'end_line': 58, 'question': 'How is the local hub root chosen when an override is empty or absent?', 'anchor': 'pub fn hub_root_from(\n    env: &dyn Fn(&str) -> Option<std::ffi::OsString>,\n) -> Option<std::path::PathBuf> {\n    if let Some(h) = env("XERJ_HUB_HOME").filter(|h| !h.is_empty()) {\n        return Some(std::path::PathBuf::from(h));\n    }\n    crate::home::home_dir_from(env).map(|home| home.join(".xerj").join("hub"))\n}', 'stratum': 'code'}, {'id': 'new-xerj-2026-11-08-14', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/build_catalogue.rs', 'start_line': 56, 'end_line': 61, 'question': 'How is catalogue refresh cadence derived from the refresh class?', 'anchor': 'fn cadence_days(refresh: &str) -> u32 {\n    match refresh {\n        "daily" => 1,\n        _ => 7,\n    }\n}', 'stratum': 'code'}, {'id': 'new-xerj-2026-11-08-15', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/build_catalogue.rs', 'start_line': 735, 'end_line': 740, 'question': 'How does extension stripping treat a leading dot in a component?', 'anchor': "fn strip_extension(comp: &str) -> &str {\n    match comp.rfind('.') {\n        Some(i) if i > 0 => &comp[..i],\n        _ => comp,\n    }\n}", 'stratum': 'code'}, {'id': 'new-xerj-2026-11-08-16', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/pack.rs', 'start_line': 244, 'end_line': 252, 'question': 'How are pack records serialized as JSON Lines with a trailing newline?', 'anchor': "fn to_jsonl<T: Serialize>(items: &[T]) -> Result<Vec<u8>> {\n    let mut out = Vec::new();\n    for item in items {\n        let line = serde_json::to_vec(item)?;\n        out.extend_from_slice(&line);\n        out.push(b'\\n');\n    }\n    Ok(out)\n}", 'stratum': 'code'}, {'id': 'new-xerj-2026-11-08-17', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/pack.rs', 'start_line': 603, 'end_line': 612, 'question': 'Which identifiers are admitted as symbol tokens in a pack?', 'anchor': 'fn is_symbol_token(tok: &str) -> bool {\n    if tok.is_empty() || tok.len() > 200 {\n        return false;\n    }\n    tok.split("::").flat_map(|p| p.split(\'.\')).all(|part| {\n        let mut chars = part.chars();\n        matches!(chars.next(), Some(c) if c.is_ascii_alphabetic() || c == \'_\')\n            && chars.all(|c| c.is_ascii_alphanumeric() || c == \'_\')\n    })\n}', 'stratum': 'code'}, {'id': 'new-xerj-2026-11-08-18', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/lockfile.rs', 'start_line': 98, 'end_line': 107, 'question': 'How is a project root found when walking ancestors finds no Git directory?', 'anchor': 'pub fn project_root(start: &Path) -> PathBuf {\n    let mut dir: Option<&Path> = Some(start);\n    while let Some(d) = dir {\n        if d.join(".git").exists() {\n            return d.to_path_buf();\n        }\n        dir = d.parent();\n    }\n    start.to_path_buf()\n}', 'stratum': 'code'}, {'id': 'new-xerj-2026-11-08-19', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/router.rs', 'start_line': 656, 'end_line': 671, 'question': 'How are identity query tokens normalized, filtered and deduplicated?', 'anchor': "fn identity_query_tokens(question: &str) -> Vec<String> {\n    let lower = question.to_ascii_lowercase();\n    let mut out = Vec::new();\n    let mut seen = HashSet::new();\n    for word in lower.split(|c: char| !(c.is_ascii_alphanumeric() || matches!(c, '_' | '-' | '.')))\n    {\n        let word = word.trim_matches(|c| c == '.' || c == '-');\n        if word.len() < IDENTITY_MIN_LEN || is_identity_stopword(word) {\n            continue;\n        }\n        if seen.insert(word.to_string()) {\n            out.push(word.to_string());\n        }\n    }\n    out\n}", 'stratum': 'code'}, {'id': 'new-xerj-2026-11-08-20', 'corpus': 'xerj-2026-11-08', 'bundle': 1, 'path': 'tools/xerj-code/hub/candidates/owner_overrides.py', 'start_line': 49, 'end_line': 60, 'question': 'How are missing fields and repeated corpora rejected while loading owner overrides?', 'anchor': 'def load_overrides(path: Path = OVERRIDES) -> list[dict]:\n    data = json.loads(path.read_text(encoding="utf-8"))\n    entries = data["overrides"]\n    seen = set()\n    for e in entries:\n        for key in ("corpus", "issue", "manifest", "ledger"):\n            if key not in e:\n                raise ValueError(f"override {e.get(\'corpus\')!r}: missing {key!r}")\n        if e["corpus"] in seen:\n            raise ValueError(f"override {e[\'corpus\']!r} listed twice")\n        seen.add(e["corpus"])\n    return entries', 'stratum': 'code'}, {'id': 'new-xerj-2026-11-08-21', 'corpus': 'xerj-2026-11-08', 'bundle': 1, 'path': 'tools/xerj-code/hub/CONTRIBUTING.md', 'start_line': 90, 'end_line': 94, 'question': 'How does subpath harvesting restrict which repository directories enter a corpus?', 'anchor': '**Subpath harvest:** a repo entry may set `"paths": ["data/osv"]` — relative directories\ninside that pin. `xerj corpus add --from` checks out only those directories, so a\nrepository that also contains reports or generated data does not become the corpus.\nOmit `paths` to harvest the whole pin. Absolute paths, `..`, and globs are refused\nhere and by the consumer gate. `go-vulndb` is the example: `data/osv` only.', 'stratum': 'documentation'}, {'id': 'new-xerj-2026-11-08-22', 'corpus': 'xerj-2026-11-08', 'bundle': 1, 'path': 'tools/xerj-code/hub/PROGRAM-100.md', 'start_line': 89, 'end_line': 96, 'question': 'How do corpus refresh classes govern updates and rewritten upstream history?', 'anchor': '| class | content | mechanism |\n|---|---|---|\n| `pinned` | specs, standards, papers, reference code at a release tag | index is stable; re-index on the 30-day clock; re-pin only when a new release matters to the domain |\n| `weekly` | curated packs whose upstream moves (advisory DBs, cheat sheets) | recipe re-run on a weekly timer, signed, dated Release asset like `rust-vulns` |\n| `daily` | feeds (KEV, OSV, GHSA) | the existing daily pack pipeline; a second feed joins it only if a consumer names a query it answers |\n\nA `pinned` corpus whose upstream rewrote history (force-push, deleted tag) is **withdrawn**\n(`status: withdrawn`), not silently re-pinned — the pin is the promise.', 'stratum': 'documentation'}, {'id': 'new-xerj-2026-11-08-23', 'corpus': 'xerj-2026-11-08', 'bundle': 2, 'path': 'README.md', 'start_line': 36, 'end_line': 40, 'question': 'How does c-ares describe its approach to parser safety and continuous validation?', 'anchor': 'c-ares has a strong focus on security, implementing safe parsers and data\nbuilders used throughout the code, thus avoiding many of the common pitfalls\nof other C libraries.  Through automated testing with our extensive testing\nframework, c-ares is constantly validated with a range of static and dynamic\nanalyzers, as well as being constantly fuzzed by [OSS Fuzz](https://github.com/google/oss-fuzz).', 'stratum': 'documentation'}, {'id': 'new-xerj-2026-11-08-24', 'corpus': 'xerj-2026-11-08', 'bundle': 3, 'path': 'README.md', 'start_line': 45, 'end_line': 58, 'question': 'Which research workflows save results and source provenance?', 'anchor': '| Workflow | What it does |\n| --- | --- |\n| `/deepresearch <topic>` | Planned investigation with parallel researchers and citation checks |\n| `/lit <topic or lab>` | Literature review: consensus, disagreements, open questions |\n| `/review <paper or draft>` | Critique with severity levels and a revision plan |\n| `/audit <paper>` | Paper claims compared with its public code |\n| `/replicate <paper>` | Replication plan; runs only after you choose an environment |\n| `/recipe <task>` | Ranked ML training recipes with datasets and code |\n| `/compare <topic>` | Source comparison matrix |\n| `/draft <topic>` | Paper-style draft from research findings |\n| `/autoresearch <idea>` | Bounded experiment loop against a benchmark |\n| `/summarize <source>` | Summary of a paper, repository, or PDF |\n\nResults are saved to `outputs/` (drafts to `papers/`). `/lit`, `/deepresearch`, and `/recipe` also write a provenance file listing the sources used and what was verified.', 'stratum': 'documentation'}]
_FROZEN_LABELS = copy.deepcopy(LABELS)


def _normal(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def _lines(text):
    return text.removesuffix('\n').split('\n') if text else []


def _identity(bundle, path):
    r = bundle['repository']
    return r['owner'] + '/' + r['repo'], r['commit'], path


def _bundles(root, corpus):
    try:
        bundles = json.loads((Path(root) / 'lab/bancada/insights' / corpus / 'exploration-bundles.json').read_text(encoding='utf-8'))
        if not bundles:
            raise ValueError('empty corpus')
        for bundle in bundles:
            for item in bundle['items']:
                digest = hashlib.sha256(item['content'].encode('utf-8')).hexdigest()
                if item['content_hash'].removeprefix('sha256:') != digest:
                    raise ValueError('source hash changed: ' + item['path'])
        return bundles
    except (OSError, KeyError, TypeError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError('missing or corrupt frozen corpus: ' + corpus) from exc


def _old_labels():
    spec = importlib.util.spec_from_file_location('old_new_target_labels', HERE.parent / 'text-splitter-pilot/evaluate.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.LABELS


def cases(repo_root):
    try:
        corpora = {c: _bundles(repo_root, c) for c in {l['corpus'] for l in LABELS}}
        out = []
        for label in LABELS:
            bundle = corpora[label['corpus']][label['bundle']]
            repository, commit, path = _identity(bundle, label['path'])
            out.append(dict(id=label['id'], corpus=label['corpus'], stratum=label['stratum'],
                request=dict(schema_version='1', question=label['question'], familiar_approaches=[], max_passages=8,
                    review_alternatives=False, algorithm_ideas=False, bundles=copy.deepcopy(corpora[label['corpus']])),
                targets=[dict(repository=repository, commit=commit, path=path, start_line=label['start_line'], end_line=label['end_line'])]))
        validate(out)
        return out
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError('invalid frozen target') from exc


def validate(cases):
    """Reject inadmissible inputs before any baseline or experimental execution."""
    try:
        if LABELS != _FROZEN_LABELS:
            raise ValueError('frozen labels changed')
        if len(cases) != 24 or len(LABELS) != 24:
            raise ValueError('expected 24 cases')
        if Counter(l['corpus'] for l in LABELS) != {'0136':12, 'xerj-2026-11-08':12}:
            raise ValueError('corpus quotas')
        if Counter(l['stratum'] for l in LABELS) != {'code':16, 'documentation':8}:
            raise ValueError('stratum quotas')
        corpora = {c: _bundles(ROOT, c) for c in {l['corpus'] for l in LABELS}}
        old = _old_labels()
        ids, questions, anchors, intervals = set(), set(), set(), []
        old_ids = {l['id'] for l in old}
        old_questions = {_normal(l['question']) for l in old}
        old_anchors = {l['anchor'] for l in old}
        for corpus in corpora:
            if any(sum(l['corpus'] == corpus and l['stratum'] == s for l in LABELS) < 3 for s in ('code','documentation')):
                raise ValueError('corpus strata')
        for label, case in zip(LABELS, cases):
            q, anchor = _normal(label['question']), label['anchor']
            if not q or not anchor.strip() or len(anchor.split()) < 2:
                raise ValueError('empty question or trivial anchor')
            if label['id'] in ids | old_ids or q in questions | old_questions or anchor in anchors | old_anchors:
                raise ValueError('duplicate or old target')
            ids.add(label['id']); questions.add(q); anchors.add(anchor)
            bundle = corpora[label['corpus']][label['bundle']]
            identity = _identity(bundle, label['path'])
            item = next((i for i in bundle['items'] if i['path'] == label['path']), None)
            if item is None or item['kind'] not in KINDS:
                raise ValueError('target absent or unreadable')
            text = item['content']
            if any(unicodedata.category(c) == 'Cc' and c not in '\n\r\t' for c in text):
                raise ValueError('unreadable source')
            start, end = label['start_line'], label['end_line']
            if type(start) is not int or type(end) is not int or not 1 <= start <= end <= min(1024,len(_lines(text))) or end-start+1 > 16:
                raise ValueError('target line cap')
            if '\n'.join(_lines(text)[start-1:end]) != anchor or len(anchor.encode('utf-8')) > 2048:
                raise ValueError('target anchor or byte cap')
            for ol in old:
                if _identity(corpora[ol['corpus']][ol['bundle']], ol['path']) == identity and start <= ol['end_line'] and ol['start_line'] <= end:
                    raise ValueError('old interval overlap')
            if any(key == identity and start <= e and s <= end for key,s,e in intervals):
                raise ValueError('new interval overlap')
            intervals.append((identity,start,end))
            expected_target = dict(zip(('repository','commit','path'), identity), start_line=start, end_line=end)
            expected_request = dict(schema_version='1', question=label['question'], familiar_approaches=[], max_passages=8,
                review_alternatives=False, algorithm_ideas=False, bundles=corpora[label['corpus']])
            expected = dict(id=label['id'], corpus=label['corpus'], stratum=label['stratum'], request=expected_request, targets=[expected_target])
            if case != expected:
                raise ValueError('case or immutable source differs from frozen input')
        if len({key for key,s,e in intervals}) < 12:
            raise ValueError('file identity quota')
    except (KeyError, IndexError, TypeError, UnicodeError, StopIteration) as exc:
        raise ValueError('invalid case or frozen label') from exc
    return None
