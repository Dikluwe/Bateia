# Fechamento do contexto de checkpoint — 2026-11-16

**Resultado:** mais 136 bytes preencheram as três omissões restantes. Os 2.585 bytes/14 trechos anteriores foram preservados literalmente e na mesma ordem; agora são **2.721 bytes/17 trechos**, cobrindo toda a função EvaluateEvidenceCheckpoint, linhas 51–106. Isso basta para explicar a política local completa perguntada, sob leitura do código e testes nos cenários registrados. Não demonstra utilidade geral do Bateia ou correção universal do runtime.

[Pedido em inglês](request.json), [protocolo anterior à leitura](../../../../00_nucleo/experimentos/fechar-contexto-checkpoint-2026-11-16.md), [fingerprints ex-ante](exante-sha256.json), [medição](measurement.json), [código e controles](evaluate.py), [testes focados](focused-tests.json).

## Continuação feita

Partimos do resultado de checkpoint congelado no [ensaio anterior](../directed-continuation-pending/README.md). Não regeneramos, coalescemos, substituímos ou descartamos trechos antigos para caber em auditores anteriores. A projeção deste ensaio admite explicitamente os 14 trechos de entrada e até três adicionais, sem mudar qualquer schema produtivo ou registro histórico.

Pedido:

> Preserve all accumulated excerpts. Recover only omitted intervals before the artifact reader call already shown, so I can check the surrounding iteration and artifact filter. Stay in the same symbol and snapshot. Stop after one round and report any remaining omissions.

Teto de **512 bytes adicionais**, três intervalos novos, uma rodada, um arquivo de até 256 KiB e acumulado limitado a 6.144 bytes/17 trechos. O seletor encontrou a chamada `actual, err := reader.ArtifactSHA256(artifact.Path)` no contexto já entregue, sem receber números de linha ou rótulos de resposta. Considerou somente omissões anteriores, por proximidade, admitindo intervalos inteiros que coubessem.

Foram entregues **89**, **87** e **84–85**, nessa ordem. A condição agora visível é `!ok || expected || artifact.Hash == ""`. O custo adicional foi **136 bytes**, com **376 bytes de saldo**, sem omissões restantes dentro do símbolo admitido. Esse teto mede texto UTF-8 entregue, não tokens ou todo trabalho de integridade/leitura. A fonte inteira é usada para conferir hashes e localizadores; não alegamos economia de aquisição.

## Resposta completa à pergunta

Pergunta: **How does EvaluateEvidenceCheckpoint reject causal changes before reading only the required artifacts and returning the first impediment?**

A união dos trechos permite conferir a ordem da política:

1. **Antes de consultar o leitor**, verifica status elegível (complete/partial/inconclusive), schema, hash de evidência, hash de regras, presença/valor do modelo opt-in e oito versões de regras na sequência codificada. A presença do campo do modelo importa mesmo quando seu valor é vazio; não resumir isso como comparação simples de strings. Em seguida, recusa leitor indisponível. Cada impedimento retorna imediatamente seu motivo/subject.
2. **Limita os caminhos consultáveis** a `discovery-snapshot.json` e `evidence/bundles.json`. Percorre stages e outputs na ordem registrada no manifesto, não numa ordenação nova por nome.
3. **O filtro pula** artefato fora dessa lista, caminho que já foi verificado com sucesso e registro de hash vazio. Dessa forma, usa a primeira ocorrência com hash não vazio de cada caminho obrigatório. Não consulta caminho arbitrário nem cobra nova leitura de uma duplicata já admitida.
4. **Na primeira leitura que falha**, retorna `CheckpointArtifactUnreadable`. Se o hash divergir, retorna `CheckpointArtifactMismatch`. Não tenta um registro duplicado posterior para compensar erro/divergência da primeira ocorrência elegível. Só marca o caminho verificado depois de leitura/hash válidos.
5. **Depois da iteração**, confere registros obrigatórios ainda ausentes na ordem fixa discovery-snapshot primeiro, bundles depois. Retorna `CheckpointArtifactUnrecorded` para o primeiro ausente; não executa leitura adicional para procurá-lo.
6. **Somente sem impedimento** retorna Reusable=true com CheckpointReusable. Isso informa elegibilidade para reaproveitar o checkpoint sob essa política, não suporte semântico das evidências ou efeito medido no alvo.

Essa leitura está de acordo com o [prompt proprietário](../../../../00_nucleo/prompts/01_core/usecase/evidence_checkpoint.md). A função completa não usa mudança de policy/target como nova causa de invalidação; preservar essa distinção é parte do contrato vigente. MANIFEST_UNAVAILABLE pertence à jornada que tenta ler o manifesto, não é produzido por este avaliador que já o recebeu em memória.

## Por que agora basta e por que parar

Antes, tínhamos as guardas iniciais e os retornos posteriores ao leitor, mas faltava a condição que escolhe o que realmente será lido. Agora cada parte da pergunta tem suporte localizado: rejeições causais anteriores a efeitos, lista de caminhos, ordem/duplicatas/hash vazio, short-circuit, falta de registros e elegibilidade final. A união cobre todas as linhas da definição admitida, não somente os intervalos rotulados.

O agente considera a evidência suficiente para explicar essa política local. `COMPLETE` continua significando só completude estrutural; não é o binário declarando que uma interpretação está correta. Não precisamos consumir os 376 bytes restantes nem abrir outro arquivo para responder a esta pergunta. Autenticidade das origens, conteúdo de todos os artefatos, comportamento de todos os leitores e validade universal da política continuam fora dessa conclusão.

## Validação e preservação

Os **13 controles** do novo harness passaram: preservação de 14 trechos com três adicionais, seleção só antes do anchor, fonte/recibo divergentes recusados, auditor rejeita literal/contador/omissão/sobreposição/COMPLETE/retenção adulterados, intervalo grande não cortado, anchor ausente sem contexto inventado e orçamento zero recusado. Auditoria recalcula hash, literal, união, omissões, saldo e custo acumulado. Código e julgamento são do mesmo agente; caso conhecido e guiado, sem avaliação independente.

Executamos `go test ./01_core/usecase -run '^TestEvidenceCheckpoint' -count=1 -v`, sem cache de resultado desses testes. O [registro](focused-tests.json) conserva todos os subcasos e seus resultados. São verificações de comportamento nos cenários de teste; não prova universal de correção nem medida de utilidade da recuperação.

[verification.json](verification.json) registra a pilha técnica da edição; [preservation.json](preservation.json) confere os arquivos iniciais; [manifest.json](manifest.json) identifica apenas os artefatos novos. Nenhum estudo, prompt proprietário, recibo ou hash histórico foi modificado. Gates selados com módulo próprio não são promovidos pela suíte raiz. Sem commit/push ou mudança no produto.

`make verify` passou: lint cristalino sem violações, auditorias 0129/0131/0145, suíte raiz Go, vet, build de `./04_wiring` em `/tmp` e diff-check. O gate usou cache normal de Go e loopback para httptest; assinatura Git das fixtures desativada somente no processo pelo runner. Separadamente, os quatro testes focados de checkpoint usaram `-count=1` e passaram. Os 13 controles Python e a saída deste ensaio foram executados/conferidos. Logs do gate em `/tmp/bateia-checkpoint-closure-verification`, com hashes no registro; módulos selados e estudos anteriores não foram reexecutados.

O inventário final conferiu os 7.123 arquivos preexistentes: nenhuma alteração ou exclusão e HEAD preservado. As adições são apenas esta bancada e seu protocolo em `00_nucleo/experimentos`. Os fingerprints ex-ante permaneceram iguais.

## Reprodução

Na raiz, Python 3 e destino novo:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 lab/bancada/insights/checkpoint-context-closure/evaluate.py \
  --output /tmp/bateia-checkpoint-closure-replay.json
```

O runner lê o resultado anterior congelado e verifica a fonte atual contra o hash do contexto. Saída existente é recusada. A medição original é a primeira execução completa, sem ajuste de política ou limites depois do resultado.
