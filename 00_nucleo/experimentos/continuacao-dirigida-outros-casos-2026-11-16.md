# Transferência da continuação dirigida — ensaio Lab

2026-11-16. Novo estudo em `lab/bancada/insights/directed-continuation-transfer`, sem alterar produto, prompts existentes ou estudos anteriores. Preservar inventário inicial e hashes. Reutilizar o localizador Go e auditores anteriores por leitura. Sem rede, commit/push ou nova integração. Um agente faz curadoria, implementação e julgamento; não é avaliação independente.

## Casos e momentos de congelamento

Três casos antigos: metadata-selection, comparison-state e neighborhood-frontier, com o contexto symbol/2048 já congelado no piloto dirigido. Não regenerar esses resultados. Dois recortes adicionais encontrados por pesquisa local no mapa/prompts/testes: checkpoint de evidência em L1 e cancelamento de fila em L3. Perguntas em inglês e rótulos de `new-cases.json` congelados antes de executar as novas seleções iniciais. Usar o localizador anterior symbol/1024, com termos obtidos pela CLI real de ExploreInsights para a mesma pergunta/arquivo/snapshot. Fonte e âncoras precisam coincidir com o HEAD do inventário antes de qualquer braço. Não alegar generalização ou descoberta cega: fontes lidas na curadoria, projeto conhecido.

Depois de obter os novos contextos iniciais, o agente pode lê-los para escrever pedidos dirigidos em inglês, congelados em requests.json ANTES de executar qualquer continuação. Essa adaptação ao material entregue é parte do método, não ajuste depois dos resultados da continuação. Rótulos não entram no seletor. Novos intervalos rotulados incluem comportamento fora do escopo Cancel: o julgamento deve reconhecer quando a pergunta exige Reserve/worker, em vez de supor que definição completa responde a toda pergunta.

## Orçamento e paradas

Para cada caso, uma continuação principal até2048bytes/quatro trechos; controle independente de512bytes para casos que pedem leitura. Contexto acumulado até6144bytes/12trechos; fonte única até256KiB; mesmo snapshot. Não encadear os dois braços ou aumentar teto silenciosamente. Nunca substituir trechos iniciais ou cobrá-los como novos. Bytes examinados e de contexto são separados; metadata/curadoria/testes não são tokens/custo medidos.

Pedido pode indicar parada pelo agente com motivo: evidência já suficiente para a dúvida local, necessidade de escopo diferente ou necessidade de experimento. Isso não é conclusão automática do binário. Nesses casos conservar contexto e retornar zero adicionais, sem executar aquisição de novos trechos. Fonte pode ser conferida por hash para validar recibo; registrar esse custo, mesmo sem trecho novo.

Para pedido de leitura, anchor é texto exato de linha já entregue, fornecido pelo agente; direção before/after. Só examinar omissões totalmente anteriores/posteriores ao anchor, ordenar por proximidade, aceitar intervalos inteiros que cabem no saldo, até4novos trechos. Mesma política de lacunas inteiras do ensaio anterior, generalizada apenas para anchor/direção parametrizados. Nenhuma divisão, sem busca de símbolos externos. Reportar candidatos que não cabem e omissões restantes. Anchor ausente, nenhuma lacuna no foco ou nenhum intervalo que caiba são paradas explícitas, sem fingir evidência suficiente. Se há adições mas lacuna persiste, encerrar a rodada e devolver pendência específica. Não fazer retuning ao observar misses.

## Admissão e avaliação

Validar recibo do resultado inicial, hash, literal, não sobreposição, escopo e omissões antes de selecionar; reutilizar auditor anterior para contadores/união/preservação. COMPLETE apenas se escopo integral; suficiência é julgamento atribuído ao agente. Controles anteriores19 mais controles novos de before/after, anchor só no material entregue, parada voluntária com zero cobrança, rejeição de direção inválida e sinalização de lacuna que não cabe. Auditor recalcula contagem e cobertura.

Medir cobertura pela união de linhas do mesmo snapshot, como no ensaio de continuação, sem substituir a métrica histórica de um cartão. Rótulos só são avaliados após seleção. Relatar separadamente três julgamentos: cobertura dos rótulos, resposta local sustentada e resposta completa à pergunta ampla. Evidência já suficiente deve parar sem gastar; definição integral pode exigir outro escopo; uma hipótese de comportamento executado não se resolve só com leitura. Rodar testes existentes pertinentes para conferir as partes pesquisadas, atribuindo a execução aos respectivos testes, sem declarar que isso valida a utilidade da recuperação.

Critério: observar em quais casos a política resolve ou não, preservando integridade e orçamento, sem meta de número de acertos. Mesmo todas as linhas cobertas não comprovam julgamento autônomo, custo reduzido, ausência global de capacidade ou ganho de produto. Gate canônico, links, fingerprints e preservação ao final; gates selados não reexecutados.
