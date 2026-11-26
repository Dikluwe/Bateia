# Revisão dirigida offline — intenção 0171

Contrato: [especificação0171](../../../contratos/revisao-dirigida-offline-v1.md), [RDI](../../../contratos/revisao-dirigida-v1.md), [aceitação](../../../contratos/revisao-dirigida-aceitacao-v1.md). Publicado antes do código. Preservar todos os modos e hashes existentes.

L1 puro: revalidar Context, fonte/relatório original, referências e toda cadeia. Reconstruir ponta/avaliações/saldo; propor/despachar serialmente e integrar apenas resultado vinculado. execute chama aprofundamento existente uma vez, sem loop/modelo. Cancelamento/falha após despacho preserva custo e estado. Emitir texto versionado ao agente a partir do rascunho RDI, sem promover significado de referências válidas.

Testes consumidores independentes: fixtures inline e expectativas do contrato, sem gerar golden pelo código. Cobrir compartilhamento entre lacunas, fontes/Context divergentes, refs tipadas, prefixos, zero informativo/sem progresso, limite/suficiência/experimento, falha e incerteza, reservas e idempotência, propostas obsoletas, tamanhos/Unicode e entrada semântica não verificada. Núcleo sem IO/relógio/modelo. CLI pelo entrypoint público, proteção de segredo/short write/flags; executar regressões legadas sem regravar expectativas.
