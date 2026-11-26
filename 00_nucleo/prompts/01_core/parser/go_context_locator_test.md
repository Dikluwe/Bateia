# Testes do localizador físico Go

Contrato normativo: [O1–O7](../../../contratos/aprofundamento-dirigido-offline-v1.md); [schema declarativo](../../../../lab/bancada/insights/directed-context-offline-spec/schema.json). Estado: intenção publicada antes da materialização, passo 0170.

**Arquivo proprietário:** `00_nucleo/prompts/01_core/parser/go_context_locator_test.md` → `01_core/parser/go_context_locator_test.go`. Consumir O3/O4, sem deduzir expectativas do AST retornado pelo próprio código testado.

Fixtures inline autorais com faixas literais esperadas: função curta, declaração sem body, função grande, método valor/ponteiro, receiver genérico, nomes homônimos de tipos distintos, símbolo ausente, função falsa em comentário/string. Verificar falta de receiver ambígua; receiver exato distingue, inclusive quando a candidata correta vem depois da oitava definição; colisões não são ordenadas como resolução implícita. Fonte Go sintaticamente válida mas semanticamente inválida não ganha alegação de type-check.

Unicode/CRLF/EOF sem LF devem conservar posições físicas/bytes. Fixture com `//line forged.go:999999` deve continuar referenciada no path e nas linhas físicas da entrada; não usar o modo ajustado como oráculo. Comentário de documentação anterior não pertence à definição; nenhum intervalo corta byte ou inventa terminador. Duas declarações na mesma linha produzem faixas de linhas completas, sem alegar isolamento de tokens.

Testar `.go` versus outro sufixo, fonte inválida/vazia, teto de bytes e teto+1, limite de nós e excesso, cancelamento antes da chamada e durante walk por contexto controlado. Em work-limit/parse error/cancelamento não aceitar índice parcial útil. Não exigir prazo de cancelamento dentro de go/parser nem introduzir relógio em L1.

Conferir compatibilidade do extrator legado com seus consumidores, sem regravar seus goldens. Nenhum disco, parser externo, modelo, execução de código ou import de Lab. ADI-T08–11/T19.
