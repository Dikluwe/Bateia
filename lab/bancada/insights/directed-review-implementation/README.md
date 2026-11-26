# Revisão dirigida offline — materialização0171

Implementação do [RDI](../../../../00_nucleo/contratos/revisao-dirigida-v1.md) conforme [especificação concreta](../../../../00_nucleo/contratos/revisao-dirigida-offline-v1.md), [passo0171](../../../../00_nucleo/passos/0171-materializar-revisao-dirigida-offline.md) e [ADR0024](../../../../00_nucleo/ADR/ADR-0024-registro-de-revisao-dirigida.md). Propostas/ensaios antigos e formatos dos modos existentes permanecem intactos.

## Uso

`bateia idea insights review --input pedido.json` recebe um passo por chamada, com fontes congeladas e estado de revisão anterior. A saída é JSON em stdout; não há --output ou armazenamento implícito. O [schema declarativo](schema.json) descreve a forma; a validação Go também confere bytes, referências, história e orçamento. O schema não é lido pelo produto.

Fluxo: start registra Context existente, relatório original literal, lacunas e tetos; assess recebe o julgamento atribuído do agente; prepare produz pedido nativo/reserva sem gastar chamada; dispatch registra o gasto do slot; execute chama DeepenInsightContext uma vez e aceita resultado válido ou falha terminal. Depois o agente reavalia e decide preparar outro passo ou stop. accept/fail permitem registrar execução externa. gap acrescenta nova lacuna ou versão, abandon cancela proposta ainda não despachada. Não existe loop/modelo no núcleo.

O chamador deve persistir o estado DISPATCHED antes de execute. Reapresentação idêntica de resultado/despacho é idempotente no histórico recebido, e execute de chamada já aceita não a refaz. Estado antigo ocultamente reapresentado por outro processo não tem exclusão global: a CLI é stateless. Na dúvida sobre execução/saída perdida, fail UNCERTAIN preserva reserva e encerra sem crédito/retry.

Lacunas compartilham limites de chamadas e payload; mudar gap não reseta saldo. Context-base e todas as avaliações/rodadas ficam no registro, com eventos próprios ligados à raiz/parent. Referência de scope não sustenta sozinha suficiência; uma citação de conteúdo válida continua apenas atribuição, sem classificador semântico. O modo emite instruções versionadas ao agente e mantém semantic_state ATTRIBUTED_NOT_VERIFIED/effect_state UNVERIFIED; o Context nativo continua NOT_ASSESSED/UNVERIFIED.

Exemplos completos são os arquivos numéricos *-request.json/*-report.json desta bancada. Eles incluem o estado literal de cada passo e o pedido nativo preparado; não são prompts escondidos ou comandos disponíveis em versões antigas.

## Bateia melhorou?

A [comparação controlada](comparison.json), fixada pelo [protocolo](../../../../00_nucleo/experimentos/comparar-revisao-dirigida-offline-0171.md) e pelos [fingerprints](comparison-exante.json), mostra ganho mecânico e não ganho de seleção semântica:

| Caso | Payload novo | Comparação com deepen puro |
| --- | ---: | --- |
| Normalizador: localizar | 0 | Relatório e Context nativos idênticos |
| Normalizador: ler corpo | 2.552bytes | Mesmo conteúdo; duas chamadas debitadas no ciclo |
| localReservation.Commit | 376bytes | Mesmo conteúdo; orçamento compartilhado com outra lacuna |
| localReservation.Release | 144bytes | Mesmo conteúdo; dois slots usados no mesmo ciclo |
| ExtractGoSymbols | 1.455bytes | Mesmo conteúdo; agente declara suficiência e encerra com um slot ocioso |

As funções Commit, Release e ExtractGoSymbols não foram alvos de recuperação nos pilotos anteriores. Isso amplia cobertura, mas permanece curadoria conhecida pelo mesmo autor, sem holdout independente. A comparação usa exatamente os pedidos preparados também na linha de base; cinco relatórios/Contexts pareados foram iguais e os prefixos antigos foram preservados.

No controle negativo, uma terceira lacuna pede worker após dois slots. Review devolve STOP/CALL_LIMIT sem executar leitura. Deepen puro aceita o pedido nativo e retorna529bytes porque seu contrato não possui cota de ciclo de revisão. Esse probe deliberado demonstra a garantia nova; não significa que deepen esteja errado ou que um operador manual correto necessariamente ultrapassaria o orçamento.

O produto passou a guardar avaliações, validar referências e impor continuidade/contabilidade antes dependentes do harness/manual. Não demonstramos maior qualidade de conclusão ou de recuperação: o seletor é compartilhado, e a semântica de uma citação válida permanece julgamento do agente. Um teste aceita uma opinião fraca com referência válida como ATTRIBUTED_NOT_VERIFIED, explicitando essa fronteira.

Há custo adicional: cada passo revalida a fonte/histórico e expõe admission_costs separados dos custos nativos em last_result. Menos erros de fluxo não implicam menor CPU, I/O, tokens ou latência; não houve benchmark dessas dimensões.

## Verificação e preservação

Testes novos cobrem reserva/despacho, duas lacunas com limites compartilhados, orçamento insuficiente, referência/snapshot/Context errado, namespace de cartão, origem literal, versão de lacuna, suficiência/experimento, zero informativo e repetição sem progresso, falha real de aprofundamento, cancelamento, incerteza, duplicatas/divergência, raiz de eventos, JSON estrito/UTF-8/limites e CLI pública/segredos/short write. Os testes L1 usam dados inline, sem I/O/modelo ou import do Lab. RDI-T01–16 inclui obrigações semânticas externas que não são comprovadas por esses testes.

before.json contém o inventário anterior; preservation.json audita todos os arquivos preexistentes e distingue sete edições de integração/índices/prompts de dados antigos intocados. verification.json registra testes, schema, comparação e gates; manifest.json identifica esta entrega, exceto si próprio. Logs completos ficam nos diretórios /tmp indicados. Nenhum recibo antigo é recalculado, nenhum gate selado é promovido e não há commit/push.
