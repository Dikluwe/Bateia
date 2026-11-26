# ADR-0023 — Aprofundamento dirigido offline

**Estado: PROPOSTO, não materializado.** Data: 2026-11-16. Pai governante: Tekt A0 / investigação A1-INV. Relacionados: ADR-0008, ADR-0012, contrato de produto e [especificação offline proposta](../contratos/aprofundamento-dirigido-offline-v1.md).

## Contexto

Os ensaios locais preservados mostraram localização Go por nome, perda de evidência em recortes grandes, recuperação incremental útil e necessidade de separar completude de função de suficiência da pergunta. Não mediram ganho geral de investigação. Reaplicar ExploreInsights pode substituir contexto; alterar ReviewAlternatives silenciosamente quebraria seus contratos/hashes. O extrator Go existente oferece linha inicial, não contrato completo de unidades/continuação.

## Decisão proposta

Criar API pura e versionada para fontes congeladas, com identidade própria, seed explícito de contexto fornecido, ledger incremental e tetos finitos. Localizar funções/métodos com AST Go e posições físicas; ler lacunas inteiras, sem modelo/ranking semântico ou seguimento de chamadas. Escopo só cresce por pedido explícito. Preservar contextos/IDs/bytes anteriores; separar fonte examinada de texto novo e completude de suficiência.

O formato público novo terá schema e codec próprios, sem mudar helpers de identidade ou formatos legados. A primeira exposição CLI proposta usa --input e stdout protegido; não presumir que o writer de trace que substitui arquivos oferece criação histórica exclusiva. Não introduzir aquisição online, novo runtime, tool MCP ou integração externa nesta fatia.

## Alternativas e consequências

Modificar o seletor histórico confundiria exploração com continuação e exigiria migração de contratos. Reutilizar a coleta coordenada forçaria ReviewAlternatives. Importar relatórios antigos por mudança de schema/hash apagaria a diferença de origem. A proposta exige entrada/validação própria, mas mantém essas capacidades intactas e permite regressões independentes.

A política de lacunas inteiras pode retornar zero bytes numa unidade grande; esse limite é intencional para o recorte inicial, sem prometer que a pergunta foi resolvida. Formatos, limites e canonicalização são propostas ex-ante revisáveis ANTES de materializar. Uma API pública exigirá confirmação deste ADR no passo de implementação, testes de fronteira e preservação dos consumidores antigos. Nenhum código ou prompt proprietário é alterado por este ADR.
