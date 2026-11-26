# Cotas de janelas por arquivo

Aumentar a cota de 3 para 8 elevou a recuperação de **27 para 30 de 69 alvos** no braço com novo ranking. O ganho líquido veio de `conc`. O Tandoor manteve 20 de 48 e perdeu diversidade de arquivos. Em ambos os corpora, o p95 variou menos de 2 ms entre as cotas.

| Corpus | Cota por arquivo | Alvos na lista local | Alvos nos 16 cartões | p95 | Arquivos distintos por resposta |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tandoor | 3 | 20/48 | 20/48 | 61,42 ms | 7,94 |
| Tandoor | 5 | 28/48 | 20/48 | 63,40 ms | 6,75 |
| Tandoor | 8 | 28/48 | 20/48 | 62,55 ms | 6,50 |
| conc | 3 | 7/21 | 7/21 | 26,78 ms | 9,13 |
| conc | 5 | 9/21 | 9/21 | 26,44 ms | 6,25 |
| conc | 8 | 10/21 | 10/21 | 26,54 ms | 6,00 |

Os três tipos de evidência continuaram representados em todas as respostas. No Tandoor, a quantidade média de cartões do arquivo mais presente subiu de 3,00 para 4,88 e 6,13. Em conc, subiu de 3,00 para 4,88 e 5,75. No agregado, as cotas 3, 5 e 8 recuperaram 27, 29 e 30 alvos de 69, com p95 de 58,86, 59,84 e 59,66 ms. Os tempos medem a sessão atual, com 720 chamadas por braço.

## De onde vieram as 42 perdas

Reexecutei a seleção gulosa de janelas na ordem efetiva do ranking até esgotar cada arquivo. Todos os 42 alvos cabiam em pelo menos uma janela bruta. A coluna de sobreposição indica que todas as janelas que continham o alvo encontraram um vencedor anterior que as interceptava, mesmo com cota local ilimitada.

| Corpus | Bloqueadas por sobreposição | Primeira admissão em 4–5 | Em 6–8 | Depois de 8 |
| --- | ---: | ---: | ---: | ---: |
| Tandoor | 18 | 8 | 0 | 2 |
| conc | 11 | 2 | 1 | 0 |
| **Total** | **29** | **10** | **1** | **2** |

Em 24 das 29 perdas por sobreposição, cada janela que continha o alvo já era bloqueada por alguma das três primeiras escolhidas no arquivo. Por exemplo, em `conc/stream/stream.go`, a janela 89–103 continha a limpeza de `Stream.Wait` nas linhas 94–102. O ranking preferiu 81–96, na primeira posição. Essa janela cobre o início da limpeza e deixa de fora seu fim.

Dos oito novos alvos que entraram nas listas locais do Tandoor com cota 5, só o fator de ajuste de porções chegou à resposta. A nova competição pelos 16 cartões também deslocou um alvo antes recuperado, o filtro de ingredientes já disponíveis. A cota 8 repetiu essa troca. Em conc, a cota 5 acrescentou o enfileiramento de canais e a propagação do pânico recuperado. A cota 8 acrescentou também a execução do callback com devolução do canal.

A cota 3 favoreceu diversidade de arquivos. A cota 5 capturou dois dos três ganhos observados em conc. A maior oportunidade para recuperar os demais alvos está na escolha das janelas que se sobrepõem. Em seguida vem a competição global pelos 16 cartões, que absorveu sete dos oito novos alvos locais do Tandoor e deslocou um acerto anterior.

## Verificação e reprodução

O [protocolo](protocol.md) manteve o ranking, os arquivos, as perguntas, os rótulos, as janelas e a seleção global do ensaio anterior. A cota 3 reproduziu, em ordem, os 384 cartões e os acertos locais e finais arquivados. O rastreio reproduziu as listas do Go para as três cotas, e os 1.152 cartões foram conferidos por coordenadas, bytes, hash e origem. As variantes rodaram em overlay de bancada.

Com o commit do Tandoor disponível em um clone local, execute na raiz do Bateia.

```sh
GOCACHE=/tmp/bateia-go-cache python3 lab/bancada/insights/card-window-quota-pilot/run.py \
  --tandoor-checkout /caminho/para/TandoorRecipes/recipes \
  --output /tmp/card-window-quota-results.json
```

O [JSON do ensaio](results.json) registra as amostras de latência, os cartões por pergunta e os bloqueadores com score, intervalo e posição de admissão.
