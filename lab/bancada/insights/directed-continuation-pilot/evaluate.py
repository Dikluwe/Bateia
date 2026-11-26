"""Lab-only append-only continuation over an existing frozen context."""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PREVIOUS = HERE.parent / 'directed-context-pilot'
spec = importlib.util.spec_from_file_location('previous_directed_auditor', PREVIOUS/'evaluate.py')
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
ANCHOR = 'if request.ReviewAlternatives {'


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def admit(content, base, receipt):
    if not isinstance(content, str) or len(content.encode()) > 256*1024:
        raise ValueError('missing or oversized source')
    if fingerprint(base) != receipt:
        raise ValueError('previous receipt mismatch')
    req = previous.request(content)
    req.update(budget=4096)
    previous.validate(req, base)


def continue_context(content, base, receipt, budget):
    if budget not in range(1, 2049):
        raise ValueError('invalid additional budget')
    admit(content, base, receipt)
    lines = content.splitlines(keepends=True)
    anchors = [e['start']+i for e in base['excerpts']
               for i, line in enumerate(e['text'].splitlines()) if line.strip() == ANCHOR]
    additions = []
    spent = 0
    if anchors:
        anchor = min(anchors)
        candidates = sorted((s for s in base['omitted'] if s['end'] < anchor),
                            key=lambda s: (-s['end'], -s['start']))
        for s in candidates:
            text = ''.join(lines[s['start']-1:s['end']])
            size = len(text.encode())
            if spent+size > budget:
                continue
            additions.append(dict(start=s['start'], end=s['end'], text=text))
            spent += size
            if len(additions) == 4:
                break
    combined = copy.deepcopy(base['excerpts']) + additions
    gaps = previous.omitted(base['scope'], combined)
    return dict(status='PARTIAL' if gaps else 'COMPLETE',
                anchor_status='LOCATED_IN_RETAINED_CONTEXT' if anchors else 'ANCHOR_NOT_AVAILABLE',
                previous_receipt=receipt, scope=copy.deepcopy(base['scope']), sha256=base['sha256'],
                retained=copy.deepcopy(base['excerpts']), additions=additions, combined=combined,
                omitted=gaps, additional_budget=budget, additional_bytes=spent,
                remaining_additional_bytes=budget-spent, cumulative_bytes=base['excerpt_bytes']+spent,
                source_bytes_examined_this_round=len(content.encode()))


def audit(content, base, receipt, out):
    admit(content, base, receipt)
    assert out['previous_receipt'] == receipt
    assert out['sha256'] == base['sha256']
    assert out['scope'] == base['scope']
    assert out['retained'] == base['excerpts']
    assert out['combined'] == base['excerpts'] + out['additions']
    assert len(out['additions']) <= 4 and len(out['combined']) <= 12
    lines = content.splitlines(keepends=True)
    for index, e in enumerate(out['combined']):
        assert 1 <= e['start'] <= e['end'] <= len(lines)
        assert any(s['start'] <= e['start'] <= e['end'] <= s['end'] for s in base['scope'])
        assert e['text'] == ''.join(lines[e['start']-1:e['end']])
        assert all(e['start'] > p['end'] or p['start'] > e['end'] for p in out['combined'][:index])
    spent = sum(len(e['text'].encode()) for e in out['additions'])
    total = sum(len(e['text'].encode()) for e in out['combined'])
    assert spent == out['additional_bytes'] <= out['additional_budget'] <= 2048
    assert total == out['cumulative_bytes'] <= 6144
    assert out['remaining_additional_bytes'] == out['additional_budget']-spent
    assert total == base['excerpt_bytes']+spent
    assert out['source_bytes_examined_this_round'] == len(content.encode())
    assert out['omitted'] == previous.omitted(base['scope'], out['combined'])
    assert out['status'] == ('PARTIAL' if out['omitted'] else 'COMPLETE')


def synthetic(content, start, end):
    lines = content.splitlines(keepends=True)
    excerpts = [dict(start=start, end=end, text=''.join(lines[start-1:end]))]
    scope = [dict(start=1, end=len(lines))]
    return dict(status='PARTIAL', sha256=previous.digest(content), scope=scope,
                excerpts=excerpts, omitted=previous.omitted(scope, excerpts),
                excerpt_bytes=sum(len(e['text'].encode()) for e in excerpts),
                examined_bytes=len(content.encode()))


def controls():
    source = 'prefix\nolder\nnearest\n'+ANCHOR+'\nkept\n'
    base = synthetic(source, 4, 5); receipt = fingerprint(base)
    good = continue_context(source, base, receipt, 2048)
    audit(source, base, receipt, good)
    assert good['additions'][0]['start'] == 1 and good['retained'] == base['excerpts']
    checks = ['retention and disjoint complete gaps']
    # Multiple omitted ranges, nearest gap must be selected first without answer labels.
    base2 = synthetic(source, 2, 2)
    base2['excerpts'].append(base['excerpts'][0]); base2['excerpt_bytes'] += base['excerpt_bytes']
    base2['omitted'] = previous.omitted(base2['scope'], base2['excerpts'])
    near = continue_context(source, base2, fingerprint(base2), 8)
    audit(source, base2, fingerprint(base2), near)
    assert near['additions'][0]['start'] == 3
    checks.append('nearest omitted region before anchor')
    small = continue_context(source, base, receipt, 1); audit(source, base, receipt, small)
    assert not small['additions']
    checks.append('no partial cutting of oversized interval')
    source_crlf = source.replace('older', 'ação').replace('\n', '\r\n')
    b = synthetic(source_crlf, 4, 5)
    o = continue_context(source_crlf, b, fingerprint(b), 2048); audit(source_crlf,b,fingerprint(b),o)
    checks.append('Unicode CRLF literal preservation')
    for name, content, b, rec, budget in [
        ('zero budget',source,base,receipt,0),('negative budget',source,base,receipt,-1),
        ('source drift',source+'changed',base,receipt,2048),
        ('missing source',None,base,receipt,2048),
        ('wrong receipt',source,base,'wrong',2048)]:
        try:
            continue_context(content,b,rec,budget)
        except (ValueError,AssertionError): checks.append(name+' rejected')
        else: raise AssertionError(name+' accepted')
    for mode in ['false previous literal','false previous omission']:
        b=copy.deepcopy(base)
        if 'literal' in mode:b['excerpts'][0]['text']='fabricated'
        else:b['omitted']=[]
        try:continue_context(source,b,fingerprint(b),2048)
        except (ValueError,AssertionError):checks.append(mode+' rejected')
        else:raise AssertionError(mode+' accepted')
    no_anchor = synthetic(source,1,1)
    o=continue_context(source,no_anchor,fingerprint(no_anchor),2048)
    audit(source,no_anchor,fingerprint(no_anchor),o)
    assert o['anchor_status']=='ANCHOR_NOT_AVAILABLE' and not o['additions']
    checks.append('missing anchor does not invent focus')
    for mode in ['retained','literal','overlap','additional counter','cumulative counter','omission','complete']:
        o=copy.deepcopy(good)
        if mode=='retained':o['retained'][0]['text']='changed'
        if mode=='literal':o['additions'][0]['text']='fabricated'
        if mode=='overlap':o['additions'].append(copy.deepcopy(base['excerpts'][0]))
        if mode=='additional counter':o['additional_bytes']+=1
        if mode=='cumulative counter':o['cumulative_bytes']+=1
        if mode=='omission':o['omitted']=[dict(start=1,end=1)]
        if mode=='complete':o['status']='PARTIAL'
        try:audit(source,base,receipt,o)
        except AssertionError:checks.append('audit rejects '+mode)
        else:raise AssertionError('audit accepted '+mode)
    assert fingerprint(base)==receipt
    return checks


def covered(excerpts, ranges):
    lines = {i for e in excerpts for i in range(e['start'],e['end']+1)}
    return [all(i in lines for i in range(a,b+1)) for a,b in ranges]


def evaluate():
    checks=controls()
    prior=json.loads((PREVIOUS/'measurement.json').read_text())
    row=next(r for r in prior['rows'] if r['case']=='review-known' and r['budget']==4096)
    base=row['arms']['symbol']; receipt=fingerprint(base)
    content=(ROOT/row['path']).read_bytes().decode()
    admit(content,base,receipt)
    rounds=[]
    for budget in [512,2048]:
        o=continue_context(content,base,receipt,budget)
        audit(content,base,receipt,o)
        rounds.append(o)
    # Answer labels are admitted only after both selections have completed.
    labels=next(c for c in json.loads((PREVIOUS/'cases.json').read_text()) if c['id']=='review-known')
    assert labels['sha256']==previous.digest(content)
    for o in rounds:
        o['coverage_before']=covered(base['excerpts'],labels['ranges'])
        o['coverage_after']=covered(o['combined'],labels['ranges'])
        o['all_required_lines_covered']=all(o['coverage_after'])
    return dict(question='How was the initial output populated before the ReviewAlternatives branch already shown?',
                request='Preserve every previously delivered excerpt. Recover omitted context immediately preceding the ReviewAlternatives branch already shown, so I can establish how the initial output was populated. Use only this file and snapshot; report anything still omitted.',
                path=row['path'],initial_bytes=base['excerpt_bytes'],initial_receipt=receipt,
                initial_scope=base['scope'],controls=checks,controls_passed=len(checks),rounds=rounds,
                limitation='Known guided case; no autonomous gap detection or semantic sufficiency claim. Coverage uses union of lines in one snapshot, unlike the previous single-card interval metric.')


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    if args.output.exists():raise SystemExit('output already exists')
    result=evaluate()
    with args.output.open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'controls_passed':result['controls_passed'],'initial_bytes':result['initial_bytes'],
                      'rounds':[{k:o[k] for k in ['additional_budget','additional_bytes','cumulative_bytes','coverage_before','coverage_after','status']} for o in result['rounds']]},indent=2))
