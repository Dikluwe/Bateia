# Continuação dos casos pendentes — checkpoint e fila

2026-11-16, regime Lab. Novo estudo `lab/bancada/insights/directed-continuation-pending`. Preservar todos os arquivos e resultados anteriores; sem alteração de produto, schemas, prompts antigos, commit/push ou integração. Um agente faz código e julgamento, sem independência de autoria.

## Entrada e orçamento ex-ante

Partir das rodadas principais congeladas de `directed-continuation-transfer/measurement.json`. Checkpoint: contexto acumulado 2144bytes/11trechos; fila: Cancel integral, 326bytes/1trecho. Não regenerar contextos iniciais ou reduzir o histórico para caber no auditor antigo, que admitia só oito trechos iniciais. Escrever admissão/auditoria de contexto acumulado com recibo explícito, hashes, linhas, literais e omissões recalculados. Tetos: até12trechos iniciais, até4novos, acumulado até16trechos/6144bytes, até2048bytes adicionais POR CASO, uma rodada, um arquivo até256KiB. Bytes de trechos não são tokens nem todo trabalho de leitura/integridade.

Pedidos em inglês de requests.json congelados antes de implementar/executar. Checkpoint: somente omissões após a chamada ao leitor já entregue, em ordem crescente, intervalos inteiros que caibam no saldo, até4; não preencher intervalos anteriores silenciosamente. Fila: extensão explícita para símbolos Reserve e worker, nessa ordem, mesmo arquivo/snapshot de Cancel, compartilhando2048bytes. Usar o localizador Go do piloto original, sem editá-lo, com nomes exatos. Admitir apenas definição inteira COMPLETE que caiba no saldo; não tomar recorte parcial como símbolo completo ou ampliar automaticamente. Ambiguidade/ausência/falta de saldo encerram com resultado explícito; preservar progresso anterior.

A extensão pode adicionar scopes de definições, mantendo os trechos de Cancel como prefixo imutável. Não alterar os registros anteriores para fingir que o novo escopo já era admitido. Relatar scopes antes/depois e chamadas de localização. Budget só cobra bytes novos; sobreposição não pode ser entregue/cobrada duas vezes. Não seguir outras chamadas ou outros arquivos. Localizador não recebe rótulos da resposta.

## Verificações e julgamento

Controles: recibo/fonte divergente recusados; prefixo preservado; orçamento adicional e acumulado; literais/omissões exatos; admissão de11trechos anteriores (sem descartar histórico); bloqueio de duplicatas/sobreposição; extensão de escopo explícita; definição que não cabe não é publicada parcialmente; contador falso/escopo falso/trecho adulterado recusados; after não resolve omissão anterior indevidamente. Controles do localizador anterior já cobrem nomes ambíguos e ausentes. Não alegar nova validação dinâmica se só houve leitura.

Após selecionar, conferir os rótulos históricos pela união de linhas. Julgamento do agente distingue pergunta local e ampla: recuperar os erros após reader não demonstra automaticamente a filtragem dos artefatos antes da chamada. Se ainda faltar algo, parar e explicitar. Na fila, relacionar contagem de states em Reserve, marcação em Cancel e remoção em worker; isso permite interpretar o desenho, mas testes concorrentes têm alcance próprio. Executar os testes existentes pertinentes com -count=1 e relatar o que realmente assertam; não apresentar observação de cancelamento como teste de término síncrono ou medição de latência.

Nenhum ajuste de política/ordem/limites depois dos resultados. Congelar fingerprints antes da primeira execução. Registros novos, gate canônico, inventário final e links. Gates selados e estudos antigos não são reexecutados nem promovidos pela suíte raiz.
