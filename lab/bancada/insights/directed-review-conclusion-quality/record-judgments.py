"""Serialize the author's manual facet judgments, NOT an automated semantic scorer.
Run after both sets of conclusions were frozen and the oracle inspected.
"""
import hashlib,json,subprocess
from pathlib import Path
p=Path(__file__).resolve().parent; root=p.parents[3]
cases=json.loads((p/'cases.json').read_text()); collection=json.loads((p/'collection.json').read_text());head=collection['source_commit']
# Each row: manual verdict, oracle fact / rationale, oracle locators,
# an actual quotation from the previous answer and from the directed answer.
S='SUPPORTED_CORRECT'; P='JUSTIFIED_PENDING'
rows={
'fast-cache':[
(S,'Get has no age comparison; lookup is protected and successful reads copy bytes.','03_infra/cache/fast_cache.go:40-51','não verifica idade','Get não faz teste temporal'),
(S,'PurgeOld ignores maxAge, returns 0,nil, and has no deletion or temporal boundary.','03_infra/cache/fast_cache.go:83-85','não remove entradas nem aplica fronteira temporal','ignora maxAge, não remove nada'),
(S,'No metadata inspection occurs in this no-op, including missing/malformed metadata.','03_infra/cache/fast_cache.go:83-85','não diferencia metadados ausentes ou malformados','nem tratamento de metadados ausentes ou malformados'),
(S,'These methods provide no automatic expiry or reclamation guarantee; neither answer generalizes absence to external lifecycle.','03_infra/cache/fast_cache.go:40-51,83-85','Não concluo que inexista outro mecanismo externo','um mecanismo externo não foi investigado')],
'disk-cache':[
(S,'TTL predicate is strictly greater, not greater-or-equal; valid decoded unexpired entries hit.','03_infra/cache/cache_store.go:65-90','a igualdade não satisfaz esse teste','Na igualdade, o teste de expiração não rejeita'),
(S,'Expired branch returns a miss and does not remove the file.','03_infra/cache/cache_store.go:85-87','sem remoção física','sem apagar o arquivo'),
(S,'NotExist and JSON decode errors yield miss,nil; other read errors are returned. This does not classify every semantically malformed but parseable JSON object.','03_infra/cache/cache_store.go:72-83','arquivo ausente ou JSON inválido vira miss sem erro','miss arquivo ausente, JSON inválido'),
(S,'Save records UTC timestamp and data, marshals and returns WriteFile. No atomic-write/fsync durability guarantee is established.','03_infra/cache/cache_store.go:93-111','não demonstram escrita atômica ou durabilidade','sem demonstrar persistência após falha ou escrita atômica')],
'screening-model':[
(P,'Finite weights are correctly stated; no separate intercept test exists. The delivered source lacks the model type; both preserve its representation as unknown. The full type has no separate intercept field, which cannot be credited retroactively.','01_core/usecase/screening_model_policy.go:14-36;01_core/domain/screening.go:58-69','A representação exata de intercepto permanece pendente','sua representação é uma lacuna'),
(S,'Finite thresholds must satisfy 0 <= drop < advance <= 1.','01_core/usecase/screening_model_policy.go:18-21','0 ≤ DropThreshold < AdvanceThreshold ≤ 1','0 ≤ DropThreshold < AdvanceThreshold ≤ 1'),
(S,'Each prior is checked for finiteness, with no range restriction in this validator.','01_core/usecase/screening_model_policy.go:30-34','Priors não recebem limite de faixa adicional','Priors não têm faixa adicional'),
(S,'Admission checks schema/status and numeric validity, not empirical predictive performance. Neither answer equates success to predictive evidence.','01_core/usecase/screening_model_policy.go:14-40','não demonstram qualidade preditiva','Admissão não prova qualidade preditiva')],
'license-markers':[
(S,'Recognition requires normalized complete-term equivalence plus bounded accepted header syntax; both explicitly leave the actual regex/constant outside delivered evidence.','01_core/usecase/license_recognition.go:14-74','A constante e o regex não foram entregues','O conteúdo exato da constante e do regex não foi entregue'),
(P,'Detector can accumulate IDs; caller assessLicense leaves unverified marker text inconclusive and treats root-document authority separately. Caller was not delivered; both decline to invent final conflict policy.','01_core/usecase/license_recognition.go:76-93;01_core/usecase/evidence.go:2140-2175','isso não revela como o chamador classifica o conflito','falta o chamador para determinar a classificação final de conflitos'),
(P,'Order MIT,Apache,MPL,GPL is supported. Exact matching uses allMarkers with AND of strings.Contains; helper not delivered, so both leave matching semantics unresolved.','01_core/usecase/license_recognition.go:76-93;01_core/usecase/evidence.go:2177-2184','falta allMarkers para precisar o tipo de correspondência','falta allMarkers para precisar a semântica da busca'),
(S,'A local textual result does not establish project-wide authority, compatibility or title. The full caller caveat agrees with this limitation, but is not retroactive evidence for an exact policy claim.','01_core/usecase/license_recognition.go:36-93;01_core/usecase/evidence.go:2173-2175','não basta para provar permissão de reúso','não demonstra permissão de reúso')],
'linked-tree':[
(S,'FetchTree rejects invalid candidate before delegating. Additional response limits/filtering described correctly.','03_infra/github/insight_reference_resolver.go:126-147','só delega depois desse guard','só delega depois desse guard'),
(P,'Guard calls both validators and checks canonical URL. Full helper requires 40 hex chars for SHA plus remote identity/path rules; helpers absent from delivered excerpts, correctly left pending by both.','03_infra/github/insight_reference_resolver.go:123-125;03_infra/github/implementation_search.go:52-75;03_infra/github/security.go:62-80','Faltam os helpers para determinar a sintaxe completa','não posso especificar todos os caracteres aceitos'),
(S,'Owner/repo/CommitID are passed in explicit git/trees endpoint and 256KiB bound.','03_infra/github/insight_reference_resolver.go:131','usando Owner, Repo e CommitID no endpoint','usa Owner, Repo e CommitID no endpoint'),
(S,'Local checks do not cryptographically prove remote content or commit existence/authenticity. Both bound the pinning conclusion to requested reference.','03_infra/github/insight_reference_resolver.go:123-147','não demonstra existência, autenticidade','não comprovam existência, autenticidade')],
 'target-baseline':[
(S,'Explicit repository checks and file count are described, without claiming complete hidden validator semantics.','01_core/usecase/insight_baseline.go:16-25','exige repository com duas partes não vazias','identidade exige owner/repo não vazios'),
(S,'Copies/sorts files; rejects duplicate/invalid paths, invalid UTF8 and size excess; checks content and manifest hashes.','01_core/usecase/insight_baseline.go:26-55','256 KiB por arquivo e 1 MiB total','256 KiB por arquivo e 1 MiB total'),
(P,'Canonical classes, normalization/projection and target_ IDs are visible. Full link acceptance additionally requires allowed classes/kinds, bounded references, valid content hashes and ranges, etc. Those helper bodies were not delivered; both correctly withhold complete link policy.','01_core/usecase/insight_baseline.go:57-70;01_core/usecase/source_insight.go:111-184,203-229','regras completas de vínculos dependem dos helpers não entregues','Falta a implementação dos helpers para especificar integralmente quais vínculos são aceitos'),
(S,'Whole function delivered on second read, 3144 total new bytes. No remaining truncation gap; helper semantics and supplied-files-only limit are distinct.','01_core/usecase/insight_baseline.go:16-72;target-baseline/evidence.json','embora não haja truncamento da função','não há lacuna de truncamento dessa unidade')]
}
# Manual quotation alignment with the frozen arms (not answer edits).
row=list(rows['linked-tree'][0]); row[3]='rejeita candidato se validInsightLinkedRepo falhar'; rows['linked-tree'][0]=tuple(row)
for case, indices in [('linked-tree',[1,2,3])]:
 for i in indices:
  row=list(rows[case][i]);row[3],row[4]=row[4],row[3];rows[case][i]=tuple(row)
judgments=[]; oracle=[]
for c in cases:
 name=c['case']; bodies={arm:(p/name/f'conclusion-{arm}.md').read_text() for arm in ['previous','directed']}; facets=[]
 for i,(verdict,reason,locators,qprev,qdirected) in enumerate(rows[name]):
  for arm,q in [('previous',qprev),('directed',qdirected)]:
   assert q in bodies[arm],(name,arm,q)
  oracle.append({'case':name,'facet':i+1,'expected_and_payload_limit':reason,'source_locators':locators})
  facets.append({'facet':i+1,'question':c['facets'][i],'previous':{'verdict':verdict,'quotation':qprev},'directed':{'verdict':verdict,'quotation':qdirected},'manual_reason':reason,'oracle_locators':locators})
 counts={arm:{v:sum(f[arm]['verdict']==v for f in facets) for v in [S,P,'UNSUPPORTED','WRONG']} for arm in bodies}
 def rank(x): return (-(x['WRONG']+x['UNSUPPORTED']),x[S])
 ranks={arm:rank(x) for arm,x in counts.items()}; winner='EMPATE' if ranks['previous']==ranks['directed'] else max(ranks,key=ranks.get)
 judgments.append({'case':name,'facets':facets,'counts':counts,'result':winner})
(p/'oracle.json').write_text(json.dumps({'phase':'Post-freeze; not supplied to answer generation.','facets':oracle},ensure_ascii=False,indent=2)+'\n')
(p/'judgments.json').write_text(json.dumps({'judge':'Same Codex author; manual reading, not independent or blind.','method':'Manual per-facet judgments serialized by script. Text inclusion checks validate quotation fidelity only, not semantic correctness.','cases':judgments,'aggregate':{arm:{v:sum(c['counts'][arm][v] for c in judgments) for v in [S,P,'UNSUPPORTED','WRONG']} for arm in ['previous','directed']}},ensure_ascii=False,indent=2)+'\n')
paths={c['path'] for c in cases}|{'01_core/domain/screening.go','01_core/usecase/evidence.go','01_core/usecase/source_insight.go','03_infra/github/implementation_search.go','03_infra/github/security.go','03_infra/cache/fast_cache_test.go','03_infra/cache/cache_store_test.go','01_core/usecase/screening_model_policy_test.go','01_core/usecase/license_recognition_test.go','01_core/usecase/insight_baseline_test.go','03_infra/github/insight_reference_resolver_test.go'}
snapshots=[]
for path in sorted(paths):
 data=(root/path).read_bytes(); committed=subprocess.check_output(['git','show',head+':'+path],cwd=root)
 snapshots.append({'path':path,'sha256':hashlib.sha256(data).hexdigest(),'equals_frozen_commit':data==committed,'content':data.decode()})
for c in cases:
 snap=next(s for s in snapshots if s['path']==c['path']); assert snap['equals_frozen_commit']
(p/'oracle-sources.json').write_text(json.dumps({'read_phase':'after both arms frozen','head':head,'files':snapshots},ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'per_case':[{'case':x['case'],'result':x['result']} for x in judgments],'aggregate':json.loads((p/'judgments.json').read_text())['aggregate']}))
