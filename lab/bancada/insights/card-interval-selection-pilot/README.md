# Seleção conjunta de janelas sobrepostas

A programação dinâmica recuperou **4 dos 29 alvos** anteriormente bloqueados por sobreposição. Quatro acertos anteriores ficaram de fora, dois por corpus, e a recuperação total permaneceu em **27 de 69**. Todos os quatro alvos recuperados chegaram aos 16 cartões finais.

| Corpus | Escolha | Recuperação final | Das perdas por sobreposição | p95 | Arquivos distintos por resposta |
| --- | --- | ---: | ---: | ---: | ---: |
| Tandoor | Gulosa | 20/48 | 0/18 | 67,76 ms | 7,94 |
| Tandoor | Intervalos | 20/48 | 2/18 | 65,36 ms | 7,94 |
| conc | Gulosa | 7/21 | 0/11 | 25,75 ms | 9,13 |
| conc | Intervalos | 7/21 | 2/11 | 27,00 ms | 9,00 |
| **Total** | **Gulosa** | **27/69** | **0/29** | **64,70 ms** | **8,33** |
| **Total** | **Intervalos** | **27/69** | **4/29** | **61,51 ms** | **8,29** |

A última coluna é a média por resposta. Todos os resultados tiveram três tipos de evidência e três cartões do arquivo mais representado. O p95 é desta sessão, com 480 chamadas por braço no Tandoor e 240 em conc. Os tempos variaram em direções diferentes entre os corpora. Os acertos locais e finais coincidiram nos dois braços.

## O que mudou nos acertos

- **Tandoor:** nas perguntas com grafia original, entraram o trecho sobre URL canônica da importação e o trecho sobre preferências da lista de compras. Saíram o trecho sobre exclusão de ingredientes disponíveis e a explicação da geração automática do cliente OpenAPI.
- **conc:** entraram a formatação e conversão do pânico em erro e o trecho em que `WaitAndRecover` devolve o pânico como valor. Saíram a captura da pilha do pânico e o trecho em que `Wait` propaga o pânico.

A alternativa melhora a combinação de janelas segundo a soma dos scores existentes. Nesta amostra, isso mudou quais evidências foram encontradas e manteve o total. A busca exaustiva em um caso sintético verificou o critério de otimização para cotas de 1 a 3, incluindo empates e intervalos sobrepostos.

## Verificação e reprodução

O [protocolo](protocol.md) fixa o teto de 16 cartões, até três janelas sem sobreposição por arquivo, as mesmas candidatas, a mesma pontuação e o mesmo ranking global. O controle reproduziu os 384 cartões arquivados da gulosa na mesma ordem. Os 768 cartões dos dois braços foram conferidos por coordenadas, bytes, hash e origem. A intervenção foi executada por overlay de bancada. Os 29 alvos foram definidos no ensaio anterior e usados para diagnosticar a recuperação nesse conjunto conhecido.

Com o commit do Tandoor disponível em um clone local, execute na raiz do Bateia.

```sh
GOCACHE=/tmp/bateia-go-cache python3 lab/bancada/insights/card-interval-selection-pilot/run.py \
  --tandoor-checkout /caminho/para/TandoorRecipes/recipes \
  --output /tmp/card-interval-selection-results.json
```

O [JSON do ensaio](results.json) contém acertos por pergunta, localizadores dos cartões e amostras de latência.
