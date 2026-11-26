# VTracer e Open Vectorizer nos recortes técnicos

Ensaio de 21/11/2026, feito na bancada do Bateia. As entradas e o Potrace 4× são os mesmos arquivos congelados no ensaio anterior. Os dois hashes por recorte são verificados pelo executor. A [especificação](SPEC.md) define o critério global, as regiões de inspeção e o teste de substituição local.

## Resultado

**Open Vectorizer recuperou uma edição localizada no p129-b007.** Com Logo sobre a máscara na grade 4×, emitiu 152 primitivas escuras. Foi possível transplantar 131 retângulos isolados para o SVG de referência, com zero pixels alterados nas imagens em tons de cinza renderizadas em 1× e 4×. São marcas de 2 a 5 px, 121 na seção esquerda, nove no conjunto direito e uma fora dos conjuntos. O ensaio sobre a máscara em 1× aceitou cinco retângulos. Para confirmar a edição de fato, a bancada alterou em memória a largura de um retângulo de 4 para 5 px. Só mudaram os três pixels da coluna esperada. A mola, as linhas de chamada, os cortes hachurados e os perfis das peças mantêm os elementos de Potrace.

| Recorte e variante | IoU em 1× | IoU em 4× | Componentes de tinta em 4× | Vazios fechados em 4× | Faixas com mesmos limites em 1× |
|---|---:|---:|---:|---:|---:|
| p129-b007 · Potrace 4× | 1,00000 | 1,00000 | 921 | 208 | — |
| p129-b007 · VTracer Pixel / Open Pixel / Open Logo 4× | 1,00000 | 0,97157 | 939 | 207 | — |
| p129-b007 · Open Logo 1× | 0,98535 | 0,94853 | 928 | 210 | — |
| p129-b007 · híbrido Open | 1,00000 | 1,00000 | 921 | 208 | — |
| 0020 · Potrace 4× | 1,00000 | 1,00000 | 25 | 340 | 6/6 |
| 0020 · VTracer Pixel / Open Pixel / Open Logo 4× | 1,00000 | 0,99331 | 26 | 338 | 6/6 |
| 0020 · Open Logo 1× | 0,99489 | 0,98669 | 41 | 335 | 3/6 |

Nenhuma das 20 saídas inteiras passou pelo critério global. O VTracer Pixel teve a menor mudança entre os perfis VTracer da grade nativa. Nos dois caminhos isolados que contêm os conjuntos do p129-b007, reduziu o número de segmentos de 9.653 para 9.053 e de 6.380 para 5.914. Nessas duas comparações de caminho, as máscaras em 1× são idênticas e as correspondências de componentes e vazios em 4× foram mantidas. Em 4× houve diferenças de até 0,25 px original. Esses caminhos são uma redução de pontos de controle com pequena alteração de perfil. O híbrido entregue usa a geometria original para os dois conjuntos.

No 0020, os dois modos Pixel mantiveram os limites das 26 faixas em cada uma das seis colunas na escala nativa. Os dois vazios que deixaram de aparecer como cavidades fechadas na comparação a 4× ficam acima das hachuras, perto de x=534–542, y=78–86 e x=646–648, y=89–90, em coordenadas do raster original. A inspeção local das primitivas Open não aprovou substituição no controle. Os caminhos isolados que o VTracer simplificou com igualdade em 1× são quatro numerais da base. 

A régua é a saída do Potrace 4×, cuja máscara em 1× coincide com a binarização Otsu. A igualdade de escala e de visualização foi conferida em librsvg 2.62.1. A etapa de edição independente seleciona primitivas pretas do modo Logo, filtra por correspondência isolada com um contorno e verifica a recomposição global. Os resultados abrangem estes dois recortes e as opções testadas.

## Evidências

- p129-b007 · [SVG com pontos editáveis](results/p129-b007/hybrid-open-grid4-native.svg) · [Mapa dos 131 retângulos](results/p129-b007/editables.png) · [Comparação visual ampliada](results/p129-b007/comparison.png) · [Medições globais](results/p129-b007/metrics.json) · [Substituições e prova de edição](results/p129-b007/isolated.json).
- 0020 · [Comparação visual ampliada](results/0020/comparison.png) · [Perfis e sondas das seis colunas](results/0020/metrics.json) · [Contornos isolados](results/0020/isolated.json).

## Reprodução

- VTracer `1.0.0-alpha.4`, [binário oficial Linux x86-64](https://github.com/visioncortex/vtracer/releases/tag/1.0.0-alpha.4), SHA-256 do binário `43ad969fdac4f9d36e31a2f5d8650781248ba8bb7438c3778b378d9a7eaaa52e`.
- Open Vectorizer [7b9e49a649c62758e1a1abecab9b2c46d752f1e5](https://github.com/vardirhq/open-vectorizer/tree/7b9e49a649c62758e1a1abecab9b2c46d752f1e5), compilado com Rust 1.92 e `cargo build --release --locked -p png2svg-cli`. SHA-256 do binário local `a6098fc5eba942db8db7387c1b7e82445ad53deb18c43fe85d12bbb611a1aade`.

A partir desta pasta, com Pillow, NumPy, SciPy, librsvg e os dois executáveis:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 bench.py /caminho/vtracer /caminho/png2svg-cli
PYTHONDONTWRITEBYTECODE=1 python3 bench.py /caminho/vtracer /caminho/png2svg-cli --grid4
PYTHONDONTWRITEBYTECODE=1 python3 isolated.py
PYTHONDONTWRITEBYTECODE=1 python3 preview.py
```

Os testes Go (com loopback), o vet e o build de `./04_wiring` passaram. O lint apontou um erro e 38 avisos em arquivos preexistentes. O Decalque e o código produtivo do Bateia ficaram fora das alterações.

