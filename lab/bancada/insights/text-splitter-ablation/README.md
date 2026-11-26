# Ablação do piloto text-splitter

**Resultado:** o empate anterior não foi causado pela ausência do alvo no splitter. Os 14 alvos estavam disponíveis antes do ranking. A seleção local reteve 10 e a seleção global por diversidade entregou 9. Sobreposição, contexto lexical e ranking interagem; resgatar as linhas omitidas não mudou a cobertura dos alvos desta amostra.

Medição de 16/11/2026 nos mesmos 14 casos e nos bundles congelados [0136](../0136/exploration-bundles.json) e [XERJ](../xerj-2026-11-08/exploration-bundles.json). Os [rótulos e métricas anteriores](../text-splitter-pilot/evaluate.py), o piloto anterior, fontes e hashes permanecem intactos. Não é holdout: este diagnóstico usa casos já conhecidos. Não mede utilidade semântica, generalização nem latência produtiva. Não altera o produto.

## Fatores fixados antes da execução

16 braços = 2 segmentações × 2 sobreposições × 2 políticas de omissão × 2 rankings. Todos recebem os corpora completos, as mesmas perguntas/familiaridade vazia e até 8 cartões, um melhor trecho por arquivo. Permanecem prefixo de 1024 linhas, 16 linhas/2048 bytes por trecho, bytes literais/CRLF/Unicode, hash da fonte inteira e dependências fixadas no piloto anterior.

- `windows`: passos 16 ou 8 para sobreposição 0 ou 8. O braço windows/8/omit/diversity reproduz a seleção do ExploreInsights real.
- `splitter`: base idêntica ao piloto anterior. Sobreposição 8 acrescenta contexto [fim−7,fim+8] nas fronteiras originais, podado aos tetos, mantendo todos os spans anteriores. **É suplemento de fronteiras, não overlap nativo da biblioteca.** Quantidades e fronteiras dos candidatos diferem das janelas; não há isolamento universal da segmentação.
- `omit`: conservar omissões do gerador. `rescue`: preencher runs de linhas ausentes da união de candidatos com trechos completos gulosos dentro dos mesmos tetos. Linhas individuais maiores que 2048 bytes não são reparadas. Nenhum alvo orienta o resgate.
- `diversity`: ranking global atual, diversidade de repositório/tipo antes dos critérios lexicais. `lexical`: retirar apenas essas prioridades globais. **A seleção local por arquivo não muda**: matches da pergunta, menor familiaridade, mais palavras distintas, empate canônico.

A ponte nova publica candidatos completos, vencedores locais e ordem global completa, além do prefixo final. O avaliador independente confere integridade de todas essas etapas e equivalência com os dois braços originais em cada uma das 14 perguntas. Nos 16 braços, os 224 resultados somaram 112/112 cartões íntegros por braço (1.792/1.792 no conjunto); ambos os controles reproduziram o piloto anterior. A origem dos IDs de baseline é produtiva; os demais IDs são experimentais.

## Matriz completa

Disponível = alvo inteiro em algum candidato; local = alvo inteiro no vencedor do arquivo; final = alvo inteiro em um dos 8 cartões. Fragmentos não são somados. Bytes são UTF-8, **não tokens**. Cortes AST mantêm o denominador cartão×declaração curta intersectante do avaliador anterior; o denominador muda entre braços e não mede retenção total da fonte.

| Segmentação / sobreposição / omissão / ranking | Disponível | Local | Final | Bytes finais | Cortes AST |
|---|---:|---:|---:|---:|---:|
| windows/0/omit/diversity | 12/14 | 9/14 | 8/14 | 96,029 | 26/42 |
| windows/0/omit/lexical | 12/14 | 9/14 | 9/14 | 96,355 | 27/48 |
| windows/0/rescue/diversity | 12/14 | 9/14 | 8/14 | 96,029 | 26/42 |
| windows/0/rescue/lexical | 12/14 | 9/14 | 9/14 | 96,355 | 27/48 |
| windows/8/omit/diversity | 14/14 | 9/14 | 9/14 | 98,371 | 32/55 |
| windows/8/omit/lexical | 14/14 | 9/14 | 9/14 | 98,610 | 36/61 |
| windows/8/rescue/diversity | 14/14 | 9/14 | 9/14 | 98,371 | 32/55 |
| windows/8/rescue/lexical | 14/14 | 9/14 | 9/14 | 98,610 | 36/61 |
| splitter/0/omit/diversity | 14/14 | 10/14 | 9/14 | 88,624 | 1/34 |
| splitter/0/omit/lexical | 14/14 | 10/14 | 10/14 | 87,787 | 1/37 |
| splitter/0/rescue/diversity | 14/14 | 10/14 | 9/14 | 89,615 | 1/32 |
| splitter/0/rescue/lexical | 14/14 | 10/14 | 10/14 | 88,965 | 1/35 |
| splitter/8/omit/diversity | 14/14 | 10/14 | 10/14 | 98,216 | 20/44 |
| splitter/8/omit/lexical | 14/14 | 10/14 | 10/14 | 95,518 | 22/50 |
| splitter/8/rescue/diversity | 14/14 | 10/14 | 10/14 | 98,216 | 20/44 |
| splitter/8/rescue/lexical | 14/14 | 10/14 | 10/14 | 95,518 | 22/50 |

Os resultados agregados ocultam trocas. No braço splitter/8/omit/diversity, a cobertura sobe de 9 para 10: ganha 0136-05 e 0136-07, mas perde xerj-2026-11-08-12 frente ao splitter sem sobreposição. Frente às janelas atuais, ganha apenas 0136-07. Por corpus: janelas atuais 5/7 e 4/7; splitter original 4/7 e 5/7; splitter com suplemento 6/7 e 4/7; splitter original com ranking lexical 5/7 e 5/7.

## Efeitos separados por pares

As comparações abaixo mantêm os demais fatores fixos. Resgate não muda nenhum dos totais de cobertura final nas 8 comparações pareadas; isso não prova que conteúdo omitido seja irrelevante fora destes 14 alvos.

| Alteração isolada | Cobertura final | Delta bytes |
|---|---:|---:|
| Janelas0→8, omit/diversity | 8→9 | +2.342 |
| Janelas0→8, omit/lexical | 9→9 | +2.255 |
| Splitter0→8, omit/diversity | 9→10 | +9.592 |
| Splitter0→8, omit/lexical | 10→10 | +7.731 |
| Splitter0, omit→rescue, diversity | 9→9 | +991 |
| Splitter0, omit→rescue, lexical | 10→10 | +1.178 |
| Janelas0/omit, diversity→lexical | 8→9 | +326 |
| Janelas8/omit, diversity→lexical | 9→9 | +239 |
| Splitter0/omit, diversity→lexical | 9→10 | −837 |
| Splitter8/omit, diversity→lexical | 10→10 | −2.698 |

O avaliador emite todos os 24 pares para o agregado e os dois corpora, incluindo as combinações com resgate. Não se somam esses deltas como efeitos independentes: há interação entre geração, concorrentes locais e limite global.

Linhas não brancas ausentes antes do ranking, contadas **uma vez por corpus**, e não repetidas pelas 7 perguntas de cada corpus:

| Gerador | 0136 | XERJ | Total após resgate |
|---|---:|---:|---:|
| Janelas0 | 12 | 0 | 0 |
| Janelas8 | 2 | 0 | 0 |
| Splitter0 | 882 | 507 | 0 |
| Splitter8 | 499 | 305 | 0 |

São perdas no prefixo legível considerado, não todas as linhas do repositório. O resgate recuperou a representabilidade das linhas, mas não reconstitui necessariamente todos os intervalos cruzando fronteiras. O avaliador JSON soma oportunidades repetidas por pergunta: não interpretar seus contadores agregados como linhas únicas. Sem resgate, esses valores permanecem ausentes. Recuperar linhas não significa que seus trechos vençam o ranking.

## Rastreio do alvo perdido: 0136-05

Fonte `NandhaKishorM/laya@3cf26cbcb18725dbc2d127bb8bb2c4c43243ae63`, `examples/02_hello_world_decision.py`, alvo 19–24 (`agent.predict`). Scores locais são [matches,−familiaridade,palavras distintas].

| Braço, com omit | Candidato contendo alvo e vencedor local | Score | Posição global | Resultado |
|---|---|---:|---:|---|
| Janelas8/diversity (baseline) | 9–24 (também existe 17–28) | [6,0,51] | 1 | Selecionado |
| Janelas0/diversity | 17–28 | [4,0,27] | 9 | Perdido no ranking global |
| Splitter0/diversity (piloto anterior) | 17–28 | [4,0,27] | 10 | Perdido no ranking global |
| Splitter0/lexical | 17–28 | [4,0,27] | 7 | Selecionado |
| Splitter8/diversity ou lexical | 9–24 (também existe 17–28) | [6,0,51] | 1 | Selecionado |

O trecho do alvo não foi descartado nem cortado no braço anterior. O contexto 9–24 acrescenta termos que aumentam o score; sem esse contexto, o cartão cai fora do limite 8 sob diversidade. Alterar apenas o ranking global também o recupera, mantendo o trecho 17–28. Resgate não muda nenhuma dessas etapas ou posições. Portanto há interação de sobreposição e ranking, com perda final na seleção global.

## Rastreio do alvo ganho: xerj-2026-11-08-12

Fonte `xerj-org/xerj@708e974516a4ba1ba9bfa312aff164041997cfd6`, `tools/xerj-code/hub/candidates/owner_overrides.py`, alvo 63–71 (`set_path`).

| Braço, com omit | Candidato contendo alvo | Vencedor local (score) | Etapa |
|---|---|---|---|
| Janelas0, ambos rankings | Nenhum | 17–32 ([4,0,63]) | Segmentação |
| Janelas8, ambos rankings | 57–71 ([4,0,27]) | 17–32 ([4,0,63]) | Ranking local |
| Splitter0, ambos rankings | 63–78 ([4,0,27]) | 63–78 ([4,0,27]) | Selecionado |
| Splitter8, ambos rankings | 63–78 ([4,0,27]) | 23–38 ([4,0,50]) | Ranking local |

O arquivo fica em 1º lugar final em todos esses braços, mas isso não prova cobertura do alvo. No baseline, o alvo já é representável: perde para outro trecho que empata em matches e tem mais palavras distintas. No splitter original, o alvo vence a seleção local. Adicionar fronteiras introduz um concorrente de maior riqueza lexical e **remove o ganho**, embora o candidato 63–78 continue disponível. O ranking global lexical não corrige essa perda, porque a escolha local permanece igual. Resgate também não muda essas decisões.

## Interpretação e limites

O principal gargalo medido é a seleção: janelas atuais 14→9→9 alvos; splitter original 14→10→9. A perda do piloto anterior é global; o ganho é local e sensível aos concorrentes gerados. Menos cortes AST não garante melhor recuperação, e mais candidatos/sobreposição não garante melhora por alvo.

O splitter com suplemento atingiu 10/14, usando 98.216 bytes contra 98.371 das janelas atuais; o splitter sem suplemento com ranking lexical também atingiu 10/14, usando 87.787 bytes. São resultados diagnósticos em amostra conhecida, com políticas diferentes. Não justificam trocar o default, retirar diversidade produtiva ou declarar superioridade semântica. Uma avaliação futura deve usar novos alvos não utilizados neste diagnóstico e tratar o desempate local por riqueza lexical como hipótese, com contrato próprio.

## Reprodução

A partir da raiz, usando os mesmos requisitos do piloto original:

```bash
ABLATION_RAM=$(mktemp -d /dev/shm/bateia-ablation.XXXXXX)
mkdir -p "$ABLATION_RAM/tmp" "$ABLATION_RAM/go-cache"
export TMPDIR="$ABLATION_RAM/tmp" GOCACHE="$ABLATION_RAM/go-cache"
export PIP_CACHE_DIR="$ABLATION_RAM/pip-cache" PYTHONDONTWRITEBYTECODE=1
python3 -m pip install --only-binary=:all: --target "$ABLATION_RAM/pydeps" -r lab/bancada/insights/text-splitter-pilot/requirements.txt
export PYTHONPATH="$ABLATION_RAM/pydeps"
go build -o "$ABLATION_RAM/bridge" ./lab/bancada/insights/text-splitter-ablation/bridge
go build -o "$ABLATION_RAM/old-bridge" ./lab/bancada/insights/text-splitter-pilot/bridge
export BATEIA_ABLATION_BRIDGE="$ABLATION_RAM/bridge"
export BATEIA_SPLITTER_BRIDGE="$ABLATION_RAM/old-bridge"
python3 -m unittest discover -s lab/bancada/insights/text-splitter-ablation -p 'test_*.py'
python3 lab/bancada/insights/text-splitter-ablation/evaluate_ablation.py --repo-root "$PWD" --bridge "$ABLATION_RAM/bridge" --output "$ABLATION_RAM/measurement.json"
```

Inspecionar o JSON apenas em RAM; remover somente o diretório criado ao terminar. Não persistir logs, resultados brutos ou manifestos de execução no acervo histórico.

[Prompt proprietário](../../../../00_nucleo/prompts/lab/bancada/insights/text-splitter-ablation/bridge/main.md). [Piloto anterior preservado](../text-splitter-pilot/README.md).
