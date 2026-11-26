# Delta futuro do despacho existente

Contrato normativo: [O1–O7](../../../../aprofundamento-dirigido-offline-v1.md); [schema declarativo](../../../../../../lab/bancada/insights/directed-context-offline-spec/schema.json). Estado: proposto, sem implementação.

**Destino ao materializar:** acrescentar seção versionada ao prompt proprietário `00_nucleo/prompts/02_shell/cli/idea_insights.md`, antes de mudar `02_shell/cli/idea_insights.go`. Não substituir seu texto histórico. Este arquivo é somente o delta proposto, sem edição do original.

Reconhecer `deepen` no despacho offline de idea insights e encaminhar os argumentos ao adaptador dedicado. Nenhuma regra nova de domínio, leitura de source por path, construção de provider ou runtime. Manter a ordem e comportamento de todos os ramos existentes; não alterar schemas/defaults/hashes. O main já possui caminho offline geral para idea insights; só mudar wiring se uma dependência concreta realmente o exigir, com prompt próprio e teste de preservação.

Não anunciar o comando em documentação de capacidades disponíveis até implementado e verificado. Nenhuma extensão MCP ou orientação default de ExploreInsights nesta primeira fatia.
