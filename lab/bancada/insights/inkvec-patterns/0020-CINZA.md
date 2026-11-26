# Prancha 0020 inteira com faixas ajustadas em cinza

Compor um desenho completo sobre o SVG Inkvec. Usar a janela central congelada para estimar periodicidade e uma região conservadora pré marcada para delimitar o corpo hachurado, protegendo a borda exterior e os cruzamentos. Estender o rastreamento ao corpo da prancha. A máscara Otsu localiza a tinta candidata, e os tons originais ajustam as duas bordas e a cor. Cada faixa deve ter seu próprio objeto SVG, mantendo o fundo de reposição separado.

Comparar Inkvec sobre cinza, Inkvec sobre Otsu, composição com bordas inteiras e composição com bordas em cinza nos mesmos pixels. Medir em 1× o erro em cinza contra o raster original, IoU contra a máscara Otsu e limites de faixas nas seis colunas congeladas. Verificar fora das regiões alteradas em 1× e 4× e deslocar um único objeto de faixa. Em 4×, a verificação de fora da região e da edição não implica conhecer as bordas subpixel reais.

## Reproduzir

```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 \
  python3 lab/bancada/insights/inkvec-patterns/gray_0020.py \
  --output /tmp/inkvec-gray-0020
```

A rodada usa librsvg 2.62.1 e os dois SVGs congelados do Inkvec 0.3.1. O script verifica SHA-256 dos três arquivos de entrada. A anotação é um polígono de busca conservador que abrange o miolo hachurado. O programa infere as linhas a partir de uma janela central e as prolonga lateralmente conforme as marcas observadas. O ajuste usa um modelo de cobertura do pixel em cada coluna no raster original, com níveis robustos de papel e tinta por faixa. O papel de reposição é um grupo separado dos 27 caminhos editáveis. As figuras acima, a moldura, os números e as interseções protegidas continuam no SVG do Inkvec.

## Medição

IoU usa a máscara Otsu da prancha. O erro em cinza é a diferença absoluta média contra o raster original, na escala 0–255. A área alterada abrange 114.396 pixels, 25,7% da prancha.

| SVG completo | Erro em cinza | IoU de tinta | Colunas com limites exatos | Bytes |
|---|---:|---:|---:|---:|
| Inkvec sobre cinza | 17,89 | 0,784 | 0/6 | 203.178 |
| Inkvec sobre Otsu | 30,68 | 0,978 | 2/6 | 67.468 |
| Composição com bordas inteiras | 11,01 | 0,934 | 6/6 | 258.649 |
| Composição com bordas em cinza | 7,84 | 0,933 | 5/6 | 326.917 |
| Bordas em cinza com simplificação de 0,25 px | 8,10 | 0,927 | 3/6 | 285.906 |
| Bordas em cinza com simplificação de 0,45 px | 9,12 | 0,912 | 0/6 | 258.441 |

O ajuste reduz em 3,17 o erro em cinza da prancha em relação à composição inteira, que usa o mesmo papel, as mesmas cores e as mesmas áreas. Na própria área editada, o erro caiu de 43,19 no Inkvec para 16,39 nas bordas inteiras e 4,06 nas bordas ajustadas. A versão de menor erro tem 27 caminhos de faixas e preserva a contagem de 26 nas seis colunas da janela histórica, que começa abaixo da faixa extra. Fora da área de edição, todos os híbridos renderizam igual ao Inkvec pixel a pixel a 1× e 4×. A edição de teste de uma faixa alterou 2.385 pixels a 1×, todos dentro da pegada original ou deslocada dessa faixa.

A redução do erro visual veio com um arquivo 61% maior que a base Inkvec em cinza. A simplificação economizou bytes em relação à melhor versão, mas perdeu precisão nos limites da máscara. A rodada cobre uma única prancha e usa uma anotação para delimitar o corpo. A igualdade a 4× fora das áreas editadas verifica a composição, sem usar uma referência subpixel presumida dentro delas.

O Bateia retornou oito cartões de evidência em exploração offline dos arquivos do Inkvec fixados no commit `0633985`. O build e o vet do Bateia passaram. O lint canônico sinalizou um aviso preexistente no snapshot do Inkvec e os testes Go com servidor HTTP local ficaram impedidos pelo bloqueio de loopback.

[SVG completo editável](0020-inteira-cinza.svg) · [Métricas completas](0020-cinza-metricas.json)
