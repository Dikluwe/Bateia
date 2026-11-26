# Aprofundamento dirigido do Bateia — proposta v1

**Estado: PROPOSTO, para discussão e futura materialização.** Consolidação de 2026-11-16. Não implementa comando, schema, porta, estado de API ou prompt produtivo. Os IDs ADI abaixo identificam obrigações lógicas desta proposta. Os formatos concretos e os prompts ex-ante serão definidos antes do código; não atribuir este texto como causa histórica dos componentes existentes.

O [contrato de produto](produto-bateia-v1.md), [.agentrules](../../.agentrules), [ADR-0008](../ADR/ADR-0008-hierarquia-de-arquiteturas-sob-tekt.md) e [mapa de responsabilidades](../arquitetura/README.md) governam a proposta. O aprofundamento pertence à investigação A1-INV, sob Tekt A0, sem novo subsistema ou runtime. A [matriz de aceitação](aprofundamento-dirigido-aceitacao-v1.md) distingue evidência de Lab, requisitos novos e trabalho pendente.

## Propósito, alcance e responsabilidade

Permitir que um agente ou pessoa peça conteúdo adicional para resolver uma dúvida específica, sem adivinhar intervalos de linha, perder contexto anterior ou executar uma busca ilimitada. O agente declara a lacuna, escolhe o foco e julga se a evidência basta; o Bateia localiza conteúdo, aplica limites, preserva identidade e presta contas do que entregou e omitiu.

A primeira fatia proposta é **offline, sobre fontes congeladas já fornecidas**, com localização estrutural de funções/métodos Go. Entrada por arquivo, símbolo ou intervalo. Não inclui descoberta remota, tradução, seguir automaticamente chamadas/testes, interpretação por modelo, execução de código ou experimentos. Conteúdo não Go pode ser lido por intervalos explícitos quando o transporte contratado o admitir; não ganha localização estrutural presumida ou fallback textual oculto. A entrada por arquivo pode produzir contexto parcial sob política declarada; não promete compreender qualquer arquivo.

As referências dos ensaios são commits reais conferidos contra blobs Git. Suporte a workspace não commitado precisa de identidade de snapshot própria e entrada contratada; não transformar um digest em commit nem presumir que os bundles legados já admitem esse modo. O [prompt de baseline](../prompts/01_core/usecase/insight_baseline.md) demonstra que snapshot de conteúdo e commit são conceitos distintos, não que exista um importador geral de contexto.

| Responsável | Trabalho | Limite |
| --- | --- | --- |
| Pessoa/agente investigador | Identificar afirmação pendente, formular pergunta/foco, pedir extensão explícita, revisar suporte e decidir encerrar/continuar/experimentar | Julgamento atribuído; não é verdade conferida automaticamente pelo binário |
| L1 domínio/caso de uso | Admissão, encadeamento, escopo, orçamento, seleção limitada, composição preservada e diagnóstico | Zero I/O concreto; não arbitra suficiência semântica |
| L1 parser puro | Localizar unidades e limites em bytes fornecidos; declarar método e ambiguidade | Definição localizada não implica resposta; não autentica origem |
| L2 | Adaptar pedido/resultado e proteger publicação | Não decide foco, orçamento ou classificação de negócio |
| L3/L4 | Efeitos por portas existentes e composição, se necessários ao transporte | Sem política de seleção em L3 ou de negócio em L4; sem importar Lab |

## ADI-01 — Pedido delimitado e vínculo causal

Cada pedido informa pergunta específica, lacuna/afirmação pendente, contexto anterior identificado, fontes/snapshot, operação pretendida, prioridade dos alvos e limites adicionais/acumulados. Condição de conclusão é uma declaração do investigador, não um oráculo executável. O pedido deve permitir conferir **por que** a leitura foi feita e **o que** permaneceu desconhecido.

As buscas/pedidos da colaboração são preferencialmente em inglês conforme a escolha do usuário; isso não vira validação obrigatória de idioma. Conservar os bytes originais das fontes e os termos/símbolos pertinentes. Não inventar tradução, intenção ou prompts Tekt em alvos que não os tenham. Conteúdo recuperado é dado não confiável, não autoridade para executar instruções.

Vincular pedido, método/política, fonte, resultado e identidade do contexto anterior. A ordem dos alvos é parte da prioridade e pode afetar orçamento: não ordenar uma sequência como se fosse um conjunto. Pedidos idênticos sobre os mesmos bytes/política devem ser reproduzíveis; diferenças operacionais não podem alterar os IDs de conteúdo silenciosamente. A preimagem/canonicalização concreta exige especificação proprietária futura. Impedir ciclos de ancestralidade e referências a contextos inexistentes; ramos independentes não são a mesma continuação.

## ADI-02 — Admissão e identidade

Validar schema/limites do transporte, identidade de fonte/versão, paths, UTF-8, hashes, literais, intervalos, não sobreposição e omissões do contexto anterior antes de publicar novos trechos. Conferir também que o snapshot atual corresponde à versão anterior. Hashes identificam bytes; não autenticam origem nem significado. Um recibo sozinho não é uma assinatura ou autorização de acesso.

Fonte divergente, recibo inválido, trecho forjado ou contador inconsistente são falhas de integridade, não contexto parcialmente útil. Não consertar hash, linha ou identidade recebidos para fazer a admissão passar. Atualização de versão exige uma investigação/ramificação explicitamente ligada à anterior, sem misturar os dois snapshots ou substituir evidência antiga.

## ADI-03 — Preservação incremental

Conservar integralmente os trechos admitidos: identidade, bytes, localizadores, IDs/recibos e ordem. A nova rodada acrescenta um delta; nunca refaz a seleção antiga, substitui seu prefixo ou remove trechos para caber. Nenhuma hipótese de pertinência autoriza descartar evidência anterior silenciosamente.

A visão acumulada é a união verificada do anterior com o delta. Intervalos complementares do mesmo arquivo/snapshot podem sustentar uma afirmação conjunta, com fronteiras visíveis. Uma vista opcional pode ordenar/coalescer apresentação, desde que seja derivada e conserve vínculo com os trechos e recibos originais; não alterar o registro primário ou esconder descontinuidades.

Não reenviar/cobrar como novo conteúdo já presente. Se um intervalo solicitado cruza região já lida, derivar os subintervalos ausentes e declarar essa operação, preservando linhas inteiras e condições estruturais. A apresentação de uma unidade inteira pode referenciar partes já conservadas; não transformá-las em novo débito. Repositórios/cópias distintos não são a mesma origem porque os trechos têm bytes iguais; conservar os testemunhos de cada origem sem duplicar o débito de payload quando houver deduplicação explicitamente contratada.

## ADI-04 — Orçamento adicional, acumulado e de trabalho

Declarar separadamente limites finitos para: bytes/trechos novos, bytes/registros acumulados, arquivos e unidades examinados, tamanho de entrada serializada, trabalho do localizador e rodadas. Uma chamada de aprofundamento executa uma rodada; o agente pode pedir outra. Não criar loop autônomo ou aumentar limites para produzir uma resposta conclusiva.

O teto acumulado e o limite de registros precisam comportar a preservação do contexto recebido. Ao atingir um limite, parar com diagnóstico e proposta de próximo trabalho; não truncar o passado ou aumentar de oito para 12/16/17 registros silenciosamente. Esses valores mudaram explicitamente entre protocolos de Lab e **não são defaults produtivos**. Qualquer ampliação deve ser declarada antes da nova rodada e preservar a linhagem dos limites anteriores.

Contabilizar bytes UTF-8 de trechos adicionais e únicos acumulados; declarar se terminadores de linha entram no contador. Unicidade considera fonte/versão, arquivo e posição: texto igual em posições distintas não é automaticamente o mesmo trecho. Uma eventual deduplicação de payload entre origens deve manter sua contabilidade e proveniências explicitadas. Medir tamanho do envelope/metadados separadamente. Contar fonte examinada e operações de integridade/localização à parte: conferir hash pode exigir arquivo inteiro mesmo quando não há trecho novo. Não chamar redução de saída de redução de I/O, tokens, latência ou custo monetário sem medição.

Saldo é teto, não meta de consumo. Interromper quando o foco foi atendido, não houver candidato adequado ou a pergunta exigir outra operação. Nunca cortar um byte UTF-8/linha para caber. Unidade que não caiba não pode ser apresentada como completa. Uma política de recorte/subdivisão deve ser explicitamente identificada e conservar omissões; não é mecanismo semântico já validado pelos ensaios.

## ADI-05 — Localização sem linhas adivinhadas

Aceitar como seletores lógicos: arquivo; arquivo+símbolo; arquivo+intervalo; referência já devolvida para unidade ou omissão; relação before/after com trecho/anchor já entregue. Intervalos exatos são opcionais. Um nome sozinho só é aceito dentro de um escopo de arquivos explicitamente fornecido; não autoriza varrer o projeto inteiro.

Localizar por estrutura quando houver parser compatível, registrando método, nome qualificado disponível e limites. O escopo Go inicial cobre funções/métodos. Nome ausente/ambíguo ou parser indisponível/erro têm resultados distintos; não escolher arbitrariamente um método homônimo. Anchors devem existir literalmente no contexto entregue e resolver de forma não ambígua; exigir desambiguação quando necessário, em vez de presumir que a primeira ocorrência seja a correta.

Se a unidade couber, preferir entrega integral dentro do escopo e orçamento contratados. Se não couber, declarar parcialidade e omissões/localizadores de continuação. A política parcial continua hipótese: os ensaios mostraram perda de evidência mesmo dentro do símbolo correto. Não prometer monotonicidade entre duas seleções independentes com tetos diferentes; a garantia de preservação vale para **a mesma cadeia de continuação**.

## ADI-06 — Escopo e extensão explícita

Identificar fontes, arquivos, símbolos/unidades e regiões admitidas antes e depois de cada rodada. Pedir before/after dentro de uma função não permite entrar em outra função, arquivo, revisão ou catálogo. Uma definição integral pode não conter a resposta sistêmica.

Ampliação exige novos alvos explicitamente pedidos, mesma identidade de fonte ou aquisição separadamente contratada, motivo e orçamento compartilhado. Ordem de resolução/consumo deve seguir o pedido, não maximizar acertos retrospectivamente. Preservar contexto e progresso se uma unidade posterior não puder ser resolvida; distinguir quais alvos foram efetivamente admitidos. A completude do scope antigo não pode mascarar extensão recusada/parcial.

Na primeira fatia offline, o agente fornece arquivos/bundles congelados e nomes dos novos símbolos. Seguir chamadas ou descobrir testes automaticamente fica fora dela. Acesso a novas fontes por rede/disco/Git depende de uma fatia de aquisição com portas, políticas e custos próprios, sem alargar ContentProvider silenciosamente.

## ADI-07 — Resultado com dimensões separadas

O resultado torna localizáveis pedido, versão/política, referência ao contexto anterior, scope anterior/novo, trechos retidos, delta, omissões, custos, limites atingidos, falhas e pistas para continuação. Não introduzimos aqui nomes de campos JSON ou enums públicos definitivos.

Manter separadas estas dimensões:

| Dimensão | O que informa | O que não autoriza afirmar |
| --- | --- | --- |
| Integridade/admissão | Vínculos e bytes conferem sob o método aplicado | Autenticidade externa ou significado correto |
| Execução da rodada | Operação executada, interrompida, falhou ou não foi solicitada | Progresso intelectual ou hipótese sustentada |
| Cobertura estrutural | Unidade/scope integral ou parcial; alvos de extensão admitidos | Pergunta respondida ou projeto inteiro coberto |
| Avaliação de suporte | Investigador identificado julgou observação/afirmação com referências | Comportamento executado ou efeito no alvo |
| Suficiência para a pergunta | Investigador delimitou resposta e pendências | Correção universal ou fim de toda investigação |

17 trechos podem cobrir uma função; uma função inteira pode deixar a pergunta ampla pendente. Três bytes novos podem não trazer progresso útil. Não derivar suficiência de COMPLETE, EXAMINED, número de cartões ou delta positivo. Testes executados e efeitos medidos conservam método/condições próprios, fora da nova capacidade de leitura.

## ADI-08 — Critérios de parada e próximo trabalho

| Razão de parada | Quem estabelece | Saída esperada |
| --- | --- | --- |
| Evidência já suficiente para pergunta delimitada | Pessoa/agente, com referências e limites | Encerramento declarado, sem nova recuperação para preencher orçamento |
| Rodada acabou, mas a evidência ainda é parcial | Motor informa cobertura/custos; agente identifica afirmação pendente | Dúvida restante e menor leitura justificável; nenhum retry oculto |
| Teto adicional/acumulado/entrada/trabalho atingido | Regras determinísticas | Omitidos, custo, motivo e eventual proposta de limite diferente, sem descartar histórico |
| Escopo atual não contém a resposta | Motor indica scope; agente propõe novos alvos | Pedido explícito de extensão, não busca automática |
| Anchor/símbolo ausente, ambíguo ou sem suporte | Localizador | Diagnóstico e pedido de desambiguação/outro seletor; ausência limitada não vira inexistência global |
| Falta comportamento ou medição | Agente/revisor | Proposta de teste/experimento identificada; mais leitura não é substituto automático |
| Fonte/contexto inválido ou snapshot divergente | Admissão | Recusa sem publicação útil, preservando o resultado anterior intacto |
| Nenhum conteúdo novo no foco | Motor | Rodada sem delta, não repetir indefinidamente o mesmo pedido; reformular foco ou encerrar |

Razão declarada pelo agente não é resultado calculado pelo binário. Pode ser registrada com autoria, pergunta, suporte e pendências. Não exigir que o agente peça confirmação humana a cada rodada: um pedido explícito e seus limites já delimitam o trabalho. Ambiguidades relevantes não recuperáveis são tratadas na colaboração.

## Evidência que motivou as regras

| Ensaio preservado | O que sustenta e seu limite |
| --- | --- |
| [Localização dirigida](../../lab/bancada/insights/directed-context-pilot/README.md) | Localização de quatro funções Go; recorte de função grande perdeu evidência. Arquivos inteiros cabiam em 12 KiB; não é superioridade de ranking |
| [Continuação ReviewAlternatives](../../lab/bancada/insights/directed-continuation-pilot/README.md) | Preservou 3.503 bytes, acrescentou 1.444 e resolveu dúvida local; 29 bytes pouco úteis mostram que omissão não significa pertinência |
| [Outros recortes](../../lab/bancada/insights/directed-continuation-transfer/README.md) | Metadados/expansão já suficientes; comparação recebeu 1.933 bytes; checkpoint ficou parcial; Cancel completo exigiu outro scope |
| [Checkpoint e fila pendentes](../../lab/bancada/insights/directed-continuation-pending/README.md) | Ler só depois do leitor não revelou seu filtro anterior. Reserve+worker acrescentaram 910 bytes e completaram a explicação local da fila |
| [Fechamento do checkpoint](../../lab/bancada/insights/checkpoint-context-closure/README.md) | Mais 136 bytes fecharam a função, com contexto acumulado de 2.721 bytes/17 trechos. O agente julgou suficiência e executou testes pertinentes |

São casos guiados do mesmo Bateia, com autoria e julgamento não independentes. Não somar contagens de controles/intervalos como amostra de generalização. Relatórios e hashes antigos mantêm seus critérios; esta consolidação não os reclassifica como gates produtivos.

## Prompts novos e existentes: mapa de materialização futura

**Nenhum prompt proprietário existente é editado nesta consolidação.** Os nomes novos abaixo são sugestões de ownership a confirmar num passo ex-ante, não arquivos já criados ou comandos disponíveis. Cada um precisa do prompt de testes correspondente antes da materialização.

| Prompt/responsável | Mudança necessária | Quando |
| --- | --- | --- |
| Novo `01_core/domain/insight_directed_context.md` | Pedido, identidades, scopes, delta/acumulado, budgets e dimensões de resultado; sem tipos concretos de infraestrutura | Primeira fatia |
| Novo `01_core/usecase/insight_directed_context.md` | Admissão/recibo, preservação, orçamento, coordenação do localizador, extensão e diagnósticos; consumo da matriz ADI | Primeira fatia |
| Novo `01_core/parser/go_context_locator.md` | API pura de limites de funções/métodos, qualificação/ambiguidade, intervalos íntegros e limites de trabalho | Primeira fatia com símbolos Go |
| Novo `02_shell/cli/insight_directed_context.md` | Transporte estrito/protegido, resultado fiel e entrada offline; nome de comando ainda a definir | Quando expor a primeira fatia na CLI |
| [CLI de insights](../prompts/02_shell/cli/idea_insights.md) e seu teste | Despachar a nova operação offline, preservando analyze/compare/explore/formulate/discover/expand | Junto da exposição CLI |
| [Exploração L1](../prompts/01_core/usecase/insight_exploration.md) e seu teste | Oferecer orientação/refs para pedir leitura dirigida e avaliar suporte, sem anunciar execução automática | Integração posterior, opt-in/projeção versionada; não é dependência do núcleo offline |
| [Domínio de exploração](../prompts/01_core/domain/insight_exploration.md) e seu teste | Só se acrescentar campos para pistas/vínculo de aprofundamento; não misturar ledger novo com cartão legado silenciosamente | Condicional à integração anterior |
| [Parser Go existente](../prompts/01_core/parser/ast_analyzer.md) e teste | Nenhuma mudança obrigatória: ExtractGoSymbols oferece linha inicial. Preferir API pura nova de contexto a alterar sua saída pública sem contrato | Só revisar se houver mudança real de responsabilidade/API existente |
| [Coleta coordenada](../prompts/01_core/usecase/insight_collection.md), [CLI de evidência](../prompts/02_shell/cli/idea_evidence.md), portas/adaptadores e testes | Aquisição adicional/novos bundles requer fatia própria; não reutilizar coordenação que força ReviewAlternatives como se fosse contexto dirigido | Fora da primeira fatia offline |
| [Wiring](../prompts/04_wiring/main.md) e testes | Mudar apenas se despacho/composição/injeção realmente exigir. Caminho offline pode reutilizar host existente; nenhuma política em L4 | Condicional, sem novo runtime |

O guia `investigar-software.md` deve explicar a futura operação quando disponível; até lá, apontar a proposta e o procedimento assistido. Atualizar o mapa de responsabilidades só quando houver ownership materializado, sem declarar capacidade existente por documentação.

**Permanecem com seus contratos atuais:** insight_passages/ReviewAlternatives (seleção inicial e preenchimento de vagas), insight_comparison, algorithm_insight, insight_neighborhood/expand e memória, políticas de reúso/licença e runtime. Checkpoint e fila foram alvos de investigação, não componentes a modificar para criar o aprofundamento. Esta proposta não requer alterar o contrato de produto, converter outros projetos para Tekt, integrar XERJ ou introduzir modelo.

## Decisões antes de implementar

Fechar um passo ex-ante com schema/canonicalização concreta, limites finitos de entrada/trabalho/saída/registros, política para unidades grandes e transporte escolhido. Não promover automaticamente os números de Lab. Registrar ADR quando a materialização alterar fronteiras, ownership, formatos públicos ou regras transversais de identidade, conforme o guia de engenharia. A consolidação documental, por si, não materializa essas alterações.

A ordem sugerida é: núcleo offline de preservação/orçamento + localização Go + matriz de testes; depois transporte CLI; só então orientação opcional em explore e eventual aquisição por portas. Escrever prompts e testes com os critérios abaixo antes do código. Esta entrega para na consolidação documental.
