# Domínio e codec — intenção nova, L1

Contrato normativo: [O1–O7](../../../contratos/aprofundamento-dirigido-offline-v1.md); [schema declarativo](../../../../lab/bancada/insights/directed-context-offline-spec/schema.json). Estado: intenção publicada antes da materialização, passo 0170.

**Estado:** intenção publicada para o passo0170. **Arquivo proprietário:** `00_nucleo/prompts/01_core/domain/insight_directed_context.md`; código em `01_core/domain/insight_directed_context.go`. Não editar o domínio antigo de exploração.

## Contrato e interface

Consumir a especificação offline O1–O6 e o schema local, acessíveis no índice deste pacote. Definir InsightDirectedContextRequest/Report e tipos de source/seed/header/round/targets/scopes/excerpts/counters/errors, com tags JSON que espelhem os campos e null/arrays exigidos. Nenhum campo `any` para seletor, contador ou resultado: tratar as variantes discriminadas com validação estrita e sem perda de null versus zero. Nenhum import de parser/usecase/infra.

O domínio possui o codec C1 e derivação dos namespaces dsource_/dscope_/dex_/dctx_ e request_sha256, exclusivamente para estes tipos. Não modificar canonicalJSON/contentHash ou a codificação de outros contratos. Expor helpers puros de canonicalização/identidade que devolvam erro para valores não representáveis; nunca ignorar falha de marshal ou substituir bytes inválidos. Limites numéricos têm fonte única na seção O3; organizar constantes desta capacidade com esse ownership, sem reutilizar constantes de APIs antigas por conveniência.

## Comportamento e limites

Conservar strings, origem externa, arrays e ordem de alvos/rodadas. Somente manifesto de arquivos é conjunto ordenado por path UTF-8; não ordenar sequências. C1 tem escapes e inteiros definidos em O5; bytes UTF-8 precisam ser conferidos ANTES de usar marshal para medir/canonicalizar, preservando U+FFFD literal. Floats e valores não finitos não entram no domínio. IDs de scope/excerpt derivam de conteúdo/posição/método segundo O5, não de endereços de memória, relógio ou mapa Go.

Definir ErrDirectedContextWorkLimit (trabalho de admissão) e ErrDirectedContextOutputLimit (serialização) sem embutir dados/segredos da fonte; reutilizar ErrInvalidRunInput/ErrIntegrity para seus contratos atuais. Tipo de resultado separa execução da rodada, cobertura de scope, NOT_ASSESSED e UNVERIFIED; não incluir booleano de suficiência automática. Tipos não executam arquivos/schema nem fazem I/O, relógio, rede, crypto rand ou acesso a Lab.

## Aceite e origem

Consumir ADI-T01–06, T13, T17–19 e o prompt de testes correspondente. Validar round-trip de valores JSON, byte versus caractere, canonicalização/IDs e não mutação com dados sintéticos. Os ensaios são motivação, não código a copiar ou novas expectativas retroativas. Cabeçalhos futuros Crystalline Lineage devem apontar ao destino canônico publicado antes da materialização.
