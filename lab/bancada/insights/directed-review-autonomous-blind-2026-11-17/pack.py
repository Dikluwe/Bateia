"""Freeze completed author outputs and produce evaluator packets without arm labels."""
import hashlib,json
from pathlib import Path
p=Path(__file__).resolve().parent
load=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
rows=load(p/'assignment-private.json');cases={c['id']:c for c in load(p/'cases.json')};mapping=load(p/'blind-map-private.json')
for x in load(p/'exante-sha256.json'):assert sha(p.parents[3]/x['path'])==x['sha256'],x['path']
freeze=[]
for row in rows:
 d=p/'runs'/row['run'];final=load(d/'final.json');assert final['answer_sha256']==hashlib.sha256(final['answer'].encode()).hexdigest()
 assert len(final['answer'].split())<=200
 assert list(d.glob('state-*-closed.json')),row['run']
 for name in ['final.json','delivered-evidence.json']:
  f=d/name;freeze.append({'path':str(f.relative_to(p)),'sha256':sha(f)})
for name in ['oracle.json','oracle.md']:
 f=p/'judge'/name;freeze.append({'path':str(f.relative_to(p)),'sha256':sha(f)})
with (p/'answers-and-oracle-frozen.json').open('x') as f:json.dump(freeze,f,indent=2);f.write('\n')
packets=[]
for assignment in mapping['cases']:
 case=cases[assignment['case']];out={'case':case['id'],'question':case['question'],'facets':case['facets'],'solutions':{}}
 for label in ['A','B']:
  d=p/'runs'/assignment[label];final=load(d/'final.json');evidence=load(d/'delivered-evidence.json')
  out['solutions'][label]={'answer':final['answer'],'excerpts':[{k:e[k] for k in ['ref','path','start_line','end_line','content_sha256','text']} for e in evidence['excerpts']],'budget':{'calls':final['calls'],'additional_bytes':final['new_bytes'],'max_calls':4,'max_additional_bytes':8192}}
 packets.append(out)
with (p/'judge/packets.json').open('x') as f:json.dump({'label_notice':'Anonymous solutions; do not infer treatment from style. Judge correctness/support/completeness, not formatting.','cases':packets},f,ensure_ascii=False,indent=2);f.write('\n')
(p/'judge/packets-sha256.json').write_text(json.dumps({'packets.json':sha(p/'judge/packets.json')},indent=2)+'\n')
print('Twelve conclusions frozen, packets prepared; no labels or intermediate ledgers in evaluator packets.')
