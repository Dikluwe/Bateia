# Investigar software com o Bateia

O primeiro resultado é um pacote de referências para investigar uma pergunta. A IA lê esse pacote, interpreta as fontes e formula possibilidades; o Bateia organiza a coleta, os localizadores e as tarefas. Para este fluxo, não é necessário criar política de reúso nem avaliações manuais.

## Percurso conversacional assistido

Quando alguém pede em conversa — por exemplo, *"investigue melhorias neste projeto com o Bateia"* — sem entregar previamente uma especificação completa ou hipóteses técnicas, o agente conduz o ciclo abaixo combinando leitura direta do alvo e os comandos existentes do Bateia. Este procedimento descreve a colaboração assistida conforme o [contrato de produto v1](../contratos/produto-bateia-v1.md#jornada-conversacional-desejada); não afirma inspeção semântica autônoma pelo binário.

### 1. Reconstruir a baseline antes de buscar

Antes de consultar fontes externas, examine código, testes e documentação do projeto alvo para declarar:
- qual problema o trecho ou sistema resolve hoje;
- qual abordagem e quais restrições já estão materializadas;
- o que é **fato observado** (com arquivo/símbolo) e o que é **inferência**;
- quais lacunas de entendimento permanecem abertas.

Se o alvo adotar **Tekt**, use prompts proprietários, contratos e ADRs como contexto adicional para conferir intenção vs. implementação (distinguindo correção de implementação de proposta para revisar a própria intenção). Em projetos que **não** adotam Tekt, reconstrua a baseline a partir de requisitos, documentação, código e testes disponíveis — a ausência de prompts Tekt não bloqueia a investigação.

Resolva ambiguidades recuperáveis por leitura direta. Pergunte à pessoa apenas por dúvidas irrecuperáveis que mudem o rumo da investigação, explicando o que já foi lido e por que a decisão depende dessa resposta.

### 2. Escolher os comandos conforme o estágio

Não é necessário começar por `analyze` ou `compare`. Escolha o comando conforme o material já disponível:

| Situação | Comando | Papel no percurso |
| --- | --- | --- |
| Precisa encontrar referências externas | `idea insights discover` | Busca contextual (`context-v2`, ou `--sources` para múltiplos sítios) e coleta limitada de READMEs |
| Já tem memória de descoberta e quer seguir links citados | `idea insights expand` | Avança a fronteira de vizinhanças sob orçamento, sem nova busca de catálogo |
| Já escolheu fontes num plano ou já tem bundles congelados | `idea evidence collect --question` ou `idea insights explore` | Prepara cartões, lacunas e tarefas para a IA sem exigir avaliações manuais (`--algorithm-ideas` para princípios/decisões) |
| Um cartão Go trouxe trecho parcial e falta contexto da função | `idea insights deepen` | Expande contexto físico por AST Go preservando prefixo e orçamento explícito |
| Precisa iterar lacunas de leitura com orçamento compartilhado | `idea insights review` | Mantém registro serial de avaliações atribuídas, lacunas e transições até critério de parada |
| Já interpretou fonte e alvo e quer conferir/registrar hipóteses | `idea insights formulate` | Valida vínculos contra os bytes de fonte e alvo e registra `ALREADY_PRESENT`, `DIFFERENT_APPROACH` ou `NOT_ESTABLISHED` |

Durante a execução, registre explicitamente: as consultas usadas, a diferença entre referência encontrada em catálogo e arquivo efetivamente lido, e todas as perdas (falhas, timeouts, truncamentos ou descartes justificados).

### 3. Encerrar com entrega mínima verificável

Toda investigação conversacional deve encerrar respondendo de forma rastreável:
1. **Baseline do alvo:** abordagem atual observada e restrições conhecidas (fatos separados de inferências).
2. **Cobertura e perdas:** fontes lidas, referências apenas em catálogo, buscas falhas e limites de orçamento.
3. **Comparação por oportunidade:** o que já existe no alvo, qual diferença a referência traz, em quais condições faz sentido e que risco ou contraexemplo pode invalidá-la.
4. **Classificação explícita de cada item:** hipótese testável, capacidade já presente (`ALREADY_PRESENT`) ou razão para manter o desenho atual, rejeição fundamentada ou lacuna aberta.
5. **Escopo de verificação:** distinguir integridade de citação, julgamento de suporte, comportamento observado em teste e efeito medido no alvo (sucesso de comando ou hash válido não comprova benefício).
6. **Fechamento:** próximo passo verificável (leitura adicional, experimento controlado ou pergunta à pessoa) ou razão explícita de parada (orçamento atingido, suficiência delimitada ou falta de suporte).

Alterações no código alvo e benchmarks só acontecem quando autorizados pela pessoa responsável.

## Preparar o executável

Na raiz, com Go 1.25 ou superior, execute `GOCACHE=/tmp/bateia-go-cache go build -o /tmp/bateia ./04_wiring`. Use um binário recém-compilado: um executável antigo deixado na raiz pode não conter os comandos atuais. O cache e o binário ficam fora do código do produto.

## Encontrar referências

```sh
/tmp/bateia idea insights discover \
  --question 'backpressure queue cancellation' \
  --familiar 'thread pool' \
  --output /tmp/descoberta.json
```

Precisa de rede. Sem `--sources`, consulta o catálogo GitHub, seleciona referências e tenta ler READMEs em commits fixados. Token é opcional, sujeito a quotas do serviço. As consultas são lexicais e não traduzem a pergunta. Prefira uma pergunta específica na língua das fontes; `--familiar` registra abordagens que você já conhece.

A descoberta usa `context-v2` por padrão: combina termos da pergunta em consultas menores, busca metadados de repositórios no GitHub (nome, descrição e tópicos) e prioriza correspondência literal antes de variedade. A revisão imutável é resolvida nas referências escolhidas para leitura. O ranking é lexical: confirme a pertinência nos documentos e reformule consultas por capacidades quando necessário. `--query-policy lexical-v1` reproduz a política anterior; não use nomes lembrados como prova de descoberta nativa.

Para outras fontes, use `--sources github,codeberg,gitlab --max-calls 15`. A leitura automática e a disponibilidade variam por fonte. A [referência completa](referencia-comandos.md) descreve credenciais, formatos e limites. Não confundir identidade no catálogo com conteúdo efetivamente lido.

Abra o JSON e confira `attempts`, os bundles e os contextos efetivamente presentes, os cartões/tarefas e as lacunas. Os nomes e a localização variam entre o formato GitHub e o multifonte. Falha, timeout ou resultado vazio não demonstram ausência de soluções.

## Continuar uma trilha

Uma descoberta multifonte conserva memória e referências citadas nos documentos. Para continuar a partir dela, sem nova busca de catálogo:

```sh
/tmp/bateia idea insights expand \
  --input /tmp/descoberta-multifonte.json \
  --focus https://github.com/org/repo \
  --output /tmp/expansao.json
```

Substitua o foco por uma referência existente na memória. Na próxima chamada, use a saída anterior como `--input`; o foco é herdado. Cada chamada realiza um salto limitado. Fronteira esgotada no foco não significa que todas as abordagens possíveis foram exploradas. Veja o [contrato de vizinhanças](../contratos/exploracao-de-vizinhancas-v1.md).

## Explorar material coletado

Se já existe uma lista JSON de bundles emitida por `idea evidence collect`, o passo é offline:

```sh
/tmp/bateia idea insights explore \
  --question 'How can corpus evidence distinguish retrieval relevance from verified behavior?' \
  --bundles /tmp/bundles.json \
  --familiar 'BM25' --familiar 'commit pinning' \
  --output /tmp/exploracao.json
```

O Bateia verifica vínculos com os bytes fornecidos e seleciona passagens. Entregue à IA a pergunta, `cards`, `tasks`, `ai_instructions`, `gaps` e `limitations`. Peça a ela para distinguir observação, interpretação e hipótese e citar os cartões usados. Explore não autentica por si só a origem dos bundles, não chama um modelo e não executa os projetos lidos.

Para experimentar sem coleta nova, substitua `/tmp/bundles.json` por `lab/bancada/insights/0136/exploration-bundles.json`. É um corpus histórico conhecido, com incompletudes documentadas, e não uma investigação atual da rede.

## Atualizar a exploração depois de coletar

Ao selecionar novas fontes úteis, faça a coleta já com a pergunta:

```sh
/tmp/bateia idea evidence collect \
  --plan /tmp/plano.json \
  --question 'What changes could address the operating constraints?' \
  --max-passages 16 \
  --output /tmp/coleta-explorada.json
```

Este modo devolve um objeto com `bundles` e `exploration`, com revisão de alternativas ativa. Sem `--question`, a saída continua sendo a lista histórica de bundles. Identidades sem commit imutável ficam em `unexplored_repositories`; falhas não viram leitura. O plano continua escolhendo fontes e alvos explicitamente; o comando não faz uma busca adicional nem chama IA.

Para bundles já existentes, acrescente `--review-alternatives` ao comando `explore`. O modo conserva os cartões iniciais e preenche vagas com até duas passagens adicionais não sobrepostas por arquivo, sob o mesmo teto global. As tarefas pedem comparar decisões dentro da mesma fonte e registrar opções consideradas, descartes justificados e lacunas. Leia os documentos completos quando as passagens não bastarem. A revisão não certifica que todas as alternativas foram encontradas; direções de pesquisa permanecem planos até serem executadas.

## Investigar princípios de algoritmos e decisões

Use `--algorithm-ideas` em `discover`, `explore` ou `evidence collect --question` para preparar a investigação de princípios, passos/invariantes, condições e decisões. Exemplo:

```sh
/tmp/bateia idea insights discover \
  --question 'code search index performance correctness' \
  --algorithm-ideas \
  --output /tmp/fontes-algoritmos.json
```

O modo acrescenta tarefas e ativa a revisão com passagens adicionais. Leia a fonte e o alvo: uma ideia pode já existir, aplicar-se apenas a outro caminho ou não ter evidência suficiente de transferência. A seleção de trechos continua lexical e o agente faz a interpretação.

Depois de formular as hipóteses, registre-as com:

```sh
/tmp/bateia idea insights formulate \
  --input /tmp/ideias-com-evidencias.json \
  --output /tmp/ideias-conferidas.json
```

O pedido contém `target` (bundle do alvo), `sources` (bundles das fontes) e `ideas`. Cada ideia exige princípio, passos, evidências da fonte e do alvo, condições/falhas, decisão atual/proposta, benefício/custo e observável/critério de rejeição. Citações precisam conferir com identidade, commit, path, hash, linhas e literal dos bundles. `target_relation` registra ALREADY_PRESENT, DIFFERENT_APPROACH ou NOT_ESTABLISHED como declaração do agente. O relatório mantém interpretação e relação com o alvo como DECLARED_NOT_REASSESSED e efeito UNVERIFIED. Aprovar o registro confere os vínculos; não certifica o algoritmo, sua novidade ou benefício.

## Transformar o contexto em propostas

Para cada ideia, registre problema concreto, fonte e trecho, mecanismo observado, diferença em relação ao alvo, condições de aplicação e experimento que poderia rejeitar a proposta. Confira se o alvo já oferece a capacidade antes de sugeri-la como nova. O [caso XERJ](../../lab/bancada/insights/xerj-2026-11-08/README.md) aplica esse procedimento.

`analyze` e `compare` atendem outra necessidade: organizar avaliações e observações fornecidas num contrato específico, com catálogo limitado. Não são um comando geral que interpreta qualquer repositório automaticamente. `idea recommend` acrescenta políticas e uma decisão de reúso. Consulte esses fluxos na [referência de comandos](referencia-comandos.md).

## Guardar e retomar

Resultados temporários ficam em `/tmp` ou numa pasta local da investigação. Uma evidência que sustenta uma conclusão preservada pertence a `lab/bancada`, com origem, versão, comandos e limites. Contratos e sínteses declarativas ficam em L0; não coloque scripts ou saídas brutas nessa camada. Investigar um projeto público não publica o Bateia nem envia propostas aos seus responsáveis.
