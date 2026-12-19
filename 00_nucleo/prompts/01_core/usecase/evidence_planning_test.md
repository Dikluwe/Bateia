# Prompt proprietário — `01_core/usecase/evidence_planning_test.go`

Origem L0 exclusiva de `01_core/usecase/evidence_planning_test.go`, criada na atomização de `evidence.go`.

## Obrigação

Verificar de forma determinística parseRepositoryReference e uniqueSortedFolded, sem rede, relógio ou ordem acidental. Os testes abrangentes do comportamento continuam em `evidence_test.go`.

## Restrições

- manter o arquivo na camada e no pacote atuais;
- não relaxar validações para satisfazer testes.
