"""Emit a declarative companion schema from published DTO bounds; not runtime code."""
import copy
import json
from pathlib import Path
import re
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
native=json.loads((ROOT/'lab/bancada/insights/directed-context-offline-spec/schema.json').read_text())
def pascal(s):
    return ''.join({'id':'ID','sha256':'SHA256','ast':'AST'}.get(x,x.capitalize()) for x in s.split('_'))
types={'DC'+pascal(k):k for k in native['$defs']}
types.update(InsightDirectedContextRequest='request',InsightDirectedContextReport='report',DCTarget='target')
defs=copy.deepcopy(native['$defs'])
text=(ROOT/'01_core/domain/insight_directed_review.go').read_text()
objects=re.findall(r'type (\w+) struct \{(.*?)\n\}',text,re.S)
for name,_ in objects: types[name]=name

def shape(t):
    if t.startswith('*'): return {'anyOf':[{'type':'null'},shape(t[1:])]}
    if t.startswith('[]'):return {'type':'array','items':shape(t[2:])}
    if t in types:return {'$ref':'#/$defs/'+types[t]}
    return {'type':{'string':'string','int':'integer','bool':'boolean'}[t]}

for name,body in objects:
    fields={}
    for _,typ,tags in re.findall(r'\n\s*(\w+)\s+(\S+)\s+`([^`]+)`',body):
        key=re.search(r'json:"([^"]+)"',tags)[1];prop=shape(typ)
        bounds=dict(re.findall(r'(dc\w+):"([^"]+)"',tags))
        target=prop['anyOf'][1] if 'anyOf' in prop else prop
        kind=target.get('type')
        if 'dcmin' in bounds:target[{'integer':'minimum','string':'minLength','array':'minItems'}[kind]]=int(bounds['dcmin'])
        if 'dcmax' in bounds:
            target[{'integer':'maximum','string':'maxLength','array':'maxItems'}[kind]]=int(bounds['dcmax'])
            if kind=='string':target['x-maxUtf8Bytes']=int(bounds['dcmax'])
        if 'dcenum' in bounds:target['enum']=bounds['dcenum'].split('|')
        if 'dcpattern' in bounds:target['pattern']=bounds['dcpattern']
        fields[key]=prop
    defs[name]={'type':'object','properties':fields,'required':list(fields),'additionalProperties':False}

def discriminate(name,key,mapping,payloads,base=None):
    rules=[]
    for kind,used in mapping.items():
        props={p:({'not':{'type':'null'}} if p in used else {'type':'null'}) for p in payloads}
        if base:props.update(base(kind))
        rules.append({'if':{'properties':{key:{'const':kind}}},'then':{'properties':props}})
    defs[name]['allOf']=rules

discriminate('InsightDirectedReviewRequest','operation',{'start':['start'],'gap':['gap'],'assess':['assessment'],'prepare':['proposal'],'dispatch':['call_id'],'execute':['call_id'],'accept':['call_id','result'],'fail':['call_id','failure'],'abandon':['call_id'],'stop':['stop_reason']},['start','gap','assessment','proposal','call_id','result','failure','stop_reason'],lambda op:{'state':{'type':'null'} if op=='start' else {'not':{'type':'null'}}})
discriminate('ReviewEvent','kind',{'GAP':['gap'],'ASSESS':['assessment'],'PREPARE':['proposal'],'DISPATCH':['call_id'],'ACCEPT':['call_id','result'],'FAIL':['call_id','failure'],'ABANDON':['call_id'],'STOP':['stop_reason']},['gap','assessment','proposal','call_id','result','failure','stop_reason'])
schema={'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:bateia:directed-review:v1','description':'Shape only. Integrity, replay, byte limits and budgets require Go admission. RV1 uses C1 without altering legacy identities.','x-maxInputBytes':8<<20,'x-maxCanonicalStateBytes':2<<20,'oneOf':[{'$ref':'#/$defs/InsightDirectedReviewRequest'},{'$ref':'#/$defs/InsightDirectedReviewReport'}],'$defs':defs}
Draft202012Validator.check_schema(schema)
(HERE/'schema.json').write_text(json.dumps(schema,indent=2)+'\n')
print('Review schema meta-validation passed.')
