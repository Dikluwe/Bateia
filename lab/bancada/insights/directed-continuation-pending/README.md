# Continuação dos casos pendentes — 2026-11-16

**Resultado:** a extensão de escopo para Reserve e worker resolveu a dúvida local de desenho da fila, preservando Cancel. A leitura após a chamada do checkpoint esclareceu os retornos de erro, mas ainda não completa a conferência do filtro anterior à chamada. Não alteramos o produto ou qualquer estudo anterior.

[Protocolo ex-ante](../../../../00_nucleo/experimentos/continuar-checkpoint-fila-2026-11-16.md), [pedidos em inglês](requests.json), [medição](measurement.json), [código/auditor/controles](evaluate.py), [fingerprints anteriores à execução](exante-sha256.json), [testes focados executados](focused-tests.json).

## Ponto de partida e limites

Partimos das rodadas principais congeladas do [ensaio anterior](../directed-continuation-transfer/README.md), sem regenerar ou reduzir o histórico:

- Checkpoint: 2.144 bytes e 11 trechos já acumulados, escopo de EvaluateEvidenceCheckpoint.
- Fila: 326 bytes, definição completa de Cancel, ainda sem Reserve ou worker no escopo.

Um teto adicional de 2.048 bytes por caso, quatro novos trechos, uma rodada e um arquivo/snapshot. A projeção nova admite até 12 trechos de entrada e 16 acumulados/6.144 bytes. Isso permite preservar os 11 trechos anteriores do checkpoint; o auditor antigo aceitava só oito iniciais e não foi alterado para fingir que esse histórico não existia. Nenhuma mudança nos formatos produtivos.

O recibo identifica o contexto anterior exato; literais, omissões e bytes são recalculados contra a fonte congelada. Hashes dos estudos anteriores permanecem iguais. O orçamento é de trechos UTF-8 entregues, sem contar metadados/pedidos/testes; não é custo total de leitura, tokens ou latência.

## Checkpoint: ler depois da chamada

Pedido:

> Preserve the accumulated context. Read only omitted intervals after the artifact reader call already shown, within the same symbol and snapshot. Establish handling of read errors, hash mismatches and missing required artifacts. Do not silently read earlier omissions; report any remaining gap.

A chamada já entregue `actual, err := reader.ArtifactSHA256(artifact.Path)` foi localizada no contexto anterior, sem fornecermos sua linha à seleção. Recuperamos somente as omissões posteriores: **91–96, 98–100 e 104–106**, num total de **441 bytes**. Os 11 trechos anteriores foram preservados literalmente e na mesma ordem; agora são 14 trechos e **2.585 bytes** acumulados.

Juntando os novos trechos às partes anteriores, podemos conferir:

- erro no leitor retorna `CheckpointArtifactUnreadable`;
- hash diferente retorna `CheckpointArtifactMismatch`;
- os caminhos obrigatórios não registrados levam a `CheckpointArtifactUnrecorded`;
- sem impedimento nesse fluxo, o resultado é reutilizável;
- os retornos antecipados encerram o processamento nesse caminho, sem precisar afirmar que todos os erros foram listados.

**A leitura basta para essa dúvida sobre o trecho posterior à chamada. Ainda não basta para a pergunta ampla original sobre consultar somente os artefatos permitidos e tratar duplicatas.** Permanecem omitidas as linhas **84–85, 87 e 89**, todas ANTES da chamada. Em especial, a condição do filtro que antecede `continue` ainda não está no contexto medido. Não a reconstruímos como se tivesse sido entregue, embora o agente já conheça a fonte por leituras de curadoria.

A rodada para aqui, com 1.607 bytes de saldo. Próximo pedido justificável: preencher as omissões que envolvem o filtro anterior à chamada e a iteração que o contém, usando os localizadores já devolvidos ou uma direção anterior ancorada na própria chamada. Não executamos esse pedido: seria outra etapa além de “leia após a chamada”. O estado estrutural permanece PARTIAL, não “erro de execução”.

## Fila: ampliar o escopo explicitamente

Pedido:

> Preserve the complete Cancel definition already delivered. Explicitly extend the admitted scope to Reserve and worker in the same file and snapshot. Locate definitions by name, not supplied line ranges. Use a shared additional budget. Establish when capacity is released and whether Cancel waits for the running handler to finish. Report incompleteness or ambiguity instead of expanding further.

O localizador Go experimental anterior resolveu os nomes exatos no arquivo local_queue.go, sem receber intervalos de resposta. Só admitimos definições inteiras que coubessem no saldo compartilhado; não aceitamos recortes parciais como símbolos completos.

| Definição | Intervalo localizado | Bytes novos |
| --- | --- | ---: |
| Reserve | 72–86 | 381 |
| worker | 132–159 | 529 |
| Total adicional | — | 910 |

Cancel 161–176 foi preservado como prefixo imutável. Agora o contexto tem **1.236 bytes**, três definições e nenhum intervalo omitido DENTRO desses três scopes admitidos. Isso não significa que o arquivo inteiro ou o runtime todo foram compreendidos. `scope_extension_fulfilled` registra que ambos os símbolos solicitados foram admitidos; a completude estrutural isolada do scope antigo não mascararia uma extensão rejeitada.

A leitura conjunta sustenta esta interpretação local:

1. Reserve inclui `len(q.states)` na contagem de capacidade.
2. Cancel marca queued como cancelled; não remove essa entrada. O worker reconhece o estado e remove a entrada ao processá-la, sem chamar o handler cancelado.
3. Para running, Cancel chama a função de cancelamento do contexto e retorna. O worker faz a limpeza após o handler retornar.

Portanto, **Cancel não oferece garantia de liberação síncrona da capacidade nem de que o handler ativo já terminou quando a chamada retorna**. Não significa que a capacidade esteja sempre ocupada depois do retorno: o worker pode progredir concorrentemente. Também não significa que o handler seja interrompido à força; o desenho usa sinalização por contexto.

Isso basta para a pergunta local de desenho que motivou a extensão. A rodada encerra sem usar os 1.138 bytes restantes. Garantias temporais em toda escala/carga, comportamento de handlers que ignoram contexto e correção universal da concorrência continuam fora dessa leitura.

## Testes e o que comprovam

Executamos os testes existentes com `-count=1`, sem cache de resultado desses testes:

- Checkpoint: `TestEvidenceCheckpointStatesAndReadOrder`, `TestEvidenceCheckpointRejectsCausalMismatchBeforeReads` e `TestEvidenceCheckpointRejectsUnverifiedArtifactsWithoutFallbackToDuplicates` passaram, incluindo subcasos de erro, hash divergente, artefatos ausentes e duplicatas.
- Fila: `TestStep0026R2QueuedCancellationWinsWithoutStartingHandler` e `TestStep0026R2RunningCancellationIsDeliveredExactlyOnce` passaram. Exercitam job queued cancelado sem iniciar handler e entrega idempotente do sinal ao ativo.

Essas execuções sustentam os cenários dos testes, não substituem a leitura do filtro que falta no pacote do checkpoint. Os testes da fila não são uma medição de prazo de liberação de capacidade nem uma prova específica de término síncrono na chamada Cancel. A conclusão sobre sinalização/limpeza acima tem suporte no fluxo de código recém-entregue; não inventamos um novo teste de latência.

Os **36 controles** do harness passaram: 26 herdados, mais admissão de 11 trechos acumulados sem perda, manutenção das omissões anteriores no modo after, recusa de fonte/recibo divergente, auditor rejeita contador/escopo/literal/duplicata adulterados, extensão explícita de dois símbolos e rejeição de definição que não cabe. O auditor confere preservação, ausência de repetição e contabilidade adicional/acumulada nas duas saídas.

O arquivo da fila tem 4.524 bytes; cada uma das duas chamadas de localização examinou seus bytes fornecidos para hash e AST, embora entregue apenas uma definição. Redução de contexto não demonstra redução de trabalho de integridade ou I/O. Não medimos custo monetário, tokens ou utilidade comparativa.

## Verificação e preservação

[verification.json](verification.json) registra o gate da edição; [preservation.json](preservation.json) compara os arquivos preexistentes; [manifest.json](manifest.json) identifica apenas esta entrega nova. Não substituir recibos históricos. Gates selados com módulo próprio não são promovidos pela suíte raiz. Sem commit ou push.

`make verify` passou integralmente: lint cristalino, auditorias 0129/0131/0145, suíte raiz Go, vet, build de `./04_wiring` em `/tmp` e diff-check. Execução com loopback para httptest e cache normal de Go; o runner desativa assinatura Git das fixtures somente no processo. Os cinco testes focados acima usaram `-count=1`. Logs completos do gate em `/tmp/bateia-pending-verification`, com hashes no registro. Os 36 controles do piloto e as duas saídas foram executados e auditados. Não reexecutamos módulos selados ou medições anteriores.

O inventário final conferiu os 7.112 arquivos preexistentes: zero alterações ou exclusões, HEAD preservado. Adições restritas a esta bancada e ao novo protocolo em `00_nucleo/experimentos`. Os fingerprints ex-ante não mudaram após os resultados.

É um experimento guiado sobre fontes já conhecidas, com código e julgamento do mesmo agente. Os rótulos históricos foram usados somente na avaliação posterior à seleção. “Todos os intervalos rotulados cobertos” continua diferente de suporte semântico, comportamento medido ou efeito útil no produto.

## Reprodução

Na raiz, Go conforme go.mod, Python 3 e destino novo:

```bash
GOCACHE=/tmp/bateia-alinhamento-go-cache go build -o /tmp/bateia-pending-locator ./lab/bancada/insights/directed-context-pilot
PYTHONDONTWRITEBYTECODE=1 python3 lab/bancada/insights/directed-continuation-pending/evaluate.py \
  --locator /tmp/bateia-pending-locator --output /tmp/bateia-pending-replay.json
```

A medição original é a primeira execução completa, sem reparo de harness ou retuning posterior. Os contextos, fontes e políticas anteriores não foram regenerados, alterados ou reclassificados retroativamente.
