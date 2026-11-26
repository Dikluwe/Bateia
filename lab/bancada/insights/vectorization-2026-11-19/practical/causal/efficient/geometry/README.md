# Distância de bordas para seleção sem SVG de referência

O seletor com bordas reutiliza os SVGs, renderizações e composição sobre preto e branco da guarda anterior. Para cada raster, suaviza os canais RGB pré-multiplicados e alfa, estima a força da borda pelo maior gradiente dos quatro canais e mantém gradientes acima do limiar. Calcula a distância da borda mais próxima em ambas as direções para penalizar também contornos acrescentados. O peso de cada ponto é seu gradiente. A distância é limitada a 3 px e cada pixel de distância simétrica média equivale a quatro níveis de MAE. O [plano](SPEC.md) fixou a regra antes da medição.

A auditoria posterior usa o `geomatch` do Inkvec com rasterização resvg. Ele mede a área discordante entre regiões como distância equivalente por unidade de comprimento da borda, em pixels da entrada. `geom_far` conta só a área mais distante de uma borda do mestre. Nenhum dos dois números participa da seleção. Essa auditoria de geometria visível não avalia editabilidade nem garante equivalência topológica.

O corpus tem 41 entradas da rodada anterior e 24 novos desenhos do corpus congelado do Inkvec 0.3.1. Selecionei quatro SVGs por família por ordenação de SHA-256 com uma semente textual fixa. Os dois primeiros desenhos de cada família foram usados no tier de 128 px e os outros dois no tier JPEG web. A amostra cobre seis famílias. A marcação de entrada opaca é lida do canal alfa do raster. Cada método foi medido três vezes por imagem, em ordem alternada, com a mesma máquina, binário Inkvec e renderizador. A medição inclui conversão, renderização e seleção e exclui a auditoria com mestres.

Há um [rascunho local de issue](upstream-issue-draft.md) em inglês sobre a deformação do retângulo e a decisão por cor. O PNG gerado com a receita reproduziu o SHA-256 da bancada. A busca de issues do repositório por `despeckle`, `rectangle` e `Trazor` não encontrou duplicatas nesses termos. O bug de limpeza está melhor isolado para contribuição. Uma mudança no padrão requer uma avaliação do gate maior do Inkvec e uma decisão sobre o caso de fragmentação identificado na câmera. Nenhuma issue ou PR foi publicado.

Arquivos que acompanham o rascunho para revisão local: [PNG de entrada](../../../inputs/rotated_rectangle.png), [SVG original](../../../outputs/inkvec/rotated_rectangle.svg) e [SVG com limpeza por cor](../../full-corpus/color_aware/rotated_rectangle.svg).

A reprodução usa o binário gerado pelo [patch da guarda](../shared-trace.patch), com SHA-256 `6d225214940d7373239bc3463c550cf022edb4e3c0e39f9379d87f434866a563` neste ensaio, e o checkout Inkvec `063398552190e9e8a1077338d6cbc4e902c387ed`. O seletor usa NumPy, Pillow, SciPy e librsvg. Apenas a auditoria offline usou `resvg-py 0.5.0` e `scikit-image 0.26.0`.

```sh
python3 experiment.py /caminho/para/inkvec /caminho/para/checkout/bench
python3 summarize.py
python3 sensitivity.py /caminho/para/inkvec /caminho/para/checkout/bench
```

O controle sintético da métrica produziu penalidade 0 para a imagem idêntica, 1,979 para um retângulo deslocado em 2 px, 0,976 com um componente espúrio e 6,000 para uma saída sem a forma. Esses números são penalidades da função de seleção, em níveis equivalentes de MAE.

## Resultado

| Método | Mediana por entrada | Redução no tempo agregado contra três conversões |
| --- | ---: | ---: |
| Três conversões com MAE | 677 ms | — |
| Guarda com reaproveitamento e MAE | 347 ms | 45,9% |
| Guarda com reaproveitamento, MAE e bordas | 374 ms | 43,3% |

A redução agregada compara a soma das medianas por imagem. A mediana das diferenças de tempo por imagem entre as duas guardas foi +7,1 ms. Ela é calculada sobre pares, enquanto a tabela mostra a mediana de cada método. O seletor novo manteve a maior parte da economia. Foram nove execuções medidas por entrada, incluindo as três repetições de cada método. A igualdade dos hashes e a repetibilidade das escolhas foram conferidas durante a execução.

O seletor de bordas mudou uma das 65 escolhas. No Twemoji `1f469-1f3fe`, escolheu a versão sem traços. O erro contra o mestre passou de 0,043780 para 0,044634 px, sem mudança em `geom_far`. Nenhuma escolha melhorou. O erro médio geométrico do conjunto foi 0,152159 px com MAE e 0,152172 px com bordas. A sensibilidade exploratória com pesos 16 e 64 mudou duas e quatro escolhas, respectivamente. Todas as mudanças aumentaram o erro geométrico medido. O retorno da borda, portanto, fica como diagnóstico experimental e o MAE continua como critério de seleção.

O [resultado individual](results.json), o [resumo](summary.json) e a [sensibilidade](sensitivity-results.json) registram os dados. A verificação Go, vet e build do Bateia passou. O lint canônico voltou a sinalizar o V17 da fonte externa congelada. Os logs estão em `verification/`.

A [rodada de perfis de contraste](profiles/README.md) avalia outra métrica, mede o limite geométrico dos candidatos disponíveis e verifica a suavização em 12 JPEGs adicionais.
