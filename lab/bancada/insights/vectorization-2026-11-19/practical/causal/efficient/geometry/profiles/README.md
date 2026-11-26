# Perfis de contraste na seleção de SVGs

A distância binária entre bordas da rodada anterior não melhorou as escolhas. Esta rodada compara os gradientes assinados em duas escalas. Isso permite distinguir mudança de contraste e deslocamento nas mesmas coordenadas sem procurar a borda mais próxima. As quatro componentes de cor pré-multiplicada e alfa preservam evidência de bordas em imagens transparentes. O seletor recebe somente o raster e as renderizações já geradas pela guarda. Quando os três SVGs são iguais, dispensa a avaliação do perfil.

A calibração usou as primeiras 41 entradas com pesos 0, 0,5, 1, 2, 4, 8 e 16 para o termo de contraste em unidades de MAE. Todos os pesos fizeram as mesmas escolhas, com erro de 0,108877 px contra os mestres pela métrica geomatch. O desempate congelou peso zero, correspondente à guarda por MAE, para as 24 entradas de validação. A auditoria exploratória também testou o peso 16. Os mestres foram usados para avaliar a calibração e as escolhas no ensaio, nunca como entrada do seletor.

A auditoria de teto avalia todos os SVGs distintos com geomatch. A escolha ideal usa o mestre e representa o máximo que qualquer seletor deste conjunto de candidatos conseguiria nesses exemplos. Os tempos do peso 16 comparam três repetições alternadas na amostra de 24 entradas, no mesmo binário e com reaproveitamento. O relógio não inclui a auditoria com mestres.

Para reproduzir com o mesmo checkout Inkvec 0.3.1 e binário da [rodada anterior](../README.md), instale as mesmas dependências e execute:

```sh
python3 study.py /caminho/para/inkvec /caminho/para/checkout/bench
python3 headroom.py /caminho/para/inkvec /caminho/para/checkout/bench
```

## Resultado dos perfis de contraste

Com o peso 16, 64 das 65 escolhas permaneceram iguais ao MAE. A única mudança foi no Twemoji `1f469-1f3fe`, com erro de 0,043780 → 0,044634 px. Nos 24 desenhos de validação, a mediana ficou em 407 ms com MAE e 440 ms com contraste, com acréscimo mediano pareado de 8,4 ms. Diferença de medianas e mediana das diferenças pareadas são estatísticas distintas.

Entre as 65 entradas, 37 tinham mais de um SVG candidato distinto. A auditoria encontrou um candidato geometricamente melhor em oito dessas entradas. Escolher sempre o melhor com acesso ao mestre reduziria a média de 0,152159 para 0,149391 px, cerca de 1,8%. Seis dessas oito oportunidades foram em JPEGs. Dois exemplos foram `book-heart.jpg` (0,090169 → 0,044536 px) e `undo.jpg` (0,038937 → 0,027027 px). O teto diz respeito aos três candidatos disponíveis nesta bancada. Ele não limita melhorias nos próprios candidatos.

Veja [resumo](summary.json), [dados da calibração](results.json) e [auditoria por candidato](headroom-results.json).

## Hipótese específica para JPEG

A segunda rodada usa MAE de baixa frequência, após suavizar igualmente raster e candidato com raio 2 px (Pillow). Foi definida depois da auditoria de teto. A amostra de verificação usa dois JPEGs por família, ordenados por SHA-256 com uma semente diferente, em desenhos ausentes da bancada anterior. É um ensaio separado com 12 entradas. Quando todos os candidatos são idênticos, a guarda reutiliza o desempate e dispensa o cálculo da métrica extra.

```sh
python3 jpeg.py /caminho/para/inkvec /caminho/para/checkout/bench
```

A suavização mudou apenas `list-checks.jpg`. O geomatch piorou de 0,075311 para 0,097648 px. A média na amostra passou de 0.320663 para 0.322524 px. A mediana ficou em 748 ms com MAE e 727 ms com suavização. A diferença pareada mediana foi -7.2 ms. [Dados individuais](jpeg-results.json) · [Resumo](jpeg-summary.json).

Os ensaios não sustentam substituir o MAE. A limitação de maior alcance foi a disponibilidade de um SVG melhor entre os candidatos, sobretudo quando o dano da entrada afeta todos os caminhos de traçado.

Os testes, vet e build do Bateia passaram. O lint canônico apontou o aviso V17 já observado na fonte externa congelada. Os logs estão em `verification/`.
