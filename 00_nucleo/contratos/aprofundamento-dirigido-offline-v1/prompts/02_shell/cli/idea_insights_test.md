# Testes do delta de despacho

Contrato normativo: [O1–O7](../../../../aprofundamento-dirigido-offline-v1.md); [schema declarativo](../../../../../../lab/bancada/insights/directed-context-offline-spec/schema.json). Estado: proposto, sem implementação.

**Destino ao materializar:** acrescentar seção ao prompt `00_nucleo/prompts/02_shell/cli/idea_insights_test.md` e testes consumidores de `idea_insights_test.go`, sem reescrever expectativas históricas.

Pelo entrypoint público, conferir que deepen chega ao novo adaptador, recebe flags intactas e usa host configurado, sem carregar .env, vocabulário, caches ou clientes online. Guardar mensagens/ordem/saídas dos demais subcomandos com seus testes existentes. API sem transporte/configuração não inventa fallback de IO. Se o wiring precisar mudar, testar o despacho do executável real antes de inicializar providers; se não mudar, não criar refatoração artificial para atender esta proposta.

Conferir segredo/JSON inválido no caminho público e que respostas parciais preservam os dados do domínio, sem marcar hipóteses como suportadas. Não registrar IDs ou recibos novos como se fossem emitidos por commits anteriores. Consumir ADI-T18/T20 e O1/O6.
