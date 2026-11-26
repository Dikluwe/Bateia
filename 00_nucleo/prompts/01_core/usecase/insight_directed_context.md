# Aprofundamento offline — caso de uso L1

Contrato normativo: [O1–O7](../../../contratos/aprofundamento-dirigido-offline-v1.md); [schema declarativo](../../../../lab/bancada/insights/directed-context-offline-spec/schema.json). Estado: intenção publicada antes da materialização, passo 0170.

**Arquivo proprietário:** `00_nucleo/prompts/01_core/usecase/insight_directed_context.md` → `01_core/usecase/insight_directed_context.go`. API DeepenInsightContext(ctx, domain.InsightDirectedContextRequest) (domain.InsightDirectedContextReport,error). Dono de O1–O6: admissão, encadeamento, limites, scopes, delta e diagnóstico. Zero I/O; sem RecommendationService, providers, filas ou modelos. Parser e codec são funções puras; não importar componentes do Lab.

Admitir ctx não nil/ativo; bytes originais; source pool e manifesto; seed ou previous; limites; operações/seletores. Não usar JSON marshal para reparar fonte/caller. Revalidar payload/scopes/IDs/contadores/parent de cada prefixo da cadeia, inclusive units SYMBOL com parser em cache por arquivo. Validar seed em ranges declarados, preservar origin_id externo e origem supplied sem alegar autoria. Hash não autentica commit. Não mutar arrays ou mapas de entrada.

Header/limites/pool/pergunta-raiz imutáveis. Contexto anterior é prefixo de valores, sem reordenação ou substituição. Aplicar a política inteira de lacunas O4: targets ordenados, scopes admitidos explicitamente, diferença de cobertura, intervalos inteiros que cabem, sem ranking lexical/subdivisão. Um scope novo pode ser localizado mas parcial sem payload; informação de localização não é entrega completa. read não expande; extend não segue chamadas. Sobreposição com cobertura não cobra/reenvia bytes. Repetição de alvo não duplica conteúdo ou scope.

Cobrar separadamente payload, fonte validada e parsing atual; limites de input/context/report também valem quando delta é zero. Nenhum oito/12/16/17 fixado a partir de um auditor antigo: aplicar os tetos explícitos da sessão. Se frame não cabe, retornar anterior intacto com round_index null e diagnóstico global, conforme O6. Em start, seed inválido/excessivo é erro. Trabalho insuficiente para validar o passado não é autorização para aceitar um recibo sem conferir.

Operações de alvo ausente/ambíguo/sem suporte/limite geram relatório limitado depois de admissão válida; adulteração/cancelamento têm erro e nenhum resultado novo. Respeitar a precedência e flags de O6. COMPLETED, COMPLETE por scope e NOT_ASSESSED não são sinônimos. Não registrar avaliação de suficiência dentro do ledger; o agente usa as referências externamente. Rodada sem delta é explícita e conta no histórico, não dispara retry.

Derivar todos IDs por C1 sem tocar helpers legados. Retornar somente relatório dentro dos tetos e com custos/delta/omissões coerentes; nenhum output secretamente normalizado ou truncado. Consumir a matriz ADI-T01–19 e os testes futuros específicos; scripts de validação documental não são dependência do produto.
