# Deep Vectorization e Potrace em dois recortes do Decalque

Ensaio de bancada em 21/11/2026. Os dois rasters foram copiados e verificados por SHA-256. O Decalque e o Bateia produtivo não foram modificados.

| Recorte | Máscara de entrada em 1× | Potrace nativo em 1× | Potrace em grade 4× renderizado em 1× | Propostas brutas aprovadas para substituir componentes inteiros |
|---|---|---|---|---:|
| p129-b007 | 939 componentes e 207 vazios fechados | 926 componentes e 207 vazios, IoU 0,892 | 939 componentes e 207 vazios, IoU 1,000 | 0 de 2.735 |
| 0020 | 26 componentes e 338 vazios fechados | 26 componentes e 337 vazios, IoU 0,948 | 26 componentes e 338 vazios, IoU 1,000 | 0 de 3.215 |

Em p129-b007, 1.548 propostas da rede só cobriram parte do componente de tinta a que melhor correspondiam. Isso é comum quando uma chamada faz parte da mesma região que o contorno da peça. Entre as propostas que chegaram ao teste local de perfil, 52 falharam no critério de sobreposição ou distância. Para testar a hipótese de que havia trechos aproveitáveis mesmo sem um componente inteiro, marcaram-se sete janelas nos prolongamentos das chamadas. Nas propostas brutas, incluindo a variante que branqueou o papel, a melhor IoU em qualquer janela foi 0,443. Nenhuma passou o critério da emenda.

Em 0020, o saldo de um vazio a menos no Potrace nativo veio de dois vazios totalmente preenchidos e um novo vazio fechado, em coordenadas registradas nas medições. As seis colunas de controle tinham 26 faixas de tinta cada. A saída da grade 4×, renderizada a 1×, conservou também o início e o fim de cada faixa nessas colunas. Renderizando o resultado a 4×, a máscara do híbrido coincide com a referência Potrace nessa escala. A grade 4× preservou a máscara Otsu em tamanho nativo. Os níveis de cinza e a equivalência em outras escalas ficaram fora dessa verificação.

O SVG das propostas visualiza a união das saídas das duas redes antes do refinamento, com duplicatas de blocos sobrepostos. É evidência da inferência bruta e da seleção conservadora. Os arquivos de métricas registram as comparações automáticas, as janelas e as candidatas de maior sobreposição.

## Evidência e reprodução

- [Comparação visual de p129-b007](results/p129-b007/comparison.png), [medições](results/p129-b007/metrics.json), [janelas](results/p129-b007/local-metrics.json) e [SVG preservado](results/p129-b007/hybrid.svg).
- [Comparação visual de 0020](results/0020/comparison.png), [medições e sondas](results/0020/metrics.json) e [SVG preservado](results/0020/hybrid.svg).

| Entrada | SHA-256 |
|---|---|
| p129-b007 de novas-ideias-completo-v05-assets | `0f183986073e5b5e9685540dcc9f4c3ab34b105e3203986e07e129da5761e282` |
| 0020 de businessoflife-ocr-layout | `d36e977a1e2f2355e8d31d77ac57d2ed6292484ce06a5ea723d1c91a594bfe37` |
| Pesos de retas | `c92f62f1d6582efe9f51df8d991d6a561a424a46051be2f1b54d9fd326b9363e` |
| Pesos de curvas | `bac97280f52fa049e9f7f6a03dbc6921f2e67709b505a7139a7768f88038dc26` |
| Binário Linux oficial de Potrace 1.16 | `e2d26f8322a7770a6ccdcf30889503b6c61e27ed8a30f13fc8f340174eb435b0` |

Deep Vectorization foi carregado do [commit 0e7db1c](https://github.com/Vahe1994/Deep-Vectorization-of-Technical-Drawings/tree/0e7db1c34f24564939c8fb0cac4a2ed2d9b9a17f) com os [pesos de retas](https://disk.yandex.ru/d/FKJuMvNJuy-K9g) e [curvas](https://disk.yandex.ru/d/yOZzCSrd-QSACA) indicados pelos autores. A inferência foi feita em CPU com PyTorch 2.13 e TorchVision 0.28. Os checkpoints foram carregados com `weights_only=True`, mapeados para CPU, com uma lista restrita de tipos NumPy usados nas estatísticas de treinamento. O adaptador usa blocos de 64 px com passo de 48, 10 candidatos por bloco e confiança mínima de 0,5. A [especificação](SPEC.md) registra os critérios de substituição. As renderizações usam librsvg 2.62.1.

A partir desta pasta, salve os pesos como `lines.weights` e `curves.weights` e execute:

```sh
python predict.py /caminho/deep-vectorization /caminho/dos/pesos results
python predict.py /caminho/deep-vectorization /caminho/dos/pesos results --white-paper
python3 compare.py /caminho/potrace results
python3 local_segments.py results/p129-b007
python3 preview.py results
```

A inferência precisa de PyTorch, TorchVision, Pillow, NumPy e SciPy. As outras etapas usam Pillow, NumPy, SciPy e `rsvg-convert`. `go test ./...` passou com loopback liberado e assinatura Git desativada somente no processo. `go vet ./...` e o build de `./04_wiring` passaram. O lint do repositório relatou um erro e 38 avisos em arquivos preexistentes.

## Refinamento upstream em CPU

No recorte inteiro, a rodada de retas usou 10 iterações, passou pela fusão e pelo pós-processamento e retornou uma reta próxima à borda da página. A rodada de curvas usou 4 iterações, emitiu 1.007 curvas após a otimização e foi interrompida na fusão global. Desses dois conjuntos, 908 primitivas passaram pelo filtro de tamanho e nenhuma passou pelo teste de substituição de um contorno inteiro. Nas sete janelas, a melhor IoU permaneceu 0,443 e nenhuma candidata passou pela emenda. Em um recorte menor da primeira chamada, as duas modalidades concluíram também a fusão após 20 iterações e geraram uma reta e oito curvas. Nenhuma passou pela mesma janela de substituição.

- [Comparação visual da rodada curta](results/p129-b007/comparison-refined.png), [contornos inteiros](results/p129-b007/metrics-refined.json) e [janelas](results/p129-b007/local-metrics-refined.json).

O teste usou o [patch de compatibilidade](refinement-cpu.patch) em checkout temporário do upstream. O adaptador força CPU, ajusta as dimensões para o canvas de saída, carrega os pesos no modo restrito e permite usar o SVG anterior à fusão. O patch trata o estado do otimizador antes do primeiro passo, escritas com máscaras que tomavam a própria memória como índice e a exportação com versões atuais de svgwrite e svgpathtools. A referência desta etapa é o Potrace já aprovado em 1×. Os orçamentos diferentes foram uma escolha da bancada e limitam qualquer comparação entre os modos. A saída completa de curvas após fusão global ficou fora deste ensaio.

No ambiente usado, o refinamento acrescentou cairocffi, css-parser, h5py, IPython, matplotlib, OpenCV, Rtree, scikit-image, scikit-learn, svgpathtools, svgwrite, svglib e tqdm. NumPy 1.26.4 leu os checkpoints legados. Aplique o patch com `git apply` ao checkout temporário e execute:

```sh
python refined_cpu.py line "$upstream" "$weights" results/p129-b007/source.png "$out/lines" --iterations 10
python refined_cpu.py curve "$upstream" "$weights" results/p129-b007/source.png "$out/curves" --iterations 4 --before-merge
python refined_to_json.py "$out/lines/lines.npy" results/p129-b007/refined-lines.json
python refined_to_json.py "$out/curves/4/model_initialization/after_optimization/source.svg" results/p129-b007/refined-curves-before-merging.json
python3 compare.py /caminho/potrace results \
  --refined results/p129-b007/refined-lines.json \
  --refined results/p129-b007/refined-curves-before-merging.json
python3 preview.py results --refined
```

Para reproduzir o foco da primeira chamada, faça o recorte `(266, 128, 342, 171)` com Pillow, rode as duas modalidades com `--iterations 20` até a fusão e informe `--offset 266 128` a `refined_to_json.py`. Passe os JSONs refinados a `local_segments.py` com um argumento `--refined` para cada arquivo.

