# Alcance da aceitação 0170

A matriz lógica ex-ante permanece preservada. Este mapeamento registra o recorte offline efetivamente testado, sem promovê-lo a avaliação geral do produto.

| Casos lógicos | Cobertura nesta fatia |
| --- | --- |
| T01–03 | Prefixo preservado, seed 14→17, CRLF/EOF, sobreposição e origens distintas nos testes do usecase |
| T04–06 | Integridade, fonte/sessão imutáveis, limites inclusivos/+1, tamanho de contexto e orçamento/trabalho separados |
| T07 | Núcleo sem I/O/modelo, imports e gates de arquitetura; CLI usa host existente |
| T08–12 | AST físico, receivers/homônimos, diagnóstico limitado sem truncar resolução, anchors dirigidos e extensão explícita |
| T13 | Coverage separado de execução; NOT_ASSESSED/UNVERIFIED fixos; replay com função parcialmente coberta e alvo da rodada completo |
| T14–15 | Julgamento do investigador continua externo; sem classificador de suficiência nem comprovação dinâmica nesta fatia |
| T16–17 | No-op/limite/cancelamento, revalidação da cadeia, determinismo e prioridade de alvos |
| T18 | Modos e helpers antigos preservados; testes consumidores e suíte atual completos; MCP não é ampliado |
| T19 | Texto não Go é legível por file/range; símbolo em idioma não suportado tem diagnóstico; inglês não é obrigatório |
| T20 | JSON estrito/limitado, UTF-8/surrogates/profundidade, segredo configurado, stdout/short write; arquivo de saída e atomicidade de persistência ficam fora do recorte |

Os exemplos usam fontes sintéticas e o próprio Bateia. Não há holdout, medição de ganho geral, classificador de suficiência, autenticação de autoria ou execução de hipóteses. Selos autocoerentes não provam quem executou um histórico fornecido.
