# Revisão dirigida offline — intenção 0171

Contrato: [especificação0171](../../../contratos/revisao-dirigida-offline-v1.md), [RDI](../../../contratos/revisao-dirigida-v1.md), [aceitação](../../../contratos/revisao-dirigida-aceitacao-v1.md). Publicado antes do código. Preservar todos os modos e hashes existentes.

L2: review --input obrigatório/único, stdout somente, host injetado. JSON estrito limitado, campos desconhecidos/duplicados/surrogates rejeitados. Erros seguros, segredos e short writes antes/publicação. Sem .env/provider/IO concreto ou política em L2. Não auto-despachar/loop; cada operação explícita.

Testes consumidores independentes: fixtures inline e expectativas do contrato, sem gerar golden pelo código. Cobrir compartilhamento entre lacunas, fontes/Context divergentes, refs tipadas, prefixos, zero informativo/sem progresso, limite/suficiência/experimento, falha e incerteza, reservas e idempotência, propostas obsoletas, tamanhos/Unicode e entrada semântica não verificada. Núcleo sem IO/relógio/modelo. CLI pelo entrypoint público, proteção de segredo/short write/flags; executar regressões legadas sem regravar expectativas.
