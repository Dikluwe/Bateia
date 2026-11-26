"""Collect matched evidence. No semantic answers or oracle are generated here."""
import copy,hashlib,json
from pathlib import Path
import subprocess,sys
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
binary=Path(sys.argv[1]).resolve();sha=lambda b:hashlib.sha256(b).hexdigest()
assert not (HERE/'collection.json').exists()
cases=json.loads((HERE/'cases.json').read_text())
review_validator=Draft202012Validator(json.loads((HERE.parent/'directed-review-implementation/schema.json').read_text()))
native_validator=Draft202012Validator(json.loads((HERE.parent/'directed-context-offline-spec/schema.json').read_text()))
protocol=ROOT/'00_nucleo/experimentos/avaliar-qualidade-conclusoes-revisao-dirigida-2026-11-16.md'
frozen=[Path(__file__).resolve(),HERE/'cases.json',protocol,binary]
fp=[{'path':str(p),'sha256':sha(p.read_bytes())} for p in frozen]
(HERE/'collection-exante.json').write_text(json.dumps(fp,indent=2)+'\n')
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
rows=[]
for case in cases:
 label=case['case'];folder=HERE/label;folder.mkdir(exist_ok=False)
 def save(name,obj):
  with (folder/name).open('x') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
 def invoke(mode,req,step):
  (review_validator if mode=='review' else native_validator).validate(req)
  save(step+'-request.json',req)
  run=subprocess.run([str(binary),'idea','insights',mode,'--input',str(folder/(step+'-request.json'))],cwd=ROOT,capture_output=True,timeout=30)
  assert run.returncode==0,(label,step,run.stderr.decode())
  out=json.loads(run.stdout);(review_validator if mode=='review' else native_validator).validate(out)
  (folder/(step+'-report.json')).write_bytes(run.stdout)
  return out
 def action(op,state):
  req={k:None for k in ('state','start','gap','assessment','proposal','call_id','result','failure','stop_reason')}
  req.update(schema_version='insight-directed-review-request-v1',operation=op,state=state,source=source)
  return req
 raw=subprocess.check_output(['git','show',head+':'+case['path']],cwd=ROOT)
 source={'repository':{'owner':'Dikluwe','repo':'Bateia','commit':head},'files':[{'path':case['path'],'content':raw.decode(),'content_sha256':sha(raw)}]}
 common={'schema_version':'insight-directed-request-v1','policy_id':'offline-go-whole-gaps-v1','operation':'start','source':source,'seed':None,'previous':None,'session_limits':{'total_bytes':32768,'total_excerpts':64,'total_scopes':16,'rounds':8},'targets':[{'kind':'range','path':case['path'],'start_line':1,'end_line':6}],
 'intent':{'question':case['question'],'focus_question':'Retain only the initial file prefix.','gap':'The implementation is not yet delivered.','completion_condition':'Keep the prefix without inferring function behavior.'},'budget':{'additional_bytes':2048,'new_excerpts':4,'parse_bytes':65536,'ast_nodes':10000}}
 base=invoke('deepen',common,'00-shared-base');orig=json.dumps(base,ensure_ascii=False,indent=2)+'\n'
 start=action('start',None);start['start']={'review_key':label,'budget_key':label+'-shared','original':{'kind':'directed-context-report','id':base['context']['id'],'content_sha256':sha(orig.encode()),'json_text':orig},'context':base['context'],
 'gaps':[{'id':'claim','version':1,'claim':case['question'],'scope':'Supplied code and its explicit limitations','completion_condition':'Support the four preregistered facets or explicitly preserve unresolved facets.'}],
 'limits':{'calls':2,'additional_bytes':4096,'max_call_bytes':4096,'new_excerpts':4,'parse_bytes':65536,'ast_nodes':10000}}
 current=invoke('review',start,'01-review-start');native=base;spent=0;calls=[]
 for index in range(2):
  remaining=4096-spent
  if remaining<=0:break
  targets=case['targets']
  if index==0:op='extend';selected=targets[0];limit=min(2048,remaining)
  elif len(targets)>1:op='extend';selected=targets[1];limit=remaining
  else:
   scope_id=current['last_result']['target_results'][0]['scope_id']
   if scope_id is None:break
   coverage=next(x for x in current['last_result']['scope_coverage'] if x['scope_id']==scope_id)
   if coverage['state']=='COMPLETE':break
   op='read';selected={'kind':'scope','scope_id':scope_id};limit=remaining
  context=current['context'];xs=(context['header']['seed']['excerpts'] if context['header']['seed'] else [])+[x for r in context['rounds'] for x in r['excerpts_added']]
  a=action('assess',current['state']);a['assessment']={'gap_id':'claim','gap_version':1,'context_id':context['id'],'author':'Codex evidence-collection phase','prompt_version':'paired-quality-protocol-v1','decision':'NEED_CONTEXT' if op=='read' else 'NEED_SCOPE_EXTENSION',
  'reason':'Collect the preregistered code unit without judging its behavior yet.','missing_fact':'The target implementation has not been delivered completely.','observation':'Use only received evidence.','interpretation':'No semantic conclusion is assigned during collection.','references':[{'kind':'excerpt','id':xs[0]['id']}]}
  current=invoke('review',a,f'{index+1}a-assess')
  prop=action('prepare',current['state']);prop['proposal']={'gap_id':'claim','gap_version':1,'assessment_id':current['gap_views'][0]['assessment_id'],'context_id':current['context']['id'],'justification':'The preregistered question requires this named unit.','operation':op,
   'intent':{'question':case['question'],'focus_question':'Read only the named unit under the shared cap.','gap':'The selected implementation is not yet supported.','completion_condition':'Deliver the unit or preserve missing ranges and stop at the budget.'},'targets':[selected],
   'budget':{'additional_bytes':limit,'new_excerpts':4,'parse_bytes':65536,'ast_nodes':10000}}
  current=invoke('review',prop,f'{index+1}b-prepare');assert current['next_action']=='DISPATCH'
  req=current['pending']['request'];assert req['previous']==native['context']
  baseline=invoke('deepen',req,f'{index+1}c-previous-flow')
  dispatch=action('dispatch',current['state']);dispatch['call_id']=current['pending']['call_id'];sent=invoke('review',dispatch,f'{index+1}d-dispatch')
  execute=action('execute',sent['state']);execute['call_id']=sent['pending']['call_id'];current=invoke('review',execute,f'{index+1}e-directed-flow')
  assert current['last_result']==baseline and current['context']==baseline['context']
  assert current['context']['rounds'][:len(native['context']['rounds'])]==native['context']['rounds']
  native=baseline;spent+=baseline['costs']['new_excerpt_bytes'];assert spent<=4096
  calls.append({'call':index+1,'target':selected,'limit':limit,'new_bytes':baseline['costs']['new_excerpt_bytes'],'identical_reports':True})
 context=current['context'];xs=(context['header']['seed']['excerpts'] if context['header']['seed'] else [])+[x for r in context['rounds'] for x in r['excerpts_added']]
 evidence={'case':label,'question':case['question'],'facets':case['facets'],'initial_context_id':base['context']['id'],'context_id':context['id'],
  'budget':{'calls_used_per_arm':len(calls),'max_calls_per_arm':2,'new_bytes_per_arm':spent,'max_new_bytes_per_arm':4096},
  'excerpts':xs,'coverage':native['scope_coverage'],'notes':'Only these excerpts and locators may support the conclusions; raw request source is not delivered evidence.'}
 save('evidence.json',evidence)
 text='QUESTION: '+case['question']+'\nFACETS:\n'+'\n'.join(f'{i+1}. {x}' for i,x in enumerate(case['facets']))+'\n'
 for x in xs:text+=f"\n[{x['id']}] {x['path']}:{x['start_line']}-{x['end_line']}\n{x['text']}\n"
 text+='\nCOVERAGE: '+json.dumps(native['scope_coverage'])+'\nBUDGET: '+json.dumps(evidence['budget'])+'\n'
 (folder/'evidence.txt').write_text(text)
 save('directed-instructions.json',{'agent_prompt_version':current['agent_prompt_version'],'ai_instructions':current['ai_instructions']})
 rows.append({'case':label,'calls':calls,'same_evidence':True,'new_bytes_per_arm':spent,'calls_per_arm':len(calls),'context_id':context['id']})
 print(json.dumps({'case':label,'calls':len(calls),'new_bytes_per_arm':spent,'matched_evidence':True}),flush=True)
assert all(sha(Path(x['path']).read_bytes())==x['sha256'] for x in fp)
(HERE/'collection.json').write_text(json.dumps({'cases':rows,'same_budget_and_evidence':True,'exante_unchanged':True,'source_commit':head,'semantic_answers_generated':False},indent=2)+'\n')
