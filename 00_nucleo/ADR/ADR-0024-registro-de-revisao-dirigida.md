# ADR-0024 — Registro próprio de revisão dirigida offline

**Decidido na materialização0171,2026-11-16.** Registro da decisão; a intenção ex-ante está no [passo0171](../passos/0171-materializar-revisao-dirigida-offline.md) e na [especificação concreta](../contratos/revisao-dirigida-offline-v1.md), publicados antes do Go. Não atribuir este ADR como causa retroativa dos pilotos ou do código anterior.

A revisão dirigida usa artefato opt-in separado, preservando relatórios, IDs e instruções dos modos antigos. Seu núcleo puro valida referências, eventos e orçamento, mas o agente fornece lacunas e decisões semânticas. A política versionada instrui o agente a justificar pedidos e parar; não existe modelo ou loop no núcleo. Um registro serial recebido não autentica orçamento global entre processos ou estados ocultos.

A CLI review adapta um passo explícito em stdout. O chamador persiste despacho antes de execute; resultado perdido exige incerteza e parada, não crédito/retry. Isso é mais verboso que uma chamada única, mas torna o débito observável e recuperável sem fingir exatamente uma execução distribuída. Context e avaliações têm históricos distintos ligados por referências; enums nativos de evidência não são promovidos.

RV1 usa a definição C1 por wrappers e namespaces próprios, sem mudar helpers/IDs legados. O novo formato tem limites de estado/transporte e replay de transições. Artefato original literal e Context-base ficam preservados, com origem declarada e integridade, sem promessa de autenticidade externa. Aquisição remota, importação geral de cartões e julgadores/modelos são outras capacidades.

A comparação deve separar ganhos mecânicos da qualidade de conclusões. Recuperação igual sob o mesmo pedido não é regressão nem melhora de seletor. Limites novos evitam despachos fora da política de revisão, mas a API deepen antiga continua com seu contrato próprio. A semântica de uma citação válida exige avaliação externa.
