"""Offline Lab experiment. No imports, writes or changes to productive components."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BUDGETS = (2048, 4096, 12288)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def request(content, **kw):
    return dict(path='control.go', content=content, sha256=digest(content), mode='symbol',
                symbol='Next', ranges=[], question='How does Next return work?',
                question_terms=['next', 'return', 'work'], budget=2048, **kw)


def call(locator, req):
    run = subprocess.run([locator], input=json.dumps(req).encode(), capture_output=True, check=True)
    return json.loads(run.stdout)


def omitted(scope, excerpts):
    covered = {i for e in excerpts for i in range(e['start'], e['end'] + 1)}
    spans = []
    for s in scope:
        start = None
        for i in range(s['start'], s['end'] + 1):
            if i not in covered and start is None:
                start = i
            if i in covered and start is not None:
                spans.append(dict(start=start, end=i-1))
                start = None
        if start is not None:
            spans.append(dict(start=start, end=s['end']))
    return spans


def validate(req, out):
    lines = req['content'].splitlines(keepends=True)
    assert out['sha256'] == digest(req['content']) == req['sha256']
    assert out['examined_bytes'] == len(req['content'].encode()) <= 256 * 1024
    assert len(out['excerpts']) <= 8
    assert out['scope']
    for s in out['scope']:
        assert 1 <= s['start'] <= s['end'] <= len(lines)
    for index, e in enumerate(out['excerpts']):
        assert 1 <= e['start'] <= e['end'] <= len(lines)
        assert any(s['start'] <= e['start'] <= e['end'] <= s['end'] for s in out['scope'])
        assert e['text'] == ''.join(lines[e['start']-1:e['end']])
        assert all(e['start'] > p['end'] or p['start'] > e['end'] for p in out['excerpts'][:index])
    total = sum(len(e['text'].encode()) for e in out['excerpts'])
    assert out['excerpt_bytes'] == total <= req['budget']
    expected = omitted(out['scope'], out['excerpts'])
    assert out['omitted'] == expected
    if out['status'] == 'COMPLETE':
        assert not expected
    else:
        assert out['status'] in ('PARTIAL', 'BUDGET_EXCEEDED') and expected


def controls(locator):
    checks = []
    small = 'package p\nfunc Next() int {\n return 1\n}\n'
    r = request(small)
    o = call(locator, r)
    validate(r, o)
    assert o['status'] == 'COMPLETE' and o['scope'] == [dict(start=2, end=4)]
    checks.append('exact small function bounds')
    for name, value in [('CRLF Unicode', small.replace('return 1', '/*ação*/ return 1').replace('\n', '\r\n'))]:
        q = request(value)
        v = call(locator, q)
        validate(q, v)
        assert v['status'] == 'COMPLETE'
        checks.append(name)
    bad = []
    q = copy.deepcopy(r); q['symbol'] = 'Missing'; bad.append(('missing symbol', q, 'NOT_FOUND'))
    q = request('package p\ntype A int\ntype B int\nfunc(A) Next(){}\nfunc(B) Next(){}\n')
    bad.append(('ambiguous methods', q, 'AMBIGUOUS'))
    q = request('package p\nfunc Next( {'); bad.append(('invalid Go', q, 'PARSE_ERROR'))
    q = copy.deepcopy(r); q['path'] = 'code.py'; bad.append(('unsupported language', q, 'UNSUPPORTED'))
    q = copy.deepcopy(r); q['sha256'] = '0'*64; bad.append(('tampered hash', q, 'INTEGRITY_ERROR'))
    q = copy.deepcopy(r); q['budget'] = 0; bad.append(('zero budget', q, 'INVALID_INPUT'))
    q = copy.deepcopy(r); q['mode'] = 'range'; q['ranges'] = [dict(start=0, end=4)]
    bad.append(('invalid range', q, 'INVALID_INPUT'))
    q = copy.deepcopy(r); q['mode'] = 'range'; q['ranges'] = [dict(start=2, end=4)]; q['budget'] = 1
    bad.append(('oracle exceeds budget', q, 'BUDGET_EXCEEDED'))
    for name, q, status in bad:
        v = call(locator, q)
        assert v['status'] == status and not v['excerpts'], (name, v)
        if status == 'AMBIGUOUS':
            assert len(v['candidates']) == 2
        checks.append(name)
    invalid = subprocess.run([locator], input=b'{"content":"\xff"}', capture_output=True)
    assert invalid.returncode != 0 and not invalid.stdout
    checks.append('raw invalid UTF8')
    huge = 'package p\nfunc Next() {\n' + ' println("generic work work work")\n'*120 + ' println("specific condition")\n}\n'
    q = request(huge); q['budget'] = 128
    v = call(locator, q); validate(q, v)
    assert v['status'] == 'PARTIAL'
    # The wanted line has no query terms; complete symbol location does not imply coverage.
    assert not any(e['start'] <= 123 <= e['end'] for e in v['excerpts'])
    checks.append('large symbol with lexically mismatched evidence remains omitted')
    q = request('package p\nfunc Next(){println("'+'x'*2200+'")}\n'); q['budget'] = 64
    v = call(locator, q); validate(q, v)
    assert v['status'] == 'PARTIAL' and not v['excerpts']
    checks.append('oversized line never sliced')
    valid = call(locator, r)
    for name in ['literal', 'counter', 'complete', 'omission']:
        v = copy.deepcopy(valid)
        if name == 'literal': v['excerpts'][0]['text'] = 'fabricated'
        if name == 'counter': v['excerpt_bytes'] += 1
        if name == 'complete':
            v['excerpts'] = []; v['excerpt_bytes'] = 0; v['omitted'] = v['scope']
        if name == 'omission': v['omitted'] = v['scope']
        try:
            validate(r, v)
        except AssertionError:
            checks.append('validator rejects false '+name)
        else:
            raise AssertionError('validator accepted '+name)
    return checks


def current(bateia, case, budget, tmp):
    source = dict(owner='Antigravity', repo='Bateia', commit=case['commit'])
    content = case['content']
    bundle = [dict(schema_version='1', repository=source, complete=False, items=[dict(
        kind='file', ref=source, path=case['path'], content=content, content_hash='sha256:'+case['sha256'])])]
    inp, output = tmp/'bundles.json', tmp/'current.json'
    inp.write_text(json.dumps(bundle))
    if output.exists(): output.unlink()
    subprocess.run([bateia, 'idea', 'insights', 'explore', '--question', case['question'],
                    '--bundles', str(inp), '--max-passages', '8', '--output', str(output)],
                   cwd=tmp, check=True, capture_output=True)
    report = json.loads(output.read_text())
    excerpts = []
    for card in report['cards']:
        ref = card['reference']
        lines = content.splitlines(keepends=True)
        assert ref['content_hash'] == 'sha256:'+case['sha256']
        # Existing API excludes the final LF from the excerpt. Normalize for line-range comparisons only.
        exact = ''.join(lines[ref['start_line']-1:ref['end_line']])
        assert exact.rstrip('\n') == ref['excerpt']
        excerpts.append(dict(start=ref['start_line'], end=ref['end_line'], text=exact))
    scope = [dict(start=1, end=len(content.splitlines()))]
    out = dict(status='PARTIAL', sha256=case['sha256'], examined_bytes=len(content.encode()),
               excerpt_bytes=sum(len(e['text'].encode()) for e in excerpts), scope=scope,
               excerpts=excerpts, omitted=omitted(scope, excerpts))
    return out, report


def evaluate(locator, bateia):
    checks = controls(locator)
    cases = json.loads((HERE/'cases.json').read_text())
    initial = json.loads((HERE/'inventario-inicial.json').read_text())
    # Entire corpus admitted and anchored before running any measured arm.
    for c in cases:
        c['content'] = (ROOT/c['path']).read_bytes().decode()
        assert digest(c['content']) == c['sha256']
        pinned = subprocess.check_output(['git','show',initial['head']+':'+c['path']],cwd=ROOT)
        assert pinned == c['content'].encode()
        c['commit'] = initial['head']
        assert c['anchors'] == ['\n'.join(c['content'].split('\n')[a-1:b]) for a,b in c['ranges']]
    rows = []
    with tempfile.TemporaryDirectory(prefix='bateia-directed-measure-') as work:
        for c in cases:
            for budget in BUDGETS:
                baseline, report = current(bateia, c, budget, Path(work))
                arms = {'current':baseline}
                for mode in ['file', 'symbol', 'range']:
                    q = request(c['content'])
                    q.update(path=c['path'], sha256=c['sha256'], mode=mode, symbol=c['symbol'] if mode=='symbol' else '',
                             ranges=[dict(start=a,end=b) for a,b in c['ranges']] if mode=='range' else [],
                             question=c['question'], question_terms=report['question_terms'], budget=budget)
                    arms[mode] = call(locator, q)
                for mode, out in arms.items():
                    q = request(c['content']); q.update(budget=budget)
                    validate(q, out)
                    out['required_ranges_covered'] = [any(e['start']<=a and b<=e['end'] for e in out['excerpts']) for a,b in c['ranges']]
                    out['all_required_ranges_covered'] = all(out['required_ranges_covered'])
                rows.append(dict(case=c['id'], question=c['question'], path=c['path'], budget=budget,
                                 question_terms=report['question_terms'], arms=arms))
    summary = {}
    for budget in BUDGETS:
        subset = [r for r in rows if r['budget']==budget]
        summary[str(budget)] = {mode:dict(covered=sum(r['arms'][mode]['all_required_ranges_covered'] for r in subset),
                                          cases=len(subset), complete_units=sum(r['arms'][mode]['status']=='COMPLETE' for r in subset),
                                          excerpt_bytes=sum(r['arms'][mode]['excerpt_bytes'] for r in subset))
                                for mode in ['current','file','symbol','range']}
    return dict(controls=checks, controls_passed=len(checks), summary=summary, rows=rows,
                scope='Four hand-labelled cases in known Bateia, no holdout or independent judgment. Range is privileged oracle. Complete means scope covered, never semantic sufficiency.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--locator', required=True)
    ap.add_argument('--bateia', required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    if args.output.exists(): raise SystemExit('output already exists')
    result = evaluate(args.locator, args.bateia)
    with args.output.open('x') as f:
        json.dump(result, f, ensure_ascii=False, indent=2); f.write('\n')
    print(json.dumps({'controls_passed':result['controls_passed'], 'summary':result['summary']},indent=2))
