"""Append receipts from already-frozen conclusions; no retrieval or answer rewriting.
Closure is recorded after oracle inspection, not represented as an independent assessment.
"""
import hashlib,json,subprocess
from pathlib import Path
from jsonschema import Draft202012Validator
p=Path(__file__).resolve().parent; root=p.parents[3]
v=Draft202012Validator(json.loads((p.parent/'directed-review-implementation/schema.json').read_text()))
manifest=json.loads((p/'conclusions-sha256.json').read_text()); summary=[]
for c in json.loads((p/'cases.json').read_text()):
 d=p/c['case']; f=d/'conclusion-directed.md'; assert hashlib.sha256(f.read_bytes()).hexdigest()==manifest[str(f.relative_to(p))]
 current=json.loads((d/'2e-directed-flow-report.json').read_text());source=json.loads((d/'01-review-start-request.json').read_text())['source']; refs=json.loads((d/'references.json').read_text())
 def invoke(op,step,**kwargs):
  req={k:None for k in ('start','gap','assessment','proposal','call_id','result','failure','stop_reason')}
  req.update(schema_version='insight-directed-review-request-v1',operation=op,state=current['state'],source=source,**kwargs)
  v.validate(req); name=d/(step+'-request.json'); assert not name.exists();name.write_text(json.dumps(req,ensure_ascii=False,indent=2)+'\n')
  r=subprocess.run(['/tmp/bateia-review-conclusion-quality','idea','insights','review','--input',str(name)],cwd=root,capture_output=True,check=True,timeout=30)
  out=json.loads(r.stdout);v.validate(out);(d/(step+'-report.json')).write_bytes(r.stdout);return out
 complete=c['case'] in ['fast-cache','disk-cache']
 assessment={'gap_id':'claim','gap_version':1,'context_id':current['context']['id'],'author':'Codex; frozen conclusion recorded after oracle inspection','prompt_version':'paired-quality-protocol-v1','decision':'SUFFICIENT_LOCAL_GAP' if complete else 'NEED_SOURCE','reason':f.read_text().strip(),'missing_fact':'None for the bounded local question.' if complete else 'Helper/caller implementations identified as missing in the frozen conclusion.','observation':'Only E1/E2 payload supports the frozen answer.','interpretation':'Do not equate coverage or ledger closure with semantic proof.','references':[{'kind':'excerpt','id':r['id']} for k,r in refs.items() if k!='E0']}
 before=current
 current=invoke('assess','03-final-assess',assessment=assessment)
 current=invoke('stop','04-final-stop',stop_reason='LOCAL_QUESTION_ANSWERED' if complete else 'CALL_LIMIT_WITH_UNRESOLVED_HELPERS')
 assert current['context']==before['context'] and current['usage']==before['usage'] and current['next_action']=='CLOSED'
 summary.append({'case':c['case'],'decision':assessment['decision'],'context_unchanged':True,'usage_unchanged':True,'next_action':current['next_action']})
(p/'closure.json').write_text(json.dumps({'timing':'Recorded after oracle inspection from immutable conclusions; not a new independent semantic judgment.','cases':summary},indent=2)+'\n')
print('Six ledgers closed; no additional retrieval or usage.')
