# Teste prático de três vetorizadores

Executado em 2026-11-19. Conclusão deste corpus: **Trazor planar/ink/cutout produziu a melhor média de fidelidade; Inkvec foi a melhor combinação observada de qualidade e latência; Open Vectorizer foi o mais rápido, mas apresentou perdas graves em alguns casos.** Nenhuma conclusão abaixo estabelece paridade com Vectorizer.AI, que não foi executado.

![Comparação de junções, traços finos, gradiente e ícone real](comparison-selected.png)

A [grade completa](comparison.png) contém os 16 casos. Os SVGs originais estão em `outputs/`, as imagens rerenderizadas em `rendered/`, os dados em `results.json` e o resumo em `summary.json`.

## Código realmente compilado e testado

| Projeto | Commit | Verificação |
| --- | --- | --- |
| Inkvec 0.3.1 | `063398552190e9e8a1077338d6cbc4e902c387ed` | Build release com lockfile; 801 testes passaram, 7 ignorados, nas bibliotecas core, fit, trace e CLI. Não é a suíte de todo o workspace. |
| Open Vectorizer | `7b9e49a649c62758e1a1abecab9b2c46d752f1e5` | Build release com lockfile; suíte do workspace e doctest: 92 passaram. |
| Trazor | `090b914086c5de2027b20c08e2b48c73e0e69c25` | Dependências do lockfile instaladas sem scripts; TypeScript passou; suíte: 1.876 testes passaram e 3 foram pulados, em 137 arquivos (2 pulados). |

Logs completos em `verification/`. Testes passando demonstram os contratos exercitados, não ausência geral de defeitos. Os três geraram SVGs parseáveis e renderizáveis para todos os casos. Foram 16 imagens × 4 configurações × 3 repetições = **192 conversões**, com saída idêntica em bytes nas três repetições de cada configuração/caso. Os testes terminaram antes do benchmark.

Checkouts e dependências ficaram em `/tmp/bateia-vector-bench`. O código upstream não foi modificado; somente foi acrescentado um runner externo ao checkout temporário do Trazor. Não houve mudança no código produtivo do Bateia.

## Corpus e método

As 16 entradas têm 128 × 128 pixels: círculo fora da grade, anel, estrela, retângulo rotacionado, junção de três cores, círculo ocluído, separação de 0,8 px, linhas de 0,8 px, contorno orgânico, gradiente, transparência com sobreposição, palavra Bateia, dois JPEGs quality=35 e dois ícones Lucide (bird/cpu). São 12 casos sintéticos, 2 versões degradadas e 2 ícones reais; não um corpus representativo de todos os logotipos ou fotografias.

SVGs mestres foram renderizados a 1024 px com librsvg e reduzidos com Lanczos. A fonte Lucide, seu commit, licença e hashes estão em `external/`; os ícones receberam cor e fundo definidos, conservando a geometria. Inputs, hashes e categorias estão em `corpus.json`. Rasterizar um vetor de referência para construir o teste não é pedir ao vetorizador que copie o SVG mestre: os motores receberam somente os pixels.

Cada SVG gerado foi renderizado a 1024 px pelo mesmo librsvg e reduzido para comparação com a entrada. A métrica é erro absoluto médio RGB, em unidades de 0 a 255, sobre fundo branco: **menor é melhor; zero é reprodução exata**. Também foram medidos fundo preto, canal alfa, PSNR e erro contra o mestre ampliado. A composição RGB da métrica usa valores sRGB codificados, não Delta E perceptual. A média inclui o fundo e pode esconder defeitos localizados; a grade e os resultados individuais são parte da avaliação.

O diagnóstico de topologia compara números de componentes e buracos da silhueta a 1024 px, com limiar fixo de distância ao branco 0,125, foreground 4-conexo e background 8-conexo. Ele detecta perdas grosseiras, pequenas ilhas e buracos; **não verifica equivalência completa do grafo de fronteiras entre cores**. O master é a referência aqui, porque um intervalo subpixel pode desaparecer numa máscara binária da própria entrada de 128 px.

## Configurações e resultado agregado

| Configuração | MAE branco ↓ | MAE preto ↓ | Erro contra mestre ampliado ↓ | Tempo mediano/processo | SVG mediano | Divergências de componentes/buracos |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Inkvec quality | 1,377 | 1,376 | 1,474 | 78 ms | 1.214 bytes | 1/16 |
| Open Vectorizer auto | 7,334 | 7,061 | 7,451 | 12 ms | 1.167 bytes | 6/16 |
| Trazor padrão | 3,004 | 5,425 | 3,416 | 603 ms | 3.710,5 bytes | 12/16 |
| Trazor planar/ink/cutout | **1,005** | **1,043** | **1,250** | 828 ms | 770 bytes | **0/16** |

Inkvec: `--mode quality --restore off --sr off`; sem modelos neurais. Open Vectorizer: defaults CLI, `auto`, 8 cores. Trazor padrão: `normalizeSettings({maxDimension:0})`; a alternativa usa `geometry:planar`, `frontEnd:ink`, `layering:cutout`, mantendo os outros padrões, incluindo 16 cores e `gradients:false`. Não é um A/B apenas do parâmetro de camadas: também mudam geometria e front-end. Gradientes opcionais e auto-recomendação do Trazor não foram avaliados nesta rodada.

Tempo é a mediana das três execuções por imagem, seguida da mediana entre imagens; inclui abertura do processo e leitura/escrita, exclui a renderização avaliadora. Trazor foi executado em Node com TypeScript via `--import tsx`, pagando startup/transpilação a cada chamada; esses tempos **não medem throughput de um serviço Node aquecido nem desempenho em navegador**. Rust usa CLIs release; não foi imposto o mesmo número de threads aos motores. Host compartilhado, sem isolamento de CPU: Ryzen 7 5800H, Linux x86_64, Rust 1.92, Node 20.20.2. Metadados e hashes dos binários em `environment.json`.

## O que apareceu nas imagens

- **Inkvec:** círculo quase exato, MAE 0,028, emitido como `<circle>`; estrela 0,023; transparência 0,208; gradiente 0,444, com elementos de gradiente reais. O anel ficou irregular e o retângulo rotacionado perdeu nitidez nas quinas. O ícone CPU apresentou artefatos e novos buracos a 1024 px (MAE 5,567). Desativar harmonização não resolveu esses casos nesta rodada.
- **Open Vectorizer:** rápido e razoável em alguns contornos, mas no default fundiu vermelho/azul na junção de três cores (MAE 25,651), uniu as duas peças separadas por 0,8 px e apagou as cinco linhas finas. No gradiente surgiram faixas, vazios e fragmentos (MAE 35,101); suporte a gradiente já era pendência declarada pelo projeto. Aumentar para 16 cores, em `logo` ou `poster`, corrigiu a junção para MAE 0,383, mas não recuperou as linhas e o gradiente continuou ruim (33,570). Esses diagnósticos estão separados em `diagnostic-results.json` e `diagnostics/`, fora da média principal.
- **Trazor padrão:** produziu irregularidades e pequenas ilhas até no círculo; a palavra e os ícones mostraram fragmentação. Não serve como configuração de qualidade para este corpus.
- **Trazor planar/ink/cutout:** melhor média e nenhuma divergência nas contagens de silhueta; bons contornos e letras, inclusive ícone bird MAE 0,930. Isso não significa todos os pixels melhores: Inkvec ganhou no círculo, estrela, transparência e gradiente. O gradiente Trazor permaneceu discretizado porque sua opção de gradientes estava desativada.

Nos JPEGs, aproximar a imagem danificada e recuperar o mestre limpo são objetivos diferentes. `fidelity` e `geometry` ficam separados nos dados justamente para não confundi-los.

## Linhagem e licença mudam a escolha

O próprio README do Trazor identifica seu front-end ink e sua geometria planar como um **port modificado do Inkvec**. Os bons resultados dessas duas configurações não constituem validação de duas famílias completamente independentes de algoritmos.

Correção da investigação anterior: o checkout do Trazor declara **FSL-1.1-ALv2**, enquanto Inkvec declara Apache-2.0 e Open Vectorizer MIT. Portanto, a lista anterior não deveria ter apresentado os três indistintamente como opções permissivas. O texto da licença FSL e o README foram preservados nesta pasta; os arquivos portados do Inkvec mantêm avisos próprios. Este ensaio não conclui elegibilidade de adoção para um produto específico.

Minha escolha técnica inicial para integração seria **Inkvec**, pelo equilíbrio medido, licença e CLI Rust. Para qualidade de formas neste conjunto, **Trazor planar merece avaliação**, considerando seus termos e testando gradientes habilitados. **Open Vectorizer exige validação caso a caso**, especialmente de paleta e detalhes finos. A medição não sustenta um vencedor universal.

## Reprodução

Dependências do harness: Python 3, Pillow, NumPy, SciPy e `rsvg-convert`. `benchmark.py prepare` reconstrói as entradas; `run` executa três repetições por configuração; `audit` mede a silhueta ampliada; `sheet` produz a grade.

Com os três checkouts nos commits acima:

```sh
# Em /tmp/bateia-vector-bench/inkvec
CARGO_HOME=/tmp/bateia-vector-bench/cargo-home CARGO_TARGET_DIR=/tmp/bateia-vector-bench/target-inkvec cargo build --release --locked -p inkvec-cli
CARGO_HOME=/tmp/bateia-vector-bench/cargo-home CARGO_TARGET_DIR=/tmp/bateia-vector-bench/target-inkvec cargo test --locked --release -p inkvec-core -p inkvec-trace -p inkvec-fit -p inkvec-cli --lib
# Em /tmp/bateia-vector-bench/open-vectorizer
CARGO_HOME=/tmp/bateia-vector-bench/cargo-home-open CARGO_TARGET_DIR=/tmp/bateia-vector-bench/target-open cargo build --release --locked -p png2svg-cli
CARGO_HOME=/tmp/bateia-vector-bench/cargo-home-open CARGO_TARGET_DIR=/tmp/bateia-vector-bench/target-open cargo test --locked --workspace
# Em /tmp/bateia-vector-bench/trazor
npm ci --ignore-scripts --cache /tmp/bateia-vector-bench/npm-cache
npm test -- --maxWorkers=2
npm run typecheck
```

Copiar `trazor-runner.ts` desta pasta para `/tmp/bateia-vector-bench/trazor/bateia-runner.ts` antes de executar o harness. Da raiz do Bateia:

```sh
python3 lab/bancada/insights/vectorization-2026-11-19/practical/benchmark.py prepare
python3 lab/bancada/insights/vectorization-2026-11-19/practical/benchmark.py run
python3 lab/bancada/insights/vectorization-2026-11-19/practical/benchmark.py audit
python3 lab/bancada/insights/vectorization-2026-11-19/practical/benchmark.py sheet
```

Os comandos exatos de cada conversão, inclusive variantes diagnósticas, estão nos JSONs. Antes de tirar conclusões de adoção, ampliar para logos reais independentes, tamanhos maiores, mais gradientes e as imagens concretas do usuário. Sem comparação direta com Vectorizer.AI nesta bancada.
