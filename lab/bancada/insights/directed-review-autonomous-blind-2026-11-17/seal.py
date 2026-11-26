"""Finalize append-only Lab manifests and verify links; no product mutations."""
import hashlib,json,os,re,subprocess,sys
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[3];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();load=lambda p:json.loads(p.read_text())
subprocess.run([sys.executable,str(P/'audit.py')],cwd=ROOT,check=True,capture_output=True)
for fp in load(P/'judgments-frozen.json'):assert sha(P/fp['path'])==fp['sha256']
assert all(v['exit_code']==0 for v in load(P/'verification/verification.json').values())
links=[]
for href in re.findall(r'\]\(([^)]+)\)',(P/'README.md').read_text()):
 target=(P/href.split('#')[0]);assert target.exists() or target in [P/'seal.json',P/'manifest.json'],href;links.append(href)
old={f['path'] for f in load(P/'before.json')['files']};new=[]
for directory,dirs,files in os.walk(ROOT):
 dirs[:]=[d for d in dirs if d not in {'.git','.codex','.cache','__pycache__'}]
 for name in files:
  f=Path(directory)/name
  if f.is_file() and str(f.relative_to(ROOT)) not in old:new.append(str(f.relative_to(ROOT)))
prefix=str(P.relative_to(ROOT))+'/'
protocol='00_nucleo/experimentos/revisao-dirigida-autonoma-cega-2026-11-17.md'
assert all(f.startswith(prefix) or f==protocol for f in new),[f for f in new if not f.startswith(prefix) and f!=protocol]
(P/'seal.json').write_text(json.dumps({'new_files_only_declared_study_paths':True,'readme_links_checked':len(links),'judgments_and_author_outputs_unchanged':True,'canonical_verification_all_pass':True,'preservation_and_native_mechanics_audit_pass':True,'not_a_proof_of_semantic_accuracy_or_external_independence':True},indent=2)+'\n')
files=sorted(f for f in P.rglob('*') if f.is_file() and f.name!='manifest.json')+[ROOT/protocol]
(P/'manifest.json').write_text(json.dumps({'excludes':'manifest.json itself','files':[{'path':str(f.relative_to(ROOT)),'sha256':sha(f)} for f in files]},indent=2)+'\n')
for href in links:assert (P/href.split('#')[0]).exists(),href
print('Sealed:',len(files),'artifacts; old files, frozen prompts, answers, oracle and judgments preserved.')
