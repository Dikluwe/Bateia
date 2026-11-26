# ReviewAlternatives — ciclo dirigido para o normalizador

2026-11-16. **Resultado:** a lacuna de normalizeInsightExploration foi resolvida com DUAS chamadas e **2.552 de 4.096 bytes adicionais**, preservando o histórico integral. Nenhuma implementação nova no produto ou nos prompts ativos. Este é um ensaio guiado no Lab, com a CLI offline existente, não um agente autônomo de revisão implementado.

[Protocolo anterior à execução](../../../../00_nucleo/experimentos/ensaiar-review-alternatives-normalizador-2026-11-16.md), [plano](plan.json), [runner](run.py), [fingerprints ex-ante](exante-sha256.json), [medição](measurement.json).

## Como a lacuna foi reconhecida

O ponto de partida é exatamente o Context de [02-read-report.json](../directed-context-offline-implementation/02-read-report.json), com duas rodadas, dois trechos e 4.283 bytes. Nenhum seed foi reconstruído. O source foi reutilizado do pedido antigo, conferido contra os blobs do commit fa5edcfaebd176aee8ce03eecff5244567c08969; root question, repositório, manifesto, fontes e session_limits permaneceram iguais.

O trecho integral de CollectInsightEvidence já mostra a atribuição de ReviewAlternatives e a chamada `request, err := normalizeInsightExploration(request)`. O trecho de ExploreInsights mostra o ramo consumidor 104–117. Nenhum deles entrega a definição do normalizador. A afirmação pendente é: quais condições visíveis de normalização ativam a revisão? A chamada já lida justifica pedir a definição, sem inferir seu conteúdo ou adivinhar linhas. A [avaliação inicial](assessment-00-gap.json) conserva o contexto-base e referências de suporte.

Esse recorte distingue três afirmações:

| Afirmação | Suporte inicial | Resultado |
| --- | --- | --- |
| A coleta coordenada força a revisão | CollectInsightEvidence 16–77 | Já suportada antes do ciclo |
| O ramo de revisão acrescenta tarefas e instruções | ExploreInsights 104–117 | Já suportada antes do ciclo |
| A normalização possui uma condição que ativa revisão | Definição não entregue | Exigiu aprofundamento |

O caso já era conhecido na discussão; a identificação e o julgamento são do mesmo agente que fez a curadoria. Não é descoberta cega, holdout ou prova de suficiência automática.

## As duas chamadas efetivas

| Chamada | Operação/alvo | Teto da chamada | Bytes novos | Estado e decisão externa |
| --- | --- | ---: | ---: | --- |
| [1](call-01-request.json) | extend por arquivo/símbolo normalizeInsightExploration, receiver null | 2.048 | 0 | PARTIAL/ADDITIONAL_BYTE_LIMIT; NEED_CONTEXT |
| [2](call-02-request.json) | read do scope_id devolvido, sem fornecer linhas | 4.096 de saldo | 2.552 | COMPLETED; SUFFICIENT_LOCAL_GAP |

A [primeira resposta](call-01-report.json) localiza a função em 137–196, mas sua lacuna inteira não cabe nos 2KiB. Não houve recorte lexical ou seleção oculta do if. Localização e conteúdo entregue continuam distintos. A [avaliação após essa chamada](call-01-assessment.json) mantém a afirmação pendente; a rodada de delta zero fica no histórico.

A segunda chamada foi prevista antes da execução: usa o saldo de payload efetivamente não consumido, até o máximo total de4KiB. Como a primeira entregou zero, ainda havia4.096bytes. O usuário fixou duas chamadas/4KiB totais; não se aplicou um teto individual fixo de2KiB à segunda chamada. Nenhum limite da sessão offline foi alterado. O [relatório final](call-02-report.json) acrescenta um único trecho de2.552bytes, a definição inteira do normalizador, sem recuperar outras funções.

O critério local foi atendido. O ciclo termina com duas chamadas usadas e1.544bytes não consumidos. Esse saldo não autoriza uma terceira chamada. Se a última resposta ainda fosse insuficiente, o protocolo mandaria parar incompleto, preservando a lacuna; não executamos sessão adicional de controle para contornar o limite de chamadas.

## O que agora basta afirmar

O trecho novo dex_f5557ea38eb2a3958a1759007ead7fc85069f5cc68991f1e06956b8687b8c600 cobre137–196. Dentro dele,141–143 mostram a condição:

> if request.AlgorithmIdeas {
>     request.ReviewAlternatives = true
> }

A função ainda executa validações posteriores e pode retornar erro. Portanto, para um pedido aceito, AlgorithmIdeas ativa ReviewAlternatives durante a normalização; o normalizador não exige que o chamador tenha enviado ReviewAlternatives=true. Isso complementa a atribuição explícita da coleta já entregue e o ramo de tarefas/instruções já lido. As referências estão na [avaliação final](call-02-assessment.json), ligada à avaliação anterior e ao Context exato usado.

**Basta para a lacuna local do normalizador.** O scope de ExploreInsights continua parcial, com omissões20–103 e118–135. Não há inventário exaustivo de todas as entradas, comprovação da ligação do caminho direto de ExploreInsights em regiões não entregues, teste de ganho de qualidade ou efeito dinâmico verificado. A granularidade deste ensaio continua sendo função inteira; resolver uma condição curta custou a entrega de2.552bytes, sem demonstrar seleção semântica mínima.

## Preservação e orçamento

O estado final possui quatro rodadas/três trechos/6.835bytes: as duas rodadas e dois trechos antigos de4.283bytes, mais a rodada de localização sem payload e a leitura nova de2.552bytes. IDs, bytes, ordem e prefixos originais permaneceram idênticos. Não houve cobrança de payload antigo como novo.

Cada pedido ainda validou14.977bytes de fonte e parseou os mesmos14.977bytes, com1.793nós AST, dentro dos tetos separados de65.536bytes/10.000nós por chamada. O orçamento de4KiB mede payload novo; não mede todo I/O, parsing, tokens, latência ou dinheiro.

Os relatórios nativos permanecem semantic_state=NOT_ASSESSED e effect_state=UNVERIFIED. As avaliações externas são apenas registros do ensaio no Lab, não um schema produtivo de revisão.

## Verificação e limites

O auditor independente do ensaio de checkpoint/fila foi importado sem executar seus casos ou escrever no diretório antigo. Confere schema, fontes, hashes C1, IDs, prefixos, faixas/literais, não sobreposição, cobertura e contabilidade. Os fingerprints do runner, protocolo, plano, auditor, schema, contexto antigo e binário foram congelados antes da primeira chamada e permanecem iguais. A saída é exclusiva, sem sobrescrita de registros.

verification.json registra o gate canônico e verificações técnicas; preservation.json confere todos os arquivos preexistentes; manifest.json identifica apenas esta entrega nova. Nenhum estudo anterior, prompt ativo, arquivo Go ou registro histórico é alterado. Gates selados não são promovidos; sem commit/push ou próxima implementação. Não reexecutar o runner nesta entrega: as duas chamadas de recuperação já foram consumidas.
