# Primeira fatia offline — especificação proposta v1

**PROPOSTA EX-ANTE, SEM IMPLEMENTAÇÃO.** 2026-11-16. Especializa o [contrato lógico](aprofundamento-dirigido-v1.md) e sua [aceitação](aprofundamento-dirigido-aceitacao-v1.md). [Schema JSON declarativo](../../lab/bancada/insights/directed-context-offline-spec/schema.json), [rascunhos de prompts de implementação/testes](aprofundamento-dirigido-offline-v1/README.md), [ADR proposto](../ADR/ADR-0023-aprofundamento-dirigido-offline.md). Não cria comandos disponíveis nem altera schemas/prompts/código existentes. Os números abaixo são decisões propostas de contenção, não desempenho demonstrado pelos pilotos.

Os rascunhos ficam em contratos, fora da árvore de prompts materializados: ainda não existe código Go correspondente. Quando a fatia for materializada, publicar o texto revisado nos destinos espelhados indicados, antes do código, e registrar o passo/ADR aplicável. Não criar código artificial ou exceção de lint para dar aparência de materialização.

## O1 — Recorte e interface

API L1 proposta: `DeepenInsightContext(ctx, InsightDirectedContextRequest) -> (InsightDirectedContextReport, error)`. Pureza total: arquivos chegam como texto congelado; não abrir paths, Git, rede, cache, modelo ou subprocesso. O path é identidade lógica. Sem execução de fonte/teste e sem aquisição implícita.

Um pedido contém arquivos de UM repositório/commit declarado, até quatro arquivos; esta versão não admite snapshot sem commit, lote multiforge ou mudança do pool de fontes durante a cadeia. Hash confere bytes, não associação autenticada ao commit; essa associação continua declarada. Usar um modo futuro de snapshot para workspace sujo, nunca inventar commit ou adaptar hashes históricos.

Operações: `start` cria cadeia, opcionalmente importando trechos fornecidos; `read` lê omissões no scope já admitido; `extend` admite novas unidades explicitamente pedidas dentro do mesmo pool congelado. Uma chamada faz uma rodada. Parada por suficiência é decisão externa do investigador: não chamar a API só para preencher orçamento e não criar classificador de suficiência ou loop de agente nesta fatia.

CLI proposta para a exposição mínima: `bateia idea insights deepen --input pedido.json`, com relatório JSON em stdout. Ainda indisponível. Sem `--output` nesta fatia: o writer atual de trace permite substituir outro arquivo regular, portanto não o apresentar como garantia de criação exclusiva de arquivo histórico. Proteção de segredo e short write continuam obrigatórias em stdout. Gravação em arquivo/novo modo de aquisição fica para uma fatia própria; não mudar o writer legado.

## O2 — Schema e significado dos campos

O schema Draft 2020-12 é inteiramente local, com `$defs`; não precisa buscar documentos na rede. Request tem `schema_version = insight-directed-request-v1`; report, `insight-directed-report-v1`; context, `insight-directed-context-v1`; política fixa `offline-go-whole-gaps-v1`. Campos desconhecidos são recusados em todos os objetos. JSON Schema cobre forma; regras de bytes, relações, integridade e semântica abaixo são adicionais e obrigatórias.

### Pedido

| Campo obrigatório | Conteúdo |
| --- | --- |
| `schema_version`, `policy_id`, `operation` | Versões e operação explícitas |
| `intent` | `question` da cadeia; `focus_question`, `gap`, `completion_condition` desta rodada. Textos declarados pelo agente, não metas executáveis |
| `source` | `repository {owner, repo, commit}` e `files [{path, content, content_sha256}]` |
| `previous` | `null` em start; Context completo e selado em read/extend |
| `seed` | `null` ou importação explícita de scopes/trechos, somente em start |
| `session_limits` | Tetos acumulados explícitos, imutáveis nesta versão |
| `targets` | 1–8 seletores ordenados; sua ordem determina prioridade e consumo |
| `budget` | Tetos adicionais e de localização desta rodada, todos explícitos |

Não há defaults silenciosos: campo obrigatório ausente, null indevido ou zero fora do domínio é erro. A seção O3 fornece um perfil recomendado para montar pedidos, não normalização automática. `question` deve coincidir literalmente com a raiz da cadeia em read/extend; a dúvida local evolui em `focus_question`/`gap`. Não aparar ou traduzir fontes/intenção para fazer hashes coincidirem.

`source.files` é um conjunto normalizado por path (ordem UTF-8); paths distintos e exatamente o mesmo manifesto em toda cadeia. `targets`, trechos e rodadas são sequências e não podem ser reordenados. Paths relativos POSIX, até 512 bytes: sem raiz, barra invertida, segmentos vazios/`.`/`..`, controles ou alias normalizado silenciosamente. Owner/repo têm até 100 bytes, sem `/`, `\\`, whitespace/controles; preservam caixa. Commit deve ser 40 ou 64 hexadecimais minúsculos; `HEAD` é inválido. Hash de conteúdo nesta API é somente 64 hexadecimais minúsculos sem prefixo. Não alterar as aceitações das APIs legadas.

### Seletores

| `kind` | Campos específicos | Operações |
| --- | --- | --- |
| `file` | `path` | start/extend |
| `symbol` | `path`, `name`, `receiver` (null ou tipo, com `*` opcional) | start/extend |
| `range` | `path`, `start_line`, `end_line` | start/extend; read só quando contido em scope anterior |
| `scope` | `scope_id` anterior | read |
| `relative` | `scope_id`, `anchor_excerpt_id`, `anchor_text`, `anchor_line` (null ou linha física), `side` before/after | read |

`relative` procura a linha somente no trecho já entregue indicado, dentro do scope. Retirar apenas terminador LF/CRLF e espaços/tabs de borda para comparação, sem alterar o trecho armazenado. Zero ocorrências → NOT_FOUND; várias → AMBIGUOUS com localizadores limitados, sem escolher a primeira. `anchor_line` desambigua somente se corresponder a uma ocorrência realmente entregue. Anchors em comentários são texto, sem autoridade ou garantia de nó de controle Go.

### Contexto e importação

Context é `{schema_version, header, rounds, id}`. Header fixa política, repositório, manifesto ordenado de arquivos (`path`, `content_sha256`, `size_bytes`), `source_id`, pergunta-raiz, limites e seed normalizado. Não contém arquivos completos; eles devem ser fornecidos e conferidos em todo novo pedido.

Seed de entrada contém `origin {label, reference}`, scopes por path/faixa e trechos com hash/faixa/texto e `origin_id` (null ou ID externo). A entrada é declaração de contexto fornecido: validar seus bytes, computar IDs próprios e preservar o ID externo em `origin_id`, sem afirmar que o Bateia executou a leitura original. O artefato original continua intacto. Não importar diretamente relatórios Explore/Lab renomeando schema ou recalculando seus recibos. Seed usa scopes `SUPPLIED_RANGE`, não afirma ter resolvido um símbolo por AST. Payload seed conta no total inicial, não como delta recuperado; sua admissão/trabalho é contabilizada.

Cada Round conserva índice, parent_context_id, request_sha256, operação, intenção, alvos, orçamento, scopes_added, excerpts_added, uso de payload, resultados por alvo, estado operacional e motivo de encerramento. Preservar todas as rodadas e o seed anteriores como prefixo literal de valores JSON. Não existe array paralelo reescrito de “melhores cartões”. A visão acumulada deriva de seed + deltas ordenados. Scopes podem se sobrepor (arquivo e sua função); trechos de payload não podem se sobrepor no mesmo arquivo/snapshot.

Scope tem ID, kind FILE/SYMBOL/RANGE, path/hash, linhas físicas inclusivas, name/receiver nulos quando não aplicáveis e método FILE_LINES/GO_AST/EXPLICIT_RANGE/SUPPLIED_RANGE. Excerpt tem ID, path/hash, linhas, texto exato e origin_id. IDs de trecho não dependem de qual scope o referencia; mesma posição não pode ser cobrada duas vezes.

### Relatório

Report contém request_sha256, previous_context_id, round_index, execution_state, stop_reason, context, scope_coverage, target_results, costs e marcadores fixos `semantic_state = NOT_ASSESSED`, `effect_state = UNVERIFIED`. `scope_coverage` lista COMPLETE/PARTIAL e todas as faixas ainda omitidas por scope. Resultados por alvo informam índice, status, scope resolvido ou null, IDs de trechos pertinentes, candidatos e truncamento dos candidatos. Localizar uma unidade e entregá-la integralmente são resultados diferentes.

O JSON Schema e o texto devem concordar; em caso de ambiguidade, corrigir a especificação antes de materializar, nunca escolher a versão conveniente no código.

## O3 — Limites numéricos e contabilidade

| Limite | Domínio proposto | Perfil recomendado explícito |
| --- | --- | --- |
| Request em bytes serializados originais | até 4 MiB, inclusive, antes do parse JSON | teto fixo |
| Profundidade JSON | até 64 containers aninhados, raiz conta como 1 | teto fixo |
| Pool de fontes | 1–4 arquivos; até 256 KiB por arquivo; soma até 1 MiB | teto fixo |
| Seed | até 16 scopes, 128 trechos; cabe no total da sessão | preferir null quando não há contexto anterior |
| `budget.additional_bytes` | 1–32.768 bytes UTF-8 | 8.192 |
| `budget.new_excerpts` | 1–16 trechos | 8 |
| `budget.parse_bytes` | 1–1.048.576 bytes de arquivos Go distintos parseados nesta chamada | 1.048.576 |
| `budget.ast_nodes` | 1–100.000 nós Go não nulos visitados | 50.000 |
| `session_limits.total_bytes` | 1–65.536 bytes únicos acumulados | 32.768 |
| `session_limits.total_excerpts` | 1–128 | 64 |
| `session_limits.total_scopes` | 1–32 | 16 |
| `session_limits.rounds` | 1–16 | 8 |
| Contexto em C1 | até 256 KiB inclusive, além dos tetos de payload | teto fixo |
| Report em stdout, serializado + LF | até 1 MiB inclusive | teto fixo |
| Candidatos diagnósticos | até 8 por alvo, indicador de truncamento | teto fixo |

Pergunta/foco até 1.000 bytes cada; gap/completion_condition até 1.500 cada; label do seed até 120, reference até 256; nome/receiver Go até 128; anchor_text até 512. Todos válidos UTF-8 e não vazios após conferir whitespace quando obrigatórios. Os `maxLength` do JSON Schema contam caracteres; `x-maxUtf8Bytes` e estas regras exigem checagem em bytes. Rejeitar controles de fonte exceto tab/CR/LF; U+FFFD literal válido não é erro por si. Rejeitar UTF-8 inválido e surrogate JSON desacoplado antes que o decoder substitua bytes.

Linhas físicas são delimitadas por LF. CR imediatamente anterior permanece como parte de CRLF. Trecho inclui seus terminadores originais; EOF sem LF não recebe LF inventado. Arquivo vazio tem zero linhas: alvo file gera EMPTY_FILE sem scope artificial 1–0. Faixas são 1-based inclusivas. Unicidade é por fonte/versão/path/posição, não igualdade de palavras ou de texto em outra origem.

Uso de payload é recalculável por rodada e total, incluindo seed: new_excerpt_bytes, total_excerpt_bytes, new_excerpts, total_excerpts, new_scopes, total_scopes. Trabalho atual registra source_bytes_validated, parse_bytes e ast_nodes. Validar os hashes de todo o pool é custo lógico de fonte, mesmo com delta zero; parser usa cache somente dentro da chamada e cobra cada arquivo Go distinto uma vez. Esses contadores não medem passagens físicas de CPU/disco ou tempo. Não refazer parsing de todas as rodadas históricas para autenticar seus contadores: recibos não são assinatura; revalidar estado, unidades e payload atuais sob teto de trabalho atual.

Os limites da sessão são imutáveis na v1. Ampliação de limites, mudança do pool/snapshot ou da pergunta-raiz exige outra versão/protocolo; esta fatia não inventa reset ou perde histórico. Uma sessão válida que atinja seu teto devolve o contexto anterior e diagnóstico, sem encurtá-lo. O perfil recomendado comporta os 17 trechos/2.721 bytes do caso conhecido, mas isso não mede adequação geral ou desempenho.

## O4 — Localização e seleção determinísticas

Go: parser nativo em memória, sem type-check, execução, build tags aplicadas ao workspace ou resolução de imports. Somente funções/métodos declarados do arquivo fornecido. Nome/receiver são sintáticos; receiver genérico remove parâmetros de tipo para a comparação e conserva o `*` quando houver. Sem receiver no pedido, mais de um método homônimo é AMBIGUOUS. Receiver informado deve coincidir exatamente com a forma normalizada. Nome encontrado em comentário/string não é definição.

Limites devem vir de posições FÍSICAS (`FileSet.PositionFor(pos, false)` ou offsets equivalentes). Diretivas `//line` não podem deslocar localizadores para outro arquivo/linha. Unidade vai da linha física de `func` até a linha de seu End; as linhas são entregues completas, mesmo se outra declaração compartilhar a linha; comentário de documentação anterior não entra automaticamente. Uma declaração sem body é unidade sintática, não implementação executada. O índice deve permitir resolução completa dentro do teto de trabalho; o corte em oito candidatos limita somente o diagnóstico, nunca a decisão de unicidade ou a busca por receiver exato. Parse inválido não autoriza regex de fallback. Outros idiomas têm UNSUPPORTED_LANGUAGE somente para localização symbol; file/range continuam leitura de texto válida.

Política `offline-go-whole-gaps-v1`: resolver alvos na ordem pedida; para file/symbol/range, admitir o scope localizado dentro dos tetos de metadados; computar suas faixas ainda não cobertas; considerar lacunas em ordem crescente de linha. `relative` usa somente lacunas desse scope inteiramente antes/depois do anchor, das mais próximas às mais distantes. Subtrair cobertura de todos os trechos já admitidos e dos novos desta rodada antes de cobrar.

Entregar apenas lacunas inteiras que caibam no saldo adicional/acumulado e na quantidade de trechos; pular as que não cabem, registrando o limite. Sem recorte lexical, AST de statements ou divisão escondida de lacuna grande. Se unidade grande não couber, o scope pode ficar localizado e PARTIAL com zero payload; suas faixas permitem novo pedido range menor pelo agente. Isso é uma escolha conservadora NOVA, não promoção do ranking parcial dos pilotos. A extensão resolve/admite scopes e sua cobertura fica separada: nunca chamar scope localizado de conteúdo completo. A v1 não descobre qual bloco responderia melhor à pergunta.

`read` não admite scope novo: scope_id deve existir; range precisa estar contido num scope anterior do mesmo arquivo; relative usa trecho anterior, nunca um anchor recém-encontrado em texto não entregue. Se mais de um scope contiver o range, usar o primeiro na ordem de admissão (seed, depois rodadas/alvos), sem criar scope novo; a cobertura global continua sem duplicatas. Caso contrário, SCOPE_EXTENSION_REQUIRED. `extend` só admite unidades explicitamente nomeadas, dentro do pool; não segue dependências. Repetir alvo já coberto não duplica scope ou trecho. Mais orçamento na mesma cadeia só acrescenta, sem trocar trechos anteriores.

## O5 — IDs, selo e canonicalização C1

Todos os hashes são SHA-256 de bytes, em hex minúsculo. C1 é codificação local desta proposta, não alegação de conformidade JCS: objetos com chaves ordenadas pelos bytes UTF-8; arrays preservados; sem espaços/LF final; inteiros decimais sem sinal positivo/zeros extras; bool/null literais JSON; sem floats. Strings escapam aspas, barra invertida, controles com escapes curtos `\b\f\n\r\t` ou `\u00xx` minúsculo; U+2028/U+2029 sempre como `\u2028`/`\u2029`; demais Unicode literal UTF-8. Não aplicar NFC, case-fold, HTML escaping ou mudança de terminador. Campos null e arrays vazios são explícitos conforme schema.

- source_id = `dsource_` + H(C1({repository, source_manifest})).
- scope_id = `dscope_` + H(C1({source_id, kind, path, content_sha256, start_line, end_line, name, receiver, method})).
- excerpt_id = `dex_` + H(C1({source_id, path, content_sha256, start_line, end_line})). Texto deve conferir, não entra como segunda fonte de verdade. origin_id externo é preservado, sem redefinir a identidade de conteúdo.
- request_sha256 = H(C1({header, previous_context_id, operation, intent, targets, budget})), usando header normalizado e herdado na continuação.
- context.id = `dctx_` + H(C1({schema_version, header, rounds})); campo id fica fora de sua própria preimagem.

Round.index começa em 1; parent_context_id é null no primeiro e o ID do prefixo anterior depois. Para revalidar uma cadeia, recalcular cada prefixo e seus deltas, scopes, IDs e contadores de payload contra as fontes fornecidas. Sem ciclos, índice pulado, parent inventado ou alteração retroativa dos limites. Histórico máximo de 16 rodadas e 256 KiB limita esse trabalho. O contexto recebível não é um recibo externo autenticado: alguém pode construir um histórico autocoerente; o produto verifica consistência e suporte literal, não prova autoria passada.

Validar scopes SYMBOL antigos com o localizador da política, em cache por arquivo, e seeds/ranges contra suas faixas. Um hash correto não permite inventar que determinada faixa seja a função pedida. Não alterar canonicalJSON, contentHash, IDs, catálogos ou preimagens de capacidades existentes. O codec C1 será proprietário e versionado para esta API nova.

## O6 — Admissão, resultado e erros

Antes de processar alvos: limites do envelope; JSON estrito/UTF-8; formas/bytes; manifesto/hashes; seed ou previous e toda sua consistência; igualdade de header/limites/pergunta/pool; compatibilidade de seletores com operação. Fontes e caller nunca são mutados. L2 checa o envelope serializado original antes de decodificar. A API tipada L1 não recebe esse envelope: confere os bytes originais de cada string e os limites estruturais antes de qualquer marshal para tamanho/cópia, seguindo ALG-01 sem reutilizar silenciosamente seus schemas. Não atribuir à API tipada validação de duplicatas, escapes ou whitespace que só existem no transporte.

Erros de entrada retornam ErrInvalidRunInput; adulteração de conteúdo/contexto, ErrIntegrity; trabalho insuficiente para revalidar contexto anterior, ErrDirectedContextWorkLimit; serialização impossível dentro dos tetos fixos, ErrDirectedContextOutputLimit. Contexto cancelado retorna ctx.Err e nenhum relatório novo. CLI não publica JSON útil/parcial nesses erros; o arquivo anterior e seus bytes ficam intactos. Os dois erros novos pertencem exclusivamente a esta API.

Depois de validar o anterior, falhas de localização de ALVOS são diagnósticos de relatório: SOURCE_NOT_PROVIDED, NOT_FOUND, AMBIGUOUS, UNSUPPORTED_LANGUAGE, PARSE_ERROR, EMPTY_FILE, SCOPE_EXTENSION_REQUIRED, WORK_LIMIT ou NOT_ATTEMPTED. Não equivalem a adulteração da fonte. Localização/entrega válidas usam COMPLETE/PARTIAL/ALREADY_COVERED por alvo. candidatos_truncated explicita diagnóstico limitado.

Estados da rodada, em ordem de precedência: LIMIT_REACHED quando um teto global de sessão/metadados/trabalho interrompe a rodada; NO_NEW_CONTEXT quando todos os alvos já estavam cobertos e nenhum scope/payload foi acrescentado; COMPLETED quando cada alvo é COMPLETE ou ALREADY_COVERED; PARTIAL nos demais casos. Exceder apenas o orçamento adicional de payload produz PARTIAL, não LIMIT_REACHED. Ao esgotar trabalho de localização ou ao não poder admitir o próximo scope por teto acumulado, parar a sequência e marcar os alvos seguintes NOT_ATTEMPTED; não sondar outros alvos para contornar o teto. Sem parada global, falhas de localização comuns permitem continuar a sequência. Se um alvo excede o saldo de saída, fica PARTIAL; os demais podem ser examinados na prioridade fixada, sem buscar alternativa mais “relevante”. Não confundir completar o processamento com cobrir scopes. O motivo principal é o primeiro impedimento na sequência de alvos; impedimentos completos ficam nos resultados por alvo. Limite global que impede prosseguir prevalece como stop_reason global e restantes ficam NOT_ATTEMPTED.

Se uma rodada puder ser registrada, ela é acrescentada ao contexto, mesmo com delta zero; isso consome uma das rodadas e impede loop ilimitado. Se teto de rodadas/metadados/contexto impedir registrar até o frame, devolver previous inalterado, round_index=null, LIMIT_REACHED e custo atual, sem anexar frame parcial. Não esconder descarte de payload calculado: nenhum novo conteúdo entra no resultado nesse caso. Em start, seed que já viola limites é erro, não contexto truncado. Se nem o primeiro frame couber, devolver ErrDirectedContextOutputLimit, pois não existe previous para devolver.

Root costs/target_results/estado devem coincidir com a rodada indicada; round_index=null é permitido somente com contexto anterior inalterado e impedimento global. Uso histórico de payload é rechecado; contadores atuais de trabalho não são embutidos no selo como prova de execução passada. `semantic_state` e `effect_state` nunca são promovidos. Avaliação do investigador fica fora do Context nesta fatia; não há enum de “resposta suficiente”.

### Exemplo de pedido dirigido no Bateia

ReviewAlternatives é um campo de política, não o nome de uma função Go. Para investigar quem o força, usar um seletor symbol para `CollectInsightEvidence` no arquivo `01_core/usecase/insight_collection.go`, com receiver null. Para investigar o ramo de revisão, usar symbol `ExploreInsights` em `01_core/usecase/insight_exploration.go`, receiver null; não pedir um símbolo inexistente chamado ReviewAlternatives. Intenção em inglês: question = “When is alternative review forced, and what does it change?”; gap = “The caller policy assignment and the consuming branch have not both been inspected.”; completion_condition = “Deliver both controlling regions, or list the missing region explicitly.” O agente preenche os arquivos congelados e seus hashes reais; este texto não é um pedido executável nem alegação de suficiência.

## O7 — Prompts e testes antes do código

Os rascunhos de domínio, localizador, caso de uso, CLI e despacho têm documentos de implementação e testes separados no [índice](aprofundamento-dirigido-offline-v1/README.md). São intenções novas; não foram copiados para prompts proprietários ativos. Cada documento identifica destino futuro, API, ownership, dependências, falhas e observáveis.

Domínio define DTOs/codec/erros; parser localiza sem I/O; usecase possui admissão/ledger/seleção; CLI adapta host e stdout; despacho só roteia. Não alterar ReviewAlternatives, coleta que força revisão, runtime, busca, EvidenceCheckpoint ou LocalQueue. Nenhum import produtivo do Lab, nenhum novo adaptador concreto ou leitura de schema JSON em runtime/L1. Schema declarativo é oráculo de revisão/testes externos, não executor do produto.

Testes futuros devem cobrir limites inclusivos e +1, Unicode/CRLF/EOF, //line físico, receiver e homônimos, seed externo com IDs preservados, 14→17 trechos sem perdas, sobreposição parcial, alvos repetidos, cadeia/limites adulterados, no-op, scope parcial com zero payload, extensão cujo segundo alvo falha, near-context-limit, cancelamento e replays legados. Os exemplos e checks desta entrega validam especificação/forma, não implementam nem testam a futura capacidade.

O passo de materialização deverá aprovar o ADR de formato, publicar os prompts revisados em seus destinos e executar a matriz de API/CLI, lint, suíte, vet e build. Esta entrega se encerra na especificação; nada é promovido ao produto por aprovação do schema.
