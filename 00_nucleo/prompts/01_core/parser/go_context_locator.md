# Localizador Go em memória — intenção nova, L1

Contrato normativo: [O1–O7](../../../contratos/aprofundamento-dirigido-offline-v1.md); [schema declarativo](../../../../lab/bancada/insights/directed-context-offline-spec/schema.json). Estado: intenção publicada antes da materialização, passo 0170.

**Arquivo proprietário:** `00_nucleo/prompts/01_core/parser/go_context_locator.md` → `01_core/parser/go_context_locator.go`. API pura: LocateGoContext(ctx, path, content, GoContextLimits) devolve GoContextIndex ou erro; índice contém funções/métodos, receiver normalizado, limites físicos, bytes parseados e nós visitados. Tipos locais do parser não contêm transporte, arquivos abertos ou runtime.

Consumir O3/O4: path termina exatamente em `.go`; fonte já congelada, validar UTF-8/tetos também na API do parser. Parse nativo go/parser/ast/token, sem type-check, imports, build tags de workspace, busca, execução, shell ou fallback regex. Não modificar ExtractGoSymbols nem sua saída antiga. Erros sintáticos e falta de suporte são diferentes de símbolo ausente.

Indexar declarações de funções/métodos, não palavras em comentários/strings. Unidade física de func até End; doc anterior não é anexado. Declaração sem body é explicitamente sintática. Use FileSet.PositionFor(pos,false) ou offsets equivalentes: diretivas //line não podem falsear arquivo ou faixa. Receiver preserva ponteiro e remove parâmetros genéricos; resolver pelo nome e, quando informado, receiver exato. Manter índice suficiente para decidir unicidade e receiver exato dentro do teto de trabalho, sem truncar a resolução em oito unidades. Somente a projeção diagnóstica limita candidatas, declarando truncamento; nome homônimo não ganha primeira escolha arbitrária.

Cobrar cada arquivo parseado uma vez por chamada; não presumir cache global. Contar nós não nulos e interromper o walk no teto; se ultrapassar, não usar índice parcial como se estivesse completo. Conferir ctx antes/depois de cada parse e durante walks; não prometer preempção instantânea dentro de uma chamada do parser padrão. Tamanho de entrada finito limita esse trecho não preemptivo. Cancelamento retorna ctx.Err, sem índice útil.

O localizador não escolhe relevância, gera IDs de ledger ou aplica orçamento de trechos. Devolver limites/language/método para o caso de uso. Consumir ADI-T08–11 e os controles negativos do prompt de testes. Cabeçalho futuro aponta ao prompt canônico publicado, sem atribuição retroativa aos pilotos.
