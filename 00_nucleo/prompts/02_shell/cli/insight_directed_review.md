# Revisão dirigida offline — intenção 0171

Contrato: [especificação0171](../../../contratos/revisao-dirigida-offline-v1.md), [RDI](../../../contratos/revisao-dirigida-v1.md), [aceitação](../../../contratos/revisao-dirigida-aceitacao-v1.md). Publicado antes do código. Preservar todos os modos e hashes existentes.

L2: review --input obrigatório/único, stdout somente, host injetado. JSON estrito limitado, campos desconhecidos/duplicados/surrogates rejeitados. Erros seguros, segredos e short writes antes/publicação. Sem .env/provider/IO concreto ou política em L2. Não auto-despachar/loop; cada operação explícita.
