"""Guided CLI experiment; selection and Go location belong exclusively to Bateia.

Run once per output directory. Historical artifacts are read-only inputs.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
PROTOCOL = ROOT / '00_nucleo/experimentos/testar-fatia-offline-checkpoint-fila-2026-11-16.md'
PENDING = ROOT / 'lab/bancada/insights/directed-continuation-pending/measurement.json'
CLOSURE = ROOT / 'lab/bancada/insights/checkpoint-context-closure/measurement.json'
SCHEMA = ROOT / 'lab/bancada/insights/directed-context-offline-spec/schema.json'
CP = '01_core/usecase/evidence_checkpoint.go'
QUEUE = '03_infra/runworker/local_queue.go'
ANCHOR = 'actual, err := reader.ArtifactSHA256(artifact.Path)'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def c1(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).replace('\u2028', '\\u2028').replace('\u2029', '\\u2029').encode()


def seal(prefix, value):
    return prefix + sha(c1(value))


def no_duplicate_keys(pairs):
    obj = {}
    for key, value in pairs:
        assert key not in obj, ('duplicate output key', key)
        obj[key] = value
    return obj


def missing_ranges(scope, excerpts):
    covered = {line for x in excerpts if x['path'] == scope['path']
               for line in range(x['start_line'], x['end_line'] + 1)}
    result = []
    for line in range(scope['start_line'], scope['end_line'] + 1):
        if line not in covered:
            if result and result[-1]['end_line'] == line - 1:
                result[-1]['end_line'] = line
            else:
                result.append({'start_line': line, 'end_line': line})
    return result


def audit(request, report, raw):
    """Check delivered evidence and accounting; do not reimplement the selector."""
    assert report['semantic_state'] == 'NOT_ASSESSED'
    assert report['effect_state'] == 'UNVERIFIED'
    assert len(raw) <= 1 << 20
    context = report['context']
    header = context['header']
    sources = {x['path']: x for x in request['source']['files']}
    expected_manifest = sorted([{'path': x['path'], 'content_sha256': sha(x['content'].encode()),
                                 'size_bytes': len(x['content'].encode())} for x in sources.values()], key=lambda x: x['path'])
    assert header['source_manifest'] == expected_manifest
    assert header['source_id'] == seal('dsource_', {'repository': request['source']['repository'], 'source_manifest': expected_manifest})
    assert header['session_limits'] == request['session_limits']
    assert header['root_question'] == request['intent']['question']
    previous = request['previous']
    parent = previous['id'] if previous else None
    assert report['previous_context_id'] == parent
    expected_request = {'header': header, 'previous_context_id': parent, 'operation': request['operation'],
                        'intent': request['intent'], 'targets': request['targets'], 'budget': request['budget']}
    assert report['request_sha256'] == sha(c1(expected_request))
    if previous:
        assert context['header'] == previous['header']
        if report['round_index'] is None:
            assert context == previous
            assert report['execution_state'] == 'LIMIT_REACHED'
        else:
            assert context['rounds'][:-1] == previous['rounds']
    else:
        supplied = request['seed']
        imported = header['seed']
        if supplied:
            assert imported['origin'] == supplied['origin']
            assert [{k: x[k] for k in supplied['excerpts'][i]} for i, x in enumerate(imported['excerpts'])] == supplied['excerpts']
            assert [{k: x[k] for k in supplied['scopes'][i]} for i, x in enumerate(imported['scopes'])] == supplied['scopes']
            assert all(s['method'] == 'SUPPLIED_RANGE' for s in imported['scopes'])
    scopes = list(header['seed']['scopes']) if header['seed'] else []
    excerpts = list(header['seed']['excerpts']) if header['seed'] else []
    prior_id = None
    for i, round_ in enumerate(context['rounds']):
        assert round_['index'] == i + 1 and round_['parent_context_id'] == prior_id
        before_bytes = sum(len(x['text'].encode()) for x in excerpts)
        scopes.extend(round_['scopes_added'])
        excerpts.extend(round_['excerpts_added'])
        total_bytes = sum(len(x['text'].encode()) for x in excerpts)
        expected_usage = {'new_excerpt_bytes': total_bytes - before_bytes, 'total_excerpt_bytes': total_bytes,
                          'new_excerpts': len(round_['excerpts_added']), 'total_excerpts': len(excerpts),
                          'new_scopes': len(round_['scopes_added']), 'total_scopes': len(scopes)}
        assert round_['usage'] == expected_usage
        assert expected_usage['new_excerpt_bytes'] <= round_['budget']['additional_bytes']
        assert expected_usage['new_excerpts'] <= round_['budget']['new_excerpts']
        limits = header['session_limits']
        assert total_bytes <= limits['total_bytes'] and len(excerpts) <= limits['total_excerpts']
        assert len(scopes) <= limits['total_scopes'] and i + 1 <= limits['rounds']
        prior_id = seal('dctx_', {'schema_version': context['schema_version'], 'header': header, 'rounds': context['rounds'][:i + 1]})
    assert prior_id == context['id'] and len(c1(context)) <= 256 << 10
    assert len({s['id'] for s in scopes}) == len(scopes)
    occupied = set()
    for s in scopes:
        assert s['content_sha256'] == sources[s['path']]['content_sha256']
        preimage = {k: v for k, v in s.items() if k != 'id'}
        assert s['id'] == seal('dscope_', {'source_id': header['source_id'], **preimage})
    for x in excerpts:
        file = sources[x['path']]
        assert sha(file['content'].encode()) == file['content_sha256'] == x['content_sha256']
        lines = file['content'].splitlines(keepends=True)
        assert x['text'] == ''.join(lines[x['start_line'] - 1:x['end_line']])
        assert any(s['path'] == x['path'] and s['start_line'] <= x['start_line'] <= x['end_line'] <= s['end_line'] for s in scopes)
        preimage = {k: x[k] for k in ('path', 'content_sha256', 'start_line', 'end_line')}
        assert x['id'] == seal('dex_', {'source_id': header['source_id'], **preimage})
        for line in range(x['start_line'], x['end_line'] + 1):
            pos = (x['path'], line)
            assert pos not in occupied
            occupied.add(pos)
    expected_coverage = []
    for s in scopes:
        gaps = missing_ranges(s, excerpts)
        expected_coverage.append({'scope_id': s['id'], 'state': 'PARTIAL' if gaps else 'COMPLETE', 'missing': gaps})
    assert report['scope_coverage'] == expected_coverage
    usage = context['rounds'][-1]['usage'].copy()
    if report['round_index'] is None:
        usage.update(new_excerpt_bytes=0, new_excerpts=0, new_scopes=0)
    else:
        round_ = context['rounds'][-1]
        assert report['round_index'] == round_['index']
        assert report['target_results'] == round_['target_results']
        assert report['execution_state'] == round_['execution_state'] and report['stop_reason'] == round_['stop_reason']
    assert all(report['costs'][k] == v for k, v in usage.items())
    assert report['costs']['new_excerpt_bytes'] <= request['budget']['additional_bytes']
    assert report['costs']['parse_bytes'] <= request['budget']['parse_bytes']
    assert report['costs']['ast_nodes'] <= request['budget']['ast_nodes']
    assert report['costs']['source_bytes_validated'] == sum(len(x['content'].encode()) for x in sources.values())
    return scopes, excerpts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--binary', default='/tmp/bateia-offline-checkpoint-queue')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    out = args.output.resolve() if args.output else HERE
    if args.output:
        out.mkdir(parents=True, exist_ok=False)
    assert not (out / 'measurement.json').exists() and not list(out.glob('*-report.json')), 'Use a fresh output directory.'
    def save(name, value):
        with (out / name).open('x') as file:
            json.dump(value, file, ensure_ascii=False, indent=2)
            file.write('\n')
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    owner, repo = 'Antigravity', 'Bateia'
    remote = subprocess.run(['git', 'remote', 'get-url', 'origin'], cwd=ROOT, capture_output=True, text=True)
    if remote.returncode == 0:
        url = remote.stdout.strip()
        path = urlsplit(url).path if '://' in url else url.split(':', 1)[-1]
        parts = path.removesuffix('.git').strip('/').split('/')
        if len(parts) >= 2:
            owner, repo = parts[-2:]
    files = {}
    for path in (CP, QUEUE):
        raw = subprocess.check_output(['git', 'show', head + ':' + path], cwd=ROOT)
        files[path] = {'path': path, 'content': raw.decode(), 'content_sha256': sha(raw)}
    historical = json.loads(PENDING.read_text())['cases']
    checkpoint = next(x['result'] for x in historical if x['case'] == 'checkpoint-read-order')
    queue = next(x['result'] for x in historical if x['case'] == 'queue-cancellation')
    closure = json.loads(CLOSURE.read_text())['result']
    assert files[CP]['content_sha256'] == checkpoint['sha256'] == closure['sha256']
    assert files[QUEUE]['content_sha256'] == queue['sha256']
    save('plan.json', {
        'checkpoint': {'seed_excerpts': 11, 'seed_bytes': 2144, 'rounds': [
            {'operation': 'start-symbol', 'additional_bytes': 1}, {'operation': 'relative-after', 'additional_bytes': 512},
            {'operation': 'relative-before-negative-control', 'additional_bytes': 3}, {'operation': 'relative-before', 'additional_bytes': 512},
            {'operation': 'round-cap-negative-control', 'additional_bytes': 512}]},
        'queue': {'seed_excerpts': 1, 'seed_bytes': 326, 'rounds': [
            {'operation': 'start-Cancel', 'additional_bytes': 1}, {'operation': 'extend-Reserve-worker', 'additional_bytes': 512},
            {'operation': 'read-worker-negative-control', 'additional_bytes': 512}, {'operation': 'read-worker', 'additional_bytes': 768}]},
        'queue-session-cap-control': {'total_bytes': 1024, 'extend_additional_bytes': 2048},
        'closed-context-controls': {'checkpoint_excerpts': 17, 'queue_excerpts': 3, 'additional_bytes': 1},
        'policy': 'Budgets frozen before CLI calls; no automatic retries or product edits.'})
    frozen = [PROTOCOL, Path(__file__).resolve(), out / 'plan.json', PENDING, CLOSURE, SCHEMA, Path(args.binary).resolve()]
    fingerprints = [{'path': str(p), 'sha256': sha(p.read_bytes())} for p in frozen]
    save('exante-sha256.json', fingerprints)
    validator = Draft202012Validator(json.loads(SCHEMA.read_text()))
    Draft202012Validator.check_schema(validator.schema)
    results = []
    def invoke(label, request, assessment):
        validator.validate(request)
        save(label + '-request.json', request)
        run = subprocess.run([args.binary, 'idea', 'insights', 'deepen', '--input', str(out / (label + '-request.json'))],
                             cwd=ROOT, capture_output=True, timeout=30)
        assert run.returncode == 0, (label, run.stderr.decode())
        report = json.loads(run.stdout, object_pairs_hook=no_duplicate_keys)
        validator.validate(report)
        scopes, excerpts = audit(request, report, run.stdout)
        with (out / (label + '-report.json')).open('xb') as file:
            file.write(run.stdout)
        row = {'case': label, 'operation': request['operation'], 'additional_limit': request['budget']['additional_bytes'],
               'new_bytes': report['costs']['new_excerpt_bytes'], 'total_bytes': report['costs']['total_excerpt_bytes'],
               'total_excerpts': report['costs']['total_excerpts'], 'execution_state': report['execution_state'],
               'stop_reason': report['stop_reason'], 'round_index': report['round_index'],
               'added': [{k: x[k] for k in ('path', 'start_line', 'end_line')} for x in (report['context']['rounds'][-1]['excerpts_added'] if report['round_index'] else [])],
               'costs': report['costs'], 'coverage': report['scope_coverage'], 'assessment': assessment,
               'prefix_payload_and_accounting_audited': True, 'context_id': report['context']['id']}
        results.append(row)
        print(json.dumps({k: row[k] for k in ('case', 'additional_limit', 'new_bytes', 'total_bytes', 'execution_state', 'stop_reason')}), flush=True)
        return report
    def seed(path, ranges, excerpts, reference):
        supplied = {'origin': {'label': 'Historical context supplied explicitly', 'reference': reference},
                    'scopes': [{'path': path, 'start_line': s['start'], 'end_line': s['end']} for s in ranges],
                    'excerpts': [{'path': path, 'content_sha256': files[path]['content_sha256'],
                                  'start_line': x['start'], 'end_line': x['end'], 'text': x['text'], 'origin_id': None} for x in excerpts]}
        for x in supplied['excerpts']:
            assert x['text'] == ''.join(files[path]['content'].splitlines(keepends=True)[x['start_line'] - 1:x['end_line']])
        return supplied
    def request(path, supplied, question, targets, total_bytes, max_excerpts, rounds):
        return {'schema_version': 'insight-directed-request-v1', 'policy_id': 'offline-go-whole-gaps-v1', 'operation': 'start',
                'intent': {'question': question, 'focus_question': 'Locate the declared units while retaining every supplied excerpt.',
                           'gap': 'The supplied context may omit required regions or related methods.',
                           'completion_condition': 'Locate only the explicitly named units and report remaining omissions.'},
                'source': {'repository': {'owner': owner, 'repo': repo, 'commit': head}, 'files': [files[path]]},
                'seed': supplied, 'previous': None, 'session_limits': {'total_bytes': total_bytes,
                    'total_excerpts': max_excerpts, 'total_scopes': 8, 'rounds': rounds}, 'targets': targets,
                'budget': {'additional_bytes': 1, 'new_excerpts': 4, 'parse_bytes': 65536, 'ast_nodes': 10000}}
    def symbol(path, name, receiver=None):
        return {'kind': 'symbol', 'path': path, 'name': name, 'receiver': receiver}
    def next_request(prior_request, prior_report, operation, targets, budget, focus, gap, condition, max_new=4):
        value = copy.deepcopy(prior_request)
        value.update(operation=operation, seed=None, previous=prior_report['context'], targets=targets)
        value['budget'].update(additional_bytes=budget, new_excerpts=max_new)
        value['intent'].update(focus_question=focus, gap=gap, completion_condition=condition)
        return value
    cp_question = 'How does EvaluateEvidenceCheckpoint reject causal changes before reading only the required artifacts and returning the first impediment?'
    cp_seed = seed(CP, checkpoint['scope_before'], checkpoint['retained'], 'lab/bancada/insights/directed-continuation-pending/measurement.json#/cases/0/result/retained')
    assert len(cp_seed['excerpts']) == 11 and sum(len(x['text'].encode()) for x in cp_seed['excerpts']) == 2144
    cp_start = request(CP, cp_seed, cp_question, [symbol(CP, 'EvaluateEvidenceCheckpoint')], 6144, 32, 4)
    cp1 = invoke('cp-01-import-locate', cp_start, 'INSUFFICIENT: the caller-provided context still omits both error paths and the preceding filter.')
    assert cp1['costs']['new_excerpt_bytes'] == 0
    scope_id = cp1['context']['rounds'][0]['scopes_added'][0]['id']
    anchor = next(x for x in cp1['context']['header']['seed']['excerpts'] if ANCHOR in x['text'])
    relative = {'kind': 'relative', 'scope_id': scope_id, 'anchor_excerpt_id': anchor['id'], 'anchor_text': ANCHOR, 'anchor_line': None, 'side': 'after'}
    cp_after = next_request(cp_start, cp1, 'read', [relative], 512, 'Read only omitted intervals after the retained reader call.',
                            'Read error, hash mismatch and missing-artifact returns have not all been delivered.',
                            'Deliver the omitted suffix only; do not fill earlier omissions.')
    cp2 = invoke('cp-02-after', cp_after, 'SUFFICIENT for the after-call subquestion; INSUFFICIENT for the full question because the preceding filter is still omitted.')
    assert cp2['costs']['new_excerpt_bytes'] == 441 and cp2['costs']['total_excerpts'] == 14
    relative['side'] = 'before'
    cp_tiny = next_request(cp_after, cp2, 'read', [relative], 3, 'Negative control: attempt before-reading under a three-byte payload cap.',
                           'The preceding filter remains absent; no whole missing interval may fit.', 'Stop this call without splitting intervals or relaxing the budget.')
    cp3 = invoke('cp-03-before-too-small', cp_tiny, 'STOP_CALL: zero progress under the declared budget; full question remains unanswered.')
    assert cp3['costs']['new_excerpt_bytes'] == 0 and cp3['stop_reason'] == 'ADDITIONAL_BYTE_LIMIT'
    cp_before = next_request(cp_tiny, cp3, 'read', [relative], 512, 'Run the separately authorized before-reading call with its own budget.',
                             'The iteration and filter before the retained reader call are still omitted.',
                             'Deliver only missing intervals before the anchor and preserve the zero-delta round.')
    cp4 = invoke('cp-04-before-enough', cp_before, 'SUFFICIENT for the local static policy question; no claim about universal correctness or evidence strength.')
    assert cp4['costs']['new_excerpt_bytes'] == 136 and cp4['costs']['total_excerpts'] == 17
    assert all(x['state'] == 'COMPLETE' for x in cp4['scope_coverage'])
    cp_cap = next_request(cp_before, cp4, 'read', [{'kind': 'scope', 'scope_id': scope_id}], 512,
                          'Negative control: check the exhausted round limit.', 'No further research is needed; test immutable session limits only.',
                          'Return the previous context unchanged without appending a frame.')
    cp5 = invoke('cp-05-round-cap', cp_cap, 'STOP_SESSION: the four-round session is exhausted; this is a terminal control, not additional research.')
    assert cp5['round_index'] is None and cp5['context'] == cp4['context'] and cp5['stop_reason'] == 'SESSION_ROUND_LIMIT'
    q_question = 'When is capacity released after Cancel, and does Cancel wait for a running handler to finish?'
    q_seed = seed(QUEUE, queue['scope_before'], queue['retained'], 'lab/bancada/insights/directed-continuation-pending/measurement.json#/cases/1/result/retained')
    assert len(q_seed['excerpts']) == 1 and len(q_seed['excerpts'][0]['text'].encode()) == 326
    q_start = request(QUEUE, q_seed, q_question, [symbol(QUEUE, 'Cancel', '*LocalQueue')], 2048, 16, 4)
    q1 = invoke('queue-01-import-cancel', q_start, 'INSUFFICIENT: Cancel alone does not establish capacity accounting and worker cleanup.')
    extension = [symbol(QUEUE, 'Reserve', '*LocalQueue'), symbol(QUEUE, 'worker', '*LocalQueue')]
    q_extend = next_request(q_start, q1, 'extend', extension, 512, 'Explicitly extend scope to Reserve and worker, in that order.',
                            'Capacity admission and cleanup are not both delivered.', 'Share one budget and report any unit that does not fit.', 2)
    q2 = invoke('queue-02-extend-limited', q_extend, 'INSUFFICIENT: Reserve is delivered; worker is located but its whole missing unit does not fit the remaining budget.')
    assert q2['costs']['new_excerpt_bytes'] == 381 and q2['target_results'][1]['status'] == 'PARTIAL'
    worker_id = q2['target_results'][1]['scope_id']
    q_tiny = next_request(q_extend, q2, 'read', [{'kind': 'scope', 'scope_id': worker_id}], 512,
                          'Negative control: read worker under a budget smaller than its whole missing interval.', 'The worker body remains missing.',
                          'Stop this call without partial lexical selection or automatic retry.', 1)
    q3 = invoke('queue-03-worker-too-small', q_tiny, 'STOP_CALL: worker needs a 529-byte whole interval; 512 bytes cannot deliver it. Keep Cancel and Reserve.')
    assert q3['costs']['new_excerpt_bytes'] == 0 and q3['stop_reason'] == 'ADDITIONAL_BYTE_LIMIT'
    q_read = next_request(q_tiny, q3, 'read', [{'kind': 'scope', 'scope_id': worker_id}], 768,
                          'Run the separately planned worker read with its own budget.', 'The missing body controls removal of queued and running entries.',
                          'Deliver only the remaining worker interval and retain every earlier round.', 1)
    q4 = invoke('queue-04-worker-enough', q_read, 'SUFFICIENT for the local code-flow question; handler cooperation and scheduling latency require behavioral experiments.')
    assert q4['costs']['new_excerpt_bytes'] == 529 and q4['costs']['total_excerpt_bytes'] == 1236
    assert all(x['state'] == 'COMPLETE' for x in q4['scope_coverage'])
    limited_start = request(QUEUE, q_seed, q_question, [symbol(QUEUE, 'Cancel', '*LocalQueue')], 1024, 16, 2)
    limited1 = invoke('queue-cap-01-import-cancel', limited_start, 'A separate session starts with an immutable 1024-byte total cap; no limit was changed in the successful chain.')
    limited_extend = next_request(limited_start, limited1, 'extend', extension, 2048,
                                  'Negative control: respect the session cap despite a larger per-round budget.',
                                  'Only 698 bytes of the total cap remain before extension.', 'Preserve partial progress and stop at the accumulated cap.', 2)
    limited2 = invoke('queue-cap-02-stop', limited_extend, 'STOP_SESSION: Cancel plus Reserve use 707 bytes; worker needs 529 but only 317 total bytes remain. Do not raise the session limit.')
    assert limited2['execution_state'] == 'LIMIT_REACHED' and limited2['stop_reason'] == 'SESSION_BYTE_LIMIT'
    assert limited2['costs']['new_excerpt_bytes'] == 381 and limited2['costs']['total_excerpt_bytes'] == 707
    full_cp_seed = seed(CP, closure['scope'], closure['combined'], 'lab/bancada/insights/checkpoint-context-closure/measurement.json#/result/combined')
    full_cp = request(CP, full_cp_seed, cp_question, [symbol(CP, 'EvaluateEvidenceCheckpoint')], 6144, 32, 2)
    cp_closed = invoke('closed-cp-no-recharge', full_cp, 'SUFFICIENT existing context: all 17 historical excerpts retained with zero additional payload.')
    assert cp_closed['costs']['new_excerpt_bytes'] == 0 and cp_closed['costs']['total_excerpt_bytes'] == 2721 and cp_closed['costs']['total_excerpts'] == 17
    full_q_seed = seed(QUEUE, queue['scope_after'], queue['combined'], 'lab/bancada/insights/directed-continuation-pending/measurement.json#/cases/1/result/combined')
    full_q = request(QUEUE, full_q_seed, q_question, [symbol(QUEUE, n, '*LocalQueue') for n in ('Cancel', 'Reserve', 'worker')], 6144, 32, 2)
    q_closed = invoke('closed-queue-no-recharge', full_q, 'SUFFICIENT existing context: all three historical definitions retained with zero additional payload.')
    assert q_closed['costs']['new_excerpt_bytes'] == 0 and q_closed['costs']['total_excerpt_bytes'] == 1236 and q_closed['costs']['total_excerpts'] == 3
    assert all(sha(Path(x['path']).read_bytes()) == x['sha256'] for x in fingerprints)
    save('measurement.json', {'schema': 'offline-checkpoint-queue-experiment-v1', 'commit': head,
                              'source_origin': 'git show immutable commit; historical points explicitly imported as supplied seed',
                              'calls_audited': len(results), 'results': results, 'exante_fingerprints_unchanged': True,
                              'product_modified': False, 'source_or_model_network_requests': 0,
                              'limitations': 'Known guided cases; one author; sufficiency judged externally for narrow static questions. No holdout, latency measurement, or proof of universal concurrent behavior.'})


if __name__ == '__main__':
    main()
