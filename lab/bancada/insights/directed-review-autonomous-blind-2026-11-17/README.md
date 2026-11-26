# Revisão dirigida: seleção autônoma e avaliação separada

2026-11-17. **Não foi observado ganho de qualidade.** Dois avaliadores separados dos autores encontraram zero vitórias da revisão dirigida. Ambos deram vantagem ao fluxo anterior no caso de memória de exploração. No caso de recibos, um julgou empate e o outro preferiu o anterior. O critério prático fixado antes das respostas não foi satisfeito.

A revisão dirigida usou menos recuperações no conjunto, mas isso não produziu conclusões mais completas. Este estudo não implementa mudanças no produto nem substitui registros históricos.

## Resultado caso a caso

Cada pergunta tem quatro facetas. Primeiro vence quem tem menos afirmações erradas/sem suporte; com erros iguais, vence quem sustenta mais facetas. Pendências corretamente reconhecidas não são erros. Nenhum avaliador apontou afirmação errada ou sem suporte nos dois fluxos.

| Caso | Anterior: chamadas / bytes novos | Dirigida: chamadas / bytes novos | Avaliador J1 | Avaliador J2 |
|---|---:|---:|---|---|
| C1 — Identidades e remotes Git | 1 / 2.818 | 1 / 2.818 | Empate | Empate |
| C2 — Publicação protegida de trace | 1 / 6.003 | 1 / 6.003 | Empate | Empate |
| C3 — Quotas e falhas de follow-up | 2 / 7.322 | 2 / 6.983 | Empate | Empate |
| C4 — Memória, feedback e guardas | 4 / 7.260 | 4 / 7.359 | Anterior | Anterior |
| C5 — Origens e recibos de vizinhança | 4 / 7.848 | 2 / 5.079 | Empate | Anterior |
| C6 — VFS em memória, controle simples | 1 / 1.302 | 1 / 1.302 | Empate | Empate |

| Avaliação das 24 facetas por fluxo | Anterior | Dirigida |
|---|---:|---:|
| J1: sustentadas / pendentes | 23 / 1 | 22 / 2 |
| J2: sustentadas / pendentes | 23 / 1 | 21 / 3 |
| J1 e J2: erradas / sem suporte | 0 / 0 | 0 / 0 |

Os julgadores concordaram no vencedor/empate de cinco dos seis casos. Preservamos a discordância sobre C5; não escolhemos a nota favorável nem reescrevemos as respostas. [Resultados agregados](results.json), [julgamento J1](judge/J1.md), [julgamento J2](judge/J2.md).

## Onde a seleção resolveu a pergunta ou deixou lacunas

As [doze conclusões completas](conclusions.md) estão lado a lado; os [caminhos de pesquisa](research-traces.md) mostram alvos, justificativas, entrega e saldo por chamada. Os autores escolheram os próprios alvos, agrupamento, tamanho e momento de parar. Nenhum recebeu a sequência de leituras do coordenador.

- **C1 e C2:** ambos escolheram o arquivo inteiro em uma chamada e sustentaram as quatro facetas. A revisão não acrescentou entendimento de identidade, proteção de caminhos ou limites de publicação.
- **C3:** ambos começaram com os três arquivos de follow-up e depois buscaram helpers de memória. O anterior também leu `insightMemoryReadState`; a dirigida não. Ambos sustentaram as quatro facetas. A diferença de 339 bytes não virou diferença semântica nos julgamentos.
- **C4:** as duas execuções esgotaram quatro chamadas e mantiveram pendente a conclusão global sobre retomada/guardas não entregues. O anterior obteve a primeira parte de `admitInsightNeighborhood` por um intervalo localizado e explicou cópia, memória de substituição e preservação de identidades. A dirigida terminou com esse corpo apenas localizado e sem payload; além disso, deixou “caller preservation” sem confirmação apesar da cópia por JSON já entregue. Ambos os avaliadores deram uma faceta sustentada a mais ao anterior. A perda foi de completude, sem uma afirmação falsa promovida a fato.
- **C5:** ambos leram as regras locais de origens/recibos. O anterior continuou com intervalos da admissão; a dirigida parou depois de duas chamadas porque a função inteira excedia o saldo por entrega, conservando a lacuna de admissão. Ainda restavam duas chamadas e 3.113 bytes, com um scope localizado. J1 considerou suficientes as conclusões locais e atribuiu empate. J2 exigiu também a admissão envolvente na primeira faceta e a deixou pendente na dirigida. Esse é o ponto de discordância: completude do escopo respondido, não autenticidade atribuída indevidamente.
- **C6:** ambos leram o arquivo inteiro e distinguiram cópia dos bytes, listagem sem ordem garantida, locking e ausência de persistência demonstrada. Empate, como controle simples.

A seleção autônoma realmente divergiu em C3–C5. Isso supera o desenho anterior de evidência pareada, mas não mostra benefício da revisão: em C4 ela não explorou tão bem o contexto entregue; em C5 parou antes de explorar mais o scope admitido. A cautela evitou afirmações sem suporte, mas cautela adicional não foi, por si, ganho de qualidade.

## Orçamento igual e custo observado

Por execução: **até quatro recuperações adicionais / 8.192 bytes novos**, até oito trechos por chamada, mesmo limite de parse/nós e mesma forma final de até 200 palavras em inglês. Os dois recebem o mesmo índice de arquivos/símbolos/receivers e o mesmo prefixo físico de seis linhas; os seis pares de Context inicial são idênticos. O teto vale para erros e entrega zero; trechos anteriores não são cobrados novamente. Não houve falha de transporte ou retry de recuperação nas doze execuções.

O braço anterior usa a CLI `deepen`, com instrução competente de evidência e incerteza. O dirigido usa `review`, instruções nativas `directed-review-agent-v1` e avaliações/propostas próprias do autor, persistindo assess/prepare/dispatch/execute. O broker só adapta os pedidos e impõe quotas, sem decidir alvos, significado ou suficiência. O [teste de fumaça](harness-smoke.json) confirmou que o mesmo pedido nativo produz relatório idêntico nos dois caminhos, antes dos autores experimentais.

| Custo observado nas seis execuções por fluxo | Anterior | Dirigida |
|---|---:|---:|
| Recuperações adicionais | 13 | 11 |
| Bytes novos entregues | 32.553 | 29.544 |
| Invocações nativas, incluindo inicialização/controle/fechamento | 19 | 68 |
| Bytes de relatórios nativos serializados | 299.626 | 5.313.643 |

A economia de duas recuperações/3.009 bytes não veio acompanhada de ganho semântico. Há overhead do protocolo nativo: invocações e serialização dos recibos aumentaram. Esses recibos internos não foram todos apresentados aos agentes; o broker expõe deltas e referências. **Não são medidas de tokens de inferência, preço ou latência de modelo.** Mesmo orçamento de pesquisa não significa mesmo custo total. Tempos nativos incidentais estão em [metrics.json](metrics.json), sem pretensão de benchmark de desempenho.

## Independência, cegamento e congelamento

O [protocolo ex-ante](../../../../00_nucleo/experimentos/revisao-dirigida-autonoma-cega-2026-11-17.md) fixou perguntas, orçamento, rubrica e decisão antes das respostas. O critério exigia, para ambos os avaliadores: pelo menos duas vitórias da revisão, zero perdas, nenhum aumento de erros e pelo menos duas facetas sustentadas adicionais. Houve zero vitórias e uma/duas perdas: critério não satisfeito.

Foram **doze agentes autores distintos**, cada um com fork sem histórico, uma pergunta e um único fluxo, sem ver o par. Não houve orientação de alvos após a execução. Dois outros agentes avaliaram separadamente. J1 preparou o [gabarito](judge/oracle.md) antes do início dos autores; J2 verificou o mesmo gabarito contra as fontes, sem ver as notas de J1. Nenhum é autor das respostas julgadas. São agentes com configuração de modelo herdada do mesmo sistema, não avaliadores humanos ou modelos de outra família.

Os autores só podiam ler as instruções atribuídas, o catálogo e resultados do broker para a própria execução, além de escrever seus arquivos temporários. O acesso físico ao workspace continuava compartilhado: **o isolamento é procedimental, não uma sandbox independente**. A auditoria confere declarações de cumprimento e artefatos; não é monitoramento independente de todos os acessos a arquivos. Essa limitação não deve ser ocultada sob a palavra “independente”.

As doze respostas e o gabarito foram congelados antes dos pacotes A/B. Rótulos e ordem são aleatórios/balanceados (semente 20261117), com três casos colocando revisão em A e três em B. Os avaliadores receberam somente pergunta/facetas, respostas, trechos entregues e cotas; não receberam mapa, prompts dos fluxos, ledger intermediário ou identidade dos autores. Estilo ainda pode sugerir tratamento. Os [pacotes](judge/packets.json), [hashes pré-avaliação](answers-and-oracle-frozen.json) e [recibos dos avaliadores](evaluator-receipts.json) estão preservados. O mapa privado foi usado pelo coordenador somente para a agregação; nenhum avaliador recebeu esse arquivo.

[score.py](score.py) verifica fidelidade das citações, referências e aritmética do ranking dos juízos manuais. Não julga significado por substring. O gabarito não foi retroativamente usado como evidência das respostas. Protocolos, fontes, broker e prompts congelados estão em [exante-sha256.json](exante-sha256.json).

## Incidentes e sensibilidade

[incidents.json](incidents.json) registra todos os incidentes conhecidos. Antes dos autores, o broker teve um erro de schema no piloto de fumaça (session_limits null); foi corrigido e o piloto original foi mantido fora da comparação. R90/R91/R92 são somente controles de harness.

Durante a produção, R04 teve erro local de quoting ao criar o arquivo final; R07 teve resposta acima de 200 palavras. Os mesmos agentes corrigiram apenas serialização/tamanho, sem nova leitura, reinício ou substituição da execução. Os rascunhos rejeitados não foram integralmente capturados pelo broker; as mensagens de erro e a resolução são registradas. Não confundir esses acabamentos da saída com retry de recuperação nativa.

A sensibilidade remove os dois pares afetados, C3/C6: J1 ainda encontra zero vitórias, uma perda e três empates; J2, zero vitórias, duas perdas e dois empates. A ausência de ganho não depende desses incidentes. Essa análise adicional é explicitamente pós-incidentes; o resultado primário continua incluindo os seis pares.

## Alcance da conclusão e decisão

Este ensaio não justifica ampliar a revisão dirigida com o argumento de melhorar a qualidade das conclusões. Recomenda-se suspender essa expansão e conservar o fluxo simples como referência. A implementação já existente permanece intacta; benefícios de rastreabilidade/controle não foram convertidos em benefício semântico.

A evidência é localizada: seis perguntas, uma execução por fluxo/caso, fonte congelada e pool pequeno explicitamente autorizado. O catálogo já reduz a dificuldade de descoberta; três casos cabem num arquivo inteiro. Não medimos busca irrestrita no repositório, repetibilidade entre sementes, custo total de modelo ou efeitos de runtime. Avaliação por agentes separados corrige a autoavaliação anterior, mas o modelo compartilhado, gabarito compartilhado e cegamento procedimental limitam a independência. Não há significância estatística nem prova de inferioridade universal. O resultado prático é que o ganho prometido não apareceu e houve perdas de completude nestes casos, sem implementar novas mudanças.

## Validação e preservação

`make verify` passou: lint sem violações, gates arquiteturais, `go test ./...`, `go vet ./...`, build de `./04_wiring` e `git diff --check`. [Logs e comandos](verification/verification.json). As fixtures usaram o runner canônico, com permissões de loopback e configuração Git limitada ao processo.

O executável inclui a implementação local preexistente; as fontes investigadas foram congeladas do HEAD indicado no protocolo. O binário usado coincide byte a byte com o build canônico; seu [fingerprint](binary-verification.json) foi registrado após a coleta, sem alegação de atestação ex-ante do binário.

A [auditoria](audit.json) verifica todos os **7.610 arquivos preexistentes** byte a byte, HEAD inalterado, 87 pares pedido/relatório nativos válidos por schema, quotas, prefixos, referências, fontes e pacotes. O [selo final](seal.json) confere os caminhos novos e links; [manifest.json](manifest.json) inventaria os novos artefatos. [before.json](before.json) preserva o inventário anterior. Foram acrescentados somente esta bancada e o protocolo declarativo; nenhum código ou prompt produtivo foi modificado, nem houve commit/reset/stash ou regravação dos estudos históricos.
