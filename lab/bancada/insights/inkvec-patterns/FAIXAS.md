# Faixas com posições independentes

A periodicidade oferece direção e escala para propor faixas dentro de recortes declarados. Cada faixa deve ocupar os intervalos de tinta observados, com posição e largura independentes em cada seção transversal. Uma forma por faixa pode conter partes separadas em cruzamentos. A tinta sem atribuição, inclusive cruzamentos, aparece separada e pode ser omitida para medir o rastreador isoladamente. A referência binária usa Otsu. Comparar SVGs renderizados em 1× com a máscara e em tons de cinza com o original, sempre na mesma janela, com Inkvec sobre cinza e sobre a própria máscara. Usar a prancha 0020 e outros desenhos reais, incluindo um recorte com famílias sobrepostas. Conferir inícios e fins nas seis colunas congeladas de 0020 e verificar que mexer em uma faixa não altera as outras formas do SVG.

## Reproduzir

Use o Inkvec 0.3.1 e as dependências da [bancada de padrões](README.md). A experiência confere os hashes das imagens completas antes do recorte. As janelas foram escolhidas à vista. Direção, período, agrupamento e limites das faixas são inferidos dentro de cada janela. As outras três imagens técnicas vêm da coleção local `decalque/output/diagrams/novas-ideias-ocr-v01/novos/technical`.

```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 \
python3 lab/bancada/insights/inkvec-patterns/track_hatches.py \
  --inkvec /path/to/inkvec \
  --decalque-technical /path/to/decalque/output/diagrams/novas-ideias-ocr-v01/novos/technical \
  --output /tmp/inkvec-hatch-result
```

O código usa picos espectrais para propor a orientação e a escala. Em cada coluna de análise, encontra intervalos de tinta com a máscara Otsu. Agrupa os centros próximos em faixas, exige uma sequência plausível de vizinhas e conserva o início e fim observados em cada coluna. A saída tem um caminho selecionável para cada faixa. No cruzamento da 0020, os trechos longos na direção transversal ficam na tinta sem atribuição. O teste desloca uma faixa em um pixel e verifica que as mudanças se restringem à diferença entre sua posição antiga e a nova.

## Resultado

IoU de tinta renderizada a 1×, comparada com a máscara Otsu do raster. A coluna de faixas mede apenas a tinta atribuída às hachuras. As duas saídas Inkvec são medidas na mesma janela e no mesmo limiar.

| Recorte real | Faixas | Padrão rígido | Faixas separadas | Inkvec em cinza | Inkvec com Otsu |
|---|---:|---:|---:|---:|---:|
| 0020 | 26 | 0,348 | 0,957 | 0,913 | 0,988 |
| p129-b007 | 11 | 0,795 | 0,968 | 0,926 | 0,928 |
| p111-b011 | 7 | 0,696 | 0,990 | 0,810 | 0,824 |
| p201-b005 | 9 | 0,649 | 0,994 | 0,876 | 0,865 |
| p194-b011, direções sobrepostas | 7 candidatas | 0,242 | 0,497 | 0,871 | 0,890 |

Na 0020, as 26 faixas coincidiram nas seis colunas congeladas de referência, incluindo o início e o fim de cada intervalo. O Inkvec sobre Otsu coincidiu em quatro dessas colunas. Com a tinta sem atribuição, o SVG tem 5.319 bytes contra 13.817 do Inkvec sobre Otsu e reproduz a máscara inteira. O erro absoluto médio em cinza nessa comparação foi 27,87 para o protótipo, 27,78 para Inkvec sobre Otsu e 5,98 para Inkvec sobre o original.

O SVG com tinta sem atribuição recompõe a máscara por construção. Isso testa o transporte binário, enquanto a IoU das faixas separadas mede quanta tinta o método conseguiu agrupar. As máscaras são vetorizadas em degraus de pixel e o Inkvec em cinza obteve menor erro de tons em todos os recortes. A sonda superou 0,96 de IoU isolada nos três recortes adicionais com uma família predominante, mas os SVGs recompostos foram maiores que os do Inkvec. Na hachura cruzada, aproximadamente metade da tinta ficou fora das faixas. As contagens fora da 0020 são do detector, sem anotações independentes de cada linha.

O Bateia retomou offline os cinco arquivos do Inkvec fixados no commit da versão 0.3.1. Foram preparados oito cartões de evidência. O build e o vet passaram. Os testes Go com HTTP local encontraram o bloqueio de loopback e o lint canônico repetiu o aviso V17 em um snapshot do Inkvec fora desta sonda.

[SVG editável da 0020](0020-faixas.svg) · [Métricas completas](faixas-metricas.json)
