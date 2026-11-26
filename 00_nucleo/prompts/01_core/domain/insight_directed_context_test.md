# Testes do domínio e codec — consumidor independente do contrato

Contrato normativo: [O1–O7](../../../contratos/aprofundamento-dirigido-offline-v1.md); [schema declarativo](../../../../lab/bancada/insights/directed-context-offline-spec/schema.json). Estado: intenção publicada antes da materialização, passo 0170.

**Arquivo proprietário:** `00_nucleo/prompts/01_core/domain/insight_directed_context_test.md` → `01_core/domain/insight_directed_context_test.go`. Não pressupor corpos da implementação; o oráculo são O2/O3/O5/O6 e os vetores de bytes revisados da especificação.

Testar serialização de todas as variantes, campos null/array vazios e recusa de variante inconsistente, desconhecidos/duplicatas no decoder quando exposto pelo domínio. C1: chaves em ordens diferentes produzem o mesmo byte stream; alvos em ordem diferente mudam request; HTML não ganha escape; CRLF/EOF/Unicode/U+2028/U+2029 e controles possuem bytes esperados fixados, sem validar um codec usando apenas seu próprio round-trip. Comparar SHA-256 com preimagens literais conhecidas, inclusive ausência de LF final.

Conferir namespaces e exclusão do próprio id da preimagem; mudar faixa/path/hash/método/parent deve alterar o ID pertinente. Mesmo trecho sob dois scopes mantém ID de conteúdo; origens externas permanecem declaradas em origin_id e não são assinaturas. Alterar contador não pode virar rehash silencioso na admissão. Contexto selado autocoerente não prova execução histórica.

Cobrir UTF-8 inválido original, U+FFFD literal válido, surrogate desacoplado no transporte pertinente, zero/ausência e extremos inteiros do contrato sem overflow. JSON Schema usa caracteres: dados com poucos caracteres multibyte ainda precisam do limite UTF-8. Verificar deep copies de slices quando retornados para evitar mutação do caller.

Testes puros: nenhum ReadFile, Git, schema em disco, relógio ou dependência do Lab em L1. Autores podem consultar os vetores/fixtures de Lab durante a escrita e inserir oráculos literais pequenos, sem importar o runner. Aprovação do schema não substitui a execução destes testes no passo0170.
