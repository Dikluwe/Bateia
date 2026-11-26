# Revisão dirigida offline — intenção 0171

Contrato: [especificação0171](../../../contratos/revisao-dirigida-offline-v1.md), [RDI](../../../contratos/revisao-dirigida-v1.md), [aceitação](../../../contratos/revisao-dirigida-aceitacao-v1.md). Publicado antes do código. Preservar todos os modos e hashes existentes.

Domínio L1: DTOs próprios, transições tipadas, eventos/IDs RV1, transporte JSON estrito/UTF-8/tetos, limites explícitos e clones. Não inferir semântica, acessar IO ou importar Lab. Codec reutiliza C1 por wrappers versionados sem alterar o legado. Shape e relações seguem0171.

Testes consumidores independentes: fixtures inline e expectativas do contrato, sem gerar golden pelo código. Cobrir compartilhamento entre lacunas, fontes/Context divergentes, refs tipadas, prefixos, zero informativo/sem progresso, limite/suficiência/experimento, falha e incerteza, reservas e idempotência, propostas obsoletas, tamanhos/Unicode e entrada semântica não verificada. Núcleo sem IO/relógio/modelo. CLI pelo entrypoint público, proteção de segredo/short write/flags; executar regressões legadas sem regravar expectativas.
