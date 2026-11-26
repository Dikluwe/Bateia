# Fatia offline nos casos de checkpoint e fila — 2026-11-16

**Resultado:** os 13 pedidos executados pela CLI passaram pelo schema e pelo auditor de preservação/contabilidade. O checkpoint precisou da leitura antes da chamada ao leitor para resolver a pergunta completa. Na fila, Reserve coube primeiro e worker exigiu outra chamada; o controle com teto acumulado menor encerrou sem completar worker. Nenhuma mudança no produto ou nos estudos anteriores, nenhuma próxima fatia.

[Protocolo ex-ante](../../../../00_nucleo/experimentos/testar-fatia-offline-checkpoint-fila-2026-11-16.md), [plano congelado](plan.json), [runner](run.py), [fingerprints anteriores às chamadas](exante-sha256.json), [medição](measurement.json), [equivalência dos contextos finais](closed-equivalence.json).

## Entradas e preservação

As fontes vieram de `git show` do commit `fa5edcfaebd176aee8ce03eecff5244567c08969`: `01_core/usecase/evidence_checkpoint.go` (4.875 bytes) e `03_infra/runworker/local_queue.go` (4.524 bytes). Os hashes coincidem com os artefatos históricos; nenhum byte modificado do workspace foi atribuído ao commit.

Os pontos incompletos importados são os campos result.retained do ensaio anterior: checkpoint com 11 trechos/2.144 bytes e fila com Cancel completo/326 bytes. São pontos de entrada anteriores à recuperação, não uma redução do resultado histórico final. Seed declara explicitamente origem e pointer do JSON; os registros antigos não tinham IDs individuais, por isso origin_id é null. A API calcula novos IDs internos sem modificar recibos anteriores. Os trechos, sua ordem e seus bytes foram preservados em todas as continuações, inclusive nas rodadas de delta zero.

Como controle separado, os contextos finais antigos também foram importados integralmente: checkpoint de 17 trechos/2.721 bytes e fila de três trechos/1.236 bytes. A localização de símbolos não cobrou novamente o payload: **zero bytes adicionais**. A comparação closed-equivalence.json confirmou que os trechos recuperados na cadeia nova e os seeds finais históricos são idênticos, inclusive nos IDs internos derivados nesta API.

## Checkpoint

Pergunta: “How does EvaluateEvidenceCheckpoint reject causal changes before reading only the required artifacts and returning the first impediment?” Localização inicial por símbolo; as continuações usam relative com anchor_text = `actual, err := reader.ArtifactSHA256(artifact.Path)`, encontrado num trecho já entregue, sem fornecer números de linha à API.

| Rodada | Teto adicional | Bytes novos | Total/trechos | Resultado e julgamento |
| --- | ---: | ---: | --- | --- |
| [Importar/localizar](cp-01-import-locate-report.json) | 1 | 0 | 2.144/11 | PARTIAL: localiza a função e conserva seed; a pergunta ainda tem lacunas |
| [Ler depois](cp-02-after-report.json) | 512 | 441 | 2.585/14 | COMPLETED para o alvo after; a pergunta completa ainda não basta |
| [Antes: controle negativo](cp-03-before-too-small-report.json) | 3 | 0 | 2.585/14 | PARTIAL/ADDITIONAL_BYTE_LIMIT: parar a chamada, sem dividir faixas ou relaxar limite |
| [Antes: orçamento previsto](cp-04-before-enough-report.json) | 512 | 136 | 2.721/17 | COMPLETED e scopes cobertos; basta para a política local completa |
| [Controle de rodadas](cp-05-round-cap-report.json) | 512 | 0 | 2.721/17 | LIMIT_REACHED/SESSION_ROUND_LIMIT; contexto anterior devolvido idêntico, round_index=null |

Depois da chamada, as faixas recuperadas foram 91–96, 98–100 e 104–106. Elas mostram retorno imediato por erro do leitor, hash divergente, artefato obrigatório não registrado e sucesso. Permaneceram 84–85, 87 e 89 antes da chamada. O COMPLETED dessa rodada não justifica afirmar que o filtro de artefatos foi conferido.

A leitura before entregou 89, 87 e 84–85, por proximidade: agora aparece `!ok || expected || artifact.Hash == ""`. Juntando tudo, a função inteira 51–106 sustenta que as validações causais precedem o leitor; só os dois caminhos obrigatórios podem ser lidos; registros sem hash e duplicatas já verificadas são pulados; a primeira leitura elegível que falha ou diverge encerra o fluxo, sem fallback a duplicata posterior; obrigatórios ausentes são conferidos na ordem fixa. Sem impedimento, o checkpoint é reutilizável sob essa política.

Basta para essa explicação de código, sem promover força da evidência. O teto de sessão foi fixado em 6.144 bytes/32 trechos/oito scopes/quatro rodadas. A chamada negativa de três bytes está preservada no histórico; a seguinte foi explicitamente prevista no protocolo, não um retry automático. A quinta chamada é somente um controle de parada, não pesquisa adicional após suficiência.

## Fila: Cancel, Reserve e worker

Pergunta: “When is capacity released after Cancel, and does Cancel wait for a running handler to finish?” Reserve e worker foram pedidos por nome e receiver *LocalQueue, com extend explícito. Após a admissão de worker, read usa seu scope_id, sem seguir outras chamadas.

| Rodada | Teto adicional | Bytes novos | Total/trechos | Resultado e julgamento |
| --- | ---: | ---: | --- | --- |
| [Importar Cancel](queue-01-import-cancel-report.json) | 1 | 0 | 326/1 | COMPLETED de Cancel; ainda insuficiente para a pergunta de capacidade |
| [Estender Reserve/worker](queue-02-extend-limited-report.json) | 512 | 381 | 707/2 | Reserve integral, worker localizado mas parcial; faltou o corpo |
| [worker: controle negativo](queue-03-worker-too-small-report.json) | 512 | 0 | 707/2 | PARTIAL/ADDITIONAL_BYTE_LIMIT: a lacuna inteira precisa de 529 bytes |
| [worker: orçamento previsto](queue-04-worker-enough-report.json) | 768 | 529 | 1.236/3 | COMPLETED; basta para a pergunta local de desenho |

As definições entregues são Cancel 161–176, Reserve 72–86 e worker 132–159. A primeira extensão compartilhou o teto: depois de Reserve, sobraram 131 bytes, sem recorte oculto de worker. A chamada de 512 bytes também não coube; a chamada seguinte de 768 foi prevista separadamente e consumiu somente 529. Os trechos e rodadas anteriores, inclusive o delta zero, permaneceram intactos.

A leitura conjunta mostra: Reserve inclui reserved+len(states) na capacidade; Cancel marca queued como cancelled ou sinaliza o contexto de running, retornando sem esperar o handler terminar; worker remove queued cancelado antes de chamar handler e limpa running após o retorno do handler. Assim, Cancel não garante término do handler nem liberação síncrona de capacidade no seu retorno. O worker pode progredir concorrentemente; não concluir que a capacidade necessariamente continua ocupada depois do retorno. Cooperação do handler e prazos sob carga exigem experimentos comportamentais.

Essa sessão tinha tetos de 2.048 bytes/16 trechos/oito scopes/quatro rodadas. Encerra por suficiência local com saldo, sem pesquisa extra.

## Quando a sessão precisa parar

O [controle com teto acumulado de 1.024 bytes](queue-cap-02-stop-report.json) é uma sessão independente desde start, com duas rodadas. Mesmo oferecendo 2.048 bytes adicionais à extensão, a CLI conserva Cancel e entrega Reserve, chegando a **707 bytes**. Worker precisa de 529 bytes, mas restam somente **317** no teto total. Retorna LIMIT_REACHED/SESSION_BYTE_LIMIT, preservando o progresso e a lacuna. Essa sessão termina; seu limite não foi elevado nem seu histórico substituído pelo de outra sessão.

## Verificação e limites das conclusões

O auditor é independente da seleção: confere forma pelo schema, fonte/manifesto e hashes C1, IDs de fonte/scope/trecho/contexto, prefixos, seed, literais/faixas, ausência de sobreposição, contadores adicionais/acumulados, omissões e budgets. Não implementa parser Go ou ranking para substituir a CLI. Parsing continua separado de payload: cada pedido valida a fonte inteira e revalida símbolos prévios sob o teto de trabalho; menor delta não é economia demonstrada de I/O ou tokens.

Os quatro testes existentes de checkpoint e os dois de cancelamento queued/running foram executados com -count=1. Eles verificam seus cenários e fronteiras; não medem latência de liberação de capacidade ou provam término síncrono. A pilha completa e seus logs são registrados em verification.json; preservation.json confere o inventário inicial e manifest.json identifica somente esta entrega nova. Gates selados não são promovidos.

A avaliação de suficiência é externa e limitada a perguntas estáticas conhecidas. Os relatórios continuam com semantic_state=NOT_ASSESSED e effect_state=UNVERIFIED. Não há holdout, comparação de utilidade geral, modelo ou aquisição remota de fontes. Nenhum commit ou push.

## Reprodução

Compilar o produto atual em /tmp e executar o runner com --output apontando para uma pasta nova. Ele recusa sobrescrever relatórios. Exemplo: `python3 lab/bancada/insights/directed-context-offline-checkpoint-queue/run.py --binary /tmp/bateia-offline-checkpoint-queue --output /tmp/bateia-checkpoint-queue-replay-novo`. O hash do runner/protocolo/plano é congelado antes das chamadas; uma reprodução não reescreve esta medição ou os estudos antigos.
