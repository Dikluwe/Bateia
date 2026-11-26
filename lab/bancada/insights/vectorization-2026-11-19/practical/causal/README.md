# Por que o Trazor planar evita deformações do Inkvec

Investigação de 2026-11-19, sobre os mesmos commits e binários da bancada anterior. A especificação ex-ante está em `../causal-SPEC.md`.

**Há uma diferença causal transferível:** o destino dos fragmentos pequenos é escolhido pela cor no Trazor, enquanto o Inkvec original usa somente a quantidade de contatos. Implementar a decisão sensível à cor no Inkvec melhorou anel e retângulo, manteve exatamente os SVGs de círculo, estrela, gradiente e transparência e reduziu o erro médio do corpus original de 1,377 para 1,014. A reconstrução automática de traços é uma segunda fonte de deformação, importante no CPU e em câmeras reamostradas.

Isso não autoriza uma troca global de defaults: desativar todos os traços piora algumas imagens nativas, e a correção de fragmentos sozinha deixou mais pequenos artefatos numa câmera. Um protótipo de seleção por fidelidade, com fallback ao original, evitou essas regressões nos 32 casos medidos, ao custo de executar/renderizar três variantes.

![Entrada, Inkvec original, correção de fragmentos, seleção protegida e Trazor planar](comparison.png)

## A diferença que foi confirmada nos dois sentidos

No Inkvec, `crates/inkvec-trace/src/regions.rs::despeckle` encontra componentes 4-conexos abaixo de `min_size` e os absorve no vizinho com mais contatos. Um pixel quase preto que toca três pixels brancos e um preto pode ir para o branco. Isso muda o mapa de labels, produz falsas quinas e junções e compromete o contorno antes que o ajuste de Bézier o veja.

No Trazor, `packages/engine/src/ink.ts::inkFrontEndSteps` fornece pixels e tintas para `ink.despeckle`; `packages/raster/src/ink/regions.ts::SpeckleFold` decide pelo custo de cor e continuidade. O princípio é um passo de ICM/Potts: para um componente S e tinta vizinha l, minimizar erro de cor dos pixels menos crédito de contatos semelhantes,

`E(l) = Σ |pixel − tinta(l)|² − 0,5 × Σ exp(−|pixel − vizinho|²)`.

A regularização e o peso são explícitos; a regra não é simplesmente escolher a tinta mais próxima. O protótipo Rust implementa essa decisão usando os componentes e a paleta já existentes, somente nas duas chamadas de despeckle do caminho opaco anteriores ao mapa planar. A entrada com transparência segue o caminho nativo original.

Fiz a intervenção inversa no Trazor: removi temporariamente o argumento de cores do despeckle e executei novamente os casos. O arquivo foi restaurado byte a byte depois. A geometria, o ajuste e o emissor continuaram os mesmos.

| Caso | Inkvec original: faces | Trazor com decisão só por contato | Inkvec com correção de cor | Trazor normal |
| --- | ---: | ---: | ---: | ---: |
| Anel | 72 | 72 | 54 | 54 |
| Retângulo rotacionado | 30 | 30 | 9 | 9 |
| CPU | 67 | 67 | 57 | 57 |

| Caso | Trazor normal: MAE | Trazor sem cor: MAE | Inkvec original: MAE | Inkvec corrigido: MAE |
| --- | ---: | ---: | ---: | ---: |
| Anel | 0,792 | 1,638 | 1,655 | 0,782 |
| Retângulo rotacionado | 0,278 | 1,473 | 1,486 | 0,289 |
| CPU | 1,905 | 2,489 | 5,567 | 3,467 |

Os mapas intermediários e as intervenções nos dois sentidos sustentam uma atribuição causal ao despeckle. A contagem de faces não é uma meta isolada: a correção foi julgada também pela imagem renderizada e pela silhueta. O CPU ainda não fica numericamente igual ao Trazor; esta investigação não atribui todo o restante a um único estágio.

## A segunda diferença: reconstruir strokes pode piorar a imagem

Inkvec executa `crates/inkvec-cli/src/ribbons.rs::stage` por padrão em quality. Ele troca faces por traços quando o MDL e o ajuste às amostras de fronteira consideram a troca vantajosa. O Trazor planar/cutout testado não executa esse mesmo estágio. Seu reconhecimento restrito de anéis como strokes é outro mecanismo.

No CPU original, retirar somente `--detect-strokes` reduziu MAE de 5,567 para 2,291. Com o despeckle corrigido, retirar o estágio reduziu de 3,467 para 2,842. Isso mostra uma interação: as intervenções não são somáveis e não devem ser promovidas com base numa porcentagem isolada.

No holdout, a câmera Lanczos 256 px ficou com MAE 3,025 no original; a correção de cor reduziu a 1,464, mas ampliou a fragmentação da silhueta de 3 componentes/7 buracos para 17/10. Com cor e sem strokes, ficou em 0,814 e 2 componentes/2 buracos, iguais às contagens da referência. Portanto, menor erro RGB sozinho não demonstra preservação topológica.

Desativar strokes globalmente também é inadequado: na câmera nativa 128 px, MAE subiu de 1,204 para 1,388; outros ícones nativos tiveram pequenas regressões. A representação deixa de oferecer aqueles traços editáveis quando a variante sem strokes é escolhida.

## Hipóteses que não explicaram o ganho principal

- **Harmonização:** já havia sido desligada na rodada anterior sem resolver os casos.
- **Detecção de entrada danificada por resíduo da borda:** existe no Trazor, mas não disparou nos casos investigados. Os resíduos ficaram em aproximadamente 0,27–0,39 nível, abaixo do limiar 3,5. A pista foi rejeitada para estes exemplos.
- **Ancoragem em extremos do pós-ajuste:** sua ablação no Inkvec não alterou anel, retângulo ou CPU; não é a correção principal.
- **Otimização global das fronteiras:** desligá-la piorou anel e retângulo e perdeu precisão do círculo. Mantida.
- **Carving:** não alterou os casos de diagnóstico.
- **Absorção de blends:** desligar ajudou alguns exemplos, mas piorou o retângulo; não há justificativa para remoção global.
- **Completar camadas e underlap:** desligá-los, após corrigir cor e retirar strokes, não explicou o restante do CPU. Desligar reparo de auto-interseções melhorou um escore do CPU, mas não foi adotado: retirar uma guarda geométrica não é uma correção segura geral.
- **`--lossy on` global:** melhorou as deformações, mas piorou círculo e estrela. Também muda a admissão e desliga a otimização de fronteiras no Inkvec não restaurado; não equivale à regra de cor do Trazor.

As ablações iniciais, variantes do protótipo e ensaios de emissão estão em `initial-results.json`, `prototype-results.json` e `emission-results.json`. Todos preservam comando, overrides, saída, logs e métricas.

## O que foi melhorado e o que ficou igual

| Caso | Inkvec original | Correção de cor | Cor sem strokes | Trazor planar |
| --- | ---: | ---: | ---: | ---: |
| Círculo | 0,028 | 0,028 | 0,028 | 0,103 |
| Estrela | 0,023 | 0,023 | 0,023 | 0,080 |
| Anel | 1,655 | 0,782 | 0,782 | 0,792 |
| Retângulo rotacionado | 1,486 | 0,289 | 0,289 | 0,278 |
| Gradiente | 0,444 | 0,444 | 0,444 | 1,370 |
| Transparência | 0,208 | 0,208 | 0,208 | 0,322 |
| CPU | 5,567 | 3,467 | 2,842 | 1,905 |

Nos quatro controles fortes, a correção de cor preservou **os mesmos bytes do SVG**, incluindo a primitiva circle e os gradientes. Na rodada de 16 casos, cor sozinha reduziu a média para 1,014; cor sem strokes para 0,975. Ambas ficaram sem divergências nas contagens da silhueta desse corpus. Houve uma pequena regressão no JPEG da palavra: 2,839 → 2,855. Não foi ocultada pela média.

## Validação fora dos exemplos de ajuste

Congelei quatro ícones Lucide novos: camera, flame, flower-2 e git-fork, no mesmo commit do corpus anterior. Cada um foi renderizado a 128 e 256 px, tanto diretamente quanto por redução Lanczos de 1024 px: **16 entradas novas**. Fontes, commit e hashes estão em `holdout/provenance.json`. Não são 16 desenhos independentes, e esse limite importa.

A correção de cor manteve os resultados dos oito renders diretos e melhorou o erro de cor dos oito reamostrados. A média caiu de 1,362 para 1,017, mas ocorreu a regressão de fragmentação da câmera descrita acima. Isso indica que reamostragem e pequenas cores de borda são condições relevantes para o defeito; não demonstra que todo PNG tenha esse problema.

## Protótipo de guarda de qualidade

`../guarded_inkvec.py` executa três candidatos: original preservado, correção de cor e correção de cor sem strokes. Renderiza os SVGs no mesmo espaço da entrada e escolhe o menor MAE médio entre composições sobre branco e preto. Não lê nem conhece o SVG mestre. Em empate, prefere o candidato anterior, começando pelo original.

| Conjunto | MAE original | MAE selecionado | Erro contra mestre ampliado: original → selecionado | Divergências da silhueta selecionada |
| --- | ---: | ---: | ---: | ---: |
| 16 casos anteriores | 1,377 | 0,973 | 1,474 → 1,117 | 0/16 |
| 16 novas entradas | 1,362 | 0,785 | 1,066 → 0,496 | 0/16 |

A ausência de piora no **critério usado para selecionar** é consequência da regra, não uma descoberta independente. A melhoria contra o mestre, que ficou fora da seleção, e a ausência de divergências da silhueta são verificações adicionais. Essas contagens não são prova completa de topologia entre cores, e MAE não captura todo defeito perceptual ou toda vantagem de editabilidade.

As seleções completas foram calculadas offline sobre as medidas congeladas dos candidatos, com a mesma regra, em `guarded-original.json` e `guarded-holdout.json`. O wrapper real foi conferido em três execuções completas: CPU escolheu cor sem strokes, câmera nativa preservou o original e câmera Lanczos 256 escolheu cor sem strokes. Recibos, hashes e SVGs em `guard-smoke/`. A guarda tem custo de três conversões e três renderizações: não preserva a latência de uma chamada simples, e essa latência nova não foi benchmarkada sob carga isolada.

## Patch, testes e reprodução

- `color-despeckle.patch`: candidato pequeno, opt-in, somente em `inkvec-trace`, com a nova regra e teste de regressão de um pixel escuro rodeado majoritariamente por branco. O teste confirma que a decisão por contatos o manda para branco e a decisão por cor o mantém com o traço escuro.
- `prototype.patch`: patch integral usado no build medido, incluindo a chave adicional de ablação de extremos; esta última fica desligada no candidato e na guarda.
- `binary-hashes.json`: baseline original e build experimental. O baseline original foi preservado antes de compilar; o protótipo com chaves desligadas reproduziu os sete SVGs originais de diagnóstico byte a byte.
- `inkvec-causal-tests.log`: **761 testes passaram, 7 ignorados**, em CLI, fit e trace; inclui o novo teste. Compilação release com lockfile passou. Aplique-check reverso do candidato e `git diff --check` passaram.

O build mantém o default original. Para executar a intervenção medida após aplicar o patch e compilar:

```sh
INKVEC_EXPERIMENT_COLOR_SPECKLE=1 /tmp/bateia-vector-bench/target-inkvec/release/inkvec entrada.png -o saida.svg --mode quality --restore off --sr off
# Acrescentar --no-detect-strokes somente para ensaiar a segunda variante.
```

O wrapper da bancada pode ser exercitado com:

```sh
python3 lab/bancada/insights/vectorization-2026-11-19/practical/guarded_inkvec.py entrada.png saida.svg --binary /caminho/inkvec-experimental --baseline /caminho/inkvec-original
```

Dependências adicionais do wrapper: Python/Pillow/NumPy/SciPy via o módulo da bancada e librsvg. O patch é um **protótipo de investigação**, não uma release, integração no Bateia ou alteração publicada no upstream. A proposta de integração é trocar a decisão de absorção por uma que use cor, mantendo a reconstrução de traços sob uma guarda de fidelidade final; não substituir todo o pipeline pelo Trazor.

Ainda falta um corpus maior e independente para calibrar custo/qualidade, um guard integrado que evite três processos e análise perceptual/editabilidade além de RGB. A evidência atual demonstra possibilidade de melhorar estes casos sem perder os quatro controles fortes, com limites de generalização explícitos.

A rodada seguinte mediu o reaproveitamento do ajuste geométrico e ampliou o corpus com nove entradas. Os resultados e o patch experimental estão na [bancada de redução de custo](efficient/README.md).

## Verificação do repositório hospedeiro

Sem alterar o código produtivo do Bateia, também executei a pilha solicitada pelo repositório. `go test ./...` passou, com loopback permitido e assinatura Git desabilitada apenas no processo; `go vet ./...` e build de `./04_wiring` passaram. O binário foi escrito em `/tmp/bateia-vector-bench/bateia-verified`, substituindo o destino não gravável `/dev/shm`.

`crystalline-lint --fail-on warning .` da instalação global falhou, incluindo diagnósticos em testes antigos de L2/L4. O gate canônico `make lint`, com ferramenta fixada pelo projeto, também não ficou verde: acusou **um warning V17 em `sources/logolabs/inkvec/crates/inkvec-trace/src/planar.rs:831`**, fonte externa congelada na investigação anterior. Os 13 controles de regressão da ferramenta passaram. A fonte de evidência não foi reescrita para satisfazer o lint, nem as regras foram relaxadas. Os logs ficam em `verification-host/`. Essa ocorrência impede declarar a pilha inteira aprovada; não é uma falha dos testes do protótipo Rust.
