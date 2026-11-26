# Piloto de seleção local: raridade lexical por arquivo

**Resultado: manter a regra atual.** Nos 24 alvos inéditos, a cobertura local passou de 8 para 9, mas a cobertura final permaneceu 8/24. O único alvo adicional escolhido localmente caiu para 11º no ranking global e ficou fora dos oito cartões. O critério ex-ante não foi satisfeito: não houve ganho final e a taxa de cortes AST aumentou ligeiramente.

## Hipótese e desenho congelados

Medição de 16/11/2026. Foi implementada uma única alternativa, sem alterar o produto: priorizar, na seleção local, os termos da pergunta que ocorrem em menos arquivos legíveis do corpus. Não foram usados pesos manuais para palavras, novos termos/stopwords, stemming, embeddings ou modelo. A regra e os limites foram fixados antes de escrever/executar os novos alvos; não houve retuning depois dos resultados.

A skill Tekt separou implementação A, autoria de alvos/testes B e integração/execução C. A terminou sem consultar os novos alvos ou testes. B congelou 24 pares pergunta/alvo antes da primeira execução de baseline/candidato: 12 por corpus, 16 de código e 8 de documentação, em 22 identidades repo@commit/path. IDs, perguntas normalizadas, âncoras e intervalos foram conferidos contra todos os 38 alvos anteriores (14 do piloto inicial e 24 da rodada seguinte); nenhum intervalo se sobrepõe na mesma fonte. Os alvos e fontes permaneceram intactos após a execução.

São novos alvos nos corpora históricos [0136](../0136/exploration-bundles.json) e [XERJ](../xerj-2026-11-08/exploration-bundles.json), completos em cada pergunta. Os projetos e arquivos continuam conhecidos; a amostra é manual, pequena e correlacionada, sem holdout independente de repositório ou alegação de generalização. As taxas de rodadas anteriores usam outros alvos e não são diretamente comparáveis às desta rodada. O produto não mudou entre essas medições.

## Única mudança: escolha local

Cada item legível com ao menos uma palavra nas primeiras 1.024 linhas conta como documento, por repo@commit/path. Palavras são letras/dígitos em minúsculas, conforme o seletor Go. Não entram nomes de arquivos ou metadados. Repetições dentro do arquivo contam uma vez; arquivos idênticos em identidades distintas contam separadamente. O universo teve 70 documentos em 0136 e 17 no XERJ.

Para cada termo canônico da pergunta:

```text
peso(t) = floor(1.000.000 × (1 + ln((N + 1)/(df(t) + 1))) + 0,5)
cobertura_ponderada = soma dos pesos dos termos literais distintos encontrados
```

N é o número de documentos e df(t) o número deles contendo o termo. A escala inteira evita decisões por arredondamento acumulado de somas em ponto flutuante. Raridade lexical não equivale a relevância semântica.

| Etapa | Regra atual | Candidato IDF |
|---|---|---|
| Entrada, fontes, hash e admissão | ExploreInsights real | Mesmos |
| Candidatos | Janelas atuais, passo 8, até 16 linhas/2.048 bytes e prefixo 1.024 | Exatamente os mesmos candidatos/IDs |
| Escolha local por arquivo | Mais matches, menos familiaridade, mais palavras distintas, empate canônico | Primeiro maior cobertura ponderada; em empate, aplicar a regra atual inteira |
| Escolha global | Novo repositório/tipo antes do score lexical original; dedup exato | Mesma regra, sem propagar IDF |
| Saída | Até 8 cartões, um por arquivo | Mesmos tetos e integridade |

Não foi usado text-splitter nesta comparação: apenas o gerador windows8 já existente. Resgate e modos adicionais ficaram desligados; familiaridade vazia. O braço current foi conferido contra os cartões reais de ExploreInsights em cada um dos 24 casos, ignorando apenas IDs/method experimentais. Ambos receberam exatamente all_cards, DF e pesos iguais por pergunta; a frequência é medida sobre as fontes, não sobre os spans ou alvos.

## Medidas da amostra inédita

| Medida | Atual | IDF local |
|---|---:|---:|
| Alvo inteiro disponível em algum candidato | 22/24 | 22/24 |
| Alvo inteiro no vencedor local | 8/24 | 9/24 |
| Alvo inteiro entre os cartões finais | 8/24 (33,33%) | 8/24 (33,33%) |
| Arquivo-alvo presente no resultado final | 21/24 | 20/24 |
| Bytes UTF-8 dos trechos finais | 182.351 | 177.773 |
| Cortes de declarações curtas AST | 36/57 (63,16%) | 38/59 (64,41%) |
| Cartões finais íntegros | 192/192 | 192/192 |
| Repositórios distintos por resposta, média | 3,00 | 3,00 |
| Tipos de evidência por resposta, média | 3,00 | 3,00 |

São 4.578 bytes a menos (−2,51%). Bytes não são tokens. Os 48 resultados finais somaram 384/384 cartões íntegros; a verificação também cobriu todos os estágios intermediários e nenhum trecho final foi repetido literalmente dentro da mesma resposta. Não houve ganho ou perda de alvos finais entre os dois braços: 24 empates, incluindo falhas compartilhadas. Isso não equivale à ausência de mudanças: a presença de arquivo caiu e a taxa AST piorou.

O denominador AST é cartão×declaração curta intersectante, incluindo aninhadas, com os tetos do avaliador anterior. Denominadores distintos não medem a retenção de todo o código. Não foi medida utilidade semântica dos trechos ou dos insights.

| Recorte | Cobertura local atual→IDF | Cobertura final atual→IDF | Bytes finais atuais→IDF |
|---|---:|---:|---:|
| 0136 | 5/12→5/12 | 5/12→5/12 | 92.211→89.810 |
| XERJ | 3/12→4/12 | 3/12→3/12 | 90.140→87.963 |
| Código | 2/16→3/16 | 2/16→2/16 | 120.063→117.225 |
| Documentação | 6/8→6/8 | 6/8→6/8 | 62.288→60.548 |

## Rastreio do ganho local que não chegou ao resultado

`local-xerj-2026-11-08-16`: pergunta **How does catalogue grading interpret truthiness of JSON values?** Alvo `engine/crates/xerj-hub/src/build_catalogue.rs:652–661`, função `truthy`, pin 1557de2f5be981d9db441969201c92a8af6d2de3.

| Janela | Score literal [matches,−familiaridade,riqueza] | Cobertura ponderada /1.000.000 | Escolha |
|---|---:|---:|---|
| 17–31, sem alvo | [3,0,76] | 4,675348 | Atual: vencedor local e 1º final |
| 649–664, contém alvo | [2,0,25] | 5,295837 | IDF: vencedor local, mas 11º global, sem cartão final |

No corpus de 17 documentos, `truthiness` ocorre em 1 arquivo e `catalogue` em 5; seus pesos são 3,197225 e 2,098612. A raridade favoreceu a janela contendo o mecanismo apesar de ela ter menos matches. O ranking global continuou usando a quantidade literal de matches, por decisão ex-ante de isolar a mudança local. O novo vencedor ficou fora do limite de oito. Não se alterou o ranking global depois de observar esse caso.

Primeira perda por etapa:

| Etapa | Atual | IDF |
|---|---:|---:|
| Segmentação: nenhum candidato contém o alvo inteiro | 2 | 2 |
| Escolha local: candidato disponível não vence | 14 | 13 |
| Escolha global: vencedor com alvo fica fora | 0 | 1 |
| Selecionado | 8 | 8 |

A mudança deslocou uma falha da escolha local para a global. Isso é evidência da interação entre critérios, sem demonstrar que mudar ambos seria melhor. Não houve ganhos finais nesta amostra.

## Controle conhecido, fora da amostra inédita

O caso anterior `new-0136-05` (`ResultPool.Wait`, alvo 41–46) foi reproduzido separadamente, sem participar das 24 perguntas, do agregado ou do critério de decisão. Na regra atual, 9–24 e 33–48 empatam em [3,0,38] e a primeira janela vence. Com N=70, os termos `reset`/`reuse` são mais raros que `result`/`after`: a soma ponderada de 33–48 é 8,253277 contra 6,534640 de 9–24. O candidato escolheu 33–48 e entregou o alvo em 6º.

Portanto a hipótese corrigiu o exemplo que ajudou a motivá-la, mas não melhorou a recuperação final nos alvos inéditos. O controle conhecido não deve ser somado à amostra para anunciar ganho. Os testes de regressão incluem a distinção de raridade com mesma contagem/riqueza, igualdade de pesos preservando current, desempates, DF por documento e proibição de IDF no ranking global.

## Cobertura por caso

G=perda na geração/segmentação; L=perda local; R=perda global; S=selecionado.

| Caso | Arquivo e alvo | Atual | IDF |
|---|---|---:|---:|
| local-0136-01 | pool/result_context_pool.go:43–47 | L | L |
| local-0136-02 | pool/result_pool.go:96–103 | L | L |
| local-0136-03 | stream/stream.go:73–81 | L | L |
| local-0136-04 | panics/panics.go:97–102 | L | L |
| local-0136-05 | pool/pool.go:72–82 | G | G |
| local-0136-06 | docker/entrypoint.py:27–33 | S | S |
| local-0136-07 | examples/_cli.py:61–65 | L | L |
| local-0136-08 | examples/_cli.py:85–94 | L | L |
| local-0136-09 | laya-java/README.md:37–45 | S | S |
| local-0136-10 | integrations/omp/README.md:13–14 | S | S |
| local-0136-11 | laya-dotnet/README.md:20–23 | S | S |
| local-0136-12 | README.md:21–28 | S | S |
| local-xerj-2026-11-08-13 | engine/crates/xerj-common/src/hub.rs:30–33 | L | L |
| local-xerj-2026-11-08-14 | engine/crates/xerj-hub/src/feedback.rs:69–77 | L | L |
| local-xerj-2026-11-08-15 | engine/crates/xerj-hub/src/lockfile.rs:59–66 | L | L |
| local-xerj-2026-11-08-16 | engine/crates/xerj-hub/src/build_catalogue.rs:652–661 | L | R |
| local-xerj-2026-11-08-17 | engine/crates/xerj-hub/src/build_catalogue.rs:724–731 | L | L |
| local-xerj-2026-11-08-18 | engine/crates/xerj-hub/src/pack.rs:614–619 | L | L |
| local-xerj-2026-11-08-19 | engine/crates/xerj-hub/src/router.rs:482–489 | L | L |
| local-xerj-2026-11-08-20 | tools/xerj-code/hub/candidates/owner_overrides.py:89–104 | S | S |
| local-xerj-2026-11-08-21 | docs/ARCHITECTURE.md:69–82 | G | G |
| local-xerj-2026-11-08-22 | docs/XERJ_QUERY_1.md:116–120 | S | S |
| local-xerj-2026-11-08-23 | tools/xerj-code/hub/README.md:71–74 | L | L |
| local-xerj-2026-11-08-24 | tools/xerj-code/hub/CONTRIBUTING.md:3–9 | S | S |

## Decisão e limites

O critério fixado no prompt exigia ganho final estrito, nenhuma piora local ou líquida por corpus, integridade 100%, taxa AST conhecida sem piora e até 10% de aumento nos bytes. O resultado foi `keep_current`: cobertura final empatada e taxa AST maior. Não houve alteração produtiva, adoção ou migração de formatos.

A medição sustenta que raridade pode resolver um empate específico, mas isolá-la na seleção local foi insuficiente neste recorte. Não é prova de que toda ponderação lexical falhe. Outra hipótese sobre intenção da pergunta, completude de mecanismo ou consistência local/global precisa de novo contrato e novos alvos; estes 24 agora são conhecidos e não devem ser retunados como se continuassem inéditos.

## Reprodução

Na raiz do repositório, com Go do go.mod e os requisitos Python já fixados:

```bash
LOCAL_PILOT_RAM=$(mktemp -d /dev/shm/bateia-local.XXXXXX)
mkdir -p "$LOCAL_PILOT_RAM/tmp" "$LOCAL_PILOT_RAM/go-cache"
export TMPDIR="$LOCAL_PILOT_RAM/tmp" GOCACHE="$LOCAL_PILOT_RAM/go-cache"
export PIP_CACHE_DIR="$LOCAL_PILOT_RAM/pip-cache" PYTHONDONTWRITEBYTECODE=1
python3 -m pip install --only-binary=:all: --target "$LOCAL_PILOT_RAM/pydeps" -r lab/bancada/insights/text-splitter-pilot/requirements.txt
export PYTHONPATH="$LOCAL_PILOT_RAM/pydeps"
go build -o "$LOCAL_PILOT_RAM/bridge" ./lab/bancada/insights/local-selection-pilot/bridge
go build -o "$LOCAL_PILOT_RAM/ablation-bridge" ./lab/bancada/insights/text-splitter-ablation/bridge
export BATEIA_LOCAL_BRIDGE="$LOCAL_PILOT_RAM/bridge"
export BATEIA_ABLATION_BRIDGE="$LOCAL_PILOT_RAM/ablation-bridge"
python3 -m unittest discover -s lab/bancada/insights/local-selection-pilot -p 'test_*.py'
python3 lab/bancada/insights/local-selection-pilot/evaluate_local.py --repo-root "$PWD" --bridge "$LOCAL_PILOT_RAM/bridge" --output "$LOCAL_PILOT_RAM/measurement.json"
```

A CLI exige arquivo de saída novo e só publica após avaliação completa. Fonte/rótulo/caso inválido, divergência do controle ou falha de integridade interrompe sem sucesso parcial. O JSON contém rastreios, DF, pesos e score de todos os candidatos do arquivo-alvo por caso; mantê-lo apenas na RAM. Remover somente o diretório criado ao terminar.

[Prompt proprietário e critério ex-ante](../../../../00_nucleo/prompts/lab/bancada/insights/local-selection-pilot/bridge/main.md). [Alvos congelados](targets.py). [Testes independentes](test_local.py). Todos os estudos e hashes históricos permaneceram intactos.
