# Inkvec e Trazor Cutout nos recortes técnicos

Ensaio de bancada em 21/11/2026. Reutilizei os rasters e os SVGs Potrace 4× do ensaio anterior, com os quatro hashes verificados. O código do Decalque e o código produtivo do Bateia não foram alterados. A [especificação](SPEC.md) registra as condições e a distinção entre igualdade de geometria e substituição com tolerância subpixel.

## O que ganhou edição

**Um trecho da primeira chamada à esquerda de p129-b007 ganhou seleção independente.** O Trazor Cutout traçou uma janela contextual da máscara Otsu ampliada 4×. Reaproveitei seu único contorno preenchido na chamada, restrito ao interior de uma janela com a moldura original preservada. O trecho tem largura visual definida pelas duas bordas do preenchimento. A moldura de um pixel e o restante da figura conservam a geometria do Potrace.

O critério de igualdade binária em 1× e 4× recusou todas as substituições. No ensaio adicional com tolerância de 0,25 px, a saída entregue igualou a máscara do Potrace inteira em 1×. Em 4×, acrescentou 32 pixels e removeu 33 pixels da imagem ampliada, com desvio máximo de 0,25 px original. Cada componente e cada vazio teve uma correspondência um a um em ambas as escalas. Fora da janela interna, até os pixels em tons de cinza ficaram idênticos. Deslocar só o elemento em 2 px numa cópia em memória mudou 220 pixels em 1×, todos dentro da janela. O SVG entregue está na posição original.

- [SVG com o trecho de chamada selecionável](results/p129-b007/hybrid-trazor-callout.svg) · [Demonstração da edição](results/p129-b007/callout-preview.png) · [Medições das sete chamadas e da mola](results/p129-b007/features.json).

**A mola continuou com o Potrace.** Nos rasters originais, Inkvec e Trazor conservaram a contagem de 19 vazios na janela da mola em 4×. Na máscara binária de imagem inteira, ambos emitiram 17. O Trazor contextual em 4× recuperou os 19 e igualou a máscara da janela em 1×, com IoU de 0,9788 a 4×. Sua melhor forma selecionável é um único preenchimento composto com 35 subcaminhos. Ele cobre também tinta adjacente e tem 1.098 pixels de tinta fora da janela em 1×. Nenhum elemento com largura explícita correspondeu à mola ou às chamadas. No Inkvec original de p129-b007, os cinco traços com largura explícita eram claros. Os dois perfis binários do Inkvec produziram a mesma máscara de p129-b007 nas escalas comparadas.

- [Mola e chamadas ampliadas](results/p129-b007/comparison.png) · [Inkvec](results/p129-b007/inkvec-metrics.json) · [Trazor](results/p129-b007/trazor-metrics.json).

## Controle de hachuras 0020

| Saída | IoU 1× | IoU 4× | Faixas por coluna em 1× | Colunas com limites idênticos |
|---|---:|---:|---|---:|
| Potrace 4× | 1,00000 | 1,00000 | 26 em cada uma | 6/6 |
| Inkvec original | 0,78379 | 0,75771 | 14 a 19 | 0/6 |
| Inkvec Otsu | 0,97818 | 0,96183 | 26 em cada uma | 2/6 |
| Inkvec Otsu com detecção de traços desligada | 0,97260 | 0,95654 | 26 em cada uma | 1/6 |
| Trazor Cutout original | 0,91717 | 0,90580 | 26 em cada uma | 0/6 |
| Trazor Cutout Otsu | 0,97044 | 0,96068 | 26 em cada uma | 1/6 |

Nas variantes que mantêm a contagem, houve deslocamento ou alteração de espessura em faixas das colunas restantes. Referência 0020 conservada. As medidas foram feitas contra o Potrace 4× com librsvg 2.62.1, limiar 128 e correspondência de componentes por interseção. Na captura visual, vermelho é tinta acrescentada e azul é tinta removida em relação à referência.

- [Comparação de hachuras](results/0020/comparison.png) · [Sondas Inkvec](results/0020/inkvec-metrics.json) · [Sondas Trazor](results/0020/trazor-metrics.json) · [SVG do controle](../results/0020/potrace-grid4.svg).

## Reprodução

Inkvec [063398552190e9e8a1077338d6cbc4e902c387ed, v0.3.1](https://github.com/logolabs/inkvec/tree/063398552190e9e8a1077338d6cbc4e902c387ed), build release com o lockfile (`cargo build --release --locked -p inkvec-cli`). SHA-256 do binário `bad41d2385df2f79e9d177ef204a4bc4218e560969b315c569c0ae2426371477`. Trazor [090b914086c5de2027b20c08e2b48c73e0e69c25](https://github.com/PhenX/Trazor/tree/090b914086c5de2027b20c08e2b48c73e0e69c25), com `npm ci --ignore-scripts` e Node 20.20.2.

O Inkvec recebeu duas cores, `quality` e os modelos neurais desligados. O Trazor recebeu `color/planar/ink/cutout`, 16 cores no raster original e duas sobre Otsu, sem gradiente nem redimensionamento de entrada. As opções diferentes no raster original fazem parte do protocolo e as variantes binárias igualam a paleta. O ensaio de regiões dá seis pixels de contexto a cada janela e amplia a máscara resultante em 4× antes do traçado.

Com NumPy, Pillow, SciPy e librsvg, a partir desta pasta:

```sh
cp trazor-runner.ts /caminho/trazor/bateia-runner.ts
RAYON_NUM_THREADS=6 PYTHONDONTWRITEBYTECODE=1 python3 run.py inkvec /caminho/inkvec
PYTHONDONTWRITEBYTECODE=1 python3 run.py trazor /caminho/trazor
PYTHONDONTWRITEBYTECODE=1 python3 features.py
PYTHONDONTWRITEBYTECODE=1 python3 preview.py
```

O `go test ./...` passou com loopback e assinatura Git desativada só no processo. `go vet ./...` e o build de `./04_wiring` passaram. O lint registrou um erro e 38 avisos em arquivos preexistentes.


## Trecho redesenhado como caneta

A rodada posterior substitui a parte exposta da primeira chamada por uma linha SVG de 2,68 px, com eixo reto e ponta redonda. O ajuste usa o contorno do Potrace como referência para a posição e a espessura, com bordas contínuas. A junção original fica fora da janela interna. Em 1× e 4×, todos os componentes e vazios mantêm correspondência um a um e a renderização é idêntica fora da janela. A maior alteração de borda medida em 4× foi 1,25 px na escala original, na ponta do traço. Aumentar a largura em 1 px alterou 195 pixels em 1×, todos dentro da janela.

Esta linha resulta de um ajuste geométrico da bancada. Para reproduzi-la, execute `PYTHONDONTWRITEBYTECODE=1 python3 pen.py` nesta pasta. [SVG com traço contínuo](results/p129-b007/hybrid-pen-callout.svg) · [Comparação visual](results/p129-b007/callout-pen-preview.png) · [Medições](results/p129-b007/pen-metrics.json).

## Demais chamadas e voltas da mola

O SVG completo da rodada de caneta usa linhas com largura explícita nos trechos expostos das sete chamadas. Na mola, as curvas Bézier cúbicas ocupam janelas nas voltas laterais. O ajuste de cada curva minimiza a diferença de cobertura em relação ao Potrace. Os cruzamentos, o contato com a chamada superior direita e as áreas hachuradas continuam com a geometria da referência. A separação por janelas limita cada edição ao trecho selecionado.

Execute `PYTHONDONTWRITEBYTECODE=1 python3 pen-spring.py` para ajustar os trechos, testar a correspondência de tinta e vazios em 1× e 4×, exigir igualdade de renderização fora das janelas e testar a largura de cada traço individualmente. O arquivo de medições registra também a comparação nas regiões hachuradas do miolo e da base da mola. [SVG com chamadas e curvas da mola](results/p129-b007/hybrid-pen-callouts-spring.svg) · [Comparação visual](results/p129-b007/callouts-spring-preview.png) · [Medições](results/p129-b007/callouts-spring-metrics.json).

## Diagonais da mola

A rodada de diagonais parte do SVG das sete chamadas e voltas laterais. Cada novo eixo reto tem largura explícita e é recortado a uma janela inclinada. As janelas terminam antes de cruzamentos e áreas hachuradas. Três janelas foram encurtadas após o teste inicial detectar alterações de conectividade.

Execute `PYTHONDONTWRITEBYTECODE=1 python3 pen-diagonals.py` para reproduzir o ajuste e a inspeção de cada janela em 1× e 4×. O ensaio confere cada vazio e componente por sobreposição com a versão anterior e com o Potrace 4×. Também compara em tons de cinza as hachuras do miolo e da base e ensaia o aumento da largura de cada diagonal separadamente. [SVG com diagonais suavizadas](results/p129-b007/hybrid-pen-spring-diagonals.svg) · [Comparação ampliada](results/p129-b007/spring-diagonals-preview.png) · [Medições](results/p129-b007/spring-diagonals-metrics.json).

## Mola por eixos contínuos

A versão seguinte reúne os trechos em 13 percursos SVG com espessura própria. Os pontos de apoio em `spring-axis-support.json` vieram do esqueleto da máscara Potrace, amostrado em 2×. Os percursos foram reunidos seguindo a direção da tinta em cada junção e ajustados como curvas Bézier cúbicas. As hachuras, o encontro com a chamada da direita e a parte inferior junto à base ficam preservados. O SVG mantém as sete chamadas da rodada anterior.

Execute `OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 pen-spring-continuous.py`. O ensaio exige correspondência um a um de tinta e vazios com o Potrace e igualdade em tons de cinza nas regiões hachuradas, em 1× e 4×. A recomposição variou um nível de cinza em 18 pixels fora da área editada a 4×. Todos mantiveram o mesmo lado do limiar de tinta. O teste de largura altera cada eixo separadamente e confirma que o efeito fica dentro da área reconstruída. [SVG](results/p129-b007/hybrid-spring-continuous.svg) · [Comparação visual](results/p129-b007/spring-continuous-preview.png) · [Medições](results/p129-b007/spring-continuous-metrics.json).

## Separação da mola e da área triangular

A versão seguinte delimita as duas partes visíveis do fundo triangular antes de definir onde o traço da mola pode mudar. O SVG tem os grupos `triangulo-hachurado` e `mola-tracos-continuos`. O primeiro referencia a geometria Potrace original e inclui os limites visíveis em que a tinta coincide com a da mola. O segundo contém eixos de largura editável e usa o recorte complementar. A ponta da chamada e a base conservam sua geometria.

Execute `OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 pen-spring-separated.py`. Verificam-se separadamente a renderização de cada grupo, a alteração independente das larguras e os vazios do recorte em 1× e 4×. A máscara de tinta do triângulo coincide com o Potrace. A 4×, a recomposição altera um nível de cinza em quatro pixels do triângulo. A base é idêntica nas duas escalas. [SVG](results/p129-b007/hybrid-spring-triangle-separated.svg) · [Camadas e composição](results/p129-b007/spring-triangle-preview.png) · [Medições](results/p129-b007/spring-triangle-metrics.json).

O recorte por área acima também incluía segmentos da mola dentro do grupo do triângulo. O ensaio corrigido usa eixos anotados sobre o Potrace na região do encontro. Cada célula do recorte é atribuída ao eixo mais próximo dentro de 3,5 px quando há uma vantagem de pelo menos 0,65 px. As demais células ficam no grupo de encontros, separado da mola e do triângulo. Os segmentos transferidos conservam o contorno do Potrace e os eixos já reconstruídos conservam a largura editável.

Execute `OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 pen-spring-triangle-ownership.py`. Em 1× e 4×, a máscara de tinta recomposta coincide com a versão anterior, os vãos correspondem aos do Potrace 4× e a área hachurada da base tem renderização idêntica à da referência. [SVG corrigido](results/p129-b007/hybrid-spring-triangle-corrected.svg) · [Grupos isolados e composição](results/p129-b007/spring-triangle-ownership-preview.png) · [Medições](results/p129-b007/spring-triangle-ownership-metrics.json).

A reconstrução seguinte encadeia 18 segmentos orientados do esqueleto em um único caminho Bézier, atravessando os dois trechos hachurados. O ajuste suaviza os desvios do esqueleto onde as hachuras encontram a espira. Os retornos visíveis também usam traços editáveis, com interrupções onde entram sob outra linha. A camada do triângulo e a base hachurada são conservadas. A comparação em 1× e 4× verifica a correspondência dos vãos e componentes de tinta com o Potrace 4×, e a edição da largura da curva principal nas duas áreas de cruzamento.

Execute `OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 pen-spring-through-crossings.py`. [SVG com traço contínuo](results/p129-b007/hybrid-spring-through-crossings.svg) · [Comparação e curva destacada](results/p129-b007/spring-through-crossings-preview.png) · [Medições](results/p129-b007/spring-through-crossings-metrics.json).

### Identificação dos elementos de p129-b007

A chamada 2 aponta para uma faixa representada por duas bordas com interior branco. O ensaio de traço contínuo acima une bordas distintas e parte de um retorno. A correspondência dos vãos mede a topologia da imagem, enquanto a identificação da peça exige reconhecer as faces delimitadas por essas bordas.

O mapa usa o raster da figura completa para anotar manualmente quatro faces dianteiras, quatro retornos visíveis, doze vãos entre as hachuras da peça 3 e três espaços livres. O encontro inferior recebe marcação própria, pois a associação à mola ainda é incerta. Cada região marcada é um subcaminho fechado extraído do Potrace por um ponto interior e verificado contra a região rasterizada. Ao ocultar o grupo `mapa-de-elementos`, a renderização coincide pixel a pixel com o Potrace 4× nas duas escalas examinadas.

A linha de chamada do **2** fica em um grupo próprio. O eixo ajustado usa quatro trechos expostos, desde a ponta dentro da face dianteira da mola até a extremidade junto ao número. O ajuste liga os trechos através da borda da mola e das paredes da carcaça. Em 4×, as 321 amostras do eixo coincidem com tinta na referência. Nos cruzamentos, a sobreposição indica o eixo inferido e conserva a tinta original.

Execute `OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 map-spring-elements.py`. [Mapa SVG com grupos selecionáveis](results/p129-b007/spring-element-map.svg) · [Raster e mapa lado a lado](results/p129-b007/spring-element-map.png) · [Pontos marcados](results/p129-b007/spring-element-map.json).

### Reconstrução pelas duas bordas

As quatro faces dianteiras têm caminhos Bézier independentes para as bordas superior e inferior. Cada retorno visível é ajustado separadamente e só é incorporado se a correspondência dos vãos e componentes de tinta passar em 1× e 4×. A chamada do 2 usa um caminho próprio nos trechos expostos. Nos encontros com a mola e a carcaça, a tinta do Potrace mantém as ligações entre os trechos. A prévia indica em cor os trechos substituídos e em preto as partes preservadas.

As oito bordas, os nove trechos de retorno e a chamada passaram no teste de largura editável. A área hachurada da base e os pixels protegidos das hachuras do triângulo coincidem com o Potrace em tons de cinza nas duas escalas. Em 1×, aumentar a largura da chamada em 1 px afeta o antialiasing de um pixel adjacente ao recorte sem mudar sua classificação como tinta ou fundo. O relatório registra a diferença de perfil e a correspondência um a um dos vãos.

Execute `OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 reconstruct-spring-edge-pairs.py`. [SVG reconstruído](results/p129-b007/hybrid-spring-edge-pairs.svg) · [Antes e depois](results/p129-b007/spring-edge-pairs-preview.png) · [Medições](results/p129-b007/spring-edge-pairs-metrics.json).

### Mola unificada

A união converte as curvas da mola em um único caminho preenchido editável pelos nós. As junções internas são resolvidas pela união geométrica em vez de conservar manchas de tinta isoladas entre trechos. O ajuste usa curvas 13% mais largas antes da união, valor que manteve a correspondência um a um dos vãos nas duas escalas medidas. A chamada do 2 continua sendo um objeto separado. A tinta de referência permanece nos contatos protegidos com as hachuras e com a carcaça. As hachuras protegidas do triângulo e da base coincidem com o Potrace em 1× e 4×.

Execute `OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 unite-spring-outline.py`, com o Inkscape disponível no terminal. [SVG com a mola unificada](results/p129-b007/hybrid-spring-unified-outline.svg) · [Antes e depois](results/p129-b007/spring-unified-outline-preview.png) · [Medições](results/p129-b007/spring-unified-outline-metrics.json).
