# Limpeza por cor no Inkvec

O patch aplica-se ao Inkvec 0.3.1 em `063398552190e9e8a1077338d6cbc4e902c387ed`. Ele muda a escolha do rótulo de componentes pequenos na segunda limpeza da rota opaca em Quality, depois da absorção e da reatribuição de pixels de mistura. A primeira limpeza e as entradas marcadas pelo Inkvec como sujeitas a perdas conservam o voto por número de contatos. O cálculo usa a imagem raster e a paleta interna.

Para cada rótulo vizinho, a regra soma o erro quadrático em sRGB do componente para a cor da paleta e subtrai oito vezes o apoio da fronteira. Cada contato contribui com `exp(-distância_sRGB²)`, de modo que contatos através de uma mudança brusca de cor valem menos. O menor custo vence e o menor rótulo desempata. O caso unitário cobre um pixel escuro junto a uma aresta escura, com mais vizinhos brancos do que escuros.

O [experimento causal anterior](../README.md) motivou o uso da cor. A escolha da segunda passagem e do peso veio de uma varredura de 84 configurações, com a câmera e os quatro controles como critérios de seleção. Esses casos medem o resultado da escolha local. O corpus oficial mede a generalização.

## Câmera e controles

| Entrada | MAE contra o raster | Componentes | Furos |
| --- | ---: | ---: | ---: |
| 128 px direta | 1,204 → 1,204 | 2 → 2 | 2 → 2 |
| 128 px Lanczos | 5,269 → 3,951 | 4 → 3 | 8 → 3 |
| 256 px direta | 0,559 → 0,559 | 2 → 2 | 2 → 2 |
| 256 px Lanczos | 3,025 → 1,542 | 3 → 3 | 7 → 7 |

O SVG de referência tem dois componentes e dois furos. As duas saídas diretas, círculo, estrela, gradiente e transparência preservaram os bytes do SVG original. No anel, o MAE caiu de 1,655 para 0,745. No retângulo rotacionado, de 1,486 para 0,289. No ícone de CPU, de 5,567 para 2,888, com a topologia passando de 3 componentes e 11 furos para 2 e 2, como na referência.

Nos 32 casos locais, o MAE médio contra o raster caiu de 1,370 para 0,991. Os dois JPEGs locais preservaram os bytes do SVG original. A avaliação de topologia conta componentes no primeiro plano e furos a 1024 px. A referência SVG entra somente na avaliação, para medir topologia e aproximação ao desenho.

[Resultados por caso e hashes](local-results.json) · [Comparação visual da câmera](camera-comparacao.png)

## Escopo em entradas JPEG

A primeira versão aplicava a regra de cor também aos JPEGs. Ela passou contra a referência publicada, mas a comparação direta com o mesmo commit sem o patch mostrou aumento de 2,72% na distância geométrica ao desenho. O limite superior unilateral de 95% foi +5,01%, acima da margem efetiva de 4,00%. Por isso o patch mantém a decisão por contatos nas entradas que o Inkvec marca como sujeitas a perdas.

## Bateria oficial

O gate passou nas oito condições Linux x86-64, com 246 ícones em cada condição e sem atualizar a referência publicada. A comparação direta com o mesmo commit sem patch também passou em cada condição. Nessa comparação, as métricas dos 246 JPEGs foram idênticas. As quatro condições Fast e as duas primeiras condições Quality produziram SVGs idênticos à referência publicada. Em Quality a 512 px sobre fundo opaco, 52 SVGs mudaram. As estimativas centrais de ΔE00 e distância geométrica caíram 0,41% cada, dentro do critério de não inferioridade do projeto.

Os casos difíceis registraram 42 de 42 aprovações em Quality e 28 de 42 em Fast, mantendo os 28 esperados pelo projeto. Os 60 testes do avaliador passaram. A suíte Rust em release registrou 1232 aprovações, zero falhas e 8 testes marcados como ignorados pelo projeto. A formatação e o Clippy passaram com Rust 1.98.0, usado pela CI. O gate de imagens foi executado com o build release local em Rust 1.92.0.

[Saída do gate](regressao.log) · [Comparações com ambas as referências](regressao.json)

## Contrato dos bindings

Quatro configurações da mesma entrada opaca de 96 px, `bindings/contract/tiny.png`, passaram a produzir outros SVGs. No caso padrão, o MAE caiu de 4,754 para 4,688 e o arquivo passou de 8.349 para 8.128 bytes. O patch atualiza os quatro hashes Linux observados e retira os hashes Windows antigos desses casos. O contrato passou no Linux também com Rust 1.98.0. A matriz de bindings do projeto gera os novos hashes Windows. Os demais casos preservam as expectativas publicadas.

## Desempenho

Nos 32 casos locais, a mediana da variação pareada do tempo de CPU total foi de −2,07%. A medição alternou os binários, usou uma thread Rayon e descartou o aquecimento antes de cinco rodadas. Uma rodada foi mais lenta com o patch. [Amostras de tempo de CPU](performance.json)

## Reprodução

Na raiz do checkout do Inkvec, aplique `inkvec-color-cleanup.patch` e execute os comandos abaixo. Os testes do restorer invocam `python` e os testes HTTP usam o loopback local. A bateria Python usa `numpy`, `scipy`, `pillow`, `scikit-image`, `resvg_py` e `svgelements`.

```sh
git apply --check /caminho/inkvec-color-cleanup.patch
git apply /caminho/inkvec-color-cleanup.patch
cargo fmt --all -- --check
cargo clippy --workspace --all-targets -- -D clippy::correctness -D clippy::suspicious
cargo test --release --workspace
cargo build --release -p inkvec-cli
python3 bench/cases.py --exe target/release/inkvec --ratchet quality
python3 bench/cases.py --exe target/release/inkvec --ratchet fast -- --mode fast
python3 bench/ci_gate.py --exe target/release/inkvec --workers 10 --no-tighten --report-json gate.json
```

No checkout do Bateia, `go test ./...`, `go vet ./...` e o build de `./04_wiring` passaram. O Crystalline Lint apontou violações em arquivos fora do patch.

## Refinamento da limpeza

Cada pixel tem um rótulo que aponta para uma tinta da paleta. Depois de absorver resíduos de mistura, o Inkvec agrupa os pixels conectados de mesmo rótulo. Para cada grupo abaixo do tamanho mínimo, calcula um custo para cada tinta que toca sua borda. A primeira parcela é a soma das distâncias quadráticas em sRGB dos pixels do grupo à tinta. A segunda é o voto da borda, multiplicado por oito e subtraído do erro. Um contato entre pixels idênticos vale um voto. Se a cor muda muito através da borda, o voto cai exponencialmente. Vence a tinta de menor custo. O SVG de referência é usado nas medições.

### Atalho para uma única tinta vizinha

Quando a fronteira só toca um rótulo, a comparação de cores tem um único resultado possível. O atalho absorve o grupo diretamente. Os 32 SVGs locais e os 246 do corpus oficial em Quality opaco a 512 px ficaram idênticos byte a byte ao patch anterior. O atalho elimina o cálculo de custos nesses grupos. O efeito no tempo total da vetorização não foi isolado nessa comparação.

[Patch incremental do atalho](inkvec-color-single-neighbor.patch)

### Experimento com duas escalas de contraste

A segunda regra calcula o voto com um kernel mais estreito e reduz seu peso de oito para dois. Ela só substitui a primeira quando as tintas vencedoras se separam por pelo menos 0,5 em distância euclidiana sRGB, com canais em `[0, 1]`. Assim, uma escolha entre branco e azul-escuro pode se beneficiar do critério mais seletivo. Uma disputa entre dois azuis próximos conserva a primeira decisão.

A busca incluiu 126 avaliações de parâmetros em duas rodadas. Uma variante sem a proteção chegou a dois componentes e dois furos na câmera de 256 px, mas criou um componente no ícone de CPU. A segunda regra com proteção conseguiu os mesmos dois componentes e dois furos na câmera e preservou os bytes do ícone de CPU. O erro da câmera caiu de 1,542 para 1,006. A câmera Lanczos de 128 px conservou os três componentes e três furos. No anel e na chama Lanczos de 128 px, o MAE subiu 0,003 aproximadamente, com topologia igual.

A variante passou as oito condições do corpus oficial usando como referência o patch anterior. Sete SVGs mudaram em Quality opaco a 512 px e as outras sete condições foram byte a byte iguais. Passou também nos 42 casos difíceis de Quality e nos três testes unitários de limpeza. Três hashes do contrato para a entrada reduzida a 48 px divergiram das expectativas atuais.

Nos 32 casos locais, a mediana do tempo de CPU subiu 12,01% em relação ao atalho, com os dois binários compilados sem LTO. Com LTO e os dois binários fixados no mesmo núcleo, uma amostra de 16 casos teve aumento mediano de 11,51% frente ao patch anterior. Os maiores aumentos de tempo ocorreram na flor e no ícone de bifurcação. Em execuções instrumentadas dessas entradas, o custo adicional apareceu principalmente no reconhecimento de traços. Desligar o reconhecimento só para diagnóstico no patch anterior devolveu a topologia de dois componentes e dois furos às duas câmeras Lanczos, mantendo as estatísticas do mapa planar e do ajuste de contorno. A limpeza pode influenciar a decisão de reconhecer um traço por meio dos rótulos que fornece.

Nessa rodada, o atalho foi o refinamento recomendado. O custo e os hashes de contrato mantiveram a variante de dois votos como experimento. Os dois arquivos incrementais aplicam-se separadamente sobre o patch anterior.

[Patch experimental](inkvec-color-contrast-experimental.patch) · [Resultados do refinamento](refinement-results.json)

## Reconhecimento de traços e correção da câmera

Na câmera Lanczos de 256 px, a regra de cor muda o mapa recebido pelo reconhecimento de traços. Antes dela, uma região conseguia ser escrita como traço com erro de ajuste de aproximadamente 32.782, contra 46.298 do contorno. Com a nova regra, o erro daquele traço subiu para aproximadamente 67.257, contra 47.719 do contorno. A comparação passou a preservar a forma como contorno. O resultado ficou com **dois componentes e dois furos**, com MAE de 1,006. Os quatro controles fortes e o ícone de CPU preservaram seus SVGs.

Na flor Lanczos de 256 px, os diagnósticos mostraram outra situação. O ajuste fez três tentativas caras para uma região de 2.803 pontos de borda, somando cerca de 2,60 s só nos ajustes dessa região. O contorno já tinha uma pontuação infinita, e a regra de aceite exige uma diferença finita de custo. O novo código faz essa verificação antes de montar e ajustar os candidatos a traço. A regra de aceite e o tratamento das regiões com pontuação finita continuam sendo os mesmos.

Essa rejeição antecipada preservou os 32 SVGs do experimento de contraste byte a byte. O arquivo abaixo é um patch completo sobre o commit original do Inkvec. Ele inclui a limpeza anterior, a regra de duas escalas, a rejeição antecipada e as expectativas Linux para as saídas alteradas.

[Patch completo de cor e reconhecimento de traços](inkvec-color-ribbon.patch)

### Tempo de CPU

A mediana da variação pareada no tempo de CPU total dos 32 casos foi **−10,53% em relação ao patch de cor anterior**, que ainda usava um só voto. Usei dois builds release com LTO e Rust 1.92.0, uma thread Rayon e o mesmo núcleo lógico para cada binário. Alternei a ordem e descartei o aquecimento antes de quatro rodadas.

| Entrada | Patch anterior, CPU mediana | Patch completo, CPU mediana |
| --- | ---: | ---: |
| Câmera Lanczos, 256 px | 1,62 s | 0,67 s |
| Flor Lanczos, 256 px | 3,40 s | 0,91 s |
| Bifurcação Lanczos, 256 px | 0,78 s | 1,73 s |

A bifurcação ainda custa mais, pois seu contorno tem uma pontuação finita e continua elegível para o ajuste. A economia no conjunto vem principalmente da flor e da câmera.

### Testes de código e contrato

Os testes Rust em release de `inkvec-cli` e `inkvec-trace` passaram com 652 aprovações, zero falhas e seis ignorados. Formatação e Clippy passaram com Rust 1.98.0. O contrato dos bindings passou no Linux após atualizar três hashes adicionais da entrada de 48 px. As expectativas Windows dessas três saídas ficam para a matriz de CI. Os checks Go do Bateia passaram, e o Crystalline Lint apontou violações em arquivos fora do patch.

### Regressão de imagens

As oito condições oficiais passaram contra o patch anterior, com 246 ícones por condição. Das 1.968 saídas, **1.961 ficaram idênticas byte a byte**, incluindo todos os JPEGs e todas as condições Fast. Os sete SVGs alterados ficaram em Quality opaco a 512 px, que passou nos quatro critérios. Os mesmos resultados também passaram na comparação recalculada com a referência Linux publicada. Os casos difíceis passaram em Quality (42 de 42) e preservaram as 28 aprovações registradas em Fast.

[Log da regressão](ribbon-regression.log) · [Métricas, tempos e comparações](ribbon-results.json)

## Recuperação do tempo na bifurcação

Na entrada Lanczos de 256 px, o primeiro traço proposto usava 137 de 144 parâmetros disponíveis. O erro quadrático inicial era 4,76 milhões, cerca de 50 vezes o limite de aceite de 94,82 mil. Mesmo depois de um ajuste caro, a região continuava como contorno.

A triagem agora combina três sinais antes do solver. O erro inicial precisa superar 32 vezes o limite de aceite, o erro RMS precisa superar 10% da largura estimada e o orçamento restante precisa comportar menos de duas divisões mínimas de segmento. A triagem vale para a leitura corrente. As outras hipóteses de traço continuam disponíveis pela busca existente. O limite é uma heurística de desempenho. Só a regra de erro alto, sem olhar o orçamento, alterou a chama de 128 px no teste exploratório.

Na mesma bancada, em sete rodadas release com LTO, uma thread Rayon, um núcleo lógico fixo e ordem alternada, a mediana para a bifurcação foi de 0,75 s com o patch só de cor, 1,66 s com o patch completo anterior e **0,89 s** com a triagem. A diferença recuperada é de **84%**. O resíduo é de aproximadamente 0,14 s frente ao patch só de cor.

Os 32 SVGs locais ficaram idênticos aos do patch completo anterior, incluindo a câmera Lanczos de 256 px com dois componentes, dois furos e MAE de 1,006. O patch abaixo é completo sobre o commit original.

[Patch completo com a triagem da bifurcação](inkvec-color-ribbon-fork.patch)

Nas três rodadas do conjunto local de 32 entradas, a mediana pareada do tempo total de CPU foi **4,37% menor** em relação ao patch completo anterior. O teste da bifurcação em sete rodadas isola o ganho no caso que motivou a mudança.

As oito condições da regressão oficial passaram contra o patch completo anterior. Das 1.968 saídas, **1.967 ficaram idênticas byte a byte**. O único SVG alterado foi a golfista do OpenMoji em Quality opaco a 512 px. Nesse caso, a distância geométrica caiu de 0,01410 para 0,01355 px de entrada e o ΔE00 de 0,01468 para 0,01363. Os parâmetros ficaram na mesma proporção. A comparação recalculada com a referência Linux publicada também passou.

Os 42 casos difíceis em Quality e as 28 aprovações esperadas em Fast foram preservados. Os testes Rust de `inkvec-cli` e `inkvec-trace` passaram com 652 aprovações, zero falhas e seis ignorados. O contrato Linux passou com os hashes da versão anterior. A formatação e o Clippy passaram com Rust 1.98.0.

[Log da regressão da bifurcação](fork-regression.log) · [Métricas e amostras de tempo de CPU](fork-results.json)

## Reúso dos ajustes na bifurcação

O perfil após a primeira triagem mostrou cerca de 120 ms no reconhecimento de traços da bifurcação, contra 39 ms com o patch só de cor. A construção da topologia pelo eixo cordal custou cerca de 8 ms. Ajustar as linhas centrais dessa leitura custou outros 42 ms entre a passada grossa e a fina. A leitura foi descartada antes de rodar o solver. O perfil também mostrou ajustes repetidos entre as leituras do esqueleto raster e das junções em ângulo.

O novo patch usa duas medidas independentes. Quando as duas leituras raster com junções arredondadas já falham na triagem de erro e orçamento, ele dispensa a leitura adicional pelo eixo cordal. Essa decisão continua sendo uma heurística. A leitura com junções em ângulo permanece disponível. Dentro de cada região, o patch também guarda o ajuste quando os pontos, as incertezas e o fechamento da linha são idênticos bit a bit. Leituras com evidência diferente continuam fazendo seu próprio ajuste.

[Patch completo com reúso de ajustes](inkvec-color-ribbon-reuse.patch)

Em sete rodadas no mesmo núcleo, com Rust 1.92.0, release com LTO e uma thread Rayon, a mediana de CPU da bifurcação foi de 0,747 s no patch só de cor, 0,893 s no patch anterior e **0,782 s** nesta versão. A otimização recuperou **0,111 s dos 0,146 s** medidos na mesma bancada, ou **76%**. A diferença restante foi de aproximadamente 0,036 s.

Os 32 SVGs locais permaneceram idênticos ao patch anterior. A câmera Lanczos de 256 px continua com **dois componentes, dois furos e MAE de 1,006**.

No conjunto de 32 casos, a mediana pareada do tempo total de CPU foi **1,12% menor** que no patch anterior. No corpus oficial, as oito condições passaram e **todas as 1.968 saídas ficaram idênticas byte a byte** em relação ao patch anterior. A comparação recalculada com a referência Linux publicada também passou.

Os 42 casos difíceis em Quality e as 28 aprovações registradas em Fast foram preservados. Os testes Rust de `inkvec-cli` e `inkvec-trace` passaram com 652 aprovações, zero falhas e seis ignorados. O contrato Linux passou com os hashes existentes. Formatação e Clippy passaram com Rust 1.98.0. Os checks Go do Bateia passaram, e o Crystalline Lint voltou a sinalizar violações em arquivos fora do patch.

[Log da regressão](fork-last-regression.log) · [Métricas e amostras de CPU](fork-last-results.json)

## Refinamento do corte vencedor

O perfil pareado encontrou cerca de 23 ms adicionais de CPU na bifurcação em outra rodada da mesma máquina. O reconhecimento de traços explicava a maior parte dessa diferença. Os ajustes de contorno também contribuíam. A diferença variou com a carga, por isso a comparação final usa três binários release com LTO intercalados no mesmo núcleo.

O ajuste de uma curva fechada avalia dois cortes por programação dinâmica. O vencedor é escolhido pelo custo discreto. O refinamento geométrico é aplicado somente depois da escolha. A prova está na ordem das dependências. O refinamento recebe a solução por referência e produz o caminho, enquanto a comparação usa o custo e os índices da solução discreta. Empates continuam favorecendo o primeiro corte.

A etapa de traços também deixa de tentar a junção em ângulo se as duas leituras raster já falharam na triagem e menos da metade da borda pareou na largura estimada. Na bifurcação, essa parcela era de aproximadamente 46%. Essa segunda mudança é uma heurística. A decisão de acrescentá-la depende dos resultados do corpus oficial. O patch também calcula o custo do caminho de uma linha central fechada apenas quando há uma primitiva concorrendo com ele.

[Patch completo com refinamento do corte vencedor](inkvec-color-ribbon-closed-fit.patch)

Na bifurcação, os diagnósticos registraram 18 linhas centrais nas leituras arredondadas antes e depois. Seis linhas da tentativa em ângulo deixaram de ser ajustadas. O SVG da bifurcação ficou idêntico.

| Mediana de CPU da bifurcação | Patch só de cor | Patch anterior | Patch atual |
| --- | ---: | ---: | ---: |
| Sete rodadas, durante as verificações | 0,796 s | 0,828 s | 0,808 s |
| Onze rodadas, após a bateria | 0,464 s | 0,480 s | 0,470 s |

O ganho foi de 20 ms na primeira medição e de 10 ms na repetição. A diferença em relação ao patch só de cor caiu para 12 ms e 7 ms, respectivamente. Nos 32 casos locais, a mediana pareada do tempo de CPU total caiu 0,66%.

As oito condições oficiais passaram. **Os 1.968 SVGs do corpus e os 32 SVGs locais ficaram idênticos ao patch anterior**, incluindo a câmera Lanczos de 256 px com dois componentes e dois furos. A comparação reaproveitando as pontuações contra a referência Linux publicada também passou. Os 42 casos difíceis em Quality e as 28 aprovações esperadas em Fast foram preservados. Os testes Rust de `inkvec-fit`, `inkvec-trace` e `inkvec-cli` passaram com 763 aprovações, zero falhas e sete ignorados. O contrato Linux, a formatação e o Clippy passaram. Os checks Go do Bateia passaram e o Crystalline Lint sinalizou violações fora deste patch.

[Log da regressão](residual-regression.log) · [Métricas e amostras de CPU](residual-results.json)

## Triagem de distâncias no reconhecimento de traços

O filtro pula a hipotenusa quando a projeção no segmento está claramente mais longe do que a melhor opção já encontrada em pelo menos um eixo. Cada componente é um limite inferior da distância euclidiana. Com a margem de arredondamento, os segmentos que ainda podem vencer passam pelo mesmo cálculo de distância, na mesma ordem.

As rodadas intercalaram três binários release com LTO e uma cópia do patch anterior no núcleo lógico 15. Os valores abaixo são as medianas das diferenças pareadas de tempo de CPU no PNG Lanczos de 256 px da bifurcação. Valor negativo significa menos CPU.

| Sessão | Rodadas | Diferença para o patch anterior | Diferença para o patch só de cor | Controle com dois binários idênticos |
| --- | ---: | ---: | ---: | ---: |
| Durante a regressão | 16 | -6,85 ms | +6,07 ms | -1,08 ms |
| Após a regressão de imagens | 20 | +4,28 ms | +10,40 ms | +17,68 ms |
| Após os demais testes | 20 | -2,68 ms | +15,23 ms | +1,89 ms |

O intervalo bootstrap de 95% da última diferença para o patch anterior foi de -4,21 a +1,83 ms. A repetição após todos os testes ainda admite tanto ganho quanto perda. O filtro fica como experimento e a contribuição continua com o patch do corte vencedor.

As oito condições da regressão oficial passaram com **1.968 SVGs idênticos** ao patch anterior. As comparações com a referência Linux publicada também passaram usando as pontuações das saídas idênticas. Os 32 SVGs locais foram comparados byte a byte. A câmera Lanczos de 256 px preservou dois componentes, dois furos e MAE de 1,0064 frente ao raster. Os casos difíceis mantiveram 42 de 42 aprovações em Quality e as 28 de 42 registradas em Fast.

A suíte Rust do workspace compilou em RAM, com o cache e os temporários em `/dev/shm`. Foram 1.234 testes aprovados e oito ignorados. Contratos Linux, formatação e Clippy passaram. Os checks Go do Bateia passaram após repetir os testes em RAM. O Crystalline Lint voltou a apontar violações fora do patch.

[Patch experimental](inkvec-color-ribbon-distance.patch) · [Log da regressão](micro-regression.log) · [Métricas e amostras de CPU](micro-results.json)

## Reúso das tangentes no ajuste de curvas

O perfil da bifurcação mostrou três ajustes de 184 pontos com cerca de 35 ms cada. O programa compara muitos segmentos candidatos que começam ou terminam no mesmo vértice. Cada contorno aberto passa a calcular uma vez o ângulo e o comprimento de cada tangente. A reta usa os comprimentos já calculados e uma única medição da corda. A cúbica usa os ângulos armazenados para formar a quártica com as mesmas operações do ajuste anterior.

O custo de uma junção satura no preço de um canto. Quando o cosseno está claramente abaixo do limiar, a reta aplica diretamente esse preço. Perto do limiar, usa a fórmula original com o arco cosseno. Um teste compara os custos bit a bit com o cálculo direto, incluindo corda nula e direções próximas do limiar. Nove traces adicionais em três ângulos configurados preservaram os SVGs da câmera, bifurcação e flor.

Os binários release com LTO foram intercalados no núcleo lógico 15. A tabela mostra as diferenças pareadas medianas de CPU no PNG Lanczos de 256 px da bifurcação. Valor negativo significa menos CPU. O controle executa duas cópias do patch anterior.

| Sessão | Rodadas | Diferença para o patch anterior | Diferença para o patch só de cor | Controle |
| --- | ---: | ---: | ---: | ---: |
| Durante a regressão, com tempos por etapa | 12 | -25,66 ms | -3,82 ms | +6,03 ms |
| Após os demais testes, sem instrumentação | 24 | -11,42 ms | -5,67 ms | -0,07 ms |

O intervalo bootstrap de 95% na última medição foi de -12,34 a -8,73 ms frente ao patch anterior e de -6,33 a -3,32 ms frente ao patch só de cor. Nos 32 casos locais, a variação pareada mediana da CPU total foi de -1,20%.

As oito condições da regressão oficial passaram. **Os 1.968 SVGs oficiais e os 32 SVGs locais ficaram idênticos ao patch anterior.** A câmera Lanczos de 256 px manteve dois componentes, dois furos e MAE de 1,0064 frente ao raster. A comparação reaproveitando as pontuações contra a referência Linux publicada também passou. Os casos difíceis mantiveram 42 de 42 aprovações em Quality e as 28 de 42 esperadas em Fast.

O binário release e a suíte Rust foram compilados em RAM, em `/dev/shm`. A suíte passou com 1.235 testes aprovados, zero falhas e 8 ignorados. Contratos Linux, formatação e Clippy passaram. Os checks Go do Bateia passaram em RAM. O Crystalline Lint apontou violações em arquivos fora do patch.

[Patch completo com reúso de tangentes](inkvec-color-ribbon-tangent-cache.patch) · [Log da regressão](directions-regression.log) · [Métricas e amostras de CPU](directions-results.json)

## Exemplos para o pull request

Os painéis usam o mesmo PNG opaco nas duas versões do Inkvec. A coluna **Inkvec 0.3.1** vem de `main` no commit [`0633985`](https://github.com/logolabs/inkvec/commit/063398552190e9e8a1077338d6cbc4e902c387ed), conferido no GitHub. A coluna **With this PR** vem do mesmo commit com o patch completo. Cada exemplo inclui o PNG de entrada e os dois SVGs originais para abrir ou baixar. O erro é a média absoluta dos canais RGB na escala 0–255 frente ao PNG de entrada.

| Exemplo | Inkvec atual | Com o PR |
| --- | --- | --- |
| [Câmera, 256 px](pr-examples/camera-256-lanczos) | 3 componentes, 7 furos e erro 3,03 | 2 componentes, 2 furos e erro 1,01 |
| [Câmera, 128 px](pr-examples/camera-128-lanczos) | 4 componentes, 8 furos e erro 5,27 | 3 componentes, 3 furos e erro 3,95 |
| [Flor, 256 px](pr-examples/flower-2-256-lanczos) | 2,55 s de CPU e erro 1,23 | 0,52 s de CPU e erro 0,73 |
| [Bifurcação, 256 px](pr-examples/git-fork-256-lanczos) | 417,8 ms de CPU | 418,4 ms de CPU |

A câmera de 128 px ainda tem irregularidades no contorno. Na flor, a redução mediana pareada foi de 79% no tempo de CPU em 12 rodadas. A flor conservou um componente e sete furos, com o SVG passando de 12.563 para 13.069 bytes. Na bifurcação, a diferença mediana pareada contra o upstream foi de +0,88 ms em 20 rodadas, com intervalo bootstrap de 95% de −2,36 a +2,71 ms. Na mesma sessão, o PR reduziu 12,79 ms frente à revisão anterior do próprio patch. Os tempos correspondem a builds release no Linux x86-64, com uma thread Rayon, fixados no mesmo núcleo lógico. Os ícones vêm do Lucide, com links e hashes registrados na [proveniência do corpus](../holdout/provenance.json).

```sh
inkvec input.png -o output.svg --mode quality --restore off --sr off
```

[Painel da câmera](pr-examples/camera.png) · [Painel da flor](pr-examples/flower.png) · [Painel da bifurcação](pr-examples/git-fork.png) · [Métricas e rodadas](pr-examples/measurements.json)

## Preservação do contorno da câmera em 128 px

Na câmera Lanczos de 128 px, o Inkvec escrevia o corpo como traço com junções angulares. O erro relativo favorecia esse traço, embora a distância máxima para a borda medida fosse de 2,23 px e houvesse 124 amostras com erro superior a meio pixel. Desligar todos os traços no diagnóstico devolveu dois componentes e dois furos, com erro médio de 1,68.

O patch preserva o contorno quando um candidato com junções angulares, numa entrada sem perdas, ultrapassa 1 px de erro máximo e mais de 5% das amostras ultrapassam 0,5 px. O corpo volta a ser desenhado como preenchimento e o traço arredondado da lente permanece. A câmera de 128 px passa de três componentes e três furos para dois de cada, com erro médio de 3,95 para 1,57 frente ao PNG. O SVG de 256 px fica idêntico.

A primeira versão aplicava o limite a todas as entradas e passou nas oito condições oficiais, inclusive na comparação com a referência publicada. Três JPEGs mudaram e dois tiveram um aumento no erro geométrico. A versão limitada às entradas sem perdas foi novamente testada em Quality Web e preservou os 246 SVGs dessa condição. Entre os 32 casos locais, mudaram apenas a câmera de 128 px e o ícone de CPU, cujo erro médio caiu de 2,89 para 2,35 com a mesma topologia.

O patch é incremental sobre [o PR com reúso de tangentes](inkvec-color-ribbon-tangent-cache.patch). O binário release e os testes da CLI foram construídos em RAM.

[Comparação visual](camera-128/camera-128-comparacao.png) · [Patch incremental](camera-128/miter-guard.patch) · [Medições](camera-128/measurements.json) · [Bateria inicial](camera-128/regression.log) · [Repetição em Quality Web](camera-128/web-regression.log)
