# Contratos consolidados

O [contrato de produto v1](produto-bateia-v1.md) define propósito, responsabilidades de busca, LLM e verificação, limites e critérios de avaliação. É uma consolidação de produto, sem criar schemas ou afirmar implementação integral.

Os contratos funcionais desta pasta reúnem regras compartilhadas entre prompts proprietários de uma capacidade. A autoridade estrutural permanece nas [regras canônicas](../../.agentrules), nos ADRs e no [mapa de responsabilidades](../arquitetura/README.md). Um contrato funcional não concede exceções às camadas Tekt.

| Capacidade | Contrato vigente | Aceitação | Origem da consolidação |
| --- | --- | --- | --- |
| Memória, aprofundamento e expansão de vizinhanças | [Exploração v1](exploracao-de-vizinhancas-v1.md) | [Matriz v1](exploracao-de-vizinhancas-aceitacao-v1.md) | [Passo0146](../passos/0146-consolidar-prompts-de-exploracao.md), após0142–0145; correção ex-ante no [passo0147](../passos/0147-corrigir-limites-e-verificar-contratos-de-exploracao.md) |

O [contrato de coleta e serialização de evidências v1](coleta-e-serializacao-de-evidencias-v1.md) reúne a admissão de planos, vínculo de origem e estabilidade de bundles do passo0158, com critérios EVD-01–05 e limites de compatibilidade histórica.

O [contrato de integridade de entradas e replay v1](integridade-de-entradas-e-replay-v1.md) declara ALG-01/DEC-01 do [passo0166](../passos/0166-validar-bytes-testemunhos-e-politicas.md): bytes originais na formulação e política de reúso finita. EVD-20/21 ampliam o contrato de coleta para testemunhos pertinentes e codificação da releitura técnica, preservando registros anteriores.

O [passo0167](../passos/0167-isolar-calibracao-e-validar-fontes-de-sintese.md) amplia esse contrato com CAL-01 (isolamento das ideias), CMP-01 (conexões repetidas), SYN-01 (identidade da execução) e SYN-02 (cursores não revisitados), sem modificar recibos históricos.

O [passo0168](../passos/0168-preservar-integridade-e-determinismo-do-oraculo.md) acrescenta ASS-01–04 (selo/variantes/gates/grounding do oráculo), MCDA-01 (escalas extremas) e MKT-01 (consolidação estável), preservando o acervo histórico.

O sufixo v1 identifica o recorte dos formatos públicos existentes; não cria um novo schema. Consolidar texto não prova que todo o código nasceu desse texto ou que todos os critérios estão cobertos. Divergências conhecidas devem aparecer no contrato e na matriz. Novas mudanças de comportamento exigem intenção ex-ante e verificação próprias. Consulte o [guia de prompts](../documentacao/escrever-prompts.md).

## Propostas em discussão

- [Aprofundamento dirigido — proposta v1](aprofundamento-dirigido-v1.md) e [matriz de aceitação proposta](aprofundamento-dirigido-aceitacao-v1.md): consolidação dos ensaios de preservação incremental, orçamento adicional, localização e ampliação explícita de escopo. Ainda sem implementação, schema ou comando produtivo; inclui o mapa dos prompts futuros e das extensões condicionais.

- [Primeira fatia offline — especificação proposta](aprofundamento-dirigido-offline-v1.md): schema novo declarativo, tetos explícitos, localização Go e preservação incremental; [prompts de implementação e testes em rascunho](aprofundamento-dirigido-offline-v1/README.md). Especializa a proposta lógica; não materializa API ou comando.

A primeira fatia offline é materializada pelo [passo0170](../passos/0170-materializar-aprofundamento-dirigido-offline.md), com seus próprios prompts e API. A proposta ex-ante e os ensaios permanecem preservados; consultar o passo e a bancada para o alcance verificado.

- [Revisão dirigida — proposta v1](revisao-dirigida-v1.md), [aceitação proposta](revisao-dirigida-aceitacao-v1.md) e [mapa de prompts/rascunhos](revisao-dirigida-prompts-v1.md): ciclo atribuído de lacunas, histórico preservado, orçamento compartilhado e critérios de parada sobre a API offline existente. Ainda sem implementar revisão ou alterar prompts ativos.

A revisão dirigida offline é materializada pelo [passo0171](../passos/0171-materializar-revisao-dirigida-offline.md), com [formato/interface próprios](revisao-dirigida-offline-v1.md) e registro de [comparação controlada](../../lab/bancada/insights/directed-review-implementation/README.md). As propostas e ensaios anteriores permanecem intactos.
