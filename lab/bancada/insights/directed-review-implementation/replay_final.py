"""Golden-input compatibility replay of the final binary, without rewriting experiments.

These are test-data replications of saved states, not new autonomous investigations.
"""
import hashlib,json
from pathlib import Path
import subprocess,sys
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
binary=Path(sys.argv[1]).resolve()
assert not (HERE/'final-replay.json').exists()
review=Draft202012Validator(json.loads((HERE/'schema.json').read_text()))
native=Draft202012Validator(json.loads((ROOT/'lab/bancada/insights/directed-context-offline-spec/schema.json').read_text()))
sha=lambda b:hashlib.sha256(b).hexdigest()
rows=[]
for path in sorted(HERE.glob('[0-9][0-9][0-9]-*-request.json')):
    raw=path.read_bytes();request=json.loads(raw);mode='review' if request['schema_version']=='insight-directed-review-request-v1' else 'deepen'
    run=subprocess.run([str(binary),'idea','insights',mode,'--input',str(path)],cwd=ROOT,capture_output=True,timeout=40)
    assert run.returncode==0,(path.name,run.stderr.decode())
    output=json.loads(run.stdout);(review if mode=='review' else native).validate(output)
    expected=path.with_name(path.name.replace('-request.json','-report.json')).read_bytes()
    assert run.stdout==expected,('Final output changed',path.name)
    rows.append({'request':path.name,'request_sha256':sha(raw),'identical_output_sha256':sha(expected),'mode':mode,'passed':True})
result={'scope':'compatibility replay of saved valid fixtures, not independent research','binary':str(binary),'binary_sha256':sha(binary.read_bytes()),'requests':rows,'all_outputs_identical':True,'count':len(rows)}
(HERE/'final-replay.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'final_binary_replay_cases':len(rows),'all_outputs_identical':True}))
