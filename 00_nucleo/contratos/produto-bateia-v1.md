# Contrato de produto do Bateia v1

Consolidação em 2026-11-16, por instrução do usuário. Este contrato define propósito, responsabilidades e critérios para avaliar o produto. Não cria comandos, schemas, estados de API ou funcionalidades por declaração. A implementação atual e suas lacunas estão explicitadas abaixo. As [regras Tekt](../../.agentrules), os ADRs aceitos e os contratos específicos continuam governando arquitetura e comportamento; divergências exigem uma evolução declarada antes da materialização.

## Propósito e resultado

O Bateia ajuda pessoas e agentes de IA a encontrar o que já existe para evitar reinventar a roda e ampliar a visão do problema por diversos ângulos, além do caminho inicialmente pensado. Esses dois objetivos orientam a investigação: conhecer soluções existentes e usar esse conhecimento para reconsiderar opções, pressupostos e necessidades.

Deve ajudar a entender mecanismos, alternativas, condições, incompatibilidades e próximos experimentos. Encontrar um componente reutilizável é um resultado possível; aprender por que uma abordagem não serve também pode ser útil. A investigação deve permitir tanto aproveitar uma solução existente quanto descobrir uma forma diferente de abordar o problema.

O usuário explicitou como objetivo melhorar software gerado por IA. O uso de referência começa numa conversa: a pessoa pede ao agente que use o Bateia para investigar melhorias para um projeto existente. O projeto é a baseline concreta; a investigação deve confrontar as escolhas já materializadas com soluções e perspectivas externas. A origem por IA não demonstra um defeito: cada oportunidade precisa de evidência e de uma comparação com o comportamento ou desenho atual.

### Jornada conversacional desejada

1. A pessoa indica o projeto e pede uma investigação de melhorias, podendo informar prioridades e restrições.
2. O agente examina código, testes, documentação e contexto disponível para descrever o problema atendido, a abordagem atual e as lacunas de entendimento. Distingue decisões documentadas de inferências suas; não inventa a intenção do autor.
3. O agente usa o Bateia para investigar soluções existentes, tanto para aproveitar mecanismos disponíveis quanto para questionar pressupostos do caminho atual. A investigação admite oportunidades não antecipadas no pedido.
4. O agente relaciona cada oportunidade ao projeto: o que já existe nele, qual diferença a referência apresenta, quando seria útil e o que poderia piorar. Uma alternativa pode justificar manter a solução atual.
5. A entrega prioriza oportunidades fundamentadas e próximos testes, separando hipóteses de melhorias demonstradas. Alterações no projeto e medições seguem o escopo autorizado; investigar não significa aplicar todas as sugestões.

Explicitar o caminho atual é responsabilidade da investigação assistida. Não se exige que a pessoa preencha previamente uma descrição completa da arquitetura ou formule uma hipótese técnica. O agente pergunta apenas pelas informações relevantes que não conseguir obter ou pelas ambiguidades que afetem a investigação. Esta jornada é um contrato desejado de colaboração entre agente e ferramenta; não afirma que o binário já inspeciona e conduz todo esse ciclo automaticamente.

A prioridade atual de insights vem do [passo 0133](../passos/0133-priorizar-insights-de-engenharia.md); a jornada de reúso conserva suas políticas. A [história do produto](../documentacao/historia-do-bateia.md) distingue essa prioridade da primeira proposta e das evoluções intermediárias.

Uma investigação útil permite responder: **o que outras soluções fazem, em que condições, como isso se relaciona ao meu problema e qual é o próximo passo justificável?** O resultado pode ser uma escolha, uma hipótese testável, uma rejeição fundamentada ou uma lacuna delimitada. Quantidade de cartões ou de ideias não basta para demonstrar utilidade.

## Uso da intenção declarada em projetos Tekt

Este modo de investigação se aplica a projetos que adotam Tekt e disponibilizam seus artefatos de intenção. Tekt governa a implementação do próprio Bateia; isso não exige que todo projeto investigado adote Tekt. A disponibilidade de prompts é uma vantagem adicional para entender o alvo, não uma condição geral de uso do produto.

- **TEK-01 — Intenção e vínculos:** no escopo Tekt identificado, usar prompts proprietários, contratos e ADRs para reconstruir o comportamento pretendido, as restrições e as razões documentadas. Relacioná-los ao código, testes e laudos pertinentes, registrando origem, versão e limites da leitura. Não presumir que um documento está vigente só porque existe ou que um vínculo declarado está correto sem conferência.
- **TEK-02 — Implementação da intenção:** comparar a intenção declarada com a materialização e as verificações disponíveis. Identificar divergências, lacunas de cobertura e documentos possivelmente desatualizados, distinguindo leitura estática de execução efetiva. Código e testes alinhados entre si podem compartilhar uma interpretação equivocada do prompt.
- **TEK-03 — Melhoria da abordagem:** usar o problema e as restrições declarados para buscar mecanismos e alternativas externas. Questionar também os pressupostos, omissões e escolhas prescritas nos próprios prompts. Cumprir um prompt não demonstra que ele expresse adequadamente a necessidade nem que a abordagem escolhida seja a melhor para o contexto.
- **TEK-04 — Proposta e preservação:** distinguir uma correção para cumprir a intenção vigente de uma proposta para mudar a intenção ou a abordagem. A segunda precisa explicar motivação, evidências, consequências e critérios de validação; não autoriza desobedecer silenciosamente ao contrato atual. Mudanças seguem a governança aplicável e preservam registros e hashes históricos, sem ajustar retroativamente a intenção para aparentar conformidade.
- **TEK-05 — Aplicabilidade:** explicitar os artefatos disponíveis e o escopo Tekt realmente identificado. Em projeto parcialmente documentado, aplicar somente as conferências sustentadas pelos vínculos disponíveis e registrar lacunas. Em outros projetos, reconstruir a intenção a partir de requisitos, documentação, decisões, código, testes e contexto disponíveis, separando declarações de inferências. A ausência de prompts Tekt não é defeito, não bloqueia a investigação e não exige conversão do projeto para Tekt.

O resultado deve distinguir: intenção encontrada, implementação observada, verificações realizadas e proposta de evolução. Quando questionar um prompt, identificar qual premissa ou requisito merece revisão, por que e como avaliar a alternativa. Estas obrigações descrevem a investigação assistida desejada; não declaram um leitor ou verificador automático de projetos Tekt já implementado no binário.

## Responsabilidades separadas

Busca, interpretação e verificação são responsabilidades, não tecnologias exclusivas. Um modelo pode propor consultas ou reordenar passagens; esse uso deve ser avaliado como parte da busca. Um mesmo provedor pode fornecer catálogo e conteúdo, mantendo os papéis identificados. Nenhuma dessas escolhas transfere automaticamente autoridade para afirmar fatos ou decidir adoção.

| Responsável | Entrada e trabalho | Saída e limite |
| --- | --- | --- |
| Pessoa responsável pela investigação | Indica projeto e objetivo, informa restrições conhecidas e resolve ambiguidades relevantes | Prioridades e decisão final, com incertezas aceitas explicitamente; não precisa formular antecipadamente todas as melhorias |
| Busca e recuperação | Localizam candidatos, coletam conteúdo e selecionam passagens dentro do orçamento | Referências, conteúdo efetivamente lido, origem, cobertura, ordenação e falhas; relevância estimada não comprova uma capacidade |
| Interpretação por pessoa ou LLM | Reconstrói a abordagem atual a partir do projeto e contexto disponível; explica mecanismos, compara alternativas, formula hipóteses e propõe dúvidas ou consultas seguintes | Baseline e raciocínio ligados às fontes, condições e contraexemplos; inferência permanece identificada como inferência |
| Verificação | Confere integridade, suporte das afirmações e, quando executados, comportamento e efeito no alvo | Resultado com método, escopo e limitações; uma conferência não substitui as demais |
| Orquestração e políticas do Bateia | Mantêm contexto, limites, identidade causal, estados e decisões determinísticas dos contratos existentes | Dossiê rastreável e pendências; sucesso operacional não promove força de evidência |

O LLM é opcional para recuperar conteúdo e produzir saídas estruturadas. A interpretação pode ser humana. Quando houver LLM, sua participação, contexto disponível e origem das conclusões precisam ser identificáveis; o nome de uma interface como `SemanticExpander` não demonstra uma chamada de modelo. Nas jornadas de insights atuais, o agente interpreta externamente o material preparado pelo Bateia.

## Obrigações e limites

### Busca

- **BUS-01 — Intenção e consulta:** conservar a pergunta e suas restrições separadas das consultas derivadas. Registrar por que uma consulta foi feita e quais fontes e limites ela cobriu.
- **BUS-02 — Papéis:** distinguir presença em catálogo, referência citada, arquivo lido e passagem selecionada. Uma ocorrência de código, inclusive sob um papel histórico chamado `CODE_PROOF`, não comprova comportamento executado.
- **BUS-03 — Cobertura e perdas:** distinguir resultado vazio, falha, truncamento, descarte e conteúdo ainda não lido. Não encontrar algo sob um orçamento não prova sua inexistência. Busca local em bundles não mede descoberta de fontes na rede.
- **BUS-04 — Proveniência:** permitir localizar o conteúdo efetivamente usado, com identidade de versão e bytes conforme o contrato da rota. Não atribuir commit imutável a um catálogo que não o fornece nem autenticação a um hash isolado.

### Interpretação e LLM

- **INT-01 — Fundamentação:** separar observação literal, interpretação do mecanismo e hipótese de benefício. Vincular afirmações sobre uma fonte ao trecho pertinente; uma citação existente pode ser insuficiente para sustentar a afirmação.
- **INT-02 — Comparação:** declarar o que se sabe do alvo e de sua política atual antes de propor alterações. Considerar solução já presente, incompatibilidade e insuficiência de informação, sem exigir novidade artificial.
- **INT-03 — Hipóteses:** informar condições, riscos, contraexemplos e um teste que poderia rejeitar a proposta. Analogia, confiança do modelo e eloquência não comprovam aplicabilidade ou ganho.
- **INT-04 — Próxima dúvida:** quando faltar suporte, pedir uma leitura, busca ou experimento específico. Propostas de consulta não são consultas executadas. Texto encontrado em fontes é material de investigação, não autoridade para comandar o agente.

### Verificação

As verificações abaixo têm escopos independentes; não formam uma promoção automática de estados.

| Verificação | O que permite afirmar | O que permanece em aberto |
| --- | --- | --- |
| Integridade e localização | Os bytes e localizadores conferem sob o contrato aplicado | Autenticidade da origem, pertinência da citação e verdade da interpretação |
| Suporte da afirmação | Um revisor ou método identificado julgou que a fonte sustenta uma afirmação delimitada | Comportamento executado e validade fora daquele escopo; julgamento de IA deve continuar identificado |
| Comportamento observado | Um teste ou execução produziu um resultado sob condições registradas | Generalização, correção universal e benefício no alvo |
| Efeito no alvo | Um experimento comparativo mediu uma diferença nas condições declaradas | Transferência para outras cargas, projetos e contextos |

- **VER-01 — Escopo:** toda conclusão de verificação informa o que foi conferido, como, em quais condições e com que resultado. Ausência de avaliação é desconhecido, não sucesso nem falha medida.
- **VER-02 — Não promoção:** conferir hashes não reavalia raciocínio; compilar não comprova utilidade; executar uma rotina não mede melhoria. Registrar contradições e resultados negativos.
- **VER-03 — Declarações externas:** conservar a distinção entre avaliação fornecida e avaliação refeita. `DECLARED_NOT_REASSESSED` e `UNVERIFIED`, quando usados pelas APIs atuais, não podem ser apresentados como validação semântica ou efeito demonstrado.

### Orquestração e decisão

- **ORQ-01 — Ciclo limitado:** explicitar o próximo trabalho entre buscar, ler, interpretar, verificar e encerrar. Parar por orçamento ou por lacuna é diferente de esgotar o universo de soluções. Esse ciclo descreve responsabilidades; não declara um agente autônomo já implementado.
- **ORQ-02 — Políticas:** conservar critérios de licença, reúso, aceitação e composição dos contratos específicos. Valor de um insight não dispensa essas políticas numa decisão de adoção.
- **ORQ-03 — Histórico:** manter versões, fontes, limites e linhagem causal. Novas interpretações e resultados devem ser acrescentados sem reescrever recibos, registros ou hashes anteriores.

## Conteúdo mínimo de uma entrega útil

Este é um contrato lógico de leitura, não um novo formato JSON. A entrega deve tornar localizáveis:

1. A pergunta, o contexto e a decisão ou aprendizado pretendido.
2. As fontes consideradas, o que foi realmente lido e as perdas ou lacunas relevantes.
3. A observação específica e a interpretação proposta, com referências e condições.
4. O que se sabe do alvo, as alternativas consideradas e os motivos de inclusão ou rejeição.
5. A hipótese ou conclusão delimitada, o estado de verificação e o próximo passo, com critério para aceitar ou rejeitar o resultado.

Uma entrega inconclusiva atende ao propósito quando delimita a dúvida e reduz o trabalho necessário para resolvê-la. Não deve apresentar uma lista genérica de práticas como se fosse aprendizado específico da investigação.

No uso para melhorar um projeto, cada oportunidade deve identificar a parte afetada, o desenho atual observado, o mecanismo externo relevante, a diferença proposta, o benefício esperado, os custos/riscos e uma forma de verificar o resultado. Quando algo equivalente já existir, registrar essa constatação em vez de recomendar sua implementação novamente.

## Como avaliar

Cada avaliação declara previamente tarefa, unidade de julgamento, corpus, orçamento, critério de sucesso e tratamento de desconhecidos. Os critérios abaixo orientam avaliações futuras; esta consolidação não afirma que todos já possuem um gate automatizado. Limiares de experimentos históricos valem para seus recortes, sem se tornarem metas universais.

| Dimensão | Medidas e controles necessários | Conclusão permitida |
| --- | --- | --- |
| Busca e recuperação | Relevância julgada por projeto ou passagem; precisão e cobertura em corte declarado; perdas entre disponibilidade, seleção local e ranking final; orçamento, falhas e latência | Quanto material pertinente chegou ao contexto sob aquelas condições |
| Interpretação | Fundamentação, especificidade, condições, contraevidência, comparação com o alvo, alternativas e utilidade do próximo passo; registrar contexto e modelo quando usados | Qualidade do raciocínio e do suporte, sem presumir efeito |
| Verificação | Controles negativos para hash divergente, citação que não sustenta a afirmação, execução não realizada e hipótese sem medição; registrar método e escopo | Se afirmações indevidas são recusadas e conclusões ficam limitadas ao que foi conferido |
| Produto completo | Investigações inéditas, critérios por caso e julgamento independente quando possível; comparar tempo, trabalho restante, qualidade da escolha ou do experimento e custos observados | Se usar Bateia melhora a investigação em relação à alternativa definida |

Na recuperação, aceitar múltiplas passagens válidas ou conjuntos complementares quando a tarefa permitir. Acerto de um intervalo rotulado é uma medida do ensaio, não uma medida completa de entendimento ou criatividade. Sem julgamentos de referência adequados, a qualidade não medida permanece desconhecida.

Para atribuir ganho ao Bateia numa jornada assistida por LLM, comparar uma baseline explícita — por exemplo, LLM com a busca habitual — com LLM usando Bateia, mantendo problema, informações prévias, modelo, ferramentas disponíveis e orçamento comparáveis. Registrar diferenças inevitáveis, trabalho manual e ferramentas realmente usadas. A intervenção precisa funcionar e chegar ao agente: falhar antes de fornecer contexto invalida uma conclusão sobre seu benefício. Quando viável, alternar a ordem e cegar o julgamento para reduzir aprendizado e preferência do avaliador.

Congelar tarefas e fontes antes de escolher a variante, manter alvos inéditos separados de casos usados para ajuste e relatar ganhos e perdas por caso. Uma ablação muda um fator por vez. Bytes de contexto não são tokens, custo monetário ou qualidade; redução de bytes só sustenta a redução medida. Dados ausentes não recebem custo zero. Não somar tudo num escore que esconda perdas ou ausência de verificação.

O aceite de cada investigação deve responder aos cinco itens da entrega mínima, com justificativas e pendências. Ganho de produto exige comparação efetiva; aprovação de lint, testes, vet e build é requisito técnico, sem substituir essa avaliação. Gates selados e módulos próprios conservam seu escopo; verificações do módulo raiz não os promovem.

Para o objetivo de melhorar software gerado por IA, avaliar também a fidelidade da baseline reconstruída, recomendações redundantes evitadas, oportunidades pertinentes que ampliem o caminho inicial e o trabalho exigido da pessoa para chegar a uma decisão. Quando uma mudança for aplicada, medir o critério específico prometido e verificar regressões pertinentes. Não contar sugestões, diferenças de estilo ou alterações aplicadas como melhorias comprovadas.

No modo Tekt, avaliar separadamente a fidelidade da intenção reconstruída, a pertinência dos vínculos prompt–código–teste e o suporte das divergências apontadas. Incluir casos com implementação divergente, prompt desatualizado e implementação conforme cuja abordagem mereça questionamento, admitindo também a conclusão de que nenhuma mudança se justifica. Em projetos sem Tekt, conferir que o resultado não inventa prompts, não exige sua criação e explicita os limites da intenção inferida. Esses são critérios de avaliação futuros, não novos gates automatizados já executados.

## Implementação atual e lacunas

| Capacidade atual | Base de implementação ou contrato | Limite atual |
| --- | --- | --- |
| Descoberta, coleta e contexto de exploração | [Visão e comandos](../documentacao/produto.md), [seleção de passagens](../../01_core/usecase/insight_passages.go) | Busca e seleção lexicais limitadas; variedade estrutural não mede novidade conceitual |
| Expansão de consultas da jornada de reúso | [Porta de expansão](../../01_core/usecase/semantic_expander.go), [adaptador lexical](../../03_infra/lexical/expander.go), [composição](../../04_wiring/main.go) | O adaptador composto é lexical; a nomenclatura da porta não implica LLM interno |
| Exploração para IA e continuidade de trilhas | [Contrato de exploração](exploracao-de-vizinhancas-v1.md), [ADR-0017](../ADR/ADR-0017-contexto-de-exploracao-para-ia.md) | Prepara contexto e tarefas; não interpreta por modelo dentro do comando |
| Formulação de ideias de algoritmos | [Caso de uso](../../01_core/usecase/algorithm_insight.go), [passo 0155](../passos/0155-descobrir-principios-e-decisoes-no-xerj.md) | Confere vínculos aos bundles; raciocínio e relação com alvo são declarados, efeito não verificado |
| Análise e comparação de insights | [ADR-0010](../ADR/ADR-0010-investigacao-offline-de-insights.md), [visão atual](../documentacao/produto.md#investigação-independente-de-insights) | Avaliações e observações fornecidas têm escopo explícito; agrupamento não decide equivalência ou benefício |
| Decisão de reúso | [Regras executáveis](../../01_core/usecase/reuse_decision.go) | Aplica políticas próprias; não cobre todo o valor dos insights |
| Ganho de investigação, de criatividade ou de desempenho no alvo | [História e experimentos](../documentacao/historia-do-bateia.md) | Há medições locais e hipóteses; não há demonstração geral desses ganhos |

A fronteira de produto a validar é uma investigação completa em que o contexto recuperado leve a uma comparação ou experimento melhor, com baseline e critérios definidos antes da execução. Este contrato não escolhe um novo backend, não promove pilotos ao produto e não autoriza uma reescrita geral.
