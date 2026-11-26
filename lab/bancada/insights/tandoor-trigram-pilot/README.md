# Ensaio de trigramas no seletor do Bateia

Em 21/11/2026, o seletor com trigramas recuperou **14 de 48 alvos rotulados**, ante **8 de 48** para o atual. A mediana da seleção subiu de **56,44 ms para 75,44 ms** (+34%) e o p95 de **91,94 ms para 119,48 ms** (+30%). O resultado sustenta um ganho de recuperação nesta amostra, com aumento de latência.

## Recuperação e latência

| Perguntas | Alvos recuperados, atual | Alvos recuperados, trigramas | Cartões relevantes, atual | Cartões relevantes, trigramas |
| --- | ---: | ---: | ---: | ---: |
| Sem erros | 5/24 | 8/24 | 4/128 | 7/128 |
| Com erros induzidos | 3/24 | 6/24 | 3/128 | 5/128 |
| Todas | 8/48 | 14/48 | 7/256 | 12/256 |

| Perguntas | Mediana atual (ms) | Mediana trigramas (ms) | p95 atual (ms) | p95 trigramas (ms) |
| --- | ---: | ---: | ---: | ---: |
| Sem erros | 56,23 | 75,39 | 91,97 | 121,06 |
| Com erros induzidos | 56,62 | 75,49 | 91,89 | 118,02 |
| Todas | 56,44 | 75,44 | 91,94 | 119,48 |

Os alvos alterados somaram nove ganhos e três perdas. Nas duas versões da pergunta sobre importação de ingredientes, o seletor ganhou dois alvos e perdeu o trecho do fallback. Na pergunta com erros sobre o cliente da API, ganhou os dois alvos do guia e perdeu o trecho do roteamento Django. Os dois braços ficaram sem alvos para as perguntas sobre composição da busca, origem da importação e fixtures de importação, em ambas as grafias. Os localizadores e tempos individuais estão em [results.json](results.json).

A segunda execução retornou os mesmos 512 cartões na mesma ordem. A mediana foi de 48,04 ms para 64,29 ms (+34%) e o p95 de 61,91 ms para 82,67 ms (+34%). Os tempos absolutos variaram entre execuções, com sobrecarga mediana próxima de um terço em ambas.

## Método e limites

O [protocolo](protocol.md) e os [alvos](questions.json) foram fixados antes de selecionar cartões. Cada braço recebeu os mesmos 21 arquivos do [commit do Tandoor](https://github.com/TandoorRecipes/recipes/commit/0fb60c193ddbb29e2ae351f40a0eb5b2015946ef), com limite de 16 cartões, revisão de alternativas e familiaridade vazia. Os arquivos foram lidos dos blobs Git e verificados pelo [manifesto](corpus.json). Cada alvo exigiu cobertura integral em um cartão. Os 24 alvos foram avaliados duas vezes, uma por grafia de cada pergunta. A contabilização de cartões relevantes usa esse mesmo conjunto de alvos explícitos.

Para a latência, foram 40 chamadas por pergunta e braço, após cinco aquecimentos, com ordem alternada em um único processo. O cronômetro incluiu segmentação, seleção e montagem dos cartões, bem como a preparação do cache aproximado. Normalização, I/O e geração do relatório ficaram fora. A execução usou Go 1.26.5, Linux amd64, Ryzen 7 5800H e `GOMAXPROCS=1`. Os 512 cartões de qualidade foram conferidos contra os arquivos. O controle reproduziu, na mesma ordem, os 16 IDs do estudo original.

Os números são de uma amostra anotada de um único repositório, com perturbações manuais em inglês e apenas uma configuração de trigramas. A troca de alvos mostra o custo de usar similaridade na pontuação regular. O modo de revisão também influencia quais janelas adicionais chegam ao teto global. A variante foi executada em um overlay de teste de bancada.

## Reprodução

Com o commit indicado disponível em um clone local do Tandoor, execute na raiz do Bateia.

```sh
GOCACHE=/tmp/bateia-go-cache python3 lab/bancada/insights/tandoor-trigram-pilot/run.py \
  --checkout /caminho/para/TandoorRecipes/recipes \
  --output /tmp/tandoor-trigram-reproducao.json
```

O runner valida o SHA-256 do seletor atual antes de derivar a variante. Para comparar também com o relatório original da coleta, passe `--reference-report` com o JSON preservado do estudo anterior. O hash esperado está no manifesto.
