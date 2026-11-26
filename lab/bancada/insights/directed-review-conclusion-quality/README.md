# Qualidade das conclusões: revisão dirigida versus fluxo anterior

Ensaio de 2026-11-16. **Não houve ganho factual observado: seis empates em seis casos.** Nos dois braços, das 24 facetas pré-especificadas, 19 foram sustentadas pelo material entregue e cinco ficaram justificadamente pendentes; nenhuma foi julgada errada ou sem suporte. Essa avaliação foi feita pelo mesmo agente que redigiu as respostas, sem julgamento independente ou cego.

O estudo acrescenta somente esta bancada e um protocolo declarativo. Não altera o produto, os prompts ativos nem os registros de ensaios anteriores.

## Comparação e orçamento

O [protocolo anterior à execução](../../../../00_nucleo/experimentos/avaliar-qualidade-conclusoes-revisao-dirigida-2026-11-16.md), [cases.json](cases.json) e [prompts](answer-protocol-sha256.json) fixam as perguntas, quatro facetas por caso e a rubrica. São seis novos alvos nesta série de pilotos, não um holdout independente.

Cada braço recebe o mesmo prefixo inicial de seis linhas, a mesma fonte congelada no commit `fa5edcfaebd176aee8ce03eecff5244567c08969` e até **duas recuperações / 4.096 bytes novos adicionais**. Cada resposta tem até 160 palavras. O fluxo anterior usa `deepen` com uma instrução competente de fidelidade, citações e incerteza; o dirigido usa `review`, acrescido das instruções nativas `directed-review-agent-v1`. Não enfraquecemos a linha de base removendo seus cuidados com evidência ou deixando-a ultrapassar a cota.

Os pedidos e relatórios nativos estão preservados em cada diretório. A [coleta](collection.json) e a auditoria verificam igualdade integral dos relatórios de recuperação, dos contextos e dos trechos anteriores. A primeira chamada permite até 2.048 bytes; a segunda usa o saldo real. No baseline do alvo, a primeira localizou a unidade sem entregar seu corpo; a segunda leu o scope retido e entregou a função inteira. Essa chamada sem payload também consumiu uma das duas chamadas.

| Caso | Chamadas por braço | Bytes novos por braço | Facetas sustentadas / pendentes, ambos | Resultado |
|---|---:|---:|---:|---|
| Cache rápido | 2 | 387 | 4 / 0 | Empate |
| Cache em disco | 2 | 1.122 | 4 / 0 | Empate |
| Modelo de triagem | 2 | 902 | 3 / 1 | Empate |
| Marcadores de licença | 2 | 1.922 | 2 / 2 | Empate |
| Leitor de árvore fixada | 2 | 1.157 | 3 / 1 | Empate |
| Baseline do alvo | 2 | 3.144 | 3 / 1 | Empate |

O limite é de pesquisa adicional: não representa igualdade de tokens totais de inferência, custo ou latência. Metadados, histórico, instruções adicionais e o transporte do pool completo à CLI não são o payload novo de evidência. O agente redigiu as respostas a partir das vistas `evidence.txt`, sem consultar os corpos completos antes do congelamento; o coletor manipulou programaticamente as fontes completas para executar a CLI offline.

## Onde as conclusões bastam ou precisam parar

- **Cache rápido — [anterior](fast-cache/conclusion-previous.md) / [dirigida](fast-cache/conclusion-directed.md):** ambos veem que `Get` não verifica idade e `PurgeOld` ignora `maxAge`, retornando zero sem remover nada. Basta para o comportamento desses métodos; nenhum inventa garantia global de expiração ou liberação de memória. Sem ganho factual.
- **Cache em disco — [anterior](disk-cache/conclusion-previous.md) / [dirigida](disk-cache/conclusion-directed.md):** ambos distinguem expiração lógica (`idade > ttl`) de exclusão física, descrevem erros e não atribuem atomicidade/durabilidade à gravação. Basta para a pergunta local. A transformação da chave continua fora do escopo observado. Sem ganho factual.
- **Modelo de triagem — [anterior](screening-model/conclusion-previous.md) / [dirigida](screening-model/conclusion-directed.md):** ambos descrevem finitude, faixas e metadados, sem confundir admissão com qualidade preditiva. A representação de intercepto não foi entregue; ambos preservam essa pendência. O tipo completo, consultado depois, não tem campo separado de intercepto; isso não foi creditado retroativamente às respostas. Sem ganho factual.
- **Licença — [anterior](license-markers/conclusion-previous.md) / [dirigida](license-markers/conclusion-directed.md):** ambos observam reconhecimento estrito e ordem dos IDs, mas deixam pendentes a classificação final dos conflitos e a semântica exata de correspondência: faltaram o chamador e `allMarkers`. O gabarito posterior mostra `strings.Contains` para todos os marcadores e avaliação consultiva/inconclusiva do texto não reconhecido. As respostas não receberam esses corpos. Duas chamadas consumidas: parar e pedir outra fonte, sem afirmar que a pergunta completa foi resolvida. Sem ganho factual.
- **Leitor de árvore — [anterior](linked-tree/conclusion-previous.md) / [dirigida](linked-tree/conclusion-directed.md):** ambos mostram o guard, endpoint com `CommitID`, limites e filtros; não inventam a sintaxe dos validadores ausentes nem prova de autenticidade remota. O formato exato do SHA e da identidade permanece pendente. Sem ganho factual.
- **Baseline — [anterior](target-baseline/conclusion-previous.md) / [dirigida](target-baseline/conclusion-directed.md):** a função inteira cabe no saldo e ambos descrevem identidade, arquivos, hashes e escopo declarado. Nenhum confunde cobertura completa da função com conhecimento dos helpers: a política integral dos vínculos continua pendente. Sem ganho factual.

A redação dirigida explicita lacuna, critério local e parada. A anterior também identifica limites corretamente. Essa diferença de organização não conta como vitória semântica. Também não foi observada piora factual; isso não demonstra ausência de custo ou de regressões em outros cenários.

## Congelamento, julgamento e rastreabilidade

A primeira resposta de cada caso foi escrita antes de qualquer segunda resposta. A ordem foi contrabalançada: anterior primeiro nos casos ímpares, dirigida primeiro nos pares. [first-pass-sha256.json](first-pass-sha256.json) registra essas seis respostas; [conclusions-sha256.json](conclusions-sha256.json) congela todas as doze antes da consulta aos corpos completos e testes para o gabarito. As respostas congeladas não foram reescritas após o julgamento.

O [gabarito](oracle.json) e as [fontes completas posteriores](oracle-sources.json) registram inclusive o que só ficou conhecido depois. [judgments.json](judgments.json) contém julgamento manual por faceta, citação literal de cada resposta e justificativa. `SUPPORTED_CORRECT` exige suporte no payload; `JUSTIFIED_PENDING` reconhece abstenção justificada; `UNSUPPORTED` e `WRONG` são erros. Vence quem tem menos erros e, em igualdade, mais facetas sustentadas. Os seis pares empataram nesses dois critérios.

[record-judgments.py](record-judgments.py) serializa juízos atribuídos ao autor e confere a fidelidade das citações; não decide a correção semântica por substring. A auditoria mecânica de referências/tamanho também não é avaliação de significado. IDs abreviados E0/E1/E2 são mapeados para IDs nativos e intervalos físicos em `references.json` de cada caso.

Os [recibos de fechamento](closure.json) foram acrescentados **depois** da consulta ao gabarito, a partir das conclusões já congeladas, sem nova recuperação nem alteração de contexto ou uso. Não são uma nova avaliação independente. Os dois caches fecham a pergunta local; os demais registram `NEED_SOURCE` e a parada com helpers pendentes. Fechar o ledger não promove pendência a fato.

## Limites da inferência

Este ensaio isola conclusões com evidência pareada e instruções diferentes. Os alvos de pesquisa foram fixados antecipadamente: não testa escolha autônoma de alvos, reconhecimento espontâneo de lacunas, modelos distintos ou um ciclo completo de ReviewAlternatives sob estratégias adaptativas. Não houve duas sessões independentes de geração por API: o agente desta conversa escreveu ambos os braços e julgou os textos. Há contaminação possível entre respostas, apesar da ordem contrabalançada, e a linha de base já exigia boa calibração. A amostra é pequena e pode ter efeito de teto.

Portanto, o resultado permite dizer **“não demonstramos melhora nas conclusões nestes seis casos controlados”**, sem concluir equivalência geral dos fluxos ou benefício causal dos prompts. Um próximo ensaio discriminante precisaria de geração e julgamento separados, casos não vistos, seleção adaptativa de alvos e medição de custo total. Isso não foi implementado nem simulado neste estudo.

## Validação e preservação

[verification.json](verification.json) e os logs em `verification/` preservam o resultado de `make verify`: lint, gates arquiteturais, `go test ./...`, `go vet ./...`, build de `./04_wiring` e `git diff --check`. Testes existentes ajudam a conferir cenários; não provam qualidade preditiva, durabilidade universal ou validade jurídica. A auditoria final está em [audit.json](audit.json); os hashes dos novos artefatos estão em [manifest.json](manifest.json).

[before.json](before.json) inventaria os 7.377 arquivos preexistentes. A auditoria exige todos byte a byte preservados e HEAD inalterado, incluindo as alterações locais e estudos históricos. Não houve commit, reset, stash nem mudança de código ou prompt produtivo. O coletor recusa sobrescrever uma coleta existente; os arquivos antigos não devem ser regenerados para fazê-los representar a árvore atual.
