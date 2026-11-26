# Aceitação proposta — aprofundamento dirigido v1

**Estado: PROPOSTA, não é gate produtivo executado.** Consumir o [contrato](aprofundamento-dirigido-v1.md). IDs abaixo são casos lógicos de teste, não estados/enums JSON. “Lab” indica evidência limitada dos ensaios preservados; não comprova cobertura na futura implementação. Nenhum teste produtivo novo foi criado nesta consolidação.

| Caso | Comportamento esperado | Evidência atual e trabalho pendente |
| --- | --- | --- |
| ADI-T01 — Retenção | Toda rodada conserva bytes, identidade, ordem e referências anteriores; delta só acrescenta | Lab ReviewAlternatives/checkpoint; futuro teste de contrato L1 e transporte |
| ADI-T02 — Histórico longo | Contexto com 14 trechos não perde registros para entrar em auditor/limite de oito; 17 acumulados exigem teto declarado suficiente | Lab fechamento; testar limite acumulado e parada sem ampliar silenciosamente |
| ADI-T03 — Sem cobrança repetida | Sobreposição com contexto antigo não reenvia/cobra payload como novo; proveniências distintas continuam identificadas | Lab cobre ausência de sobreposição; falta teste de pedido cruzando fronteira e de origens com bytes idênticos |
| ADI-T04 — Integridade | Hash/recibo/literal/intervalo/omissão/contador adulterado recusados antes de publicar conteúdo útil | Controles Lab; reproduzir na API futura com atomicidade/imutabilidade |
| ADI-T05 — Snapshot | Nova revisão não é colada no contexto antigo; digests locais não são commits | Lab conferiu blobs reais; testar troca de versão, namespace de snapshot e fonte parcial |
| ADI-T06 — Orçamentos | Teto adicional e acumulado separados; nenhum byte/linha cortado; metadados/trabalho limitados; saldo não exige consumo | Lab 512/2 KiB e linha grande; faltam estresse de entrada, máximo de registros e custo de auditoria |
| ADI-T07 — Sem efeito oculto | Núcleo offline não busca, lê disco, chama modelo ou executa código/testes; contexto é fornecido por dados | Harness Lab usa processo/transporte próprios, não prova pureza da API futura; testar portas/imports/efeitos |
| ADI-T08 — Símbolo sem linhas | Nome no arquivo resolve definição Go com limites literais corretos | Lab quatro funções e controles; ampliar corpus independente e qualificação de receiver |
| ADI-T09 — Ambiguidade | Nome/anchor com múltiplas ocorrências não recebe escolha arbitrária; ausente/ambíguo/sem suporte/erro distintos | Lab testou métodos homônimos e ausentes; anchor ambíguo é requisito futuro, não foi validado pelos casos conhecidos |
| ADI-T10 — Unidade grande | Não cabe → parcialidade/omissões/método explícitos; nenhuma alegação de suficiência; intervalo restante pode ser solicitado depois | Lab revelou perdas e chave de três bytes sem progresso; validar política futura de recorte |
| ADI-T11 — Direção | before/after só lê regiões do foco no scope admitido e preserva todas as outras pendências | Lab checkpoint depois/antes; testar foco ausente e unidade contendo anchor em comentário/texto |
| ADI-T12 — Extensão | Novo símbolo/arquivo precisa pedido explícito e orçamento compartilhado; alvos parcialmente resolvidos ficam identificados | Lab Cancel → Reserve/worker; testar alvo posterior ambíguo, saldo insuficiente e nenhuma ampliação transitiva |
| ADI-T13 — Dimensões | Scope integral e extensão concluída separados de rodada concluída e de pergunta respondida | Lab Cancel integral com pergunta ampla pendente; testar que apresentação não promove COMPLETE |
| ADI-T14 — Parada suficiente | Agente identifica suporte suficiente e encerra sem recuperação para preencher vagas | Lab metadados/expansão; julgamento fornecido pelo agente, não classificador validado |
| ADI-T15 — Falta comportamento | Se a hipótese exige execução/medição, relatório preserva lacuna e propõe experimento, não aumenta contexto indefinidamente | Distinção mantida nos ensaios; avaliar casos inéditos e recusa de promoção indevida |
| ADI-T16 — Sem progresso | Delta zero/sem candidato/limite encerram rodada sem retry oculto; delta positivo não prova progresso semântico | Lab 3 bytes no controle do checkpoint; testar repetição, cancelamento e loops de ancestralidade |
| ADI-T17 — Idempotência/prioridade | Mesmos bytes/pedido/política reproduzem identidade; ordem intencional de alvos é preservada; ramos distintos não se confundem | Lab fingerprints e ordem explícita; preimagens/formato definitivo e testes ainda pendentes |
| ADI-T18 — Compatibilidade | Defaults, IDs, hashes e bytes dos modos legados inalterados; orientação nova em explore só por extensão explicitada | Lab não mudou produto; exige replays e contratos CLI/MCP relevantes na materialização |
| ADI-T19 — Linguagens e Tekt | Sem parser não inventar suporte; inglês não vira idioma obrigatório; prompts Tekt opcionais no alvo | Lab Go/UNSUPPORTED; testar fontes não Go e projetos sem Tekt antes de ampliar promessas |
| ADI-T20 — Transporte protegido | Entrada estrita/limitada, alias/segredos/publicação atômica e falhas sem relatório útil enganoso | Reaproveitar padrões existentes; a operação nova ainda não tem transporte ou testes próprios |

Os prompts proprietários futuros devem atribuir cada caso a domínio, usecase, parser, casca ou composição, com controles negativos que testem o observável, sem copiar apenas a implementação. O gate técnico completo segue obrigatório, mas não promove essa matriz a comprovação de utilidade.

Além dos casos técnicos, avaliar com julgadores identificados a qualidade de pedidos, fidelidade da baseline, suporte das conclusões, trabalho restante e paradas em projetos inéditos. Os ensaios conhecidos do Bateia servem a desenvolvimento/regressão, não a holdout de produto. Seguir os critérios de comparação do [contrato de produto](produto-bateia-v1.md#como-avaliar).
