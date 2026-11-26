# Janelas com termos complementares

Premiar termos complementares recuperou **5 dos 29 alvos** antes bloqueados por sobreposição. A soma de scores recuperou 4. A recuperação total da alternativa caiu para **21/69**, ante **27/69** nos dois controles.

| Corpus | Escolha local | Alvos nos 16 cartões | Das perdas por sobreposição | p95 | Média de arquivos |
| --- | --- | ---: | ---: | ---: | ---: |
| Tandoor | Gulosa | 20/48 | 0/18 | 44,76 ms | 7,94 |
| Tandoor | Soma de scores | 20/48 | 2/18 | 43,91 ms | 7,94 |
| Tandoor | Termos complementares | 17/48 | 4/18 | 49,08 ms | 8,56 |
| conc | Gulosa | 7/21 | 0/11 | 17,76 ms | 9,13 |
| conc | Soma de scores | 7/21 | 2/11 | 17,77 ms | 9,00 |
| conc | Termos complementares | 4/21 | 1/11 | 19,50 ms | 9,38 |
| **Total** | **Gulosa** | **27/69** | **0/29** | **43,72 ms** | **8,33** |
| **Total** | **Soma de scores** | **27/69** | **4/29** | **42,88 ms** | **8,29** |
| **Total** | **Termos complementares** | **21/69** | **5/29** | **47,95 ms** | **8,83** |

A alternativa ganhou seis alvos e perdeu doze em relação à gulosa. Em relação à soma de scores, ganhou quatro e perdeu dez. Dos 29 alvos bloqueados, seis entraram na lista local da alternativa. Cinco chegaram aos cartões finais. O alvo recuperado localmente para `MapErr`, em conc, ficou fora na seleção global. No Tandoor, o ranking global também deixou de fora um alvo da pergunta sobre composição da busca, fora do conjunto das 29 perdas por sobreposição.

O p95 ficou cerca de 12% acima da soma de scores no Tandoor e 10% acima em conc. A média de arquivos aumentou nos dois corpora. Todos os braços mantiveram três tipos de evidência e três cartões no arquivo mais representado. O prêmio por cobertura de termos distintos resultou em menos passagens rotuladas no total desta amostra.

## Método e reprodução

O [protocolo](protocol.md) mantém os candidatos, o ranking global, até três janelas locais e o teto de 16 cartões por pergunta. A alternativa desconta o peso IDF dos termos repetidos dentro do conjunto de janelas de um arquivo. Os bônus por identificadores e proximidade continuam por janela. A busca usa ramificação e poda e foi conferida contra enumeração exaustiva em um caso sintético com cotas de 1 a 3.

Cada braço foi medido 720 vezes nesta sessão, após aquecimento, num único processo Go com `GOMAXPROCS=1`. A gulosa e a soma reproduziram os 768 cartões arquivados, em ordem. Os 1.152 cartões da comparação foram conferidos por coordenadas, bytes, hash e origem. A intervenção foi executada por overlay de bancada. As perguntas e os 29 alvos já eram conhecidos; foi testado um único peso para o desconto.

Com o commit do Tandoor disponível em um clone local, execute na raiz do Bateia.

```sh
GOCACHE=/tmp/bateia-go-cache python3 lab/bancada/insights/card-complementarity-pilot/run.py \
  --tandoor-checkout /caminho/para/TandoorRecipes/recipes \
  --output /tmp/card-complementarity-results.json
```

O [JSON de resultados](results.json) contém acertos locais e finais por pergunta, localizadores dos cartões e amostras de latência.
