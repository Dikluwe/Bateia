# Revisão da especificação offline — 2026-11-16

Entrega documental da [primeira fatia proposta](../../../../00_nucleo/contratos/aprofundamento-dirigido-offline-v1.md), com [schema declarativo](schema.json), [dez rascunhos de prompts](../../../../00_nucleo/contratos/aprofundamento-dirigido-offline-v1/README.md) e ADR proposto. Nenhuma implementação Go, comando disponível ou alteração de prompt proprietário ativo.

## Escopo verificado

`python3 lab/bancada/insights/directed-context-offline-spec/validate_spec.py` valida o meta-schema Draft 2020-12, seis exemplos positivos e dezoito controles negativos de forma, além de quatro vetores literais C1. Requer o pacote `jsonschema` instalado, sem downloads ou referências remotas. Os arquivos `example-*.json` são exemplos sintéticos autorais, com pergunta/pedido em inglês; não são saídas de uma capacidade existente. O pool declara um commit fictício de exemplo, sem alegar associação autenticada a Git.

O script monta valores fixos, calcula identidades de exemplo e verifica codificação/forma; não localiza Go, seleciona trechos, aprofunda contexto ou avalia suficiência. Os testes funcionais descritos nos prompts permanecem futuros. Não importar este script ou suas fixtures no produto ou em L1.

Os três testemunhos em [schema-checks.json](schema-checks.json) mostram limites do JSON Schema: hash de conteúdo falso, pergunta multibyte acima do teto em bytes e faixa invertida passam pela forma, mas deverão ser recusados pela futura validação semântica. Duplicatas JSON, surrogates, tamanho do envelope, profundidade, relações entre IDs, contabilidade e limites cumulativos também exigirão validação própria; não são garantidos por este check.

O primeiro gate identificou o schema JSON novo em L0 como material não Markdown não permitido. O schema foi colocado neste Lab e os links atualizados; não se alterou o gate nem sua lista de exceções.

## Preservação e verificação

[inventario-inicial.json](inventario-inicial.json) conserva os hashes dos 7.141 arquivos existentes antes desta entrega, HEAD e estado local. [navigation-addition.txt](navigation-addition.txt) delimita a única adição ao índice de contratos existente; os demais documentos/ensaios históricos devem permanecer byte a byte. Nenhum recibo antigo é recalculado como resultado desta proposta.

`preservation.json` registra a auditoria final; `verification.json`, os resultados de schema, links e `make verify`; `manifest.json`, os hashes finais desta entrega (exceto o próprio manifesto). Os registros finais são acrescentados depois da verificação, sem alterar o inventário inicial.

A suíte existente testa o produto atual. Sua aprovação não demonstra a futura API DeepenInsightContext. O ensaio desta entrega termina no contrato e nos rascunhos ex-ante.
