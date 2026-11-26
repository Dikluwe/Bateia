"""Unblind and aggregate frozen manual judgments; no semantic grading by code."""
import json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent;load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
valid=['SUPPORTED_CORRECT','JUSTIFIED_PENDING','UNSUPPORTED','WRONG']
packets={c['case']:c for c in load(P/'judge/packets.json')['cases']};mapping={c['case']:c for c in load(P/'blind-map-private.json')['cases']};assignments={r['run']:r for r in load(P/'assignment-private.json')}
alljudgments=[];fingerprints=[]
for label in ['J1','J2']:
 path=P/'judge'/f'{label}.json';j=load(path);assert j['judge']==label and len(j['cases'])==6
 fingerprints.extend({'path':f'judge/{label}.{ext}','sha256':sha(P/'judge'/f'{label}.{ext}')} for ext in ['json','md'])
 result=[]
 for case in j['cases']:
  cid=case['case'];assert cid in packets and len(case['facets'])==4
  counts={arm:{v:0 for v in valid} for arm in ['deepen','review']}
  for facet in case['facets']:
   assert facet['facet'] in [1,2,3,4]
   for anonymous in ['A','B']:
    assessment=facet[anonymous];verdict=assessment['verdict'];assert verdict in valid
    solution=packets[cid]['solutions'][anonymous];assert assessment['quote'] in solution['answer'],(label,cid,anonymous,assessment['quote'])
    refs={e['ref'] for e in solution['excerpts']};assert all(ref in refs for ref in assessment['references'])
    assert assessment['reason'].strip()
    arm=assignments[mapping[cid][anonymous]]['mode'];counts[arm][verdict]+=1
  assert sorted(f['facet'] for f in case['facets'])==[1,2,3,4]
  def rank(x):return (-(x['WRONG']+x['UNSUPPORTED']),x['SUPPORTED_CORRECT'])
  rankA=rank(counts[assignments[mapping[cid]['A']]['mode']]);rankB=rank(counts[assignments[mapping[cid]['B']]['mode']])
  expected='TIE' if rankA==rankB else 'A' if rankA>rankB else 'B';assert case['winner']==expected,(label,cid,case['winner'],expected)
  winner='TIE' if expected=='TIE' else assignments[mapping[cid][expected]]['mode']
  result.append({'case':cid,'winner':winner,'counts':counts})
 assert len({c['case'] for c in result})==6
 def aggregate(subset):
  totals={arm:{v:sum(c['counts'][arm][v] for c in subset) for v in valid} for arm in ['deepen','review']}
  wins=sum(c['winner']=='review' for c in subset);losses=sum(c['winner']=='deepen' for c in subset);ties=sum(c['winner']=='TIE' for c in subset)
  gain=totals['review']['SUPPORTED_CORRECT']-totals['deepen']['SUPPORTED_CORRECT'];old_errors=totals['deepen']['WRONG']+totals['deepen']['UNSUPPORTED'];new_errors=totals['review']['WRONG']+totals['review']['UNSUPPORTED']
  return {'totals':totals,'review_wins':wins,'review_losses':losses,'ties':ties,'additional_supported_facets':gain,'criterion_pass':wins>=2 and losses==0 and new_errors<=old_errors and gain>=2}
 alljudgments.append({'judge':label,'cases':sorted(result,key=lambda c:c['case']),'aggregate':aggregate(result),'sensitivity_excluding_output_incidents_C3_C6':aggregate([c for c in result if c['case'] not in ['C3','C6']]),'oracle_issues':j.get('oracle_issues',[])})
summary={'judges':alljudgments,'preregistered_gain_demonstrated':all(j['aggregate']['criterion_pass'] for j in alljudgments),'criterion':'Both judges: >=2 review case wins, 0 losses, no aggregate increase in errors, >=2 additional supported facets. Practical threshold, not significance.','case_winner_agreement':sum(a['winner']==b['winner'] for a,b in zip(alljudgments[0]['cases'],alljudgments[1]['cases'])),'mechanical_quote_and_reference_checks_pass':True,'note':'Code aggregates attributed independent manual verdicts. It does not determine semantic correctness.'}
(P/'judgments-frozen.json').write_text(json.dumps(fingerprints,indent=2)+'\n')
(P/'results.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False))
