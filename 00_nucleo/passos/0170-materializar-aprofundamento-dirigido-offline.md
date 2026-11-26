# 0170 — Materializar aprofundamento dirigido offline

Intenção ex-ante autorizada em 2026-11-16: implementar a primeira fatia do [contrato offline](../contratos/aprofundamento-dirigido-offline-v1.md) e do [ADR-0023](../ADR/ADR-0023-aprofundamento-dirigido-offline.md), sem alterar exploração, runtime ou registros históricos. A autorização do usuário confirma o ADR para esta materialização.

L1 possui DTOs/C1, localizador Go físico e caso de uso puro; L2 adapta entrada estrita e stdout protegido. Publicar os prompts de implementação/testes antes do código. Contexto preservado por seed e rodadas, orçamento adicional e acumulado explícitos, extensão de escopo sob pedido, sem decisão automática de suficiência. L3/L4 reutilizam host e despacho offline existentes.

Aceite: schema novo, localização por AST física, lacunas inteiras, continuidade sem perdas, erros de integridade/limites, diagnóstico e saída limitada. Executar testes novos e consumidores existentes, crystalline-lint, arquitetura, go test ./..., go vet ./..., build de ./04_wiring. Recibos e auditoria de preservação na [bancada própria](../../lab/bancada/insights/directed-context-offline-implementation/README.md); nenhum resultado bruto em L0.

## Materialização e resultado

DTOs/C1 próprios, localizador Go físico, continuidade pura e CLI --input/stdout foram materializados nos caminhos dos prompts. O despacho offline e o host existentes bastaram; não houve mudança em L3/L4, exploração, runtime ou hashes legados. A proposta/ADR e os pilotos anteriores permanecem como documentos ex-ante intactos.

A verificação canônica final passou em lint, arquitetura, go test ./..., go vet ./..., build e diff-check. A bancada contém a [verificação](../../lab/bancada/insights/directed-context-offline-implementation/verification.json), o [alcance da aceitação](../../lab/bancada/insights/directed-context-offline-implementation/acceptance.md) e a [auditoria de preservação](../../lab/bancada/insights/directed-context-offline-implementation/preservation.json). As sete edições em arquivos existentes foram revertidas apenas em memória e seus bytes originais conferidos pelo inventário; o workspace continua com as alterações locais.

No replay do próprio Bateia, 2.546 bytes iniciais e 1.737 bytes adicionais sob teto de 2.048 entregaram a atribuição e o ramo ReviewAlternatives, preservando o prefixo. A função maior continua parcialmente coberta; não há promoção de suficiência semântica, efeito verificado, utilidade geral ou gate selado. Nenhuma fatia seguinte foi iniciada.
