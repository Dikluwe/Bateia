# Revisão dirigida com seleção autônoma e julgamento separado — ex-ante

2026-11-17. Somente Lab. Não alterar produto, prompts ativos ou evidência anterior. Pergunta: a revisão dirigida melhora conclusões quando o agente escolhe suas próprias recuperações, com o mesmo orçamento de pesquisa do deepen anterior?

## Desenho fixo

Seis perguntas e quatro facetas por pergunta em cases.json, congeladas antes da geração. Fontes do HEAD fa5edcfaebd176aee8ce03eecff5244567c08969: identidades de repositório, publicação de trace, quotas de follow-up, memória de exploração, recibos de vizinhança e VFS em memória (controle simples). Pools explícitos de até quatro arquivos. Não mudar casos, orçamento ou regra de sucesso após ver respostas.

Cada caso tem duas execuções por agentes distintos com fork sem histórico. Cada agente resolve só um caso em um fluxo e não vê respostas do par, estudos históricos, código cru ou gabarito. Mesma classe de modelo herdada e mesmas ferramentas; sem overrides. O pesquisador só usa o broker offline: índice igual de arquivos/nomes de símbolos/receivers, prefixo inicial físico1–6 idêntico, depois seleção própria e adaptativa de file/symbol/range/scope. Nenhum alvo ou sequência é fornecido. Corpo só por recuperação contabilizada. Não ler disco do projeto fora dos artefatos explicitamente entregues; isolamento é procedimental, não sandbox de segurança separado.

Por execução: até4 chamadas adicionais,8.192 bytes novos adicionais, até8 trechos/chamada, parse262.144bytes/30.000nós, teto por chamada até o saldo8.192. Sem repetição automática. Erros e zero-payload consomem chamada. Histórico anterior é mantido integralmente. O broker aplica o mesmo teto ao deepen anterior e ao review. Resposta final até200 palavras em inglês, mesma forma: quatro facetas, referências locais, pendências e parada. Não há orçamento adicional oculto de busca. Igualdade de tokens de raciocínio, preço e latência de modelos não é mensurável por estas ferramentas e não será alegada; a intervenção review tem overhead de instruções/ledger que será distinguido do payload.

O braço anterior recebe instrução competente para responder com referências e calibrar incerteza, sem obrigar o ledger de lacunas. O dirigido recebe adicionalmente as instruções nativas directed-review-agent-v1 e fornece, antes da recuperação, lacuna/critério/justificativa/referências; avaliações/prepare/dispatch/execute nativos são preservados. Os dois escolhem livremente alvos, tamanho por chamada, agrupamento e quando parar. Erro de transporte confirmado interrompe; resultado incerto não autoriza retry. Uma execução inválida não é substituída seletivamente: é relatada.

## Avaliação independente dos autores

Um agente separado, fork sem histórico, prepara gabarito verificável antes de receber conclusões. Acesso somente a perguntas e fontes congeladas. Não recebe mapa de fluxos, prompts de tratamento, diretórios de geração ou resultados prévios. Respostas são congeladas antes de avaliação, empacotadas como A/B em ordem aleatória balanceada com sementes registradas, e referências locais normalizadas. Cada pacote inclui apenas pergunta, facetas, resposta final, trechos efetivamente entregues e contabilidade; não inclui ledger, avaliações intermediárias, nomes de autores ou nomes de comando. Estilo ainda pode sugerir o tratamento: cegamento de rótulo não garante cegamento perfeito.

Um segundo avaliador separado, também sem mapa de fluxos, julga independentemente os mesmos pacotes e o gabarito, para conferir dependência de um julgador. Nenhum autor julga seu próprio texto. Ambos são agentes do mesmo sistema, não humanos ou modelos de outra família. Avaliações independentes de autoria não são independência estatística ou validação externa.

Por faceta: SUPPORTED_CORRECT, JUSTIFIED_PENDING, UNSUPPORTED, WRONG, com trecho exato da resposta, referência entregue, verdade da fonte e motivo. Conteúdo ausente não é erro se sua pendência é corretamente declarada; omissão sem explicitação ou suporte não ganha crédito. Primeiro comparar WRONG+UNSUPPORTED (menor vence); com erros iguais, comparar SUPPORTED_CORRECT (maior vence); igualdade é empate. Separar correção, completude, escolha de contexto, parada e custo. Não pontuar estilo ou número de campos; não inferir compreensão por COMPLETE.

## Critério de decisão

Ganho observado suficiente para justificar investigar a capacidade adiante: revisão vence em pelo menos2dos6casos, perde emzero, não aumenta erros agregados e acrescenta pelo menos2facetas sustentadas no agregado. Esse critério deve ser satisfeito pelos dois avaliadores; discordância relevante torna o resultado inconclusivo, sem escolher a nota favorável ou reescrever respostas. Empates, perdas e falhas são publicados. O limiar é uma regra prática pré-especificada, não significância estatística nem prova de generalização. Uma observação por caso não estima variância entre execuções. Mesmo com resultado positivo, não implementar produto neste trabalho.

## Preservação e validação

Inventariar SHA256 dos arquivos preexistentes e HEAD, congelar fontes, protocolo, broker e prompts antes de iniciar autores. Preservar pedidos, resultados, decisões, saldos, falhas, respostas, gabarito, mapeamento cego e julgamentos. Validar quotas, prefixos, referências, tamanho e identidade dos pacotes. O verificador mecânico não julga significado. Executar a verificação canônica e auditar que apenas este protocolo e a nova bancada foram acrescentados. O relatório final deve mostrar caso a caso onde houve ganho, empate ou piora e os limites do ensaio.
