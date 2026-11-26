# 0171 — Materializar revisão dirigida offline

Intenção ex-ante autorizada em2026-11-16: implementar o [contrato RDI](../contratos/revisao-dirigida-v1.md) conforme a [especificação concreta](../contratos/revisao-dirigida-offline-v1.md), preservando código/comportamento legado e registros locais. L1 possui registro próprio, validação, projeção e um passo por operação; o agente fornece julgamento, L2 adapta CLI/stdout, host e fiação existentes preservados.

Antes do Go, publicar prompts novos de implementação/testes para domínio/usecase/CLI e delta de despacho. Não alterar ExploreInsights, normalizador, seleção inicial ou runtime. Validar RDI-T01–16 por observáveis mecânicos e declarar limites das avaliações semânticas. Comparar o fluxo dirigido com o aprofundamento puro em casos conhecidos e outras funções, com mesmo orçamento e fontes. Não anunciar ganho geral de qualidade sem evidência independente.

Executar gates canônicos, testes novos, consumidores antigos e auditoria SHA256 de todos os arquivos preexistentes; logs e resultados na [bancada](../../lab/bancada/insights/directed-review-implementation/README.md). Sem regravar recibos ou promover gates selados.

## Resultado da materialização

O comando review e seus DTOs/eventos/codec/instruções/validação foram materializados em arquivos próprios. Foram preservados os modos antigos, o aprofundamento puro e seus hashes. O chamador fornece avaliações; o núcleo verifica referências, continuidade e cotas, sem classificador semântico.

A comparação pareou cinco recuperações e encontrou relatórios/Contexts nativos idênticos. O normalizador foi resolvido em duas chamadas/2.552bytes adicionais; Commit/Release consumiram376/144bytes; ExtractGoSymbols consumiu1.455bytes e deixou uma chamada ociosa. Um probe de terceira lacuna foi bloqueado pelo registro antes de leitura; deepen aceita esse pedido fora da política de revisão por não possuir esse orçamento de ciclo. Não é defeito do contrato antigo.

O ganho demonstrado é mecânico: registro de avaliações, orçamento compartilhado e transições verificados pelo produto em vez do controle manual. Não foi demonstrada melhor seleção de conteúdo ou qualidade semântica; o extrator é o mesmo e julgamentos continuam atribuídos. Casos são guiados pelo mesmo autor, não holdout independente.

make verify passou em lint, arquitetura, testes raiz, vet, build e diff-check. O binário final repetiu38fixtures válidas com saídas idênticas à comparação. A [verificação](../../lab/bancada/insights/directed-review-implementation/verification.json) e a [auditoria](../../lab/bancada/insights/directed-review-implementation/preservation.json) conservam o alcance e a preservação dos7.270arquivos preexistentes, com sete edições autorizadas reversíveis em memória. Nenhum recibo antigo ou gate selado foi promovido/regravado.
