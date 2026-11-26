# Revisão dirigida offline v1 — especificação ex-ante 0171

2026-11-16. Materialização autorizada do [contrato RDI](revisao-dirigida-v1.md). Esta intenção antecede código. Entrada própria `insight-directed-review-request-v1`, estado `insight-directed-review-state-v1`, saída `insight-directed-review-report-v1`, política/instruções `directed-review-agent-v1`. Comando novo `bateia idea insights review --input pedido.json`, stdout somente. Modos anteriores permanecem intactos.

## Dados e limites

O pedido tem operation, source congelado DCSource e campos nullable state/start/gap/assessment/proposal/call_id/result/failure/stop_reason. Somente campos correspondentes à operação podem ser não null; desconhecidos, ausências, duplicatas, valores extras, UTF-8 inválido/surrogates e floats são recusados. Transporte até8MiB/profundidade64; estado canonical até2MiB; saída serializada+LF até8MiB; máximo64eventos,16lacunas,32referências por avaliação. O núcleo confere bytes e agregados antes de copiar/marshal, com teto adicional de4MiB de bytes de strings no DTO recebido/projetado. Sem default implícito de limites.

Start contém review_key e budget_key (1–120bytes cada), original{kind,id,content_sha256,json_text}, context completo, gaps e limits. Original json_text é byte literal UTF-8 até256KiB, hash SHA256 minúsculo sem prefixo; kind é directed-context-report ou exploration-report. O primeiro exige context id/objeto iguais ao Context-base; o segundo exige schema/ID/pergunta originais e validação de cartões referidos contra a fonte. Não autenticar autoria. IDs/hashes antigos não são substituídos. Falta de Context exige preparação/importação externa, não fallback.

Cada gap tem id(1–120bytes), version(1–32), claim(1–1500), scope(1–1000), completion_condition(1–1500). Até16IDs distintos; version inicial1. Uma operação gap acrescenta lacuna ou versão seguinte da mesma lacuna, invalidando a vista da avaliação atual sem apagar registros anteriores. Pergunta-raiz continua no Context-base.

Assessment contém gap_id/gap_version/context_id, author/prompt_version, decision, reason/missing_fact/observation/interpretation e references[{kind,id}]. Author/prompt_version até120bytes, textos até1500bytes. Decisões: SUFFICIENT_LOCAL_GAP, NEED_CONTEXT, NEED_SCOPE_EXTENSION, NEED_SOURCE, NEED_EXPERIMENT, STOP_INCOMPLETE. References são excerpt/scope/card, namespaces conferidos. Suficiência exige pelo menos referência de conteúdo (excerpt ou cartão literal validado), nunca apenas scope. Referência válida não comprova interpretação semântica. Fonte é dado não confiável.

Proposal contém gap_id/gap_version/assessment_id/context_id, justification(1–1500), operation(read/extend), intent DCIntent, targets e budget DCBudget. Exige última avaliação pendente da lacuna, baseada na ponta corrente, com referência que justifica o alvo; ramos lógicos compartilham ponta e saldo. NEED_CONTEXT permite read; NEED_SCOPE_EXTENSION permite extend. Alvos devem estar no pool, sem seguir calls/imports automaticamente. Não repetir pedido idêntico sem informação nova. Um zero com scope novo é progresso estrutural, não entrega semântica.

Limits explícitos: calls1–8; additional_bytes1–65536; max_call_bytes1–32768; new_excerpts1–16; parse_bytes1–1048576; ast_nodes1–100000. Perfil dos ensaios:2calls,4096bytes novos,max_call_bytes4096,4trechos,65536parse/10000nós. Reserva por chamada cabe no saldo do ciclo e no da sessão nativa imutável. O primeiro pedido pode alocar2048, o segundo o saldo real4096 se o primeiro entregar zero. Soma dos tetos não é débito. Cada despacho consome slot; dados antigos não são cobrados como novos. Budget_key agrupa lacunas e ramos no registro serial recebido, sem garantir exclusão global entre processos/estados ocultos.

## Eventos e transições

Estado contém header{review_key,budget_key,original,base_context,gaps,limits,policy_id}, events e id. Eventos têm root_id (ID do estado com mesmo header e events vazio),index,parent_id,kind e payload discriminado gap/assessment/proposal/call_id/result/failure/stop_reason; campos não usados são null. Há uma só proposta/reserva em voo. A vista (Context corrente, lacunas, saldo e pending) é reconstruída do log e conferida, não campos mutáveis do estado.

- start cria header e log vazio; não recupera contexto.
- gap/assess acrescentam versão/avaliação e preservam a anterior. Com reserva em voo são recusados.
- prepare valida proposta e devolve request nativo/pending PREPARED. Não consome chamada; reserva payload. Requer espaço para resultado e eventos subsequentes. Sem saldo/slots, devolve decisão de parada sem executar leitura.
- dispatch, após persistir a proposta pelo chamador, registra DISPATCHED e consome um slot. Repetição idêntica desse despacho é idempotente.
- execute exige estado DISPATCHED já registrado e chama DeepenInsightContext uma única vez, aceitando o relatório ou registrando falha terminal. Não há loop/modelo.
- accept permite integrar resultado obtido externamente, ligado ao mesmo pending. Valida integridade, prefixo, novos bytes/trechos, limites e correspondência ao pedido. Resultado repetido idêntico do mesmo call_id não duplica débito; divergente é erro. execute de chamada já aceita não a executa novamente.
- fail registra REJECTED/CANCELED/UNCERTAIN após despacho. Todas consomem o slot já debitado; erro confirmado encerra com último Context válido; incerteza conserva a reserva e encerra sem crédito/retry. Falhas não fornecem conteúdo parcial útil.
- abandon cancela proposta ainda PREPARED, sem gastar chamada.
- stop encerra com pendências e motivo; pode abandonar reserva PREPARED, mas não liberar DISPATCHED sem fail explícito. Suficiência é atribuída à avaliação. Limite não impede avaliação final após último resultado.

A CLI é stateless: o executor deve persistir o estado DISPATCHED antes de execute, e passar sempre a ponta recebida. Não garante exatamente uma execução se um processo ocultamente reapresentar estado antigo ou perder stdout. Na dúvida, fail UNCERTAIN; nenhum auto-retry. Esse limite é explícito, não promessa de orçamento distribuído.

## Identidade, erros e projeção

Codec de revisão RV1 usa os bytes C1 já especificados, por funções próprias; não altera codificação/IDs legados. Evento = `drve_`+SHA256(C1(corpo do evento sem id)); call_id=`dcall_`+hash do evento PREPARE; estado=`drv_`+SHA256(C1({schema_version,header,events})). Cadeia de index/parent e transições é revalidada, incluindo Contexts fornecidos e quotas. Selos verificam consistência, não autoria/execução histórica.

ErrInvalidRunInput para forma, ErrIntegrity para divergência de bytes/estado/referências, erro próprio de transição e ErrDirectedContextWorkLimit para trabalho de admissão insuficiente. Sem novo efeito em L1. Saída protege segredos configurados e short writes, não promete rollback de stdout. Nenhum --output.

Relatório projeta state, context corrente, gap_views, usage(calls_used,payload_used,reserved_payload), admission_costs (fonte/parsing/nós da validação deste passo, separados dos custos do aprofundamento em last_result), pending com request nativo, last_result, next_action, stop_reason/limit_reasons, instruções versionadas, semantic_state ATTRIBUTED_NOT_VERIFIED e effect_state UNVERIFIED. O Context/relatório nativo continua NOT_ASSESSED/UNVERIFIED. Next_action orienta avaliação humana/agente; não infere suficiência por sucesso operacional.

## Verificação e comparação

Prompts proprietários de domínio/usecase/CLI e testes serão publicados antes dos Go. Root wiring/host existentes bastam. Comparar deepen puro com review sob fontes/Context/targets/orçamento idênticos, incluindo normalizador conhecido e funções ainda não usadas nos pilotos: igualdade de bytes recuperados, histórico preservado, teto compartilhado entre lacunas e parada correta. Incluir falha/timeout/idempotência/proposta obsoleta/ref falsa. Avaliações fornecidas pelo agente não são evidência de melhoria semântica automática. Métricas de mecânica e suporte ao fluxo são distintas de ganho em qualidade de decisões.

Schema declarativo/fixtures/medições e auditoria de preservação em [bancada0171](../../lab/bancada/insights/directed-review-implementation/README.md), sem reescrever ensaios anteriores ou promover gates selados.
