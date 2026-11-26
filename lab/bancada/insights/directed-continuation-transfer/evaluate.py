"""Transfer of the Lab continuation policy; productive sources are read-only."""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
PREVIOUS=HERE.parent/'directed-continuation-pilot'
spec=importlib.util.spec_from_file_location('continuation_auditor',PREVIOUS/'evaluate.py')
old=importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)


def advance(content,base,receipt,req,budget):
    if not 1<=budget<=2048:
        raise ValueError('invalid budget')
    if req['action'] not in ('read','stop'):
        raise ValueError('invalid action')
    if req['action']=='read' and req.get('direction') not in ('before','after'):
        raise ValueError('invalid direction')
    old.admit(content,base,receipt)
    lines=content.splitlines(keepends=True)
    anchors=[]
    if req['action']=='read':
        anchors=[e['start']+i for e in base['excerpts']
                 for i,line in enumerate(e['text'].splitlines()) if line.strip()==req['anchor']]
    additions=[];spent=0;blocked=[]
    reason=req.get('stop_reason','ANCHOR_NOT_AVAILABLE')
    if req['action']=='read' and anchors:
        anchor=min(anchors)
        if req['direction']=='before':
            candidates=sorted((s for s in base['omitted'] if s['end']<anchor),key=lambda s:-s['end'])
        else:
            candidates=sorted((s for s in base['omitted'] if s['start']>anchor),key=lambda s:s['start'])
        reason='NO_GAP_IN_FOCUS' if not candidates else 'NO_INTERVAL_FITS'
        for s in candidates:
            text=''.join(lines[s['start']-1:s['end']]);size=len(text.encode())
            if spent+size>budget:
                blocked.append(dict(start=s['start'],end=s['end'],bytes=size,reason='BUDGET'))
                continue
            additions.append(dict(start=s['start'],end=s['end'],text=text));spent+=size
            if len(additions)==4:break
        if additions:reason='ROUND_ENDED_WITH_NEW_CONTEXT'
    combined=copy.deepcopy(base['excerpts'])+additions
    omitted=old.previous.omitted(base['scope'],combined)
    result=dict(status='PARTIAL'if omitted else 'COMPLETE',
                anchor_status='LOCATED_IN_RETAINED_CONTEXT'if anchors else 'NOT_REQUESTED'if req['action']=='stop'else 'ANCHOR_NOT_AVAILABLE',
                previous_receipt=receipt,scope=copy.deepcopy(base['scope']),sha256=base['sha256'],
                retained=copy.deepcopy(base['excerpts']),additions=additions,combined=combined,
                omitted=omitted,additional_budget=budget,additional_bytes=spent,
                remaining_additional_bytes=budget-spent,cumulative_bytes=base['excerpt_bytes']+spent,
                source_bytes_examined_this_round=len(content.encode()),round_stop_reason=reason,
                blocked_intervals=blocked)
    old.audit(content,base,receipt,result)
    return result


def controls():
    checks=old.controls()
    text='before\nANCHOR\nafter\n'
    base=old.synthetic(text,2,2);receipt=old.fingerprint(base)
    for direction,line in [('before',1),('after',3)]:
        out=advance(text,base,receipt,dict(action='read',direction=direction,anchor='ANCHOR'),64)
        assert out['additions'][0]['start']==line
        checks.append('direction '+direction+' respects retained anchor')
    for reason in ['ALREADY_SUFFICIENT','SCOPE_EXTENSION_REQUIRED']:
        out=advance(text,base,receipt,dict(action='stop',stop_reason=reason),64)
        assert not out['additions'] and out['cumulative_bytes']==base['excerpt_bytes'] and out['round_stop_reason']==reason
        checks.append(reason+' without additional text')
    out=advance(text,base,receipt,dict(action='read',direction='after',anchor='not delivered'),64)
    assert out['round_stop_reason']=='ANCHOR_NOT_AVAILABLE' and not out['additions']
    checks.append('anchor cannot be invented from unreturned source')
    out=advance(text,base,receipt,dict(action='read',direction='before',anchor='ANCHOR'),1)
    assert out['round_stop_reason']=='NO_INTERVAL_FITS' and out['blocked_intervals'] and not out['additions']
    checks.append('whole gap over budget has explicit stop')
    try:advance(text,base,receipt,dict(action='read',direction='elsewhere',anchor='ANCHOR'),64)
    except ValueError:checks.append('invalid direction rejected')
    else:raise AssertionError('invalid direction accepted')
    return checks


def evaluate():
    checks=controls()
    prior=json.loads((HERE.parent/'directed-context-pilot'/'measurement.json').read_text())
    bases={r['case']:dict(path=r['path'],base=r['arms']['symbol'],question=r['question'])
           for r in prior['rows']if r['budget']==2048 and r['case']!='review-known'}
    for row in json.loads((HERE/'new-initial.json').read_text()):bases[row['case']]=row
    requests=json.loads((HERE/'requests.json').read_text())
    # Admit all initial contexts before any experimental continuation.
    for row in bases.values():
        row['content']=(ROOT/row['path']).read_bytes().decode()
        old.admit(row['content'],row['base'],old.fingerprint(row['base']))
    results=[]
    for req in requests:
        row=bases[req['case']];receipt=old.fingerprint(row['base'])
        budgets=[512,2048]if req['action']=='read'else[2048]
        rounds=[advance(row['content'],row['base'],receipt,req,b)for b in budgets]
        results.append(dict(case=req['case'],path=row['path'],question=row['question'],request=req,
                            initial=copy.deepcopy(row['base']),initial_receipt=receipt,rounds=rounds))
    # Labels are evaluated only after all five cases have been selected/stopped.
    labels={c['id']:c for c in json.loads((HERE.parent/'directed-context-pilot'/'cases.json').read_text())}
    labels.update({c['id']:c for c in json.loads((HERE/'new-cases.json').read_text())})
    for result in results:
        label=labels[result['case']]
        assert label['sha256']==old.previous.digest(bases[result['case']]['content'])
        result['coverage_before']=old.covered(result['initial']['excerpts'],label['ranges'])
        for out in result['rounds']:
            out['coverage_after']=old.covered(out['combined'],label['ranges'])
            out['all_required_lines_covered']=all(out['coverage_after'])
    return dict(controls_passed=len(checks),controls=checks,cases=results,
                limits='Known Bateia, same agent curated and judged; agent stop requests are declarations, not inferred semantic sufficiency. No cross-symbol extension or automatic budget escalation.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise SystemExit('output already exists')
    result=evaluate()
    with args.output.open('x')as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'controls_passed':result['controls_passed'],'cases':[
        dict(case=r['case'],initial_bytes=r['initial']['excerpt_bytes'],coverage_before=r['coverage_before'],
             rounds=[{k:o[k]for k in ['additional_budget','additional_bytes','cumulative_bytes','coverage_after','round_stop_reason']}for o in r['rounds']])for r in result['cases']]},indent=2))
