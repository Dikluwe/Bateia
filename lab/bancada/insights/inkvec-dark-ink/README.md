# Preservação de tinta escura com duas entradas no Inkvec

Experimento local sobre o Inkvec 0.3.1, revisão `063398552190e9e8a1077338d6cbc4e902c387ed`. A regressão compara o mesmo executável com a regra ligada e desligada e confere o resultado desligado contra o binário original na 0020. A instrumentação grava a primeira classificação, antes da limpeza ou dos gradientes. As seis colunas e a máscara Otsu seguem a [investigação anterior](../inkvec-thin-lines/README.md).

## Regra avaliada

Depois da seleção normal, a regra só é elegível com `--colors 2`, duas tintas claras e próximas em OKLab e no máximo 1% de pixels em grupos de cor com cromaticidade acima de 0,035. Ela conserva a primeira tinta e procura, em ordem de frequência, um grupo escuro e aproximadamente neutro que represente ao menos 1% dos pixels. O grupo ainda passa pelos filtros existentes de aceitação. A troca é feita antes do refinamento final da paleta. Os limiares são experimentais.

Esta regra prioriza contraste tonal sob um orçamento muito pequeno. Material com dois claros intencionais e um terceiro tom escuro pode exigir outra decisão, e tons escuros espalhados entre vários grupos podem ficar abaixo do piso por grupo. A regra só é ativada pela variável `INKVEC_EXPERIMENT_DARK_INK`.

## Reproduzir

Usar a revisão indicada, Python com NumPy, Pillow e SciPy, librsvg, o executável original 0.3.1 e o Bateia. O checkout indicado por `--repo` fornece os rasters dos ícones do corpus e dos logos de exemplo. O diretório Decalque fornece as pranchas adicionais. A bancada grava os hashes das entradas.

```sh
cd /repos/Antigravity/Bateia
D=lab/bancada/insights/inkvec-dark-ink
mkdir -p /tmp/inkvec-dark-src
git -C /path/to/inkvec archive 0633985 | tar -x -C /tmp/inkvec-dark-src
python3 lab/bancada/insights/inkvec-thin-lines/instrument.py /tmp/inkvec-dark-src
python3 "$D/experiment.py" /tmp/inkvec-dark-src
(cd /tmp/inkvec-dark-src && CARGO_PROFILE_RELEASE_LTO=false cargo build --release --offline -p inkvec-cli --bin inkvec)
go build -o /tmp/inkvec-dark-bateia ./04_wiring
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python3 "$D/bench.py" \
  --repo /path/to/inkvec --original /path/to/original/inkvec \
  --inkvec /tmp/inkvec-dark-src/target/release/inkvec \
  --bateia /tmp/inkvec-dark-bateia --output /tmp/inkvec-dark-report \
  --decalque-technical /path/to/decalque/output/diagrams/novas-ideias-ocr-v01/novos/technical
```

O roteiro executa Quality com duas cores, restauração e super-resolução desligadas. Cada ícone é testado a 128 px na condição limpa e na entrada JPEG do conjunto de regressão. A comparação é por bytes do SVG. Quando os bytes mudam, o roteiro guarda os dois SVGs e mede o erro médio contra o raster visualizado sobre branco. Isso cobre um ensaio específico com duas cores, enquanto o gate oficial também cobre outros modos, tamanhos e métricas.

O Bateia reuniu oito cartões e dez tarefas a partir de sete arquivos fixados no commit. Ver especialmente [a ordem de aceitação e o teto da paleta](https://github.com/logolabs/inkvec/blob/063398552190e9e8a1077338d6cbc4e902c387ed/crates/inkvec-trace/src/color/mdl.rs#L121) e [a composição do gate de ícones](https://github.com/logolabs/inkvec/blob/063398552190e9e8a1077338d6cbc4e902c387ed/bench/ci_gate.py).

## Resultado nos desenhos

| Medida na 0020 | Inkvec com duas cores | Com a regra |
|---|---:|---:|
| Níveis de cinza da paleta inicial | 226 e 235 | 35 e 227 |
| Intervalos ausentes nas seis colunas da classificação | 156 de 156 | 0 de 156 |
| Intervalos ausentes nas seis colunas do SVG | 60 de 156 | 0 de 156 |
| Erro médio em cinza na prancha | 17,89 | 8,30 |
| Sobreposição da tinta com a máscara Otsu na prancha | 0,784 | 0,967 |
| Bytes do SVG | 203.178 | 138.262 |

A saída tem 26 intervalos sem fusões em cada coluna. A fronteira binária coincidiu em todos os intervalos de apenas uma das seis colunas. O erro em cinza é medido contra o raster original. Para comparação, o ensaio anterior com paleta automática obteve erro médio 6,79 usando seis cores.

Os nove desenhos adicionais ficaram idênticos byte a byte. O ganho desta rodada está demonstrado na 0020 sob o teto de duas cores. [SVG da 0020](0020-duas-cores.svg) · [Métricas dos desenhos](technical.json)

O build e o vet do Bateia passaram. O lint canônico repetiu um aviso no snapshot anterior do Inkvec e os testes de HTTP local continuaram bloqueados pela falta de loopback no ambiente. O teste de regressão e a comparação do corpus rodam separados desses gates.

## Tratamento de execuções incompletas

A comparação registra cada par no momento em que termina. O tempo padrão por execução de logo ou ícone é 90 segundos. Um caso que não produz SVG dentro desse prazo é inconclusivo. Na primeira rodada um PNG transparente do Noto Emoji não terminou no perfil de referência. Uma repetição isolada com limite curto também não produziu SVG em nenhuma das duas configurações, embora ambas completassem a etapa de rastreamento. O caso é mantido no relatório com seu identificador, separado dos pares comparados.

## Resultado em logos e ícones

Dos 496 casos, 495 produziram SVGs iguais byte a byte. Foram 245 PNGs limpos a 128 px, os 246 JPEGs web e quatro logos fornecidos pelo projeto. O PNG `noto-emoji/128ss/emoji_u1f62d.png` atingiu o limite de 90 s no controle com a regra desligada. Na repetição isolada com 14 s, ambas as configurações atingiram o limite após informar o final do rastreamento. Esse arquivo ficou inconclusivo.

As comparações cobrem a configuração de duas cores desta bancada. O ensaio não mede regressões em outros modos ou sobre tipos de arte ausentes do corpus, nem confirma ganho em outros desenhos que ativariam a troca. [Hashes e estado de cada caso](artwork.json)
