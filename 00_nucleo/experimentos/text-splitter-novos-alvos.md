# Avaliação prospectiva de novos alvos do text-splitter

Intenção declarativa de bancada, sem mudança produtiva ou nova materialização Go. Harness Python no Lab text-splitter-new-targets, consumidor dos pilotos anteriores. Não editar código, rótulos, resultados, fontes ou hashes dos pilotos anteriores. Sem promoção produtiva, commits ou publicação implícitos. Toda compilação/cache/log/resultado intermediário/mutante em diretório exclusivo /dev/shm, removido ao concluir. Persistir somente código, testes, alvos congelados como dados do avaliador e medição concisa em novo README, sem JSON de execução, recibos ou manifestos de hashes.

## Papéis Tekt e congelamento

A implementa somente evaluate_new_targets.py, sem acesso aos novos alvos ou testes B antes de terminar. B escreve somente targets.py e test_new_targets.py, a partir desta mesma especificação e do mesmo snapshot inicial, sem consultar código/raciocínio A e sem executar baseline ou candidatos. B deve terminar e congelar os 24 novos pares pergunta/alvo antes da primeira execução de qualquer braço. C integra e executa, sem ajustar política, alvos ou perguntas após observar saídas. Corrigir somente falhas de implementação contra este contrato; testes não se adaptam a resultados de recuperação.

São alvos inéditos nos dois corpora existentes, não repositórios inéditos nem independência de corpus. Usar os bundles históricos 0136 e xerj-2026-11-08 completos em cada pergunta. Reter documentação da dependência desta amostra manual e conhecida: sem alegação de holdout independente de repositório, novidade semântica, significância ou generalização.

## Braços fixos

Expor ARMS como dict em evaluate_new_targets.py, exatamente:

- current_windows: ('windows',8,'omit','diversity'). Equivalente à seleção real ExploreInsights; confirmar por baseline real em cada caso.
- splitter_overlap: ('splitter',8,'omit','diversity'). Suplemento de fronteiras da ablação anterior, não overlap nativo da biblioteca.
- splitter_lexical: ('splitter',0,'omit','lexical'). Alterar apenas ranking GLOBAL do braço splitter sem sobreposição; seleção local continua lexical original.

Reutilizar ablation.py e ponte Go de text-splitter-ablation inalterados, mesmas dependências semantic-text-splitter e tree-sitter fixadas no piloto original. max_passages8, familiaridade vazia, modos adicionais desligados, prefixo1024,16linhas/2048bytes por cartão, um vencedor por arquivo. Resgate desligado em todos os braços. Não ajustar callback, gramáticas, limites, políticas ou alvos para melhorar resultados.

## Alvos B: targets.py

Expor LABELS como lista de 24 dicts, cada um com id,corpus,bundle,path,start_line,end_line,question,anchor,stratum. Exatamente12alvos por corpus, exatamente16de código e8de documentação no total, ao menos3de cada estrato por corpus. Perguntas claras e naturais sobre mecanismo/comportamento da fonte; não repetir a pergunta anterior ou formar consulta artificial só com tokens do alvo. Um alvo curto e suficiente por pergunta, inteiro <=16linhas/2048bytes no prefixo1024. Não escolher trivialmente uma palavra isolada. Âncora literal independente da saída dos candidatos. Preferir arquivos nunca usados como alvo anteriormente e distribuir fontes/arquivos, com >=12identidades repo@commit/path distintas. Restringir a itens legíveis conforme o piloto.

Novidade: ID, pergunta normalizada e anchor não podem repetir os 14 antigos; proibir sobreposição de intervalo com alvo anterior no mesmo repo@commit/path; proibir duplicação ou sobreposição entre os novos alvos de mesma identidade. Não usar o mesmo alvo com pergunta parafraseada. Os arquivos/corpora continuam conhecidos e isso deve ser explícito.

Expor cases(repo_root) e validate(cases). cases lê fontes históricas, verifica anchor literal, hash integral e imutabilidade via pedido produtivo depois, e retorna lista de dicts {id,corpus,stratum,request,targets}. targets contém UM dict {repository,commit,path,start_line,end_line}. request é o InsightExplorationRequest schema1 com corpus completo e as opções fixas acima. validate deve verificar quota/estratos/novidade/identidade, dados da pergunta/âncora e limites contra as fontes, inclusive IDs/perguntas duplicados, overlap antigo/novo, alvo ausente, conteúdo/anchor alterado. Falha interrompe antes de executar qualquer candidato. Ausência ou corrupção de fonte não vira sucesso nem cobertura zero silenciosa. Pode carregar os rótulos antigos para checar novidade; nunca modificá-los. validate retorna None ou lança ValueError.

## Runner A: evaluate_new_targets.py

Expor evaluate_cases(cases,bridge_path), evaluate(repo_root,bridge_path), summarize(rows) e CLI --repo-root --bridge --output. evaluate_cases valida via targets.validate ANTES de qualquer chamada ao bridge; não altera cases. evaluate usa targets.cases(repo_root). Nenhum import deve executar candidatos ou escrever artefatos.

Reutilizar funções measure_arm/trace_target/selection e métricas OLD da ablação anterior, sem alterar seu código. Para cada caso, baseline real mais três braços fixos; conferir equivalência current_windows com baseline real ignorando apenas ID/method experimentais. Inspecionar todos os estágios all_cards/local_cards/global_order/cards com verificação de integridade da ablação, caps e invariantes. Falhas de admissão, integridade, execução de braço ou equivalência interrompem sem publicar resultado parcial/JSON de sucesso. CLI não pode sobrescrever fonte/pedido ou arquivos existentes; output só pode ser novo arquivo e só depois de avaliar tudo com sucesso.

rows são cases de resultado com id,corpus,stratum,arms; cada arms[nome] tem final,all_cards,local_cards,global_order (dicionários de métricas), diagnostics, trace (lista com um rastreio do alvo), e diversity={repositories:int,kinds:int} contados nos cartões finais. Incluir baseline (métricas produtivas) na linha. Traces contêm candidatos que contêm alvo, score, vencedor local, posições global/final e etapa inicial de perda, conforme API anterior. Fonte e hash integrais, trechos e localizadores permanecem literais.

summarize(rows) retorna dict com status='measured',cases=rows,groups (keys all,corpus:<nome>,stratum:<nome>); cada groups[group][arm] inclui final,all_cards,local_cards,global_order agregados pelas métricas antigas, diversity={repository_total,kind_total,responses,repository_mean,kind_mean}. Não somar linhas omitidas repetidas por pergunta como se fossem fonte única.

pairs é dict para os dois candidatos, cada um com wins,losses,ties (LISTAS de IDs únicos segundo targets_covered final frente às janelas), targets_delta:int,excerpt_bytes_delta:int. Grupos e pares devem usar exatamente as mesmas linhas válidas e alvos; nenhum caso excluído por resultado. Critério ex-ante advisory[arm] em 'extend_pilot' somente se cobertura final estritamente maior que baseline, integridade100% em todos os cartões e etapas, cortes AST finais conhecidos e não piores que baseline, e bytes finais<=110% do baseline. Caso contrário 'keep_current'; campos sem denominador são Unknown e não satisfazem critério. Critério autoriza apenas investigação futura, nunca promoção produtiva. Sem score composto. summarize([]) deve falhar em vez de produzir conclusão perfeita. Incluir limitations com os limites de amostra/corpus conhecido, bytes≠tokens, suplemento≠overlap nativo, e ausência de validação semântica ou generalização.

## Verificação

Testes B cobrem quotas/novidade/identidades/âncoras e imutabilidade dos24alvos sem execução de candidatos; rejeição de fontes/labels corrompidos, overlap antigo/novo, duplicatas, caps; runner braços fixos e validação antecipada; metadados por caso, integridade, equivalência baseline, falha sem publicação parcial; agregados/pares/decisão com ganho/perda/empate e métricas Unknown, diversidade e rastreios; CLI não sobrescreve arquivos. Sintéticos/mocks podem exercitar runner sem acesso ao código A. C executa novos testes, pilotos anteriores, mutações funcionais dirigidas e make verify com V0–V27 ativas. Inventário histórico em RAM deve confirmar que arquivos anteriores, inclusive pilotos e rótulos, continuam byte a byte iguais.

Seams públicos para testes independentes do runner: TARGETS aponta módulo targets.py; ABLATION aponta ablation.py anterior; METRICS aponta evaluate_ablation.py anterior. Importar esses módulos não executa candidatos. evaluate_cases deve usar TARGETS.validate, METRICS.bridge (baseline), ABLATION.run_arm e METRICS.measure_arm/trace_target/selection, permitindo mocks dessas fronteiras sem conhecer a implementação nova.
