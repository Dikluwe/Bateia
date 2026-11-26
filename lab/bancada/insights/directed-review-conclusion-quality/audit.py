"""Audit preservation, frozen artifacts, paired receipts and mechanical bounds.
This does not grade semantic quality. It does not rerun native retrieval.
"""
import hashlib,json,os,re,subprocess
from pathlib import Path
from jsonschema import Draft202012Validator
p=Path(__file__).resolve().parent;root=p.parents[3]
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
load=lambda path:json.loads(path.read_text())
old=load(p/'before.json');changed=[x['path'] for x in old['files'] if not (root/x['path']).is_file() or sha(root/x['path'])!=x['sha256']]
assert not changed,changed
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()==old['head']
for name in ['first-pass-sha256.json','conclusions-sha256.json']:
 for f,h in load(p/name).items():assert sha(p/f)==h,f
for name in ['answer-protocol-sha256.json','collection-exante.json']:
 for x in load(p/name):
  f=Path(x['path']);f=f if f.is_absolute() else root/f
  assert sha(f)==x['sha256'],str(f)
validators={True:Draft202012Validator(load(p.parent/'directed-review-implementation/schema.json')),False:Draft202012Validator(load(p.parent/'directed-context-offline-spec/schema.json'))}
receipts=0; pairs=0
for c in load(p/'cases.json'):
 d=p/c['case']; evidence=load(d/'evidence.json'); refs=load(d/'references.json')
 base=load(d/'00-shared-base-report.json');last=base;spent=0
 for i in [1,2]:
  a=load(d/f'{i}c-previous-flow-report.json');b=load(d/f'{i}e-directed-flow-report.json')
  assert a==b['last_result'] and a['context']==b['context']
  previous=last['context']['rounds'];assert a['context']['rounds'][:len(previous)]==previous
  spent+=a['costs']['new_excerpt_bytes'];last=a;pairs+=1
 assert spent==evidence['budget']['new_bytes_per_arm'] and spent<=4096
 closed=load(d/'04-final-stop-report.json');original=load(d/'2e-directed-flow-report.json')
 assert closed['context']==original['context'] and closed['usage']==original['usage'] and closed['next_action']=='CLOSED'
 assert closed['usage']['calls_used']==2
 source=load(d/'00-shared-base-request.json')['source']['files'][0];text=source['content'].splitlines(keepends=True)
 for i,x in enumerate(evidence['excerpts']):
  assert x['text']==''.join(text[x['start_line']-1:x['end_line']])
  assert refs[f'E{i}']['id']==x['id']
  assert x['content_sha256']==source['content_sha256']
 for arm in ['previous','directed']:
  answer=(d/f'conclusion-{arm}.md').read_text();assert len(answer.split())<=160
  for citation in re.findall(r'\[(E[\d,E]+)\]',answer):
   for ref in citation.split(','):assert ref in refs
 for f in d.glob('*.json'):
  if f.name.endswith(('-request.json','-report.json')):
   x=load(f);validators['review' in x['schema_version']].validate(x);receipts+=1
j=load(p/'judgments.json');assert len(j['cases'])==6 and all(c['result']=='EMPATE' for c in j['cases'])
for c in j['cases']:
 for facet in c['facets']:
  for arm in ['previous','directed']:assert facet[arm]['quotation'] in (p/c['case']/f'conclusion-{arm}.md').read_text()
for x in load(p/'oracle-sources.json')['files']:assert sha(root/x['path'])==x['sha256']
assert all(x['exit_code']==0 for x in load(p/'verification.json').values())
# Relative Markdown artifact links must resolve. Product and protocol links are included.
links=0
for f in [p/'README.md']:
 for href in re.findall(r'\]\(([^)]+)\)',f.read_text()):
  target=f.parent/href.split('#')[0]
  assert target.exists() or target in [p/'audit.json',p/'manifest.json'],href;links+=1
oldpaths={x['path'] for x in old['files']};new=[]
for directory,dirs,files in os.walk(root):
 dirs[:]=[d for d in dirs if d not in {'.git','.codex','.cache','__pycache__'}]
 for file in files:
  path=Path(directory)/file;rel=str(path.relative_to(root))
  if rel not in oldpaths:new.append(rel)
allowed=str(p.relative_to(root))+'/'
protocol='00_nucleo/experimentos/avaliar-qualidade-conclusoes-revisao-dirigida-2026-11-16.md'
assert all(x.startswith(allowed) or x==protocol for x in new),[x for x in new if not x.startswith(allowed) and x!=protocol]
report={'preexisting_files_checked':len(old['files']),'preexisting_files_changed':changed,'head_unchanged':True,'frozen_prompts_protocol_collector_and_conclusions_unchanged':True,'native_schema_valid_receipts':receipts,'matched_native_report_pairs':pairs,'all_context_prefixes_preserved':True,'per_arm_additional_calls_max':2,'per_arm_additional_payload_max':4096,'all_answer_word_and_reference_bounds_pass':True,'six_ledgers_closed_without_additional_retrieval':True,'readme_links_checked':links,'new_files_only_in_declared_study_paths':True,'canonical_verification_all_pass':True,'semantic_judgment_is_manual_not_proven_by_this_audit':True}
(p/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
files=sorted(f for f in p.rglob('*') if f.is_file() and f.name!='manifest.json')+[root/protocol]
(p/'manifest.json').write_text(json.dumps({'excludes':'manifest.json itself','files':[{'path':str(f.relative_to(root)),'sha256':sha(f)} for f in files]},indent=2)+'\n')
for href in re.findall(r'\]\(([^)]+)\)',(p/'README.md').read_text()):
 assert (p/href.split('#')[0]).exists(),href
print(json.dumps(report))
