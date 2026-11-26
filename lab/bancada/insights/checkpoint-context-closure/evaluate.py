"""Read-only Lab closure of a frozen accumulated checkpoint context."""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
spec=importlib.util.spec_from_file_location('pending_auditor',HERE.parent/'directed-continuation-pending'/'evaluate.py')
pending=importlib.util.module_from_spec(spec);spec.loader.exec_module(pending)
old=pending.old


def admit(content,prior,receipt):
    assert old.fingerprint(prior)==receipt
    assert len(content.encode())<=256*1024
    assert old.previous.digest(content)==prior['sha256']
    assert len(prior['combined'])<=14
    pending.check_excerpts(content,prior['scope_after'],prior['combined'])
    assert sum(len(e['text'].encode())for e in prior['combined'])==prior['cumulative_bytes']<=6144
    assert prior['omitted']==old.previous.omitted(prior['scope_after'],prior['combined'])


def close_context(content,prior,receipt,request):
    admit(content,prior,receipt)
    budget=request['additional_budget']
    if not 1<=budget<=512:raise ValueError('invalid additional budget')
    lines=content.splitlines(keepends=True)
    anchors=[e['start']+i for e in prior['combined']for i,line in enumerate(e['text'].splitlines())
             if line.strip()==request['anchor']]
    additions=[];spent=0;blocked=[]
    if anchors:
        for s in sorted((s for s in prior['omitted']if s['end']<min(anchors)),key=lambda s:-s['end']):
            text=''.join(lines[s['start']-1:s['end']]);size=len(text.encode())
            if spent+size>budget:blocked.append(s);continue
            additions.append(dict(start=s['start'],end=s['end'],text=text));spent+=size
            if len(additions)==3:break
    combined=copy.deepcopy(prior['combined'])+additions
    gaps=old.previous.omitted(prior['scope_after'],combined)
    out=dict(previous_receipt=receipt,sha256=prior['sha256'],scope=copy.deepcopy(prior['scope_after']),
             retained=copy.deepcopy(prior['combined']),additions=additions,combined=combined,
             additional_budget=budget,additional_bytes=spent,cumulative_bytes=prior['cumulative_bytes']+spent,
             remaining_additional_bytes=budget-spent,omitted=gaps,status='PARTIAL'if gaps else'COMPLETE',
             anchor_status='FOUND_IN_PRIOR_CONTEXT'if anchors else'NOT_FOUND',blocked=blocked,
             supplied_source_bytes=len(content.encode()))
    audit(content,prior,receipt,out)
    return out


def audit(content,prior,receipt,out):
    admit(content,prior,receipt)
    assert out['previous_receipt']==receipt and out['sha256']==prior['sha256']
    assert out['scope']==prior['scope_after']
    assert out['retained']==prior['combined']
    assert out['combined']==prior['combined']+out['additions']
    assert len(out['additions'])<=3 and len(out['combined'])<=17
    pending.check_excerpts(content,out['scope'],out['combined'])
    spent=sum(len(e['text'].encode())for e in out['additions'])
    assert spent==out['additional_bytes']<=out['additional_budget']<=512
    assert out['additional_budget']>0
    assert out['cumulative_bytes']==sum(len(e['text'].encode())for e in out['combined'])<=6144
    assert out['cumulative_bytes']==prior['cumulative_bytes']+spent
    assert out['remaining_additional_bytes']==out['additional_budget']-spent
    assert out['omitted']==old.previous.omitted(out['scope'],out['combined'])
    assert out['status']==('PARTIAL'if out['omitted']else'COMPLETE')


def controls():
    lines=['line '+str(i)+'\n'for i in range(1,31)];lines[26]='reader call\n';content=''.join(lines)
    excerpts=[dict(start=i,end=i,text=lines[i-1])for i in range(1,28,2)]
    scope=[dict(start=1,end=30)]
    prior=dict(sha256=old.previous.digest(content),scope_after=scope,combined=excerpts,
               omitted=old.previous.omitted(scope,excerpts),cumulative_bytes=sum(len(e['text'].encode())for e in excerpts))
    receipt=old.fingerprint(prior);request=dict(anchor='reader call',additional_budget=512)
    out=close_context(content,prior,receipt,request)
    assert len(out['retained'])==14 and len(out['combined'])==17
    assert all(e['end']<27 for e in out['additions'])
    checks=['14 retained excerpts preserved with 3 additions','only omissions before retained anchor']
    for name,source,rec in [('source drift',content+'changed',receipt),('receipt drift',content,'wrong')]:
        try:close_context(source,prior,rec,request)
        except AssertionError:checks.append(name+' rejected')
        else:raise AssertionError(name+' accepted')
    for mode in ['literal','counter','omission','overlap','complete','retained']:
        bad=copy.deepcopy(out)
        if mode=='literal':bad['additions'][0]['text']='forged'
        if mode=='counter':bad['additional_bytes']+=1
        if mode=='omission':bad['omitted']=[]
        if mode=='overlap':bad['additions'].append(copy.deepcopy(prior['combined'][0]))
        if mode=='complete':bad['status']='COMPLETE'
        if mode=='retained':bad['retained']=bad['retained'][1:]
        try:audit(content,prior,receipt,bad)
        except AssertionError:checks.append(mode+' rejected by auditor')
        else:raise AssertionError(mode+' accepted')
    req=dict(anchor='reader call',additional_budget=1)
    tiny=close_context(content,prior,receipt,req)
    assert not tiny['additions'] and tiny['blocked']
    checks.append('over-budget whole intervals skipped without cutting')
    req=dict(anchor='not delivered',additional_budget=512)
    absent=close_context(content,prior,receipt,req)
    assert not absent['additions'] and absent['anchor_status']=='NOT_FOUND'
    checks.append('missing anchor does not invent new context')
    try:close_context(content,prior,receipt,dict(anchor='reader call',additional_budget=0))
    except ValueError:checks.append('zero budget rejected')
    else:raise AssertionError('zero budget accepted')
    return checks


def evaluate():
    checks=controls()
    request=json.loads((HERE/'request.json').read_text())
    previous=json.loads((ROOT/request['prior']).read_text())
    case=next(c for c in previous['cases']if c['case']=='checkpoint-read-order')
    prior=case['result'];receipt=old.fingerprint(prior)
    content=(ROOT/case['path']).read_bytes().decode()
    out=close_context(content,prior,receipt,request)
    labels=next(c for c in json.loads((HERE.parent/'directed-continuation-transfer'/'new-cases.json').read_text())if c['id']=='checkpoint-read-order')
    assert labels['sha256']==old.previous.digest(content)
    out['coverage_after']=old.covered(out['combined'],labels['ranges'])
    return dict(question=request['question'],path=case['path'],request=request,initial_bytes=prior['cumulative_bytes'],
                controls_passed=len(checks),controls=checks,result=out,
                limitation='Known guided case, one author; structural coverage is not autonomous semantic sufficiency or universal correctness.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise SystemExit('output already exists')
    out=evaluate()
    with args.output.open('x')as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(dict(controls_passed=out['controls_passed'],initial_bytes=out['initial_bytes'],
        result={k:out['result'][k]for k in ['additional_budget','additional_bytes','cumulative_bytes','status','omitted','coverage_after']},
        additions=out['result']['additions']),ensure_ascii=False,indent=2))
