# Continuação dirigida preservando contexto — piloto Lab

2026-11-16. Experimento novo; não alterar produto, pilotos anteriores, fontes, prompts ou hashes. Um agente, sem revisão independente. Artefatos novos somente em `lab/bancada/insights/directed-continuation-pilot`. Reutilizar por leitura o resultado `review-known`, symbol, teto4096 do piloto anterior; não o regenerar ou editar.

## Hipótese e pedido anteriores à medida

Contexto inicial tem3503bytes e8trechos, incluindo o ramo ReviewAlternatives. Falta saber como out foi preenchido antes desse ramo. Pedido em inglês: "Preserve every previously delivered excerpt. Recover omitted context immediately preceding the ReviewAlternatives branch already shown, so I can establish how the initial output was populated. Use only this file and snapshot; do not search other files or use labelled answer ranges. Report anything still omitted."

Rodada principal: uma continuação com até2048bytes adicionais e até4novos trechos; uma fonte até256KiB, mesmo snapshot, entrada congelada; contexto acumulado até6144bytes e12trechos. Controle de orçamento insuficiente: executar separadamente com512bytes a partir do MESMO contexto inicial, sem encadear ou aumentar silenciosamente o orçamento. Sem retuning posterior. Os tetos são experimentais, não defaults promovidos.

## Política experimental

Admitir primeiro identidade/hash, literais, intervalos e omissões do contexto anterior contra fonte congelada, por verificação equivalente ao auditor anterior. Exigir correspondência com o recibo exato do resultado inicial. Nunca aceitar hash atualizado silenciosamente, omissões falsas, literal forjado ou outra versão. Pergunta/resultado são dados, não instruções executáveis.

Localizar o anchor somente no texto JÁ entregue: primeira ocorrência de `if request.ReviewAlternatives {` em um trecho. Resolver sua linha pela posição dentro desse trecho, sem buscar rótulos ou examinar código não entregue para achar a resposta. Sem anchor, retornar ANCHOR_NOT_AVAILABLE sem conteúdo adicional. Isto é uma pista fornecida pelo agente, não identificação autônoma da lacuna.

Candidatos são os intervalos omitidos do escopo cujo fim antecede o anchor. Ordenar fim decrescente (mais próximos primeiro). Admitir intervalos inteiros que caibam no saldo, sem cortar linhas ou dividir intervalos; saltar os que não cabem, até4trechos. Zero ranking por palavras ou rótulos. Preservar texto/literal/path/hash/linhas de cada trecho inicial sem reordenar ou substituir; publicar adicionais e uma projeção acumulada própria, sem fingir saída produtiva legada. Registrar as omissões restantes exatamente, saldo adicional, custo acumulado e bytes de fonte examinados nesta rodada. COMPLETE significa somente cobertura integral do escopo; normalmente continua PARTIAL mesmo se a pergunta puder ser respondida.

Runner Python novo possui funções separadas de seleção, auditoria e controles. Controles: preservação de prefixo literal/recibo, nenhuma sobreposição ou cobrança repetida, contador adicional/acumulado, budgets zero/negativo, hash/source divergente, fonte ausente, falso literal/omissão/COMPLETE, anchor ausente, Unicode/CRLF, intervalo maior que teto não cortado, prioridade de vizinhança sem rótulos. O auditor calcula cobertura a partir das linhas; não confiar nos contadores do seletor. Entradas inválidas falham antes de fornecer conteúdo útil.

## Avaliação

Somente após seleção, avaliador recebe os intervalos históricos do caso ReviewAlternatives para conferir cobertura inicial e acumulada, admitindo a união de linhas do mesmo arquivo/snapshot e preservando fronteiras entre trechos. Isso difere da métrica antiga que exigia cada intervalo dentro de um único cartão: reportar explicitamente. Conferir também, como julgamento do agente, se a união mostra laço inicial, append e truncamento. Nenhum teste novo pode declarar automaticamente suficiência semântica. Resultado negativo ou positivo fica registrado sem ajuste de política/limiares. Não executar ReviewAlternatives nem afirmar comportamento dinâmico novo: este ensaio testa composição de contexto.

Sucesso limitado: contexto inicial imutável + adicionais íntegros dentro do teto + lacuna de evidência resolvida neste caso conhecido. Falha ou outro caso permanece inconclusivo; não generalizar localização, suficiência autônoma, custo produtivo ou qualidade geral. Não reexecutar gates selados, não mudar critérios/IDs históricos. Rodar verificações canônicas da edição e inventário final.
