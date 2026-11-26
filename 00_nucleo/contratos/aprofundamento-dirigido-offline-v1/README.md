# Rascunhos da primeira fatia offline

**PROPOSTOS, SEM CÓDIGO MATERIALIZADO.** A [especificação central](../aprofundamento-dirigido-offline-v1.md) possui schema, limites e política. O [schema JSON](../../../lab/bancada/insights/directed-context-offline-spec/schema.json) é declarativo e fica no Lab: o gate TestNucleusContainsDeclarationsNotRawBenchResults admite somente Markdown novo em L0. Não é executor ou dependência de runtime.

Os documentos abaixo são prompts ex-ante prontos para revisão. Permanecem fora de `00_nucleo/prompts` enquanto não houver materialização, evitando declarar ownership ativo ou criar prompts órfãos de Go. Seus cabeçalhos indicam o destino canônico FUTURO. Ao aprovar a fatia, publicá-los ali antes do código com a linhagem correspondente; não usá-los como causa retroativa dos pilotos.

| Responsabilidade | Implementação | Testes |
| --- | --- | --- |
| DTOs, erros e codec C1 — L1 domínio | [Domínio](prompts/01_core/domain/insight_directed_context.md) | [Domínio: testes](prompts/01_core/domain/insight_directed_context_test.md) |
| Localização física Go — L1 parser | [Localizador](prompts/01_core/parser/go_context_locator.md) | [Localizador: testes](prompts/01_core/parser/go_context_locator_test.md) |
| Admissão, contexto e política — L1 usecase | [Caso de uso](prompts/01_core/usecase/insight_directed_context.md) | [Caso de uso: testes](prompts/01_core/usecase/insight_directed_context_test.md) |
| Transporte offline/stdout — L2 | [CLI](prompts/02_shell/cli/insight_directed_context.md) | [CLI: testes](prompts/02_shell/cli/insight_directed_context_test.md) |
| Extensão do despacho existente — L2 | [Delta do despacho](prompts/02_shell/cli/idea_insights.md) | [Delta: testes](prompts/02_shell/cli/idea_insights_test.md) |

L3 e L4 permanecem com portas/host existentes na primeira fatia; validar isso no passo de materialização. Se aparecer necessidade de efeito novo, parar e contratar a extensão em vez de inserir fallback concreto em L1/L2. Não alterar ExploreInsights, ReviewAlternatives, MCP, busca, runtime ou formatos de outros comandos.

O [registro de revisão da especificação](../../../lab/bancada/insights/directed-context-offline-spec/README.md) distingue checks de schema/documentação de testes funcionais ainda não escritos. A aprovação de um exemplo pelo JSON Schema não verifica hashes, fonte, orçamento real ou causalidade.
