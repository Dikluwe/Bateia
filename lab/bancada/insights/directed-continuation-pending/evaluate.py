"""Lab-only continuation of accumulated context and explicit symbol scope extension."""
import argparse
import copy
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
spec=importlib.util.spec_from_file_location('prior_transfer',HERE.parent/'directed-continuation-transfer'/'evaluate.py')
transfer=importlib.util.module_from_spec(spec);spec.loader.exec_module(transfer)
old=transfer.old


def check_excerpts(content,scopes,excerpts):
    lines=content.splitlines(keepends=True)
    for s in scopes:assert 1<=s['start']<=s['end']<=len(lines)
    for i,e in enumerate(excerpts):
        assert any(s['start']<=e['start']<=e['end']<=s['end']for s in scopes)
        assert e['text']==''.join(lines[e['start']-1:e['end']])
        assert all(e['start']>p['end']or p['start']>e['end']for p in excerpts[:i])


def admit(content,prior,receipt):
    assert old.fingerprint(prior)==receipt
    assert isinstance(content,str)and len(content.encode())<=256*1024
    assert old.previous.digest(content)==prior['sha256']
    assert len(prior['combined'])<=12
    check_excerpts(content,prior['scope'],prior['combined'])
    assert sum(len(e['text'].encode())for e in prior['combined'])==prior['cumulative_bytes']<=6144
    assert prior['omitted']==old.previous.omitted(prior['scope'],prior['combined'])


def compose(content,prior,receipt,scope,additions,budget,details):
    admit(content,prior,receipt)
    combined=copy.deepcopy(prior['combined'])+copy.deepcopy(additions)
    gaps=old.previous.omitted(scope,combined)
    result=dict(previous_receipt=receipt,sha256=prior['sha256'],scope_before=copy.deepcopy(prior['scope']),
                scope_after=copy.deepcopy(scope),retained=copy.deepcopy(prior['combined']),
                additions=copy.deepcopy(additions),combined=combined,omitted=gaps,
                status='PARTIAL'if gaps else 'COMPLETE',additional_budget=budget,
                additional_bytes=sum(len(e['text'].encode())for e in additions),
                cumulative_bytes=sum(len(e['text'].encode())for e in combined),
                supplied_source_bytes=len(content.encode()),details=details)
    audit(content,prior,receipt,result)
    return result


def audit(content,prior,receipt,out):
    admit(content,prior,receipt)
    assert out['previous_receipt']==receipt and out['sha256']==prior['sha256']
    assert out['scope_before']==prior['scope']
    assert all(s in out['scope_after']for s in prior['scope'])
    assert out['retained']==prior['combined']
    assert out['combined']==prior['combined']+out['additions']
    assert len(out['additions'])<=4 and len(out['combined'])<=16
    check_excerpts(content,out['scope_after'],out['combined'])
    spent=sum(len(e['text'].encode())for e in out['additions'])
    assert spent==out['additional_bytes']<=out['additional_budget']<=2048
    assert out['additional_budget']>0
    assert out['cumulative_bytes']==prior['cumulative_bytes']+spent<=6144
    assert out['omitted']==old.previous.omitted(out['scope_after'],out['combined'])
    assert out['status']==('PARTIAL'if out['omitted']else 'COMPLETE')


def after(content,prior,receipt,req):
    admit(content,prior,receipt)
    budget=req['additional_budget']
    if not 1<=budget<=2048:raise ValueError('invalid budget')
    lines=content.splitlines(keepends=True)
    anchors=[e['start']+i for e in prior['combined']for i,line in enumerate(e['text'].splitlines())
             if line.strip()==req['anchor']]
    additions=[];spent=0;blocked=[]
    if anchors:
        for s in sorted((s for s in prior['omitted']if s['start']>min(anchors)),key=lambda s:s['start']):
            text=''.join(lines[s['start']-1:s['end']]);size=len(text.encode())
            if spent+size>budget:blocked.append(s);continue
            additions.append(dict(start=s['start'],end=s['end'],text=text));spent+=size
            if len(additions)==4:break
    return compose(content,prior,receipt,prior['scope'],additions,budget,
                   dict(operation='after',anchor_status='FOUND_IN_PRIOR_CONTEXT'if anchors else 'NOT_FOUND',blocked=blocked))


def extend(content,prior,receipt,req,path,locator):
    admit(content,prior,receipt)
    budget=req['additional_budget']
    if not 1<=budget<=2048:raise ValueError('invalid budget')
    scopes=copy.deepcopy(prior['scope']);additions=[];spent=0;probes=[]
    for symbol in req['symbols']:
        if spent==budget:probes.append(dict(symbol=symbol,status='BUDGET_EXHAUSTED'));break
        q=old.previous.request(content)
        q.update(path=path,mode='symbol',symbol=symbol,budget=budget-spent,question=req['request'],question_terms=[])
        out=old.previous.call(locator,q)
        probes.append(dict(symbol=symbol,status=out['status'],scope=out['scope'],
                           locator_examined_bytes=out['examined_bytes'],locator_output_bytes=out['excerpt_bytes']))
        if out['status']!='COMPLETE':break
        old.previous.validate(q,out)
        for s in out['scope']:
            assert all(s['end']<p['start']or s['start']>p['end']for p in scopes),'overlapping scope'
        scopes+=out['scope'];additions+=out['excerpts'];spent+=out['excerpt_bytes']
    fulfilled=len(probes)==len(req['symbols'])and all(p['status']=='COMPLETE'for p in probes)
    return compose(content,prior,receipt,scopes,additions,budget,
                   dict(operation='explicit_symbol_extension',probes=probes,scope_extension_fulfilled=fulfilled))


def controls(locator):
    checks=transfer.controls()
    text=''.join('line '+str(i)+'\n'for i in range(1,24))
    initial=old.synthetic(text,1,1)
    excerpts=[dict(start=i,end=i,text=text.splitlines(keepends=True)[i-1])for i in range(1,22,2)]
    prior=dict(sha256=old.previous.digest(text),scope=initial['scope'],combined=excerpts,
               cumulative_bytes=sum(len(e['text'].encode())for e in excerpts),
               omitted=old.previous.omitted(initial['scope'],excerpts))
    receipt=old.fingerprint(prior)
    req=dict(anchor='line 11',additional_budget=2048)
    result=after(text,prior,receipt,req)
    assert len(result['retained'])==11 and all(e['start']>11 for e in result['additions'])
    assert any(s['start']<11 for s in result['omitted'])
    checks+=['11 accumulated excerpts admitted without history loss','after never fills earlier omissions']
    for name,source,rec in [('source drift',text+'changed',receipt),('receipt drift',text,'wrong')]:
        try:after(source,prior,rec,req)
        except AssertionError:checks.append(name+' rejected')
        else:raise AssertionError(name+' accepted')
    for name in ['counter','scope','literal','duplicate']:
        bad=copy.deepcopy(result)
        if name=='counter':bad['additional_bytes']+=1
        if name=='scope':bad['scope_after']=[]
        if name=='literal':bad['additions'][0]['text']='fabricated'
        if name=='duplicate':bad['additions'].append(copy.deepcopy(prior['combined'][0]))
        try:audit(text,prior,receipt,bad)
        except AssertionError:checks.append(name+' rejected by accumulated auditor')
        else:raise AssertionError(name+' accepted')
    go='package p\nfunc Cancel(){}\nfunc Reserve(){println("'+'x'*100+'") }\nfunc worker(){}\n'
    initial=old.synthetic(go,2,2)
    prior=dict(sha256=initial['sha256'],scope=[dict(start=2,end=2)],combined=initial['excerpts'],
               cumulative_bytes=initial['excerpt_bytes'],omitted=[])
    r=dict(additional_budget=2048,symbols=['Reserve','worker'],request='Read explicitly requested definitions.')
    out=extend(go,prior,old.fingerprint(prior),r,'control.go',locator)
    assert len(out['scope_after'])==3 and out['status']=='COMPLETE'
    checks.append('explicit two-symbol scope extension preserves original definition')
    r['additional_budget']=1
    out=extend(go,prior,old.fingerprint(prior),r,'control.go',locator)
    assert not out['additions'] and out['scope_after']==prior['scope'] and not out['details']['scope_extension_fulfilled']
    checks.append('oversized definition not admitted as partial scope extension')
    return checks


def evaluate(locator):
    checks=controls(locator)
    source=json.loads((HERE.parent/'directed-continuation-transfer'/'measurement.json').read_text())
    bases={r['case']:r for r in source['cases']if r['case']in ['checkpoint-read-order','queue-cancellation']}
    requests=json.loads((HERE/'requests.json').read_text())
    results=[]
    for req in requests:
        row=bases[req['case']];prior=row['rounds'][-1];receipt=old.fingerprint(prior)
        content=(ROOT/row['path']).read_bytes().decode()
        result=after(content,prior,receipt,req)if req['operation']=='after'else extend(content,prior,receipt,req,row['path'],locator)
        results.append(dict(case=req['case'],path=row['path'],request=req,initial_bytes=prior['cumulative_bytes'],
                            initial_excerpts=len(prior['combined']),result=result))
    labels={c['id']:c for c in json.loads((HERE.parent/'directed-continuation-transfer'/'new-cases.json').read_text())}
    for r in results:
        r['coverage_after']=old.covered(r['result']['combined'],labels[r['case']]['ranges'])
        r['all_required_lines_covered']=all(r['coverage_after'])
    return dict(controls_passed=len(checks),controls=checks,cases=results,
                limits='Guided known cases, one author; coverage is union of intact lines, semantic sufficiency judged separately.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--locator',required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise SystemExit('output already exists')
    result=evaluate(args.locator)
    with args.output.open('x')as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(dict(controls_passed=result['controls_passed'],cases=[dict(case=r['case'],initial_bytes=r['initial_bytes'],
        additional_bytes=r['result']['additional_bytes'],cumulative_bytes=r['result']['cumulative_bytes'],
        coverage_after=r['coverage_after'],omitted=r['result']['omitted'],details=r['result']['details'])for r in result['cases']]),indent=2))
