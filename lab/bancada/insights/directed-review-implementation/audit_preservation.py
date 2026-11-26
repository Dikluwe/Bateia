"""Audit all original bytes; reverse only the seven authorized edits in memory."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent

def restore(path,data):
    s=data.decode()
    if path=='00_nucleo/arquitetura/README.md':return ''.join(x for x in s.splitlines(keepends=True) if not x.startswith('| Revisão dirigida offline |')).encode()
    if path=='00_nucleo/contratos/README.md':return s.split('\nA revisão dirigida offline é materializada pelo [passo0171]',1)[0].encode()
    if path=='00_nucleo/passos/README.md':return s.split('\n- [0171 — Materializar revisão dirigida offline]',1)[0].encode()
    if path in ('00_nucleo/prompts/02_shell/cli/idea_insights.md','00_nucleo/prompts/02_shell/cli/idea_insights_test.md'):return s.split('\n\n## 0171 — Revisão dirigida offline\n\n',1)[0].encode()
    if path=='02_shell/cli/idea_insights.go':return s.replace('\tif len(args) > 0 && args[0] == "review" {\n\t\treturn runInsightDirectedReview(args[1:], stdout)\n\t}\n','',1).encode()
    if path=='02_shell/cli/idea_insights_test.go':return s.split('\nfunc TestInsightReviewDispatchRequiresInput',1)[0].encode()
    return None

baseline=json.loads((HERE/'before.json').read_text());modified=[];bad=[]
for x in baseline['files']:
    p=ROOT/x['path'];assert p.is_file(),x['path'];data=p.read_bytes()
    if hashlib.sha256(data).hexdigest()==x['sha256']:continue
    modified.append(x['path']);restored=restore(x['path'],data)
    if restored is None or hashlib.sha256(restored).hexdigest()!=x['sha256']:bad.append(x['path'])
assert not bad,bad
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();assert head==baseline['head']
record={'preexisting_files':len(baseline['files']),'head_unchanged':head,'authorized_modified_files':modified,'authorized_changes_reversed_in_memory_and_hash_verified':True,'unexpected_changes':bad,'original_local_changes_and_historical_artifacts_preserved':True,'existing_deepening_and_exploration_code_unchanged':True}
(HERE/'preservation.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'preexisting_files':len(baseline['files']),'authorized_edits':len(modified),'unexpected_changes':bad}))
