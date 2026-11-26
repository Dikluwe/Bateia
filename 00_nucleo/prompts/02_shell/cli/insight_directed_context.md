# CLI offline/stdout — intenção nova, L2

Contrato normativo: [O1–O7](../../../contratos/aprofundamento-dirigido-offline-v1.md); [schema declarativo](../../../../lab/bancada/insights/directed-context-offline-spec/schema.json). Estado: intenção publicada antes da materialização, passo 0170.

**Arquivo proprietário:** `00_nucleo/prompts/02_shell/cli/insight_directed_context.md` → `02_shell/cli/insight_directed_context.go`. Receber `deepen --input pedido.json`, conforme O1–O3/O6. --input é escalar obrigatório e único; recusar posicionais/flags desconhecidas/repetidas. Sem --output, busca, cache, .env, provider, modelo ou novo tool MCP.

Ler pelo host de arquivos já injetado, com teto do request antes de parse; validar UTF-8 original e JSON estrito, duplicatas/valores extras/profundidade/surrogates antes que decoder substitua bytes. Não alargar helpers de intake de outros comandos. Adaptar DTO e delegar a regra ao caso de uso puro; não calcular scopes, IDs, budgets ou suficiência na casca.

Publicar report válido em stdout usando política de serialização/rejeição de segredos existente, com teto próprio O3, LF final e erro de short write. Sem arquivo de saída, não atribuir ao writer legado garantia de no-clobber. Nenhum log de source/content, headers, tokens ou erros externos. Erro de admissão/cancelamento não publica relatório útil; resultado diagnóstico PARTIAL/LIMIT_REACHED válido é JSON com sucesso de transporte, não falha de negócio promovida. Mensagens seguras em stderr pelo chamador.

Receber configuração apenas no startup existente; não construir adaptador L3 ou fallback de IO. Arrays/null e ordem são projeções fiéis; não remover histórico para serializar. Se surgir efeito novo, contratar fora desta fatia, sem colocá-lo em L2.
