# Onde o Inkvec perde linhas finas

A perda dominante na 0020 vem da paleta sob `--colors 2`. O Inkvec 0.3.1 reservou as duas entradas para cinzas claros (226 e 235 numa escala de 255), sem tinta escura. Testar três entradas acrescentou um cinza escuro de nível 35 e recuperou os 156 intervalos observados nas seis colunas já na classificação inicial. A paleta automática também preservou as 26 faixas por coluna até o SVG final. A versão automática teve erro médio de 6,79 na prancha inteira, contra 17,89 com duas cores e 7,84 no nosso híbrido anterior.

## Cadeia causal na 0020

1. A extração agrupa cores em OKLab, percorre os grupos pela frequência e para ao atingir o teto de entradas aceitas. A classificação atribui cada pixel à tinta mais próxima. Com limite de duas, nenhum intervalo escuro das seis colunas aparece nos mapas de cor, também com limiares alternativos de 96 e 160.
2. A limpeza de pequenos componentes, a absorção de misturas e o ajuste de gradientes ainda deixam zero intervalos escuros nessas colunas. Quando o código procura regiões que o preenchimento atual não explica, recupera 100 dos 156 intervalos de referência por sobreposição. Desativar só essa recuperação deixa o SVG final sem tinta abaixo do limiar na janela.
3. O SVG final do perfil com duas cores ainda sobrepõe 96 dos 156 intervalos. Desativar a absorção ou o refinamento global de fronteiras reproduziu o mesmo SVG byte a byte. O diagnóstico também registra que o refinamento global excedia seu orçamento de memória nessa entrada. Com a paleta automática, todos os 156 intervalos continuam presentes, embora a espessura e a aparência possam mudar.

Fontes: [ordem e limite da paleta](https://github.com/logolabs/inkvec/blob/063398552190e9e8a1077338d6cbc4e902c387ed/crates/inkvec-trace/src/color/mdl.rs#L121), [sequência do rastreamento](https://github.com/logolabs/inkvec/blob/063398552190e9e8a1077338d6cbc4e902c387ed/crates/inkvec-trace/src/lib.rs#L414) e [recuperação residual e gradientes](https://logolabs.github.io/inkvec/algorithm/05-gradients.html).

## Outros desenhos

Intervalos abaixo são interseções de tinta em seis colunas de recortes definidos na bancada anterior. Um intervalo está ausente quando não sobrepõe nenhuma tinta na saída. Fusão, divisão e limites exatos são registrados separadamente. As imagens foram processadas inteiras e só as medições são locais.

| Desenho | Intervalos de referência | Ausentes na primeira classificação de 2 cores | Ausentes no SVG de 2 cores | Ausentes no SVG automático |
|---|---:|---:|---:|---:|
| 0020 | 156 | 156 | 60 | 0 |
| p129-b007 | 24 | 0 | 0 | 0 |
| p111-b011 | 28 | 0 | 3 | 1 |
| p201-b005 | 19 | 1 | 1 | 0 |

Em p111-b011, a limpeza inicial passa de zero a dois intervalos ausentes. A etapa que absorve misturas recupera um. Em p201-b005, com paleta automática, a ausência sobe de um para três na limpeza, recua para um após a absorção e chega a zero no SVG. Nos três desenhos adicionais a sobreposição da máscara caiu do mapa após a recuperação residual até o SVG no perfil de duas cores. Essa diferença agrupa o refinamento geométrico, o ajuste de curvas e a renderização. O ensaio não atribui toda a diferença a uma etapa única. A repetição do apagamento em massa da 0020 não ocorreu nessa amostra.

## Reproduzir

Usar a revisão Inkvec `063398552190e9e8a1077338d6cbc4e902c387ed`. O roteiro exige Python com NumPy, Pillow e SciPy, o librsvg, o binário Inkvec 0.3.1 original e o Bateia. Aplicar o instrumento em uma cópia descartável do código.

```sh
cd /repos/Antigravity/Bateia
D=lab/bancada/insights/inkvec-thin-lines
mkdir -p /tmp/inkvec-thin-src
git -C /path/to/inkvec archive 0633985 | tar -x -C /tmp/inkvec-thin-src
python3 "$D/instrument.py" /tmp/inkvec-thin-src
(cd /tmp/inkvec-thin-src && CARGO_PROFILE_RELEASE_LTO=false cargo build --release --offline -p inkvec-cli --bin inkvec)
go build -o /tmp/inkvec-thin-bateia ./04_wiring
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python3 "$D/bench.py" \
  --repo /path/to/inkvec --inkvec /path/to/original/inkvec \
  --instrumented /tmp/inkvec-thin-src/target/release/inkvec \
  --bateia /tmp/inkvec-thin-bateia --output /tmp/inkvec-thin-report \
  --decalque-technical /path/to/decalque/output/diagrams/novas-ideias-ocr-v01/novos/technical
PYTHONDONTWRITEBYTECODE=1 python3 "$D/palette_sweep.py" \
  --instrumented /tmp/inkvec-thin-src/target/release/inkvec --output /tmp/inkvec-thin-palette
```

O Bateia produziu oito cartões e dez tarefas a partir de sete arquivos congelados do Inkvec. A instrumentação foi limitada à leitura dos estados. O SVG de duas cores foi idêntico ao do binário original nos quatro desenhos. Os perfis usam Quality, restauração e super-resolução desligadas. Os mapas intermediários são projeções de cor na grade de rótulos. A comparação do erro em cinza usa o raster original, enquanto a contagem em 1× e a IoU usam a sua máscara Otsu como referência operacional.

[Métricas por etapa](metrics.json) · [Variação do teto da paleta](palette-sweep.json) · [Comparação da prancha inteira](whole-0020.json)
