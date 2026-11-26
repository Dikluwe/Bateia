# Ensaio de redistribuição dos cartões

A redistribuição com a pontuação atual elevou a recuperação de **9 para 24 de 69 alvos** e reduziu o p95 de **95,20 para 38,93 ms** neste ensaio. O novo ranking recuperou **27 de 69** a **86,70 ms**. Os três alvos líquidos adicionais vieram das perguntas inéditas sobre `sourcegraph/conc`.

## Recuperação e latência

Cada célula mostra alvos recuperados e p95 da seleção.

| Corpus | Atual | Redistribuição | Redistribuição com novo ranking |
| --- | ---: | ---: | ---: |
| Tandoor, sem erros induzidos | 5/24 · 98,18 ms | 13/24 · 40,24 ms | 12/24 · 88,35 ms |
| Tandoor, com erros induzidos | 3/24 · 95,15 ms | 7/24 · 39,35 ms | 8/24 · 87,73 ms |
| **Tandoor total** | **8/48 · 96,46 ms** | **20/48 · 39,53 ms** | **20/48 · 88,35 ms** |
| **conc, perguntas inéditas** | **1/21 · 33,63 ms** | **4/21 · 15,71 ms** | **7/21 · 35,59 ms** |
| **Total** | **9/69 · 95,20 ms** | **24/69 · 38,93 ms** | **27/69 · 86,70 ms** |

O p95 combinado é calculado sobre as amostras reunidas, que contêm duas chamadas do Tandoor por chamada de conc. Na redistribuição simples, os 15 alvos adicionais vieram sem perdas nos dois corpora. Com o novo ranking, o Tandoor trocou dois alvos por outros dois. Em conc, os três ganhos adicionais foram em distribuição de tarefas do pool, registro da pilha do pânico e configuração de fail-fast.

| Diagnóstico, ambos os corpora | Atual | Redistribuição | Redistribuição com novo ranking |
| --- | ---: | ---: | ---: |
| Alvos presentes em alguma janela | 69 | 69 | 69 |
| Alvos retidos na seleção por arquivo | 9 | 24 | 27 |
| Alvos perdidos após a seleção por arquivo | 0 | 0 | 0 |
| Cartões com pelo menos um alvo | 8/384 | 23/384 | 26/384 |
| Média de arquivos por resposta | 16,00 | 8,96 | 8,33 |

O ganho veio com menor diversidade de arquivos. Todos os alvos retidos por arquivo entraram nos 16 cartões finais. As 42 perdas restantes no braço com novo ranking ocorreram nessa escolha por arquivo. O [JSON de resultados](results.json) contém amostras, localizadores e acertos por pergunta.

## Como foi medido

- Tandoor usa os 21 arquivos de `0fb60c1` e as mesmas 16 perguntas do piloto de trigramas. Cada par de grafias compartilha os mesmos rótulos. O segundo corpus usa o bundle congelado de [`sourcegraph/conc@5f936ab`](https://github.com/sourcegraph/conc/commit/5f936abd7ae87036af1f75c95fb9d0daaf00116b) com oito perguntas novas. Os 21 intervalos rotulados foram conferidos contra 19 anotações históricas do mesmo corpus. O corpus conc já era conhecido na bancada. [Perguntas e alvos de conc](conc-questions.json) · [Corpus congelado](../0136/exploration-bundles.json)
- Os três braços usaram o teto de 16 cartões. Os candidatos da redistribuição conservaram as janelas e os limites da primeira fase atual. A seleção local admite até três passagens não sobrepostas por arquivo. As candidatas locais disputam os lugares no ranking global com os mesmos critérios de diversidade por repositório e tipo de evidência. O terceiro braço combina raridade por arquivo, partes de identificadores e proximidade. [Protocolo pré-execução](protocol.md)
- Um processo Go 1.26.5 em Linux amd64, Ryzen 7 5800H e `GOMAXPROCS=1`, executou 30 chamadas por pergunta e braço após três aquecimentos. Foram 480 amostras por braço no Tandoor e 240 em conc. A latência mede o seletor. A variante simples prepara as janelas em uma única varredura. O seletor atual volta aos arquivos na fase de revisão, e a vantagem de latência medida inclui essa diferença de implementação.
- O controle com uma janela por arquivo reproduziu os IDs do seletor atual, em ordem, nas 24 perguntas. As 16 respostas atuais do Tandoor também reproduziram os localizadores do piloto anterior. O seletor foi determinístico nas repetições. Os 1.152 cartões da comparação foram conferidos contra os bytes dos arquivos.

A redistribuição simples oferece o melhor compromisso medido. O ranking novo obteve recuperação extra em conc, a custo de mais que dobrar o p95 da redistribuição simples nos dois corpora. Os resultados cobrem dois repositórios, rótulos manuais, uma configuração por braço e uma sessão de medição. As variantes foram executadas em overlay na bancada.

## Reprodução

Com o commit do Tandoor disponível num clone local, execute na raiz do Bateia.

```sh
GOCACHE=/tmp/bateia-go-cache python3 lab/bancada/insights/card-redistribution-pilot/run.py \
  --tandoor-checkout /caminho/para/TandoorRecipes/recipes \
  --output /tmp/card-redistribution-results.json
```
