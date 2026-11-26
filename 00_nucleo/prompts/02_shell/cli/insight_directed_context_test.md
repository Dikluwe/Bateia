# Testes de transporte do aprofundamento

Contrato normativo: [O1–O7](../../../contratos/aprofundamento-dirigido-offline-v1.md); [schema declarativo](../../../../lab/bancada/insights/directed-context-offline-spec/schema.json). Estado: intenção publicada antes da materialização, passo 0170.

**Arquivo proprietário:** `00_nucleo/prompts/02_shell/cli/insight_directed_context_test.md` → `02_shell/cli/insight_directed_context_test.go`. Usar host/leituras/saída controlados ou composição externa de teste já adotada; nenhum adaptador concreto importado pelo código produtivo L2.

Conferir --input obrigatório/único, desconhecidas/posicionais, --output recusado e validação antes da leitura quando parse inválido. Request no teto serializado e teto+1; profundidade máxima e excesso; UTF-8 inválido bruto, surrogate isolado, U+FFFD válido, campos duplicados/desconhecidos e segundo valor JSON. Tamanho em bytes, não caracteres. Erro não publica stdout útil nem altera entrada.

Um pedido válido deve produzir valores iguais ao caso de uso, incluindo histórico/IDs/custos/omissões e estados. PARTIAL ou LIMIT_REACHED não viram erro de JSON; não chamar ausência de símbolo de inexistência global. Conferir limite de report, segredo em trecho/campo de metadata antes da primeira escrita e io.ErrShortWrite. stdout não é armazenamento transacional; não prometer desfazer um short write.

Nenhum writer de arquivo ou leitura de .env/provider/modelo no caminho. Teste com esses efeitos instrumentados deve registrar zero chamadas. Não criar golden a partir da própria implementação; usar contexto esperado manualmente/oráculo revisado. Contratos antigos de analyze/compare/explore/formulate/discover/expand permanecem iguais. ADI-T18/T20 e O6.
