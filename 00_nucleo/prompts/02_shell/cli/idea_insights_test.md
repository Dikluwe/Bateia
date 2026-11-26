# Contrato da CLI de insights

**Camada:** L2  
**Arquivo proprietário:** `02_shell/cli/idea_insights_test.go`  
**Contrato:** passo 0105

Verificar despacho público, stdout JSON ou arquivo atômico, rejeição sem saída/mutação para inputs inválidos, aliases de output e writers curtos. Fixtures de fontes congeladas sem chamadas de provedores ou runtime. Nenhum teste deve alterar saídas legadas ou goldens históricos.


## 0170 — Aprofundamento dirigido offline

# Testes do delta de despacho

Contrato normativo: [O1–O7](../../../contratos/aprofundamento-dirigido-offline-v1.md); [schema declarativo](../../../../lab/bancada/insights/directed-context-offline-spec/schema.json). Estado: proposto, sem implementação.

**Destino ao materializar:** acrescentar seção ao prompt `00_nucleo/prompts/02_shell/cli/idea_insights_test.md` e testes consumidores de `idea_insights_test.go`, sem reescrever expectativas históricas.

Pelo entrypoint público, conferir que deepen chega ao novo adaptador, recebe flags intactas e usa host configurado, sem carregar .env, vocabulário, caches ou clientes online. Guardar mensagens/ordem/saídas dos demais subcomandos com seus testes existentes. API sem transporte/configuração não inventa fallback de IO. Se o wiring precisar mudar, testar o despacho do executável real antes de inicializar providers; se não mudar, não criar refatoração artificial para atender esta proposta.

Conferir segredo/JSON inválido no caminho público e que respostas parciais preservam os dados do domínio, sem marcar hipóteses como suportadas. Não registrar IDs ou recibos novos como se fossem emitidos por commits anteriores. Consumir ADI-T18/T20 e O1/O6.


## 0171 — Revisão dirigida offline

Encaminhar review ao adaptador dedicado antes do parser legado. Somente modo explícito e um passo por operação; ReviewAlternatives/AlgorithmIdeas não autorizam recuperação automaticamente. Preservar todos os outros ramos, mensagens, flags, IDs e bytes. Testar despacho público e ausência de fallback de provider/runtime.
