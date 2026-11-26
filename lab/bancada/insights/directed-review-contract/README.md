# Consolidação do contrato de revisão dirigida — 2026-11-16

Entrega documental: [contrato proposto RDI-01–09](../../../../00_nucleo/contratos/revisao-dirigida-v1.md), [aceitação futura RDI-T01–16](../../../../00_nucleo/contratos/revisao-dirigida-aceitacao-v1.md) e [mapa de prompts/rascunhos](../../../../00_nucleo/contratos/revisao-dirigida-prompts-v1.md). Não materializa a capacidade de revisão, schema novo, CLI, loop, agente autônomo ou instrução ativa.

## O que foi lido e consolidado

O [ciclo do normalizador](../review-alternatives-normalizer-cycle/README.md) fornece o caso de referência: lacuna atribuída, duas chamadas/4 KiB totais, primeira localização sem payload, segunda leitura de 2.552 bytes e avaliação local com histórico preservado. O [ensaio checkpoint/fila](../directed-context-offline-checkpoint-queue/README.md) distingue alvo completo de pergunta completa, limite adicional de acumulado e parada preservando progresso. São medições históricas somente referenciadas; não foram reexecutadas ou reclassificadas nesta consolidação.

Foram conferidos os prompts proprietários atuais de domínio/exploração/coleta, caso de uso offline, localizador Go e CLI, além do mapa Tekt/ADR-0008 e contratos de aprofundamento. O contrato novo separa o histórico de evidências do registro atribuído de avaliações, explicita orçamento compartilhado/serial/reservas, mantém a suficiência fora de Context e define paradas. O mapa distingue intenções novas obrigatórias de mudanças condicionais em exploração/transporte e componentes reutilizados intactos.

## Limites da verificação

A matriz RDI-T01–16 e os rascunhos não são testes funcionais executados. Os ensaios anteriores têm autoria única e fontes conhecidas; não comprovam qualidade geral de julgamento ou classificadores automáticos. Esta entrega não cria validação semântica por modelo no núcleo. Schema/codec/IDs, limites de entrada/saída, erros e transporte do futuro registro de revisão ainda devem ser especificados antes de Go.

O gate canônico confirma a integridade estrutural e o produto atual, não a capacidade futura. `verification.json` registra resultados/logs e verificação de links; `preservation.json` compara os hashes do inventário `before.json`; `manifest.json` identifica arquivos desta entrega, exceto o próprio manifesto. Nenhum novo pedido de contexto ou replay do ciclo fechado foi executado. Gates selados não são promovidos.

## Preservação

O inventário anterior contém 7.259 arquivos e o HEAD. A única edição em arquivo preexistente é o acréscimo de navegação em `00_nucleo/contratos/README.md`, delimitado por `navigation-addition.txt`; removê-lo apenas em memória deve restaurar seu hash inicial. Propostas/ensaios/recibos antigos, código Go, prompts ativos e alterações locais permanecem intactos. Sem commit ou push.
