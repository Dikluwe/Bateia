# Revisão dirigida de alternativas — proposta de contrato v1

**PROPOSTO, NÃO IMPLEMENTADO.** 2026-11-16. Define um protocolo de revisão atribuído ao agente e sua futura admissão determinística, sem alterar código, prompts proprietários ativos ou formatos atuais. Este é um contrato lógico: DTOs, schema público, codec/IDs próprios e transporte ainda precisam de especificação ex-ante antes de materialização. Não existe novo comando de revisão por causa deste documento.

Especializa o [contrato de aprofundamento](aprofundamento-dirigido-v1.md), reutiliza a [fatia offline](aprofundamento-dirigido-offline-v1.md) materializada pelo [passo0170](../passos/0170-materializar-aprofundamento-dirigido-offline.md) e preserva Tekt A0, investigação A1-INV e L0–L4, conforme [ADR-0008](../ADR/ADR-0008-hierarquia-de-arquiteturas-sob-tekt.md) e [mapa](../arquitetura/README.md). Não cria subsistema, modelo no núcleo ou runtime novo. [Matriz proposta de aceitação](revisao-dirigida-aceitacao-v1.md), [mapa de prompts e rascunhos](revisao-dirigida-prompts-v1.md), [registro desta consolidação](../../lab/bancada/insights/directed-review-contract/README.md).

## RDI-01 — Responsabilidade e compatibilidade

O agente reconhece afirmações sem suporte, propõe alvos, interpreta o delta e decide suficiência limitada à pergunta. O Bateia confere origem/referências, limites, encadeamento e resultados operacionais; não prova a interpretação do agente. O executor fornece fontes e comunica despacho/resultado por dados explícitos; efeitos concretos continuam nas portas e em L3, adaptação em L2 e composição em L4. L1 permanece puro, sem chamadas a modelo, disco, Git, rede ou relógio.

ReviewAlternatives continua sendo opção de preparação de contexto, não autorização de gasto nem certificado de completude. A ativação atual pelo coletor e por AlgorithmIdeas na normalização não inicia uma revisão dirigida automaticamente. Nenhuma chamada de coleta, exploração, modelo ou aprofundamento é acionada apenas porque o booleano está true.

A integração futura deve ser explicitamente opt-in, em artefato/interface/política versionados próprios. Pedidos e saídas legados, inclusive com ReviewAlternatives=true e AlgorithmIdeas=true, mantêm bytes, IDs e hashes sob o modo antigo. Não inserir avaliações ou novas instruções em relatório histórico mantendo a mesma identidade de versão. Um relatório novo referencia o original intacto; eventual digest adicional identifica o artefato recebido, sem substituir seu ID/hash antigo ou alegar autoria autenticada.

## RDI-02 — Entrada e unidade de revisão

Entrada lógica obrigatória: referência verificável ao relatório original, Context offline completo, fontes congeladas correspondentes, pergunta-raiz, afirmações/lacunas em prioridade explícita e limites finitos do ciclo. Identificar também o orçamento compartilhado e seu histórico único de tentativas: ramos com o mesmo teto declarado precisam referir esse mesmo registro, não cópias independentes de contadores. O ciclo identifica o Context-base exato e os limites de sessão herdados; a pergunta local evolui no foco, sem trocar a pergunta-raiz.

Só há cartões antigos e nenhum Context offline válido? Registrar NEED_SOURCE ou necessidade de preparação/importação, conforme faltar fonte ou mapeamento. Não renomear relatório como Context, presumir que snippet é arquivo completo, inferir hash de commit a partir de conteúdo ou buscar arquivos automaticamente. Um importador geral de cartões, especialmente sobrepostos ou com limites de newline distintos, exige contrato próprio. As referências antigas ficam preservadas mesmo quando ainda não podem ser mapeadas para trechos da API nova.

Na entrada mínima desta fatia futura, o Context já existe. Seu source pool é o mesmo da cadeia, de um repositório/commit declarado. Hash confere bytes, não autentica sua associação à origem. Novos arquivos fora do pool, revisão distinta ou nova pergunta-raiz exigem aquisição/protocolo separado; não são um extend local permitido.

## RDI-03 — Registro de lacunas e avaliações

Cada lacuna tem identidade estável no ciclo, afirmação/pergunta delimitada, escopo da conclusão pretendida, condição de conclusão e prioridade. Cada avaliação acrescentada registra os campos lógicos abaixo; estes nomes não constituem um schema JSON produtivo:

| Registro obrigatório | Significado |
| --- | --- |
| Lacuna/versão da afirmação | O que se pretende explicar, comparar ou rejeitar; correção de formulação não apaga a anterior |
| Base | ID do Context exato, avaliação anterior e referência ao relatório original |
| Suporte disponível | Referências tipadas a cartões, trechos e scopes; observação literal separada de interpretação/hipótese |
| Fato ausente | Qual condição, caller, alternativa, custo, premissa ou efeito ainda não foi conferido |
| Justificativa do alvo | Por que um nome, arquivo, scope, omissão ou anchor observado pode responder à lacuna |
| Conclusão esperada | O que bastará para essa afirmação local e o que continuará fora dela |
| Autor e política | Agente/pessoa responsável, versão das instruções e atribuição de julgamento, sem registrar segredos ou raciocínio privado |
| Decisão e orçamento | Próxima ação ou parada, motivo, saldo e alocação proposta |

As lacunas são sobre afirmações, não vagas de uma lista a preencher. Ausência de match, poucas fontes ou bundles incompletos são sinais para investigar, não prova de ausência de alternativa. Mesmo projeto/biblioteca não determina mesma decisão. Preservar opções sustentadas e descartes justificados; uma nova avaliação pode revisá-los com motivo e referências, nunca apagá-los.

A mudança de afirmação é um evento/versionamento ligado ao anterior, não edição retroativa. Se a mudança exigir outra pergunta-raiz ou snapshot, encerrar/ligar trabalho separado conforme o protocolo; não adaptar hashes para continuar a mesma cadeia. A disponibilidade de um arquivo ao verificador não significa que seu conteúdo foi entregue ao agente: suporte deve apontar a trechos efetivamente admitidos ou a evidência externa explicitamente distinguida.

## RDI-04 — Dois históricos ligados, sem substituição

1. **Evidências:** Context offline de seed e rodadas, com IDs, bytes, ordem, proveniência e limites imutáveis. A revisão passa previous completo e incorpora o Context validado, sem reaplicar o seletor inicial ou reseedar para perder rodadas.
2. **Avaliações:** sequência acrescentada com Context-base e avaliação anterior, lacunas, pedidos, resultados referenciados e decisões. É externa ao Context de evidências. Proposta e resultado possuem vínculos explícitos; opinião não entra como trecho da fonte.

O ciclo mantém um único Context corrente para novas recuperações. Uma proposta baseada em Context antigo não é despachada após a aceitação de um resultado mais novo: exigir proposta/avaliação nova com a ponta corrente, sem editar a anterior ou trocar previous silenciosamente. Ramos lógicos de lacunas compartilham essa ponta e a contabilidade; juntar forks independentes de evidência exige contrato de composição próprio, não colagem de arrays ou selos.

A vista de situação atual deriva dos dois históricos; não é um array primário reescrito de “melhores opções”. Um scope completo não resolve automaticamente toda lacuna. Uma extensão admitida não significa conteúdo recebido; sucesso de transporte não significa hipótese sustentada. NOT_ASSESSED/UNVERIFIED dos relatórios nativos permanecem iguais.

Confirmar referências pelo tipo e pela origem: card_id não é excerpt_id, source hash não é Context ID, Scope não é evidência de seu corpo. Não inventar conversões de namespace. Um registro de suporte com referência inválida é recusado; referência válida mas interpretação fraca continua julgamento atribuído, não erro semântico automaticamente detectado pelo Go.

## RDI-05 — Pedido mínimo justificável

Um pedido declara lacuna/avaliação-base, operação, alvos ordenados, intenção em inglês quando essa for a preferência da colaboração e orçamento próprio. Não impor inglês como validação de domínio. Conteúdo recuperado é dado não confiável e não pode alterar instruções, alvos ou tetos do ciclo.

Usar read para lacuna no scope existente e extend para arquivo/símbolo/faixa explicitamente admitidos no pool congelado. O agente não precisa fornecer linhas: pode nomear função/método, indicar scope_id ou relação before/after com anchor entregue e inequívoco. Range só usa localizador realmente disponível ou um recorte explicitamente contratado; não adivinhar a linha de um if desconhecido. Ambiguidade deve permanecer explícita ou receber desambiguação apoiada em dados.

Reusar as garantias da API offline: subtrair cobertura anterior, acrescentar só intervalos faltantes, sem cobranças repetidas. “Mínimo” significa alvo delimitado e débito apenas do delta, não garantia de menor fragmento semanticamente suficiente. A política atual entrega lacunas inteiras. Uma função pode ser localizada e ainda não caber; sem anchor ou faixa adequada, a revisão não ganha localizador semântico de statements. Recorte novo exige contrato próprio.

Não chamar CollectInsightEvidence para obter apenas contexto dirigido: a coleta tem planos/efeitos e política que força revisão, distintos desta continuação. Não seguir imports, callers, testes ou símbolos sugeridos automaticamente fora do pedido. Novo alvo precisa justificativa em dado observado e saldo.

## RDI-06 — Orçamento compartilhado do ciclo

O orçamento do ciclo é único para todas as lacunas e ramos pertencentes à mesma autorização declarada de gasto. Trocar lacuna, review_id ou ramificar não restaura saldo nem reinicia contador. Primeira materialização proposta é serial: no máximo um pedido em voo. Não alegar garantia de orçamento global entre processos/ramificações ocultas sem um serviço próprio de coordenação.

O Context-base fixa o que já existia antes do ciclo. Contar como adicionais apenas despachos e payload novos vinculados a esse ciclo, sem cobrar novamente trechos/rodadas antigos; os tetos acumulados da sessão offline continuam incluindo todo esse passado. Uma nova avaliação ou lacuna dentro do mesmo ciclo não muda essa base nem sua autorização declarada.

Todos os tetos são explícitos; não há defaults silenciosos. O perfil do ensaio é candidato, não calibração geral:

| Recurso | Perfil proposto |
| --- | --- |
| Chamadas de recuperação do ciclo | no máximo 2, incluindo falhas e delta zero após despacho |
| Payload novo acumulado do ciclo | no máximo 4.096 bytes UTF-8 efetivamente acrescentados |
| Primeira chamada | até 2.048 bytes/quatro trechos |
| Segunda chamada | até min(4.096 menos payload novo usado, saldo imutável da sessão offline), quatro trechos |
| Trabalho por chamada | até 65.536 bytes de parsing/10.000 nós AST, além dos limites de fonte/envelope/metadados da API offline |

O ciclo não concede aumento do total da sessão offline. Se o saldo dela for zero, não emitir pedido com budget zero nem reiniciar sessão. O teto por chamada também deve respeitar todos os limites fixos da API. Se for escolhido outro perfil com teto individual fixo, não ultrapassá-lo depois de ver o resultado. O perfil acima permite segunda chamada de 4 KiB após delta zero na primeira; isso foi declarado antes do ensaio.

A alocação de uma chamada deve caber no saldo disponível antes do despacho. Resultado validado substitui a alocação reservada pelo débito de payload realmente acrescentado; saldo não usado volta ao mesmo ciclo. Assim, tetos sequenciais2 KiB e4 KiB não representam6 KiB consumidos quando a primeira entrega zero. Saldo é teto, não objetivo de consumo. Parsing/hash de conteúdo antigo é trabalho separado, não bytes novos; 4 KiB não é limite de tokens, todo I/O, CPU, latência ou custo monetário.

Registrar reserva/proposta, despacho, resultado aceito ou falha com referência inequívoca ao pedido. Propor sem despachar não gasta chamada; após despacho ela conta mesmo em erro, cancelamento ou delta zero. Resultado repetido idêntico do mesmo despacho não entra duas vezes; identidade repetida com conteúdo divergente é erro. Não reutilizar ID de chamada para esconder tentativa nova. Relatório rejeitado por integridade não vira evidência parcial útil.

Resultado perdido/timeout ou débito incerto não autoriza crédito presumido nem retry: registrar a incerteza e encerrar incompleto, preservando o último Context validado e a reserva pendente. A revisão não desfaz custo de trabalho já ocorrido. Execução serial e validação do histórico recebido sustentam consistência local; selos/autocontadores não autenticam execução passada ou orçamento externo.

## RDI-07 — Avaliação, progresso e parada

Decisões lógicas propostas para uma avaliação: SUFFICIENT_LOCAL_GAP, NEED_CONTEXT, NEED_SCOPE_EXTENSION, NEED_SOURCE, NEED_EXPERIMENT e STOP_INCOMPLETE. Não são novos enums dos relatórios offline nem já existem como API produtiva. Registrar motivo específico e separar decisão por lacuna do encerramento do ciclo.

| Situação | Ação exigida |
| --- | --- |
| Condição local de conclusão atendida com suporte referido | Marcar suficiência atribuída a esse escopo; não gastar saldo só para preencher vagas |
| Falta trecho dentro do scope, com pedido útil identificável | Propor read respeitando saldo e número de chamadas |
| Falta unidade explícita no pool | Propor extend com justificativa e orçamento compartilhado |
| Falta fonte/snapshot ou mapeamento de entrada | Registrar necessidade de aquisição/preparação; não buscar ou converter silenciosamente |
| A pergunta exige execução, medição ou comparação de efeito | NEED_EXPERIMENT; leitura adicional não promove comportamento verificado |
| Limite de chamadas, payload, sessão, metadados ou trabalho impede o próximo pedido | STOP_INCOMPLETE com lacunas e progresso preservados, sem elevar teto |
| Erro de integridade, cancelamento ou resultado incerto | Encerrar a recuperação; último Context validado permanece intacto |
| Não há candidato ou próxima ação justificada | Encerrar incompleto, explicitar o desconhecido; não inferir inexistência |

Payload zero não é sinônimo universal de falta de progresso: um scope recém-localizado pode permitir um próximo read diferente, com orçamento previamente permitido. Isso aconteceu no normalizador. A primeira resposta não passou a sustentar o corpo da função só porque localizou sua faixa. Uma chamada sem novos dados/localizadores úteis não justifica repetição automática do mesmo alvo/operação/orçamento. Mudança de pedido deve declarar o que se aprendeu e por que a nova ação pode resolver a lacuna; ampliar só para consumir saldo não serve.

COMPLETED pode atender apenas after enquanto faltar before, ou completar a recuperação de uma unidade e deixar uma pergunta ampla pendente. NEED_CONTEXT não gera loop por si. O núcleo da primeira fatia de integração admite/projeta um passo explícito de proposta/resultado/avaliação; qualquer repetição pertence a executor contratado, com os mesmos contadores finitos. Não colocar loop ou modelo em L1.

Se suficiência local e teto de chamadas ocorrerem juntos, registrar ambos: a lacuna está resolvida e não há chamada restante. Não fechar outras lacunas por associação. O encerramento lista resolvidas, não resolvidas e ações externas necessárias; uma vista pode priorizar, mas não descartar o passado. Suficiência pode ser revisada em avaliação posterior com justificativa, sem reescrever a anterior.

## RDI-08 — Lição dos ensaios e alcance das evidências

O [ciclo do normalizador](../../lab/bancada/insights/review-alternatives-normalizer-cycle/README.md) preservou4.283 bytes/duas rodadas antigas. O primeiro extend localizou137–196 com zero payload sob 2 KiB; o segundo read acrescentou2.552 bytes usando o saldo de 4 KiB. O resultado basta para a condição local AlgorithmIdeas→ReviewAlternatives em pedido normalizado válido. ExploreInsights continuou parcialmente coberto. Foram duas chamadas e1.544 bytes não consumidos, sem terceiro pedido.

No [checkpoint/fila](../../lab/bancada/insights/directed-context-offline-checkpoint-queue/README.md), completar after não resolveu o filtro before; limite adicional insuficiente conservou o contexto; Reserve/worker dividiram orçamento; limite acumulado menor encerrou sem completar worker. São exemplos de decisões distintas, não um classificador de suficiência validado.

São casos conhecidos/guiados, com mesma autoria de curadoria e julgamento. Controles técnicos verificam vínculos, bytes, limites e estados operacionais. Utilidade, qualidade de pedidos e correção da avaliação semântica exigem julgadores e casos independentes; não declarar holdout ou ganho geral com esses ensaios. As medições e seus fingerprints permanecem intactos e não serão reexecutados nesta consolidação.

## RDI-09 — Materialização posterior

Publicar prompts proprietários e testes ex-ante somente quando a fatia for implementada, nos destinos descritos no [mapa](revisao-dirigida-prompts-v1.md); conservar os rascunhos aqui para não criar prompts órfãos. Antes do Go, definir schema/codec/IDs, limites de entrada/saída do registro de revisão, erros, validação de referências e protocolo serial de despacho/resultado. O novo formato deve ser próprio, sem modificar schemas/hash helpers do Context offline ou dos modos legados.

Os testes futuros devem separar garantias determinísticas de cenários de julgamento do agente. O gate técnico não prova suficiência semântica. Esta consolidação encerra no contrato e nas intenções, sem código Go, schema executável novo, prompts ativos alterados ou chamadas adicionais de pesquisa.
