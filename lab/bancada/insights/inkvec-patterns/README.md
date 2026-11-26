# Reconhecimento de padrões para o Inkvec

Experimento local em tons de cinza. O detector propõe listras e hachuras de uma família com FFT, estima período, orientação e fase e refina os parâmetros usando a área coberta de cada pixel. Para grades alinhadas, procura deslocamentos repetidos nos dois eixos, agrega as células e testa uma elipse ou um motivo com contorno em degraus. Todos os candidatos passam pelo mesmo renderizador antes da decisão. O SVG tem um preenchimento `<pattern>` editável, delimitado pelo retângulo analisado.

A busca sem recortes agrupa componentes escuros e claros pelas dimensões e pelo espaçamento dos centros. Também classifica janelas sobrepostas pela concentração de energia no espectro. Os indicadores de fidelidade e os limites estão na [especificação](SPEC.md).

## Reproduzir

Use Inkvec no commit `063398552190e9e8a1077338d6cbc4e902c387ed` (0.3.1) e seu checkout com `bench/data/corpus_svg` preenchido para Lucide, Material Icons e Simple Icons. O programa verifica os hashes dos dois rasters técnicos congelados da bancada e registra os hashes dos demais arquivos consumidos. Dependências do ensaio: Python 3.12, NumPy 1.26.4, SciPy 1.11.4, Pillow 10.2.0 e librsvg 2.62.1.

```sh
go build -o /tmp/inkvec-pattern-bateia ./04_wiring
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 \
python3 lab/bancada/insights/inkvec-patterns/bench.py \
  --inkvec /path/to/inkvec --inkvec-repo /path/to/inkvec-checkout \
  --bateia /tmp/inkvec-pattern-bateia --output /tmp/inkvec-pattern-run --scan
```

O relatório registra a entrada, o SVG do Inkvec e sua versão renderizada para cada comparação. Quando há uma hipótese, registra também o SVG periódico e seu raster, mesmo que rejeitado. `metrics.json` inclui as comparações e `scan-attempts.json` registra as janelas propostas e rejeitadas. A execução verifica os seis controles sintéticos e termina com código diferente de zero se houver regressão. O Bateia gera `exploration.json` offline a partir de cinco arquivos do Inkvec, extraídos do commit citado via Git e conferidos por SHA-256.

## Referências

- [Liu e Collins, extração de motivos e grades](https://www.cs.cmu.edu/~rcollins/Pub/cvpr00.html)
- [Liu et al., grades em texturas quase regulares](https://openaccess.thecvf.com/content_iccv_2015/papers/Liu_PatchMatch-Based_Automatic_Lattice_ICCV_2015_paper.pdf)
- [Inkvec, teoria de repetição e custo de descrição](https://logolabs.github.io/inkvec/theory-optimal.html)
- [Pranchas técnicas congeladas](../vectorization-2026-11-21-technical/SPEC.md)
- [Lucide grip-horizontal](https://lucide.dev/icons/grip-horizontal)

## Resultado local

| Amostra | IoU da sonda | IoU Inkvec | Bytes da sonda | Bytes Inkvec | Passou na comparação |
|---|---:|---:|---:|---:|---|
| Listras sintéticas | 0,950 | 0,864 | 381 | 2.358 | Não |
| Hachura diagonal sintética | 0,946 | 0,957 | 418 | 3.707 | Não |
| Grade sintética | 1,000 | 0,992 | 343 | 12.316 | Sim |
| Lucide grip-horizontal, janela automática | 1,000 | 1,000 | 346 | 1.011 | Sim |
| Material Icons view_list, janela automática das listras | 1,000 | 1,000 | 384 | 1.119 | Sim |
| Prancha 0020, janela congelada | 0,489 | 0,916 | 376 | 27.549 | Não |

Os três padrões sintéticos foram reconhecidos, e os três controles foram rejeitados. Listras e hachura sintéticas tiveram erro em cinza maior que o Inkvec. A IoU das listras sintéticas é sensível ao limiar porque vários pixels estão na transição de cinza. Por isso, a avaliação também mede erro em cinza.

A busca automática aceitou três janelas em dois dos cinco desenhos reais. As três vieram dos agrupamentos de componentes. A busca espectral sozinha não aceitou janelas nesse conjunto. Nas dez propostas para a prancha 0020, a melhor sobreposição foi 0,846. Nas seis colunas da referência técnica existente, os centros das 26 faixas se afastam até 2,85 px de uma grade ajustada com passo perto de 7,99 px. Essa medida é compatível com a rejeição de uma única grade rígida e indica por que preservar deslocamentos locais precisa de um ensaio separado.

Os resultados medem arte monocromática ou convertida em cinza e renderizada a 1× em um renderizador. A comparação é por janela e não mede economia no documento integrado. Os dois ícones são arte existente do corpus rasterizada para a comparação, e as pranchas são rasters da bancada. A busca e os limiares foram desenvolvidos com esse conjunto.

[Medidas completas](metrics.json) · [Tentativas de localização](scan-attempts.json)

O binário comparado reportou Inkvec 0.3.1 e SHA-256 `7be45c43d4cd3582ca42092af1f747f3af238c1a46d3510b3293186596cf2a18`. A exploração offline retornou oito cartões e dez tarefas. O build do Bateia e `go vet ./...` passaram. A suíte Go encontrou fixtures bloqueadas pela falta de loopback. O lint canônico acusou V17 no snapshot anterior do Inkvec em `vectorization-2026-11-19/sources`.
