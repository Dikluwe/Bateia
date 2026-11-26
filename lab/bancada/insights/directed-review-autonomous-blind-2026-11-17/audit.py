"""Mechanical audit only. Does not assign semantic verdicts or rerun retrieval."""
import hashlib,json,re,subprocess,os
from pathlib import Path
from jsonschema import Draft202012Validator
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=load(P/'before.json');changed=[x['path'] for x in old['files'] if not (ROOT/x['path']).is_file() or sha(ROOT/x['path'])!=x['sha256']]
assert not changed,changed
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==old['head']
for x in load(P/'exante-sha256.json'):assert sha(ROOT/x['path'])==x['sha256'],x['path']
for x in load(P/'answers-and-oracle-frozen.json'):assert sha(P/x['path'])==x['sha256'],x['path']
fp=load(P/'oracle-preanswers-sha256.json')
for name in ['oracle.json','oracle.md']:assert sha(P/'judge'/name)==fp[name]
assert sha(P/'judge/instructions.txt')==load(P/'judge-instructions-sha256.json')['sha256']
assert sha(P/'judge/packets.json')==load(P/'judge/packets-sha256.json')['packets.json']
vs={k:Draft202012Validator(load(P.parent/f/'schema.json')) for k,f in [('review','directed-review-implementation'),('deepen','directed-context-offline-spec')]}
def xs(c):return (c['header']['seed']['excerpts'] if c['header']['seed'] else [])+[x for r in c['rounds'] for x in r['excerpts_added']]
rows=load(P/'assignment-private.json');metrics=[];native_count=0
for row in rows:
 d=P/'runs'/row['run']; final=load(d/'final.json');states=sorted(f for f in d.glob('state-*.json') if not f.name.endswith('-closed.json'));previous=None
 source=load(P/'sources'/f"{row['case']}.json");sourcefiles={f['path']:f for f in source['files']}
 for f in states:
  state=load(f);c=state['context']
  if previous:
   assert c['header']==previous['header'] and c['rounds'][:len(previous['rounds'])]==previous['rounds']
  assert len(xs(c))==len({e['id'] for e in xs(c)})
  for e in xs(c):
   file=sourcefiles[e['path']];assert e['content_sha256']==file['content_sha256']
   assert e['text']==''.join(file['content'].splitlines(keepends=True)[e['start_line']-1:e['end_line']])
  assert state['spent']==sum(len(e['text'].encode()) for e in xs(c))-sum(len(e['text'].encode()) for e in xs(load(d/'state-00.json')['context']))
  assert 0<=state['calls']<=4 and 0<=state['spent']<=8192
  if row['mode']=='review':assert state['native']['usage']['calls_used']==state['calls'] and state['native']['usage']['payload_used']==state['spent']
  previous=c
 closed=load(next(d.glob('state-*-closed.json')));assert closed['terminal'] and closed['context']==previous
 assert final['context_id']==previous['id'] and final['calls']==closed['calls'] and final['new_bytes']==closed['spent']
 assert final['protocol_compliance']=='Only broker-delivered evidence and catalogue used; no external files, other runs or oracle read.'
 assert len(final['answer'].split())<=200 and hashlib.sha256(final['answer'].encode()).hexdigest()==final['answer_sha256']
 delivered=load(d/'delivered-evidence.json')['excerpts'];refs={e['ref'] for e in delivered}
 assert [{k:v for k,v in e.items() if k!='ref'} for e in delivered]==xs(previous)
 for group in re.findall(r'\[(E[0-9,E]+)\]',final['answer']):assert all(r in refs for r in group.split(','))
 choices=sorted(d.glob('*-agent-choice.json'));assert len(choices)==final['calls']
 attempts=0;stdoutbytes=0;wall=0
 for f in d.glob('*-request.json'):
  q=load(f);vs['review' if 'review' in q['schema_version'] else 'deepen'].validate(q)
  report=f.with_name(f.name.replace('-request.json','-report.json'));assert report.exists()
  vs['review' if 'review' in q['schema_version'] else 'deepen'].validate(load(report));native_count+=1
  transport=load(f.with_name(f.name.replace('-request.json','-transport.json')));assert transport['exit_code']==0
  stdoutbytes+=report.stat().st_size;wall+=transport['elapsed_seconds']
  if (q['schema_version']=='insight-directed-request-v1' and q['operation']!='start') or (q['schema_version']=='insight-directed-review-request-v1' and q['operation']=='execute'):attempts+=1
 assert attempts==final['calls']
 metrics.append(dict(row,calls=final['calls'],new_bytes=final['new_bytes'],answer_words=len(final['answer'].split()),native_invocations=len(list(d.glob('*-request.json'))),serialized_report_bytes=stdoutbytes,native_wall_seconds=wall,targets=[load(f)['targets'] for f in choices]))
for case in sorted({r['case'] for r in rows}):
 pair=[r for r in rows if r['case']==case];a,b=[load(P/'runs'/r['run']/'state-00.json')['context'] for r in pair];assert a==b
packets=load(P/'judge/packets.json');mapping=load(P/'blind-map-private.json')['cases']
for packet in packets['cases']:
 assignment=next(m for m in mapping if m['case']==packet['case'])
 assert set(packet['solutions'])=={'A','B'}
 for label,s in packet['solutions'].items():
  d=P/'runs'/assignment[label];final=load(d/'final.json');assert s['answer']==final['answer']
  assert s['budget']['calls']==final['calls'] and s['budget']['additional_bytes']==final['new_bytes']
  for e in s['excerpts']:
   actual=next(x for x in load(d/'delivered-evidence.json')['excerpts'] if x['ref']==e['ref']);assert all(actual[k]==v for k,v in e.items())
  assert set(s)=={'answer','excerpts','budget'}
assert sum(next(x for x in rows if x['run']==m['A'])['mode']=='review' for m in mapping)==3
(P/'metrics.json').write_text(json.dumps({'runs':metrics,'note':'Native wall/report bytes include protocol overhead; these are not model inference tokens, cost, or latency.'},indent=2)+'\n')
result={'preexisting_files_checked':len(old['files']),'preexisting_changed':changed,'head_unchanged':True,'twelve_runs_complete':True,'native_requests_and_reports_schema_valid':native_count,'native_transport_failures_in_study':0,'all_six_initial_context_pairs_identical':True,'context_prefixes_and_unique_excerpts_preserved':True,'calls_and_new_bytes_within_equal_limits':True,'final_references_and_word_limits_valid':True,'blind_packets_match_frozen_answers_and_delivered_evidence':True,'balanced_anonymous_order':True,'exante_and_answers_and_oracle_fingerprints_unchanged':True,'procedural_isolation_not_os_enforced':True,'compliance_basis':'Fresh-agent instructions and agent-declared compliance text, not independent filesystem access monitoring.','semantic_judgment_not_proven_by_audit':True}
(P/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
