"""Paired native CLI comparison, explicit investigator assessments, no model calls."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
binary=sys.argv[1] if len(sys.argv)>1 else '/tmp/bateia-directed-review'
assert not (HERE/'comparison.json').exists(), 'Use a fresh experiment; do not overwrite receipts.'
review_validator=Draft202012Validator(json.loads((HERE/'schema.json').read_text()))
native_validator=Draft202012Validator(json.loads((ROOT/'lab/bancada/insights/directed-context-offline-spec/schema.json').read_text()))
sha=lambda b:hashlib.sha256(b).hexdigest()

def save(name,value):
    with (HERE/name).open('x') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')

frozen=[Path(__file__).resolve(),ROOT/'00_nucleo/experimentos/comparar-revisao-dirigida-offline-0171.md',ROOT/'00_nucleo/contratos/revisao-dirigida-offline-v1.md',HERE/'schema.json',Path(binary).resolve()]
fingerprints=[{'path':str(p),'sha256':sha(p.read_bytes())} for p in frozen]
save('comparison-exante.json',fingerprints)
serial=0
records=[]
def invoke(mode,value,label):
    global serial
    serial+=1;name=f'{serial:03d}-{label}'
    (review_validator if mode=='review' else native_validator).validate(value)
    save(name+'-request.json',value)
    run=subprocess.run([binary,'idea','insights',mode,'--input',str(HERE/(name+'-request.json'))],cwd=ROOT,capture_output=True,timeout=40)
    assert run.returncode==0,(name,run.stderr.decode())
    report=json.loads(run.stdout);(review_validator if mode=='review' else native_validator).validate(report)
    (HERE/(name+'-report.json')).write_bytes(run.stdout)
    return report

def empty(op,source,state=None):
    r={k:None for k in ('state','start','gap','assessment','proposal','call_id','result','failure','stop_reason')}
    r.update(schema_version='insight-directed-review-request-v1',operation=op,source=source,state=state)
    return r

def all_excerpts(c):
    return (c['header']['seed']['excerpts'] if c['header']['seed'] else [])+[x for r in c['rounds'] for x in r['excerpts_added']]

def start(label,source,base,gap_ids):
    raw=json.dumps(base,ensure_ascii=False,indent=2)+'\n'
    req=empty('start',source)
    req['start']={'review_key':label,'budget_key':label+'-shared','original':{'kind':'directed-context-report','id':base['context']['id'],'content_sha256':sha(raw.encode()),'json_text':raw},'context':base['context'],
                  'gaps':[{'id':g,'version':1,'claim':'Explain '+g,'scope':'Only the requested supplied units','completion_condition':'Deliver the named unit and judge this local claim.'} for g in gap_ids],
                  'limits':{'calls':2,'additional_bytes':4096,'max_call_bytes':4096,'new_excerpts':4,'parse_bytes':65536,'ast_nodes':10000}}
    return invoke('review',req,label+'-start')

def assess(label,source,out,gap,decision,refs=None):
    req=empty('assess',source,out['state']);req['assessment']={'gap_id':gap,'gap_version':1,'context_id':out['context']['id'],'author':'Codex guided investigator','prompt_version':'directed-review-agent-v1','decision':decision,
      'reason':'Known-case code inspection; not an autonomous semantic classification.','missing_fact':'The requested definition/condition is not yet supported.' if decision!='SUFFICIENT_LOCAL_GAP' else '',
      'observation':'Use only the delivered excerpts and scope metadata.','interpretation':'The supplied citation is an attributed support claim, not a verified effect.',
      'references':refs or [{'kind':'excerpt','id':all_excerpts(out['context'])[0]['id']}]}
    return invoke('review',req,label+'-assess')

def prepare(label,source,out,gap,op,targets,limit):
    view=next(g for g in out['gap_views'] if g['gap']['id']==gap)
    req=empty('prepare',source,out['state']);req['proposal']={'gap_id':gap,'gap_version':1,'assessment_id':view['assessment_id'],'context_id':out['context']['id'],
       'justification':'Inspect only the explicitly named unit for this declared local claim.','operation':op,
       'intent':{'question':out['context']['header']['root_question'],'focus_question':'Read the named definition without replacing old evidence.','gap':'The unit needed for this local claim is still missing.','completion_condition':'Deliver that unit or report a bounded omission.'},
       'targets':targets,'budget':{'additional_bytes':limit,'new_excerpts':4,'parse_bytes':65536,'ast_nodes':10000}}
    return invoke('review',req,label+'-prepare')

def paired(label,source,out):
    assert out['next_action']=='DISPATCH'
    native_req=out['pending']['request'];baseline=invoke('deepen',native_req,label+'-baseline')
    previous=copy.deepcopy(out['context']);call_id=out['pending']['call_id']
    req=empty('dispatch',source,out['state']);req['call_id']=call_id;sent=invoke('review',req,label+'-dispatch')
    req=empty('execute',source,sent['state']);req['call_id']=call_id;done=invoke('review',req,label+'-execute')
    assert done['last_result']==baseline and done['context']==baseline['context']
    assert done['context']['rounds'][:len(previous['rounds'])]==previous['rounds']
    record={'case':label,'same_native_report':True,'same_payload_and_context':True,'prior_rounds_preserved':True,'new_bytes':baseline['costs']['new_excerpt_bytes'],
            'review_calls_used':done['usage']['calls_used'],'review_new_bytes_used':done['usage']['payload_used'],
            'review_admission_costs':done['admission_costs'],'native_costs':baseline['costs']}
    records.append(record)
    print(json.dumps({'case':label,'new_bytes':record['new_bytes'],'equal_retrieval':True,'calls':record['review_calls_used']}),flush=True)
    return done

def target(path,name,receiver=None):return {'kind':'symbol','path':path,'name':name,'receiver':receiver}

def fresh(label,path,question):
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    raw=subprocess.check_output(['git','show',head+':'+path],cwd=ROOT)
    source={'repository':{'owner':'Dikluwe','repo':'Bateia','commit':head},'files':[{'path':path,'content':raw.decode(),'content_sha256':sha(raw)}]}
    req={'schema_version':'insight-directed-request-v1','policy_id':'offline-go-whole-gaps-v1','operation':'start','source':source,'seed':None,'previous':None,
         'intent':{'question':question,'focus_question':'Retain a bounded initial file prefix.','gap':'The named implementation has not been delivered.','completion_condition':'Keep the prefix without claiming the function is known.'},
         'session_limits':{'total_bytes':32768,'total_excerpts':64,'total_scopes':16,'rounds':16},'targets':[{'kind':'range','path':path,'start_line':1,'end_line':6}],
         'budget':{'additional_bytes':2048,'new_excerpts':4,'parse_bytes':65536,'ast_nodes':10000}}
    return source,invoke('deepen',req,label+'-base')

# Known normalizer regression, with the exact historical context retained.
history=ROOT/'lab/bancada/insights/directed-context-offline-implementation'
old_request=json.loads((history/'02-read-request.json').read_text());base=json.loads((history/'02-read-report.json').read_text());source=old_request['source']
normal=start('normalizer',source,base,['normalizer'])
normal=assess('normalizer-initial',source,normal,'normalizer','NEED_SCOPE_EXTENSION')
normal=paired('normalizer-first',source,prepare('normalizer-first',source,normal,'normalizer','extend',[target('01_core/usecase/insight_exploration.go','normalizeInsightExploration')],2048))
assert normal['last_result']['costs']['new_excerpt_bytes']==0
scope=normal['last_result']['target_results'][0]['scope_id']
normal=assess('normalizer-missing-body',source,normal,'normalizer','NEED_CONTEXT',[{'kind':'scope','id':scope}])
normal=paired('normalizer-second',source,prepare('normalizer-second',source,normal,'normalizer','read',[{'kind':'scope','scope_id':scope}],4096))
assert normal['usage']=={'calls_used':2,'payload_used':2552,'reserved_payload':0}
ref=normal['last_result']['context']['rounds'][-1]['excerpts_added'][0]
assert 'if request.AlgorithmIdeas {' in ref['text'] and 'request.ReviewAlternatives = true' in ref['text']
normal=assess('normalizer-resolved',source,normal,'normalizer','SUFFICIENT_LOCAL_GAP',[{'kind':'excerpt','id':ref['id']}]);assert normal['next_action']=='STOP'
req=empty('stop',source,normal['state']);req['stop_reason']='Local normalizer gap resolved; no third retrieval.';normal=invoke('review',req,'normalizer-stop')

# Other real functions, not used as retrieval targets in the earlier pilots.
path='03_infra/runworker/local_queue.go';source,base=fresh('reservations',path,'How do reservation Commit and Release enforce one-time consumption?')
queue=start('reservations',source,base,['commit','release','worker'])
for gap,name in [('commit','Commit'),('release','Release')]:
    queue=assess('reservation-'+gap,source,queue,gap,'NEED_SCOPE_EXTENSION')
    queue=paired('reservation-'+gap,source,prepare('reservation-'+gap,source,queue,gap,'extend',[target(path,name,'*localReservation')],2048))
    excerpt=queue['last_result']['context']['rounds'][-1]['excerpts_added'][0]
    assert '.once.Do(' in excerpt['text']
    queue=assess('reservation-'+gap+'-resolved',source,queue,gap,'SUFFICIENT_LOCAL_GAP',[{'kind':'excerpt','id':excerpt['id']}])
queue=assess('reservation-third-gap',source,queue,'worker','NEED_SCOPE_EXTENSION')
blocked=prepare('reservation-third-gap',source,queue,'worker','extend',[target(path,'worker','*LocalQueue')],1024)
assert blocked['next_action']=='STOP' and blocked['stop_reason']=='CALL_LIMIT' and blocked['state']==queue['state']
# Deliberate misuse probe outside the review policy, not a fair-workflow baseline error.
probe={'schema_version':'insight-directed-request-v1','policy_id':'offline-go-whole-gaps-v1','operation':'extend','source':source,'seed':None,'previous':queue['context'],
       'intent':{'question':queue['context']['header']['root_question'],'focus_question':'Negative control: third retrieval outside the cycle policy.','gap':'The review controller has no remaining call.','completion_condition':'Demonstrate the native API does not enforce a separate review-cycle quota.'},
       'session_limits':queue['context']['header']['session_limits'],'targets':[target(path,'worker','*LocalQueue')],
       'budget':{'additional_bytes':1024,'new_excerpts':4,'parse_bytes':65536,'ast_nodes':10000}}
raw_probe=invoke('deepen',probe,'negative-third-native-only')
assert raw_probe['costs']['new_excerpt_bytes']==529

path='01_core/parser/ast_analyzer.go';source,base=fresh('go-extraction',path,'What syntactic Go declarations does ExtractGoSymbols capture?')
extract=start('go-extraction',source,base,['extraction']);extract=assess('go-extraction',source,extract,'extraction','NEED_SCOPE_EXTENSION')
extract=paired('go-extraction',source,prepare('go-extraction',source,extract,'extraction','extend',[target(path,'ExtractGoSymbols')],4096))
ref=extract['last_result']['context']['rounds'][-1]['excerpts_added'][0]
assert '*ast.FuncDecl' in ref['text'] and '*ast.TypeSpec' in ref['text']
extract=assess('go-extraction-resolved',source,extract,'extraction','SUFFICIENT_LOCAL_GAP',[{'kind':'excerpt','id':ref['id']}]);assert extract['next_action']=='STOP' and extract['usage']['calls_used']==1
assert all(sha(Path(x['path']).read_bytes())==x['sha256'] for x in fingerprints)
save('comparison.json',{'paired_retrievals':records,'paired_count':len(records),'all_paired_reports_equal':True,
                       'negative_call_limit_probe':{'review_blocks_before_retrieval':True,'raw_deepen_accepts_third_by_design':True,'raw_extra_bytes':529,'is_baseline_contract_bug':False},
                       'early_sufficient_stop':{'calls_used':extract['usage']['calls_used'],'calls_unused':1,'preserves_unspent_budget':True},
                       'normalizer_gap':{'calls':2,'new_bytes':2552,'initial_history_bytes':4283,'result':'local normalization condition delivered'},
                       'mechanical_improvement':'Cycle budget, provenance and attributed review history are now checked by the product, previously manual in the Lab.',
                       'semantic_quality_improvement_demonstrated':False,'retrieval_selection_improvement_demonstrated':False,
                       'limits':'Known/guided cases, same author; new target functions are additional coverage, not independent holdout. Agent supplies semantic decisions; valid irrelevant citations are not rejected semantically.'})
