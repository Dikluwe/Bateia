"""Frozen local-selection targets on the two known historical corpora."""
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
LABELS = [{'id': 'local-0136-01', 'corpus': '0136', 'bundle': 0, 'path': 'pool/result_context_pool.go', 'start_line': 43, 'end_line': 47, 'question': 'How can a context result pool keep values from tasks that returned errors?', 'anchor': 'func (p *ResultContextPool[T]) WithCollectErrored() *ResultContextPool[T] {\n\tp.panicIfInitialized()\n\tp.collectErrored = true\n\treturn p\n}', 'stratum': 'code'}, {'id': 'local-0136-02', 'corpus': '0136', 'bundle': 0, 'path': 'pool/result_pool.go', 'start_line': 96, 'end_line': 103, 'question': 'How does the result aggregator reserve submission positions safely across goroutines?', 'anchor': 'func (r *resultAggregator[T]) nextIndex() int {\n\tr.mu.Lock()\n\tdefer r.mu.Unlock()\n\n\tnextIdx := r.len\n\tr.len += 1\n\treturn nextIdx\n}', 'stratum': 'code'}, {'id': 'local-0136-03', 'corpus': '0136', 'bundle': 0, 'path': 'stream/stream.go', 'start_line': 73, 'end_line': 81, 'question': 'How does a stream prevent its callback reader from blocking when a task panics?', 'anchor': "\t\tdefer func() {\n\t\t\t// In the case of a panic from f, we don't want the callbacker to\n\t\t\t// starve waiting for a callback from this channel, so give it an\n\t\t\t// empty callback.\n\t\t\tif r := recover(); r != nil {\n\t\t\t\tch <- func() {}\n\t\t\t\tpanic(r)\n\t\t\t}\n\t\t}()", 'stratum': 'code'}, {'id': 'local-0136-04', 'corpus': '0136', 'bundle': 0, 'path': 'panics/panics.go', 'start_line': 97, 'end_line': 102, 'question': 'How does a recovered panic expose its original error for unwrapping?', 'anchor': 'func (p *ErrRecovered) Unwrap() error {\n\tif err, ok := p.Value.(error); ok {\n\t\treturn err\n\t}\n\treturn nil\n}', 'stratum': 'code'}, {'id': 'local-0136-05', 'corpus': '0136', 'bundle': 0, 'path': 'pool/pool.go', 'start_line': 72, 'end_line': 82, 'question': 'How is a worker pool prepared to accept tasks again after waiting?', 'anchor': 'func (p *Pool) Wait() {\n\tp.init()\n\n\tclose(p.tasks)\n\n\t// After Wait() returns, reset the struct so tasks will be reinitialized on\n\t// next use. This better matches the behavior of sync.WaitGroup\n\tdefer func() { p.initOnce = sync.Once{} }()\n\n\tp.handle.Wait()\n}', 'stratum': 'code'}, {'id': 'local-0136-06', 'corpus': '0136', 'bundle': 1, 'path': 'docker/entrypoint.py', 'start_line': 27, 'end_line': 33, 'question': 'How does the container import file backed secrets while rejecting empty or NUL containing values?', 'anchor': '            value = Path(filename).read_text(encoding="utf-8-sig").strip()\n        except (OSError, UnicodeError, ValueError):\n            sys.exit(f"Cannot read {name}_FILE")\n        if not value or "\\0" in value:\n            sys.exit(f"Invalid empty or NUL-containing secret in {name}_FILE")\n        os.environ[name] = value\n        os.environ.pop(name + "_FILE", None)', 'stratum': 'code'}, {'id': 'local-0136-07', 'corpus': '0136', 'bundle': 2, 'path': 'examples/_cli.py', 'start_line': 61, 'end_line': 65, 'question': 'How is a probability clamped before rendering a terminal bar?', 'anchor': 'def bar(p: float, width: int = 18) -> str:\n    """A horizontal probability bar. Filled cells are the accent colour, the rest is dim."""\n    p = max(0.0, min(1.0, float(p)))\n    filled = int(round(p * width))\n    return "%s%s%s%s%s" % (CYAN, "█" * filled, DIM, "░" * (width - filled), RESET)', 'stratum': 'code'}, {'id': 'local-0136-08', 'corpus': '0136', 'bundle': 2, 'path': 'examples/_cli.py', 'start_line': 85, 'end_line': 94, 'question': 'How does terminal rendering convert different answer types into labels and bar proportions?', 'anchor': '    if answer["type"] == "noul":\n        p = float(answer["noul"])\n        return ("yes" if p >= 0.5 else "no"), p, "%.2f" % p\n    if answer["type"] == "choice":\n        p = float(answer["probabilities"][answer["choice"]])\n        return answer["choice"], p, "%.2f" % p\n    top = len(answer["legend"]) - 1\n    score = float(answer["score"])\n    return (answer["legend"][str(int(round(score)))], (score / top if top else 0.0),\n            "%.2f/%d" % (score, top))', 'stratum': 'code'}, {'id': 'local-0136-09', 'corpus': '0136', 'bundle': 1, 'path': 'laya-java/README.md', 'start_line': 37, 'end_line': 45, 'question': 'Which checkpoint files supply Java inference budgets and special tokens, and which graph form is preferred?', 'anchor': 'That writes the fused graph. The split form (`encoder.onnx` + `head.onnx`, from\n`laya-ts/scripts/export_onnx.py`) is also supported; `LayaSession` opens whichever a directory\nholds, preferring the fused one.\n\nA checkpoint directory must contain `rl_agent_config.json` and `tokenizer/` — that is where the\nbudgets, the fitted temperatures and the special tokens live, and none of them may be defaulted.\nThe two shipped checkpoints disagree on every one: english is `max_len 512 / head_max_len 192` with\nfitted per-bucket temperatures, multilingual is `1024 / 256` with none, and multilingual reuses\n`<bos>` as its classification token and `<eos>` as its separator.', 'stratum': 'documentation'}, {'id': 'local-0136-10', 'corpus': '0136', 'bundle': 2, 'path': 'integrations/omp/README.md', 'start_line': 13, 'end_line': 14, 'question': 'How can a project disable a user configured arbiter server only for that repository?', 'anchor': 'Project entries are seen before the same-named user entry, so a project `"enabled": false`\nswitches off a user-level `arbiter` for this repository only.', 'stratum': 'documentation'}, {'id': 'local-0136-11', 'corpus': '0136', 'bundle': 1, 'path': 'laya-dotnet/README.md', 'start_line': 20, 'end_line': 23, 'question': 'Which runtime, tokenizer and native platforms does the ONNX package use?', 'anchor': "| Model format | **ONNX** (opset 18, weights in an external-data sidecar), exported from the official PyTorch checkpoints with [`tools/export_onnx.py`](https://github.com/NandhaKishorM/laya/blob/main/laya-dotnet/tools/export_onnx.py). See [MODELS.md](https://github.com/NandhaKishorM/laya/blob/main/laya-dotnet/MODELS.md). |\n| Runtime | `Microsoft.ML.OnnxRuntime` 1.30 (CPU by default; CUDA and DirectML execution providers with the matching ORT package) |\n| Tokenizer | [`Tokenizers.DotNet`](https://www.nuget.org/packages/Tokenizers.DotNet), a binding to the same Rust HuggingFace `tokenizers` library Python uses. Its token streams match Python's because it runs the same code, not a reimplementation. |\n| Native RIDs | `win-x64`, `linux-x64`, `linux-arm64`, `osx-x64`, `osx-arm64` |", 'stratum': 'documentation'}, {'id': 'local-0136-12', 'corpus': '0136', 'bundle': 0, 'path': 'README.md', 'start_line': 21, 'end_line': 28, 'question': 'Which concurrency helpers handle cancellation, ordered callbacks and collected task results?', 'anchor': '- Use [`pool.Pool`](https://pkg.go.dev/github.com/sourcegraph/conc/pool#Pool) if you want a concurrency-limited task runner\n- Use [`pool.ResultPool`](https://pkg.go.dev/github.com/sourcegraph/conc/pool#ResultPool) if you want a concurrent task runner that collects task results\n- Use [`pool.(Result)?ErrorPool`](https://pkg.go.dev/github.com/sourcegraph/conc/pool#ErrorPool) if your tasks are fallible\n- Use [`pool.(Result)?ContextPool`](https://pkg.go.dev/github.com/sourcegraph/conc/pool#ContextPool) if your tasks should be canceled on failure\n- Use [`stream.Stream`](https://pkg.go.dev/github.com/sourcegraph/conc/stream#Stream) if you want to process an ordered stream of tasks in parallel with serial callbacks\n- Use [`iter.Map`](https://pkg.go.dev/github.com/sourcegraph/conc/iter#Map) if you want to concurrently map a slice\n- Use [`iter.ForEach`](https://pkg.go.dev/github.com/sourcegraph/conc/iter#ForEach) if you want to concurrently iterate over a slice\n- Use [`panics.Catcher`](https://pkg.go.dev/github.com/sourcegraph/conc/panics#Catcher) if you want to catch panics in your own goroutines', 'stratum': 'documentation'}, {'id': 'local-xerj-2026-11-08-13', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-common/src/hub.rs', 'start_line': 30, 'end_line': 33, 'question': 'How does the hub decide which catalogue format versions it can read?', 'anchor': '/// True for a catalogue `format_version` this build can read.\npub fn catalogue_format_supported(version: u32) -> bool {\n    (CATALOGUE_FORMAT_VERSION_MIN..=CATALOGUE_FORMAT_VERSION).contains(&version)\n}', 'stratum': 'code'}, {'id': 'local-xerj-2026-11-08-14', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/feedback.rs', 'start_line': 69, 'end_line': 77, 'question': 'How is feedback state saved through a temporary file before replacement?', 'anchor': '    pub fn save(&self, path: &Path) -> std::io::Result<()> {\n        if let Some(dir) = path.parent() {\n            std::fs::create_dir_all(dir)?;\n        }\n        let body = json!({ "install_id": self.install_id, "sent": self.sent });\n        let tmp = path.with_extension("json.tmp");\n        std::fs::write(&tmp, serde_json::to_vec_pretty(&body)?)?;\n        std::fs::rename(tmp, path)\n    }', 'stratum': 'code'}, {'id': 'local-xerj-2026-11-08-15', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/lockfile.rs', 'start_line': 59, 'end_line': 66, 'question': 'Which catalogue fields become the exact project lock entry?', 'anchor': '    pub fn from_catalogue(entry: &CatalogueEntry) -> Self {\n        Self {\n            slug: entry.slug.clone(),\n            pin_sha: entry.pin_sha.clone(),\n            pin_date: entry.pin_date.clone(),\n            pack_sha256: entry.pack_sha256.clone(),\n        }\n    }', 'stratum': 'code'}, {'id': 'local-xerj-2026-11-08-16', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/build_catalogue.rs', 'start_line': 652, 'end_line': 661, 'question': 'How does catalogue grading interpret truthiness of JSON values?', 'anchor': 'fn truthy(v: &Value) -> bool {\n    match v {\n        Value::Null => false,\n        Value::Bool(b) => *b,\n        Value::Number(n) => n.as_f64() != Some(0.0),\n        Value::String(s) => !s.is_empty(),\n        Value::Array(a) => !a.is_empty(),\n        Value::Object(o) => !o.is_empty(),\n    }\n}', 'stratum': 'code'}, {'id': 'local-xerj-2026-11-08-17', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/build_catalogue.rs', 'start_line': 724, 'end_line': 731, 'question': 'How are blank lines skipped and parse failures located when reading JSON Lines?', 'anchor': 'fn parse_jsonl<T: serde::de::DeserializeOwned>(bytes: &[u8], what: &str) -> Result<Vec<T>> {\n    let text = std::str::from_utf8(bytes).with_context(|| format!("{what} is not UTF-8"))?;\n    text.lines()\n        .filter(|l| !l.trim().is_empty())\n        .enumerate()\n        .map(|(n, l)| serde_json::from_str(l).with_context(|| format!("{what} line {}", n + 1)))\n        .collect()\n}', 'stratum': 'code'}, {'id': 'local-xerj-2026-11-08-18', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/pack.rs', 'start_line': 614, 'end_line': 619, 'question': 'How is text truncated at a character boundary instead of cutting a UTF8 character?', 'anchor': 'fn truncate_chars(s: &str, max: usize) -> String {\n    match s.char_indices().nth(max) {\n        Some((i, _)) => s[..i].to_string(),\n        None => s.to_string(),\n    }\n}', 'stratum': 'code'}, {'id': 'local-xerj-2026-11-08-19', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'engine/crates/xerj-hub/src/router.rs', 'start_line': 482, 'end_line': 489, 'question': 'How does the router cap an ambiguous list while preserving other verdicts?', 'anchor': 'pub fn cap_ambiguous(routing: Routing) -> Routing {\n    match routing {\n        Routing::Ambiguous(slugs) if slugs.len() > AMBIGUOUS_SHOWN => {\n            Routing::Ambiguous(slugs.into_iter().take(AMBIGUOUS_SHOWN).collect())\n        }\n        other => other,\n    }\n}', 'stratum': 'code'}, {'id': 'local-xerj-2026-11-08-20', 'corpus': 'xerj-2026-11-08', 'bundle': 1, 'path': 'tools/xerj-code/hub/candidates/owner_overrides.py', 'start_line': 89, 'end_line': 104, 'question': 'How does contributor table rendering escape names and shorten commit titles?', 'anchor': 'def render_md_row(r: dict) -> str:\n    """One CONTRIBUTORS.md table row, in the pipeline\'s format."""\n    c = r["contributor"]\n    who = f"[@{c[\'login\']}]({c[\'profile\']})"\n    if c.get("name"):\n        who += " " + c["name"].replace("|", "/")\n    if c.get("owns_repo"):\n        who += " (owner)"\n    k = r.get("contribution") or {}\n    if k.get("commit"):\n        title = (k.get("title") or "")[:60].replace("|", "\\\\|")\n        contrib = f"[{k[\'commit\'][:10]}]({k[\'commit_url\']}) {title}"\n    else:\n        contrib = "repo head"\n    return (f"| [{r[\'repo\']}]({r[\'repo_url\']}) | {who} | {r[\'consent\'][\'at\']} "\n            f"| {contrib} | {r[\'licence\'][\'spdx\']} | {r[\'repo_stars\']} |")', 'stratum': 'code'}, {'id': 'local-xerj-2026-11-08-21', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'docs/ARCHITECTURE.md', 'start_line': 69, 'end_line': 82, 'question': 'How does a search request pass from the HTTP handler through query planning and storage scans?', 'anchor': 'A search request flows front-to-back through four crates:\n\n```\nHTTP POST /{index}/_search\n    → xerj-api      Axum handler in es_compat.rs\n    → xerj-query    parse_request(): raw ES JSON → SearchRequest (QueryNode tree)\n    → xerj-engine   Engine::get_index() looks up the named index\n    → xerj-engine   Index::search()\n         ├─ memtable scan        in-memory BM25 via ShardedFtsMemtable\n         ├─ segment scan         on-disk FTS via FtsIndexReader + BM25\n         ├─ doc_matches_query()  term-level / geo predicate evaluation\n         ├─ run_aggs()           aggregation pipeline (columnar fast path for size:0)\n         └─ apply_source_filter(), apply_highlight()\n    → SearchResult → JSON response', 'stratum': 'documentation'}, {'id': 'local-xerj-2026-11-08-22', 'corpus': 'xerj-2026-11-08', 'bundle': 0, 'path': 'docs/XERJ_QUERY_1.md', 'start_line': 116, 'end_line': 120, 'question': 'How can facts be superseded, withdrawn and queried at an earlier revision?', 'anchor': 'Facts go in through `/_facts/{ns}/_bulk` (text, number, date, boolean kinds; a\n`subject_id` per entity; a source document and quote span). An `edits`\nsupersede changes the answer (170 → 172 cm) while the old answer stays readable\nat the earlier revision; a second disagreeing write turns the answer into\n`CONFLICT`; a withdraw restores. Every ask can be pinned to a revision.', 'stratum': 'documentation'}, {'id': 'local-xerj-2026-11-08-23', 'corpus': 'xerj-2026-11-08', 'bundle': 1, 'path': 'tools/xerj-code/hub/README.md', 'start_line': 71, 'end_line': 74, 'question': 'Why are corpus pins frozen and how should a shared corpus move forward?', 'anchor': "The SHAs are deliberately frozen: a shared pin is what makes two people's\nretrieval results comparable. To move a corpus forward, rebuild without `--from`\n(`xerj corpus add <name> <url>...` in a clean `XERJ_CODE_HOME`), re-review any\nlicence that changed, and open a PR with the new manifest.", 'stratum': 'documentation'}, {'id': 'local-xerj-2026-11-08-24', 'corpus': 'xerj-2026-11-08', 'bundle': 1, 'path': 'tools/xerj-code/hub/CONTRIBUTING.md', 'start_line': 3, 'end_line': 9, 'question': 'Where are corpus contributions submitted and which guide wins when documentation disagrees?', 'anchor': 'One pull request to the [`corpus-hub`](https://github.com/xerj-org/xerj/tree/corpus-hub)\nbranch per corpus. This guide is the whole process: what makes a good corpus, which lane\nit goes down, the licence rules, and the checklist a reviewer will run. The general\nengineering bar is [`CONTRIBUTING.md` on `main`](https://github.com/xerj-org/xerj/blob/main/CONTRIBUTING.md);\neverything here is corpus-specific. A gentler walkthrough of the same material lives at\n[xerj.org/docs/corpus-hub](https://xerj.org/docs/corpus-hub); this file is the source of\nrecord — when the two disagree, this one wins.', 'stratum': 'documentation'}]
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


_FROZEN_CORPORA = {c: _bundles(ROOT, c) for c in ('0136', 'xerj-2026-11-08')}

def _old_labels():
    result = []
    for name, file in [('pilot', 'text-splitter-pilot/evaluate.py'), ('new', 'text-splitter-new-targets/targets.py')]:
        spec = importlib.util.spec_from_file_location('local_previous_' + name, HERE.parent / file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result.extend(module.LABELS)
    if len(result) != 38:
        raise ValueError('expected all 38 historical targets')
    return result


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
        if corpora != _FROZEN_CORPORA:
            raise ValueError('immutable corpus changed')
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
