# Investigação de vetorização raster → SVG

Data: 2026-11-19. Pedido: usar o Bateia para procurar alternativas abertas à pilha descrita no texto anexado sobre Vectorizer.AI.

O candidato mais forte desta investigação é **logolabs/inkvec**. Há código para as quatro capacidades procuradas: subpixel, representação planar, primitivas e simetria limitada. Isso não demonstra equivalência integral com Vectorizer.AI, nem superioridade em qualidade ou velocidade. Nenhum vetorizador foi executado nesta investigação.

## Procedimento e proveniência

Binário compilado da worktree atual, que já continha alterações do usuário, com `GOCACHE=/tmp/bateia-go-cache go build -o /tmp/bateia-vector-search ./04_wiring`. Nenhum código do Bateia foi alterado.

As primeiras tentativas estão em `discovery-raster.json` e `discovery-raster-online.json`; falharam no provedor. A execução pública sem carregar `.env` local funcionou. Não foi investigada a validade das credenciais locais.

Com cwd `/tmp` e `env -u GITHUB_TOKEN`, foram executados:

```sh
/tmp/bateia-vector-search idea insights discover --question 'raster vectorization svg topology primitive' --algorithm-ideas --max-references 8 --max-passages 16 --timeout 120s --output /repos/Antigravity/Bateia/lab/bancada/insights/vectorization-2026-11-19/discovery-public.json
/tmp/bateia-vector-search idea insights discover --question 'vectorizer subpixel symmetry' --algorithm-ideas --max-references 8 --max-passages 16 --timeout 120s --output /repos/Antigravity/Bateia/lab/bancada/insights/vectorization-2026-11-19/discovery-geometry.json
```

A primeira rodada concluiu cinco consultas, reuniu 23 candidatos únicos e oito bundles. A segunda teve quatro consultas com resultados e uma vazia, nove candidatos e três bundles; resultado parcial. A seleção lexical trouxe rasterizadores, bibliotecas SVG e pesquisas de outros domínios. Sucesso operacional não atesta relevância.

Inkvec, Open Vectorizer, Trazor e vectorise vieram de **busca web complementar**, não da descoberta nativa registrada. Seus commits foram resolvidos por `git ls-remote URL HEAD`; arquivos foram obtidos por HTTP raw nos commits fixados, após esgotamento da quota REST pública. `supplementary-sources.json` conserva URLs, commits, hashes e métodos; `sources/` conserva bytes. Bundles foram preparados manualmente a partir desses bytes e processados offline pelo Bateia:

```sh
/tmp/bateia-vector-search idea insights explore --question 'raster vectorization subpixel planar topology symmetry primitive circle' --bundles lab/bancada/insights/vectorization-2026-11-19/supplementary-bundles.json --algorithm-ideas --max-passages 16 --output lab/bancada/insights/vectorization-2026-11-19/supplementary-exploration.json
```

Essa admissão confere vínculos dos bytes; não autentica automaticamente a coleta nem valida a interpretação.

## Achados

| Projeto | Evidência e interpretação | Limite |
| --- | --- | --- |
| [Inkvec](https://github.com/logolabs/inkvec/tree/063398552190e9e8a1077338d6cbc4e902c387ed) | `planar.rs` contém `Edge`, `PlanarMap`, `build`, `refine_subpixel`; `coverage.rs` contém campos de cobertura; `primitives.rs` contém ajuste de círculos/arcos; `symmetry.rs` contém detecção e aplicação de reflexões e meia-volta. É o candidato com maior cobertura observada. | Inspeção estática parcial. Documentação e código divergem sobre abrangência da simetria. Sem benchmark independente. |
| [Open Vectorizer](https://github.com/vardirhq/open-vectorizer/tree/7b9e49a649c62758e1a1abecab9b2c46d752f1e5) | README descreve contornos subpixel, círculos/elipses/retângulos e seleção após rerasterização. Rust, CLI e WASM. | Evidência documental; gradientes e recuperação de strokes permanecem pendências declaradas. |
| [Trazor](https://github.com/PhenX/Trazor/tree/090b914086c5de2027b20c08e2b48c73e0e69c25) | README descreve ajuste único de fronteiras compartilhadas, junções fixadas, gradientes e centerlines, em TypeScript. | Evidência documental. Não demonstrada cobertura geral de simetrias/primitivas. |
| [vectorise](https://github.com/pfurini/vectorise/tree/f6654c44ad687c61f06069484bb7bbb725d67313) | README oferece detecção de primitivas SVG, tolerância de forma e verificação por renderização. | Evidência documental, sem inspeção do algoritmo ou execução. |
| [VTracer](https://github.com/visioncortex/vtracer/tree/aede2c61979c8dc5daca3ccc3ce2d314043e8ddc) | Descoberto e README congelado pelo Bateia. A documentação 1.0 alpha apresenta `--hierarchical cutout` com fronteiras compartilhadas. | A caracterização do texto como exclusivamente empilhado está desatualizada para essa versão. Isso não demonstra reconhecimento geral de primitivas. |

## Divergência relevante no Inkvec

`PIPELINE_EXPLANATION.md`, Stage 10, anuncia reflexões diagonais e rotações de ordens 3, 4, 5, 6 e 8. No arquivo `crates/inkvec-trace/src/symmetry.rs` inspecionado, `Mirror` enumera apenas `V`, `H` e `Rot180`. Portanto, esta investigação sustenta somente esse escopo de código; não promove toda a documentação a capacidade verificada. O arquivo também exige concordância da fronteira refinada antes de impor simetria, para reduzir regularização indevida.

O mapa planar interno e o SVG emitido são representações diferentes: compartilhar uma aresta internamente não implica que o arquivo SVG represente duas faces com uma única curva armazenada.

## Conclusão e validação pendente

O texto anexado omite candidatos que cobrem boa parte da combinação procurada. Inkvec merece o primeiro ensaio; Open Vectorizer é outra opção para logos geométricos. A inexistência de réplica integral permanece **não estabelecida**: a busca não prova ausência e a pilha proprietária não foi auditada.

Próximo experimento: mesmos logos e ícones, incluindo JPEG degradado, transparência, junções de três cores, formas simétricas e círculos parcialmente ocluídos; comparar erro de rerasterização, quantidade de nós, primitivas, preservação de conectividade e tempo com Vectorizer.AI. Benchmarks publicados pelos próprios projetos permanecem alegações não reproduzidas aqui.
