# XERJ investigando o caminho da pergunta ao cartão no Bateia

**Resultado:** a CLI pública reproduziu um alvo recuperado e um perdido. O perdido já estava em duas janelas válidas: uma perdeu por empate canônico e outra por riqueza lexical. A escolha local manteve uma janela anterior, que chegou ao resultado final sem conter o alvo. O XERJ ajudou a localizar o código dessas decisões; a execução do Bateia e a verificação independente sustentam o diagnóstico numérico.

## Recorte e método

Estudo de 16/11/2026, com os casos fixados antes da execução a partir da [avaliação anterior](../text-splitter-new-targets/README.md):

- Recuperado: `new-0136-10`, `NandhaKishorM/laya@3cf26cbcb18725dbc2d127bb8bb2c4c43243ae63`, `examples/hooks/README.md:5–10`.
- Perdido: `new-0136-05`, `sourcegraph/conc@5f936abd7ae87036af1f75c95fb9d0daaf00116b`, `pool/result_pool.go:41–46`.

Ambos usaram integralmente o corpus histórico [0136](../0136/exploration-bundles.json), familiaridade vazia, máximo de oito cartões e as janelas produtivas atuais. Não houve mudança de algoritmo, pergunta, alvo, fonte, formato ou hash histórico. Esta é uma investigação **guiada por resultados já conhecidos**, não descoberta cega, comparação de superioridade ou avaliação de generalização. A IA interpretou as passagens; o XERJ recuperou documentos e localizadores.

O produto foi compilado da árvore com HEAD `fa5edcfaebd176aee8ce03eecff5244567c08969`, sem alterações produtivas. Os pilotos adicionais do workspace ficaram fora do índice. Foi usada a [release oficial XERJ v1.0.0-rc.102](https://github.com/xerj-org/xerj/releases/tag/v1.0.0-rc.102), binário Linux x86_64 musl, com checksum publicado conferido. Nó exclusivo em loopback, feedback desativado, indexação sem modelos neurais/semântica e sem grafo; dados, cópias, resultados e logs somente em RAM.

## O que o XERJ pesquisou

A cópia de entrada conservou os caminhos de L1–L4, testes Go e prompts proprietários: 1.943 arquivos/5.943.390 bytes. O XERJ desduplicou sete arquivos idênticos e concluiu com 1.936 arquivos, 944 arquivos de código indexados, 8.716 registros e zero junk/skips. Lab, relatórios, corpora de avaliação, arquivos ocultos e segredos não fizeram parte dessa cópia. Portanto não se tratou de indexar todo o repositório.

A primeira consulta foi `idea insights explore question bundles cards`; ela retornou `ExploreInsights`, a CLI de exploração e seu teste de entrada/saída. Consultas seguintes usaram os símbolos retornados, por exemplo:

- `normalizeInsightExploration explorationTerms selectInsightPassages`;
- `selectInsightPassages MatchedQuestionTerms DistinctExcerptWords`;
- `explorationTerms stop question words unicode`;
- `RunIdeaCommand insights explore runInsightExploration`;
- `explorationScoreGreater`.

Foram 14 buscas, uma consulta `def` e seis leituras de documentos pelo API do próprio nó. Algumas buscas amplas trouxeram funções vizinhas ou só assinaturas; `def` também não mostrou o corpo da normalização. Os documentos correspondentes continham o campo `impl`: recuperamos esse campo pelo API do XERJ para conferir normalização, leitura JSON, publicação e comparador. Não apresentamos uma assinatura como se fosse seu corpo.

Os trechos relevantes foram conferidos literalmente contra a cópia congelada. Os offsets do corpo de `selectInsightPassages` coincidiram com os bytes originais; os corpos `impl` conferidos coincidiram com suas linhas. `start_line=1` de um registro de arquivo inteiro não foi usado como se fosse a linha exata da passagem. Os localizadores abaixo são das linhas verificadas.

## Cadeia recuperada e conferida

```mermaid
flowchart TD
  A[CLI: pergunta e bundles] --> B[Admissão e normalização]
  B --> C[Termos literais da pergunta]
  C --> D[Janelas por arquivo]
  D --> E[Um vencedor local por arquivo]
  E --> F[Diversidade e dedup globais]
  F --> G[Até oito cartões no JSON final]
```

| Etapa | Código localizado pelo XERJ | Decisão observada |
|---|---|---|
| Entrada/composição | [main.go:105](../../../../04_wiring/main.go#L105) | `idea insights` segue pelo despacho offline e host de arquivos configurado. |
| Despacho/flags | [idea_insights.go:19](../../../../02_shell/cli/idea_insights.go#L19), [insight_exploration.go:19](../../../../02_shell/cli/insight_exploration.go#L19) | `explore` lê pergunta/bundles, mantém máximo oito e chama `ExploreInsights`; sem busca externa ou modelo. |
| Leitura de entrada | [idea_intake.go:107](../../../../02_shell/cli/idea_intake.go#L107) | Leitura por porta e JSON estrito, rejeitando campos desconhecidos e valores extras. |
| Admissão/normalização | [insight_exploration.go:137](../../../../01_core/usecase/insight_exploration.go#L137) | Confere schema, pergunta, limites e identidades; chama `validateEvidenceBundle`, ordena fontes/itens e projeta hash integral do conteúdo. |
| Coordenação | [insight_exploration.go:19](../../../../01_core/usecase/insight_exploration.go#L19) | Normaliza, deriva termos, seleciona passagens e compõe o relatório. |
| Termos | [insight_passages.go:17](../../../../01_core/usecase/insight_passages.go#L17) | Minúsculas, palavras por letras/dígitos, stopwords, mínimo três runes e até 24 termos distintos; sem ponderação semântica. |
| Geração | [insight_passages.go:37](../../../../01_core/usecase/insight_passages.go#L37) | Itens legíveis, prefixo de 1.024 linhas, janelas de até 16 linhas avançando oito; poda bordas brancas e fim para caber em 2.048 bytes. |
| Escolha local | [insight_passages.go:94](../../../../01_core/usecase/insight_passages.go#L94), [comparador:244](../../../../01_core/usecase/insight_passages.go#L244) | Mais matches, menos familiaridade, mais palavras distintas. Só substitui quando estritamente melhor; empate conserva a primeira janela. |
| Escolha global | [insight_passages.go:118](../../../../01_core/usecase/insight_passages.go#L118) | Novidade de repositório/tipo precede score lexical; deduplica trechos exatos e respeita o teto. |
| Publicação | [idea_trace.go:117](../../../../02_shell/cli/idea_trace.go#L117), [trace_files.go:118](../../../../03_infra/host/trace_files.go#L118) | Serializa o relatório, preserva IDs/trechos e delega escrita protegida ao host. |

A CLI real e a instrumentação anterior windows/8 produziram os mesmos cartões, fontes, localizadores, scores e motivos. Apenas os IDs experimentais da ponte diferem; `trace.analyze` devolve os cartões e IDs reais da CLI sem reescrevê-los. Os dois relatórios tiveram oito cartões íntegros. Em ambos: quatro bundles fornecidos, três fontes selecionadas, 70 arquivos elegíveis, 12 itens ignorados, dois arquivos limitados ao prefixo e três bundles incompletos. Essas limitações não explicam a perda abaixo, porque o intervalo-alvo estava em candidatos válidos.

## Caso recuperado: exemplos de hooks

Pergunta: **Which prediction hook examples avoid inference or remove personal data from state?**

Termos derivados: `which`, `prediction`, `hook`, `examples`, `avoid`, `inference`, `remove`, `personal`, `data`, `state`.

O alvo era o intervalo 5–10. A janela 1–10 continha o alvo inteiro e mostrou os exemplos de auditoria, remoção de emails/telefones, cache e telemetria. Matches literais: `prediction`, `hook`, `examples`, `inference`, `state`. Familiaridade: nenhuma. Riqueza: 49 palavras distintas de pelo menos três runes.

| Decisão | Resultado |
|---|---|
| Score local [matches, −familiaridade, riqueza] | [5, 0, 49] |
| Melhor trecho do arquivo | 1–10; contém o alvo 5–10 |
| Posição global/final | 1º / 1º |
| Motivos finais | NEW_REPOSITORY, NEW_EVIDENCE_KIND, LITERAL_QUESTION_TERM_MATCH |
| Primeira etapa de perda | Nenhuma: `selected` |

O cartão foi selecionado por coincidências lexicais e diversidade. O resultado não constitui uma interpretação automática de privacidade ou validade dos exemplos; a fonte foi tratada como texto, sem executar seus scripts.

## Caso perdido: reset de ResultPool

Pergunta: **How is a result pool reset for reuse after waiting?**

Termos derivados: `result`, `pool`, `reset`, `reuse`, `after`, `waiting`.

O alvo era o corpo de `Wait`, linhas 41–46, que espera tarefas, coleta resultados e reinicializa o agregador para reúso. Ele apareceu inteiro nas janelas 33–48 e 41–56.

| Janela | Contém alvo? | Matches literais | Score | Decisão local |
|---|---|---|---:|---|
| 9–24 | Não | result, pool, after | [3, 0, 38] | Vence; aparece antes da janela empatada |
| 33–48 | Sim | pool, reset, reuse | [3, 0, 38] | Perde por empate canônico |
| 41–56 | Sim | pool, reset, reuse | [3, 0, 27] | Perde por menos palavras distintas |

O comparador conta a quantidade de termos, sem dar peso maior a `reset`/`reuse` do que a `result`/`after`. As duas primeiras janelas empatam nos três números. Como o laço percorre inícios crescentes e só troca o melhor em comparação estrita, 9–24 permanece vencedor.

A janela escolhida mostra `NewWithResults` e comentários sobre configuração e ordem de resultados. Esse cartão chegou em **6º lugar entre os oito finais**, com LITERAL_QUESTION_TERM_MATCH. Portanto o arquivo estava presente, mas o alvo específico não. A primeira perda foi `local_ranking`, antes da diversidade global. A pergunta pode ter outros contextos úteis no relatório; esta medição verifica a cobertura daquele intervalo, não a suficiência semântica da resposta inteira.

## O que aprendemos

Neste caso, a evidência necessária foi lida e representada, mas a política de escolha local preferiu outra janela. Isso sustenta investigar o contrato da seleção local — em particular pesos dos termos, completude do mecanismo e desempates — com novos casos, antes de alterar o produto. Não demonstra necessidade de reescrever todo o Bateia nem estabelece que uma alternativa já seja melhor.

O estudo mostrou um uso concreto do XERJ para orientar a leitura do Bateia: pergunta pública → funções relevantes → corpos recuperados → execução conferida. Não mede vantagem sobre leitura direta, qualidade geral da ferramenta, latência produtiva ou benefício semântico. Não houve pesquisa de melhorias para o XERJ nesta rodada.

A implementação e os testes do rastreador foram separados pela skill Tekt. A execução independente corrigiu uma falha do novo rastreador na conferência do hash declarado do alvo; nenhuma correção produtiva foi feita. Testes reforçados também verificam pontuações erradas propagadas coerentemente por todos os estágios. `analyze` é puro e não chama processos/rede, não regenera o universo de janelas e não substitui a admissão produtiva: verifica o universo fornecido pela ponte anterior e observa sua ordem global.

## Reprodução

Usar uma cópia em RAM do escopo de código descrito acima e um nó próprio da release fixada. A indexação executada foi equivalente a:

```bash
XERJ_DISABLE_FEEDBACK=true "$XERJ_BIN" autoindex "$STUDY_RAM/indexed-bateia" \
  --url "$OWN_NODE_URL" --prefix bateia-study --no-semantic --no-graph \
  --workers 2 --max-index-size 512mb --yes
XERJ_DISABLE_FEEDBACK=true "$XERJ_BIN" search --url "$OWN_NODE_URL" \
  --prefix bateia-study 'idea insights explore question bundles cards' -k 6 --full 6000 --json
```

As variáveis representam binário fixado, diretório RAM e URL loopback exclusivamente deste estudo. Para reproduzir os cartões, compilar o produto e a ponte anterior em RAM, com TMPDIR/GOCACHE ali, e usar:

```bash
"$STUDY_RAM/bateia" idea insights explore \
  --question 'Which prediction hook examples avoid inference or remove personal data from state?' \
  --bundles lab/bancada/insights/0136/exploration-bundles.json --max-passages 8 \
  --output "$STUDY_RAM/recovered.json"
"$STUDY_RAM/bateia" idea insights explore \
  --question 'How is a result pool reset for reuse after waiting?' \
  --bundles lab/bancada/insights/0136/exploration-bundles.json --max-passages 8 \
  --output "$STUDY_RAM/lost.json"
```

Com os requisitos do piloto anterior disponíveis somente na RAM, carregar `trace.py` por importlib, obter os casos por `text-splitter-new-targets/targets.py`, gerar spans por `text-splitter-ablation/ablation.py` com windows/8/omit e obter a saída candidate do bridge com diversity. Chamar `analyze(request, target, baseline_cli, instrumented)`. A função rejeita divergências de fonte, hash, localizadores, score, vencedor local ou cartões finais; ausência de cobertura válida retorna uma etapa de perda.

Executar `python3 -m unittest discover -s lab/bancada/insights/xerj-investigando-bateia -p 'test_*.py'` com PYTHONDONTWRITEBYTECODE=1 e temporários na RAM. Guardar consultas/retornos e JSON de execução apenas ali. Encerrar somente o PID do nó próprio e remover somente seus diretórios temporários, nunca os registros históricos.

[Protocolo anterior à execução](../../../../00_nucleo/experimentos/xerj-investigando-bateia.md). [Rastreador](trace.py). [Testes independentes](test_trace.py).
