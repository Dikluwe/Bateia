"""Lab-only, append-only broker for autonomous offline context selection.
No model, semantic scorer or product dependency. Review/deepen are existing APIs.
"""
import copy,fcntl,hashlib,json,sys,subprocess,time
from pathlib import Path
from jsonschema import Draft202012Validator
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];BIN='/tmp/bateia-review-autonomous'
load=lambda p:json.loads(p.read_text());sha=lambda b:hashlib.sha256(b).hexdigest()
CASES={c['id']:c for c in load(HERE/'cases.json')}
SCHEMAS={k:Draft202012Validator(load(HERE.parent/folder/'schema.json')) for k,folder in [('review','directed-review-implementation'),('deepen','directed-context-offline-spec')]}
def save(p,x):
 with p.open('x') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def excerpts(context):return (context['header']['seed']['excerpts'] if context['header']['seed'] else [])+[x for r in context['rounds'] for x in r['excerpts_added']]
def review_action(op,state,source,**kwargs):
 q={k:None for k in ('start','gap','assessment','proposal','call_id','result','failure','stop_reason')}
 q.update(schema_version='insight-directed-review-request-v1',operation=op,state=state,source=source,**kwargs);return q
def invoke(folder,mode,q,tag):
 errors=list(SCHEMAS[mode].iter_errors(q))
 if errors:raise ValueError('Request schema rejected; stop without retry. No raw source exposed.')
 req=folder/(tag+'-request.json');save(req,q)
 before=time.monotonic();run=subprocess.run([BIN,'idea','insights',mode,'--input',str(req)],cwd=ROOT,capture_output=True,timeout=40)
 save(folder/(tag+'-transport.json'),{'exit_code':run.returncode,'elapsed_seconds':time.monotonic()-before,'stderr':run.stderr.decode()})
 (folder/(tag+'-stdout.txt')).write_bytes(run.stdout)
 if run.returncode:raise RuntimeError('Native operation rejected; stop, do not retry: '+run.stderr.decode()[:500])
 result=json.loads(run.stdout);SCHEMAS[mode].validate(result);save(folder/(tag+'-report.json'),result);return result
def read_head(folder):
 closed=sorted(folder.glob('state-*-closed.json'))
 return load(closed[-1] if closed else sorted(folder.glob('state-*.json'))[-1])
def emit_view(state,new=None):
 x=state['context'];xs=excerpts(x);refmap={e['id']:f'E{i}' for i,e in enumerate(xs)}
 out={'case':state['case'],'context_id':x['id'],'remaining_calls':4-state['calls'],'remaining_new_bytes':8192-state['spent'],'terminal':state['terminal'],'new_excerpts':[dict(e,ref=refmap[e['id']]) for e in (xs if new is None else new)],'retained_references':[{'ref':refmap[e['id']],'id':e['id'],'path':e['path'],'start_line':e['start_line'],'end_line':e['end_line']} for e in xs], 'target_results':state.get('target_results',[]),'scope_coverage':state.get('scope_coverage',[])}
 if state['mode']=='review':out['ai_instructions']=state['native']['ai_instructions']
 return out
def init(runid,caseid,mode):
 folder=HERE/'runs'/runid;folder.mkdir(exist_ok=False);case=CASES[caseid];source=load(HERE/'sources'/f'{caseid}.json')
 q={'schema_version':'insight-directed-request-v1','policy_id':'offline-go-whole-gaps-v1','operation':'start','source':source,'seed':None,'previous':None,'session_limits':{'total_bytes':16384,'total_excerpts':64,'total_scopes':32,'rounds':6},'targets':[{'kind':'range','path':case['paths'][0],'start_line':1,'end_line':6}],'intent':{'question':case['question'],'focus_question':'Initial shared file prefix only.','gap':'Question implementation is not delivered.','completion_condition':'Retain prefix, do not infer behavior.'},'budget':{'additional_bytes':2048,'new_excerpts':8,'parse_bytes':262144,'ast_nodes':30000}}
 base=invoke(folder,'deepen',q,'00-base');current=base
 if mode=='review':
  orig=json.dumps(base,ensure_ascii=False,indent=2)+'\n';q=review_action('start',None,source,start={'review_key':runid,'budget_key':runid,'original':{'kind':'directed-context-report','id':base['context']['id'],'content_sha256':sha(orig.encode()),'json_text':orig},'context':base['context'],'gaps':[{'id':'question','version':1,'claim':case['question'],'scope':'Only frozen supplied pool; no remote experiments','completion_condition':'Answer the four facets with evidence or explicitly preserve missing facts.'}],'limits':{'calls':4,'additional_bytes':8192,'max_call_bytes':8192,'new_excerpts':8,'parse_bytes':262144,'ast_nodes':30000}})
  current=invoke(folder,'review',q,'00-review-start')
 state={'case':caseid,'mode':mode,'calls':0,'spent':0,'terminal':False,'native':current,'context':base['context']};save(folder/'state-00.json',state)
 save(folder/'initial-view.json',dict(emit_view(state),question=case['question'],facets=case['facets'],catalog=load(HERE/f'catalog-{caseid}.json')))
def step(folder,choice):
 state=read_head(folder);assert not state['terminal'];assert state['calls']<4 and state['spent']<8192
 n=state['calls']+1;save(folder/f'{n:02}-agent-choice.json',choice)
 b=choice['bytes'];assert isinstance(b,int) and 1<=b<=8192-state['spent'];assert choice['operation'] in ['extend','read'];assert 1<=len(choice['targets'])<=8
 reason=choice['reason'];assert isinstance(reason,str) and 1<=len(reason.encode())<=1000
 case=CASES[state['case']];source=load(HERE/'sources'/f"{state['case']}.json");prior=state['context'];oldxs=excerpts(prior)
 budget={'additional_bytes':b,'new_excerpts':8,'parse_bytes':262144,'ast_nodes':30000}
 gap=choice.get('gap','The answer is not yet fully supported.');condition=choice.get('completion_condition','Support the question facets or explicitly state unresolved limits.')
 intent={'question':case['question'],'focus_question':reason,'gap':gap,'completion_condition':condition}
 if state['mode']=='review':
  assert 'gap' in choice and 'completion_condition' in choice and 'references' in choice
  ids={f'E{i}':e['id'] for i,e in enumerate(oldxs)}
  refs=[{'kind':'excerpt','id':ids[x]} for x in choice['references']];assert refs
  current=state['native'];a={'gap_id':'question','gap_version':1,'context_id':prior['id'],'author':'isolated autonomous participant','prompt_version':'autonomous-agent-v1','decision':'NEED_CONTEXT' if choice['operation']=='read' else 'NEED_SCOPE_EXTENSION','reason':reason,'missing_fact':gap,'observation':choice.get('observation','Only delivered excerpts and catalogue are observed.'),'interpretation':choice.get('interpretation','The missing implementation requires a bounded read.'),'references':refs}
  current=invoke(folder,'review',review_action('assess',current['state'],source,assessment=a),f'{n:02}a-assess')
  proposal={'gap_id':'question','gap_version':1,'assessment_id':current['gap_views'][0]['assessment_id'],'context_id':prior['id'],'justification':reason,'operation':choice['operation'],'intent':intent,'targets':choice['targets'],'budget':budget}
  current=invoke(folder,'review',review_action('prepare',current['state'],source,proposal=proposal),f'{n:02}b-prepare');assert current['next_action']=='DISPATCH',current['next_action']
  current=invoke(folder,'review',review_action('dispatch',current['state'],source,call_id=current['pending']['call_id']),f'{n:02}c-dispatch')
  current=invoke(folder,'review',review_action('execute',current['state'],source,call_id=current['pending']['call_id']),f'{n:02}d-execute');report=current['last_result'];assert report is not None
 else:
  q={'schema_version':'insight-directed-request-v1','policy_id':'offline-go-whole-gaps-v1','operation':choice['operation'],'source':source,'seed':None,'previous':prior,'session_limits':prior['header']['session_limits'],'targets':choice['targets'],'intent':intent,'budget':budget}
  current=invoke(folder,'deepen',q,f'{n:02}-deepen');report=current
 context=report['context'];assert context['rounds'][:len(prior['rounds'])]==prior['rounds'];added=excerpts(context)[len(oldxs):]
 assert sum(len(e['text'].encode()) for e in added)==report['costs']['new_excerpt_bytes']
 state.update(calls=n,spent=state['spent']+report['costs']['new_excerpt_bytes'],context=context,native=current,target_results=report['target_results'],scope_coverage=report['scope_coverage'])
 assert state['spent']<=8192
 if state['mode']=='review':assert current['usage']['calls_used']==n and current['usage']['payload_used']==state['spent']
 save(folder/f'state-{n:02}.json',state);out=emit_view(state,added);save(folder/f'{n:02}-view.json',out);return out
def finish(folder,answer):
 state=read_head(folder);assert not state['terminal'] and not (folder/'final.json').exists()
 assert isinstance(answer['answer'],str) and len(answer['answer'].split())<=200
 xs=excerpts(state['context']);ids={f'E{i}' for i in range(len(xs))}
 for group in __import__('re').findall(r'\[(E[0-9,E]+)\]',answer['answer']):
  for ref in group.split(','):assert ref in ids,ref
 assert answer['stop_reason'] and answer.get('protocol_compliance')=='Only broker-delivered evidence and catalogue used; no external files, other runs or oracle read.'
 save(folder/'final.json',dict(answer,answer_sha256=sha(answer['answer'].encode()),context_id=state['context']['id'],calls=state['calls'],new_bytes=state['spent']))
 if state['mode']=='review':
  source=load(HERE/'sources'/f"{state['case']}.json");current=state['native'];suff=answer.get('local_sufficient',False)
  refs=[{'kind':'excerpt','id':x['id']} for x in xs[1:]] or [{'kind':'excerpt','id':xs[0]['id']}]
  a={'gap_id':'question','gap_version':1,'context_id':state['context']['id'],'author':'isolated autonomous participant','prompt_version':'autonomous-agent-v1','decision':'SUFFICIENT_LOCAL_GAP' if suff else 'STOP_INCOMPLETE','reason':answer['stop_reason'][:1200],'missing_fact':answer.get('remaining_unknowns','No further local claim.')[:1200],'observation':'Final answer is frozen in final.json.','interpretation':'Ledger closure is not semantic proof.','references':refs[:32]}
  current=invoke(folder,'review',review_action('assess',current['state'],source,assessment=a),'05-final-assess')
  current=invoke(folder,'review',review_action('stop',current['state'],source,stop_reason='PARTICIPANT_FINISHED'),'05-final-stop');state['native']=current
 state['terminal']=True;save(folder/f'state-{state["calls"]:02}-closed.json',state)
 save(folder/'delivered-evidence.json',{'excerpts':[dict(x,ref=f'E{i}') for i,x in enumerate(xs)],'scope_coverage':state.get('scope_coverage',[])})
 return {'finished':True,'answer_sha256':sha(answer['answer'].encode()),'calls':state['calls'],'new_bytes':state['spent']}
if __name__=='__main__':
 if sys.argv[1]=='--init':init(*sys.argv[2:]);sys.exit(0)
 runid,command=sys.argv[1:3];assert __import__('re').fullmatch('R[0-9]{2}',runid);folder=HERE/'runs'/runid;assert folder.is_dir()
 with (folder/'.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  if command=='view':out=load(folder/'initial-view.json')
  elif command=='fetch':out=step(folder,load(Path(sys.argv[3])))
  elif command=='finish':out=finish(folder,load(Path(sys.argv[3])))
  else:raise ValueError(command)
  print(json.dumps(out,ensure_ascii=False,indent=2))
