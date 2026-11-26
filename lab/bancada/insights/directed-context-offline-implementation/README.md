# Primeira fatia offline — materialização 0170

Implementa o [contrato ex-ante](../../../../00_nucleo/contratos/aprofundamento-dirigido-offline-v1.md) confirmado pelo usuário e o [passo0170](../../../../00_nucleo/passos/0170-materializar-aprofundamento-dirigido-offline.md). A proposta, o schema e os pilotos anteriores permanecem intactos. Prompts proprietários foram publicados antes do Go.

## Uso e fronteira

`bateia idea insights deepen --input pedido.json` recebe fontes congeladas no JSON e publica relatório em stdout. Exemplos completos estão em [01-start-request.json](01-start-request.json) e [02-read-request.json](02-read-request.json). Não há --output, aquisição de fontes, busca, modelo, resolução de imports ou execução de código. O commit da fonte é declarado e o hash confere bytes; o selo verifica consistência, sem autenticar autoria de um histórico fornecido.

L1 expõe DeepenInsightContext, codec C1 próprio e LocateGoContext. L2 recebe o arquivo pelo host existente, valida transporte estrito e publica stdout limitado/protegido contra segredos configurados e short writes. O despacho offline existente de L4 é reutilizado; L3/L4, ExploreInsights, ReviewAlternatives, runtime e hashes legados não mudam.

As operações start/read/extend preservam seed e prefixo de rodadas, IDs externos e bytes exatos; trechos não se sobrepõem. O orçamento adicional não reseta os tetos acumulados. Go usa AST/posições físicas, homônimos são ambíguos e o limite de candidatos afeta só o diagnóstico. A política entrega lacunas inteiras, sem ranking lexical ou subdivisão automática. Unidades grandes podem ficar localizadas com zero payload; o agente pede range menor. NO_NEW_CONTEXT consome rodada; um frame que não cabe devolve o contexto anterior intacto.

## Verificação e replay

Os testes novos cobrem C1 literal, transporte/UTF-8/surrogates/profundidade, limites inclusivos/+1, fontes/seletores, AST físico/receivers/cancelamento, seed 14→17, anchors, omissões e sobreposição, expansão, integridade, trabalho e tamanho de contexto, limites de sessão, no-op e CLI pública/segredos/short write. Testes L1 são inline, sem I/O ou import do Lab.

`python3 lab/bancada/insights/directed-context-offline-implementation/replay.py /tmp/bateia-directed-offline` usa `git show` do HEAD imutável para congelar dois arquivos do próprio Bateia; não lê fontes do workspace sujo como se fossem daquele commit. Perguntas são em inglês. O script é Lab e não integra o produto.

No replay, o primeiro pedido localiza CollectInsightEvidence e ExploreInsights, entregando 2.546 bytes e deixando a segunda unidade parcial. A continuação pede somente o ramo ReviewAlternatives, com limite adicional de 2.048 bytes, e entrega 1.737 bytes preservando a rodada anterior. Esse contexto basta para a pergunta estreita sobre atribuição e ramo consumidor. ExploreInsights permanece parcialmente coberto; COMPLETED descreve os alvos da rodada, sem declarar resposta semanticamente suficiente ou efeito verificado. Consultar [replay-summary.json](replay-summary.json).

`before.json` registra o estado inicial desta materialização. `preservation.json` distingue os arquivos autorizados a mudar dos registros antigos preservados; `verification.json` registra checks finais e `manifest.json` os hashes dos arquivos novos/modificados (exceto o próprio manifesto). Logs completos de verificação ficam no diretório /tmp indicado pelo registro. As fixtures Git da suíte recebem assinatura desativada somente no processo do runner; a configuração do usuário não é alterada. Gates selados não são promovidos.
