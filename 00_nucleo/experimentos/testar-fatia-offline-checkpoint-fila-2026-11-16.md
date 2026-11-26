# Testar a fatia offline em checkpoint e fila

2026-11-16, regime Lab. Usar a CLI materializada no passo0170; nenhuma mudança de produto, prompts proprietários, formatos ou ensaios anteriores. Preservar a árvore inicial por inventário SHA-256. A bancada nova é `lab/bancada/insights/directed-context-offline-checkpoint-queue`.

## Entradas e causalidade

Congelar os dois arquivos de fonte por `git show` do HEAD imutável, conferir seus hashes e os literais contra os registros anteriores. Não associar bytes locais modificados ao commit. Importar os pontos históricos de entrada registrados em `directed-continuation-pending/measurement.json`: checkpoint `result.retained` (11 trechos/2.144 bytes) e fila `result.retained` (Cancel completo, 326 bytes). Não apresentar esses pontos anteriores como se fossem o resultado final já enriquecido. Importação é seed fornecido, com origem e referência ao artefato/pointer; não inventar IDs externos ausentes nos registros. A API deriva seus próprios IDs, sem regravar recibos antigos.

Controles de contexto já completo: importar o checkpoint final de `checkpoint-context-closure/measurement.json` (17 trechos/2.721 bytes) e os três scopes/trechos finais de fila em `directed-continuation-pending/measurement.json` (1.236 bytes). Conferir zero payload adicional, sem apagar/reordenar trechos para caber na validação.

Perguntas e pedidos em inglês. O agente avalia suficiência após conferir apenas o payload acumulado; o conhecimento de curadoria da fonte não é tratado como texto entregue. É um ensaio guiado com fonte conhecida e mesmo autor, sem holdout ou medição de utilidade geral.

## Rodadas fixadas antes da execução

Todos os pedidos usam até 65.536 bytes de parsing e 10.000 nós AST por chamada; o custo lógico de fonte continua separado do delta. Uma chamada é uma rodada, sem retry automático. Tetos de payload abaixo são bytes UTF-8, não tokens, I/O total ou tempo.

Checkpoint: total de 6.144 bytes, 32 trechos, oito scopes e quatro rodadas. Importar o seed e localizar EvaluateEvidenceCheckpoint por nome, orçamento adicional de um byte para estabelecer localização sem completar lacunas. Depois, pedir relative after ancorado na chamada ao leitor já entregue, até 512 bytes e quatro novos trechos. A pergunta completa ainda exige verificar o filtro anterior. Controle negativo seguinte: relative before com apenas três bytes; registrar falta de progresso e parar essa chamada, sem relaxar teto. Uma quarta chamada explicitamente prevista fornece 512 bytes adicionais para before. Uma quinta chamada é somente controle do teto de rodadas: deve devolver contexto inalterado, round_index null, sem novo payload.

Fila: total de 2.048 bytes, 16 trechos, oito scopes e quatro rodadas. Importar Cancel e localizar seu símbolo com receiver *LocalQueue, orçamento de um byte e nenhum payload novo necessário. Estender explicitamente Reserve e worker, nessa ordem, com orçamento compartilhado de 512 bytes/dois trechos. Depois pedir read do scope de worker com 512 bytes/um trecho: se não couber inteiro, encerrar sem subdivisão oculta. Uma quarta chamada explicitamente prevista concede 768 bytes/um trecho para completar worker. Sem seguir outros símbolos.

Controle de parada acumulada: sessão separada desde start, com limite imutável de 1.024 bytes e duas rodadas; preservar Cancel e pedir Reserve/worker com 2.048 bytes adicionais. Orçamento por rodada não pode ultrapassar o limite acumulado. Ao atingir o impedimento, preservar progresso e encerrar; não aumentar limite nem migrar essa cadeia para fingir continuação.

Controles de contextos completos: sessões próprias de duas rodadas, 6.144 bytes/32 trechos/oito scopes. Pedir símbolos cujas definições já estão no seed, com um byte adicional: admitir localização sem cobrar bytes antigos.

## Verificação e critérios de parada

Usar o schema local como verificador de forma, acrescido de auditor independente de prefixos, IDs preservados, hashes/literais/linhas, ausência de sobreposição e contabilidade por rodada. O auditor não implementa seleção nem localização Go em substituição à CLI. Conferir slots e budgets antes de avaliar utilidade. Congelar hashes do protocolo, runner e plano antes da primeira chamada; não ajustar números para acomodar resultados.

Basta para checkpoint quando a união permite explicar validações causais anteriores ao leitor, whitelist/filtro/duplicatas, primeiro erro/hash divergente, ausência de obrigatórios e retorno reutilizável. Basta para fila quando Cancel, contagem de capacidade em Reserve e limpeza em worker sustentam a distinção entre sinalização, término do handler e liberação de capacidade. Isso não mede latência ou prova concorrência universal. COMPLETED de um alvo não é automaticamente suficiência da pergunta; NOT_ASSESSED/UNVERIFIED permanecem fixos.

Parar a chamada sem progresso quando a lacuna inteira não cabe, mantendo diagnóstico; parar a sessão quando o teto acumulado ou de rodadas impedir avanço. O agente pode encerrar por suficiência mesmo com saldo. Não executar rodada adicional de pesquisa após os passos explicitamente previstos; os controles negativos são testes deliberados, não um loop autônomo.

Executar testes existentes pertinentes de checkpoint/cancelamento com -count=1 e o gate canônico make verify, sem alterar gates. Resultados, logs referenciados, resumo de suficiência, auditoria de preservação e manifesto pertencem somente à bancada nova. Gates selados não são promovidos. Sem commit/push ou próxima fatia.
