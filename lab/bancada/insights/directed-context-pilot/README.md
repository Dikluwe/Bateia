# Piloto de localização e contexto dirigido — 2026-11-16

**Resultado:** é viável localizar funções Go pelo nome e devolver sua definição sem o agente fornecer linhas. Quando a definição não cabe, a seleção lexical de statements continua podendo omitir partes necessárias. O piloto não promove capacidade ao produto e não justifica chamar um recorte de semanticamente suficiente.

O protótipo fica exclusivamente no Lab; não há comando produtivo novo, mudança de schema/default, implementação em L1–L4 ou dependência produtiva do Lab. [Prompt e protocolo anteriores à execução](../../../../00_nucleo/prompts/lab/bancada/insights/directed-context-pilot/main.md), [casos congelados](cases.json), [fingerprints anteriores às medidas](exante-sha256.json), [medição](measurement.json). O [inventário inicial](inventario-inicial.json) identifica HEAD, status e os 7.077 arquivos preexistentes. Nenhum estudo anterior foi reescrito.

## O que foi comparado

Quatro perguntas em inglês sobre o próprio Bateia: ReviewAlternatives, seleção por metadados, estado da comparação e ordem da expansão de vizinhança. São perguntas/rótulos manuais em projeto conhecido, fixados antes de implementar/executar variantes. O caso ReviewAlternatives já tinha sido investigado; os outros três não constituem holdout independente. Nenhum avaliador independente ou LLM novo julgou suficiência. Os intervalos rotulados são critérios verificáveis de cobertura, não toda resposta válida possível.

Cada chamada recebe o MESMO arquivo congelado e conferido com blob do HEAD `fa5edcfaebd176aee8ce03eecff5244567c08969`. Os braços dirigidos não recebem os rótulos, exceto o controle por intervalo, explicitamente privilegiado. Nenhum pedido conhece linhas por meio do localizador nos modos arquivo/símbolo.

| Braço | Entrada e política |
| --- | --- |
| `current` | CLI real `idea insights explore`, pergunta e bundle de um arquivo; sem review/algorithm; até 8 passagens. O contrato atual devolve um vencedor por arquivo, até 16 linhas/2.048 bytes |
| `file` | Arquivo e pergunta; AST nativa Go. Entregar arquivo inteiro se couber; caso contrário selecionar funções/statements por matches literais |
| `symbol` | Arquivo, nome exato e pergunta; mesma política, limitada à definição resolvida. Entregar definição inteira se couber |
| `range` | Intervalos conhecidos previamente: oráculo, não descoberta. Devolver todo o pedido somente se couber |

Nos modos parciais, a política experimental ordena matches de termos distintos da pergunta, tamanho crescente e linha crescente; seleciona até 8 spans sem sobreposição. Os termos são os retornados pela API real para a mesma pergunta. Não houve retuning após os resultados. Nome exato só resolve função/método Go, não referências, tipos, aliases, overloads ou chamadas transitivas. Métodos homônimos ficam AMBIGUOUS, sem escolha arbitrária. Outros idiomas ficam UNSUPPORTED; não há fallback textual oculto.

Uma rodada, um arquivo até 256 KiB, até 10.000 nós AST; tetos de saída de 2/4/12 KiB (2.048/4.096/12.288 bytes). Contabilizar bytes de trechos UTF-8 separadamente dos bytes de fonte examinados. Metadados/pedidos/logs não entram nesse teto: não é limite de tokens ou custo total. A linha original completa, com seu terminador, é preservada nos braços dirigidos. Para comparar localização da CLI atual, o runner repõe apenas o LF final da linha a partir da fonte depois de conferir seu trecho; os contadores abaixo usam essa projeção, que pode acrescentar um byte por cartão sobre a API histórica.

## Cobertura dos intervalos requeridos

São quatro casos por teto, não12tarefas independentes. Todos os intervalos de um caso precisam estar cobertos; um intervalo não é completado somando fragmentos. A conjunção de intervalos permite evidências complementares explicitamente rotuladas.

| Teto por chamada | Atual | Arquivo AST | Símbolo AST | Intervalos-oráculo |
| --- | ---: | ---: | ---: | ---: |
| 2KiB | 0/4 | 2/4 | 2/4 | 4/4 |
| 4KiB | 0/4 | 3/4 | 3/4 | 4/4 |
| 12KiB | 0/4 | 4/4 | 4/4 | 4/4 |

**Não interpretar essa tabela como superioridade de produto.** O modo atual conserva um trecho por arquivo, mesmo quando o teto do ensaio é maior; as variantes mudam segmentação, quantidade e tamanho de trechos. O símbolo também é informação adicional fornecida pelo agente. No teto12KiB, os arquivos inteiros cabem: a recuperação de4/4 não demonstra qualidade do ranking. `range` recebe respostas de localização privilegiadas e não é uma alternativa automática.

## Caso concreto ReviewAlternatives

Pergunta: **How does ReviewAlternatives preserve initial cards when MaxPassages is full?**

Sem linhas no pedido, `symbol` localizou `selectInsightPassages` nas linhas 37–242. A definição contém 8.187 bytes; o arquivo inteiro contém 9.757 bytes.

| Teto | O que o modo símbolo entregou | O que faltou para o critério do caso |
| --- | --- | --- |
| 2KiB | 1.459 bytes; inclui laço inicial 119–156 e linha237, entre outros statements | Condição de entrada da revisão e sequência de append/truncamento rotulada; PARTIAL |
| 4KiB | 3.503 bytes; inclui ramo 157–239 e outros statements | Laço inicial 119–156; PARTIAL |
| 12KiB | 8.187 bytes, definição 37–242 inteira | Nenhum dos intervalos rotulados ficou fora; COMPLETE apenas estrutural |

O problema com 4 KiB não é localizar a função errada: a seleção parcial omite uma peça necessária ao critério fixado. O resultado devolve os intervalos omitidos, permitindo uma leitura posterior por localizador já encontrado; este piloto não implementa escolha automática da próxima leitura. A cobertura do laço inicial estava presente em 2 KiB e foi perdida em 4 KiB: mais orçamento não garante seleção parcial monotônica. Não ajustamos a política para corrigir esse caso depois de observá-lo.

Com a definição completa, a leitura permite estabelecer a ordem seleção inicial → acréscimos → truncamento que preserva o prefixo. Isso responde ao comportamento local já investigado; testes de chamadores, limites de execução e utilidade continuam com escopo próprio. Esta rodada não executou fontes ou teste de ReviewAlternatives novamente: executou os controles do novo harness e a CLI real de exploração.

## Outros casos e custo observado

- Seleção contextual: os modos dirigidos cobriram 98–107 já em 2 KiB; a função completa cabe em 4 KiB. O atual mostrou 129–144, sem o filtro rotulado.
- Comparação: em 2 KiB, a CLI atual mostrou o estado/limitações, mas não a atualização sob BOTH_DECLARED; a seleção dirigida mostrou o outro lado e omitiu estado/limitações. Em4KiB reuniu os dois. Isso mostra a necessidade de evidência complementar, sem promover equivalência semântica.
- Expansão: função 14–54 cabe em 2 KiB e mostra a ordem fronteira → fila → conclusão. Ler o corpo não comprova o comportamento das funções delegadas.

Em 12 KiB, entregar os quatro arquivos completos somou 23.423 bytes e entregar as quatro funções somou 16.375 bytes. Os mesmos 23.423 bytes de fontes foram examinados em cada braço/teto: reduzir saída não reduziu aquisição. Não medimos latência produtiva, tokens, custo monetário, ganho de raciocínio ou qualidade da decisão. O conjunto inclui um arquivo pequeno e é pequeno/selecionado demais para generalizar.

## Controles e verificações

Os 17 controles de `evaluate.py` passaram antes das medidas: função curta/limites exatos; Unicode/CRLF; símbolo ausente; homônimos; parse Go inválido; idioma não suportado; hash adulterado; orçamento zero; intervalo inválido; intervalo que excede teto; bytes UTF-8 inválidos; símbolo grande com evidência lexicalmente diferente omitida; linha maior que teto não cortada; validador recusa literal, contador, COMPLETE e omissão falsos.

O validador Python confere hashes, bytes, localizadores, não sobreposição, tetos e complemento exato das omissões para as 48 saídas (4 casos × 3 tetos × 4 braços). A localização AST é experimental, não uma extensão do extrator produtivo. Código do localizador e validador foram escritos pelo mesmo agente: são verificações distintas, sem independência de autoria. Completude estrutural não vira suficiência semântica. Os fingerprints ex-ante permaneceram idênticos após a medição.

O [registro de verificação](verification.json) conserva os comandos e códigos do gate canônico: lint cristalino sem violações, auditorias arquiteturais 0129/0131/0145, `go test ./...`, `go vet ./...`, build de `./04_wiring` em `/tmp` e diff-check passaram. A execução teve permissão de loopback para testes httptest e cache normal de Go; assinatura Git de fixtures desativada somente no processo pelo runner. Os controles Python e as chamadas da CLI do piloto foram executados, não apenas os testes Go. Logs completos ficam em `/tmp/bateia-directed-verification`; seus hashes estão no registro. Gates selados com módulo próprio e os experimentos antigos não foram reexecutados ou promovidos pela suíte raiz.

A [conferência de preservação](preservation.json) verificou os 7.077 arquivos iniciais: zero mudanças ou exclusões, HEAD preservado. Adições restritas a esta bancada e ao novo prompt do piloto. O [manifesto desta entrega](manifest.json) é novo e não substitui qualquer recibo histórico. Não houve commit ou push.

## Decisão para a próxima conversa

Há suporte para especificar **localização por símbolo e entrega integral quando cabe**, com método/ambiguidade/omissões explícitos. Não há suporte para declarar resolvida a seleção automática dentro de funções grandes ou a percepção autônoma de lacunas. Antes de promover, precisamos de outros projetos/linguagens, casos não usados no desenho e julgamento da utilidade dos pedidos seguintes.

Para os contratos propostos: separar `localizado`, `unidade integral/parcial` e a avaliação de suficiência pelo agente; registrar limites de entrada/trabalho/saída; permitir continuar por intervalos omitidos sem obrigar o agente a adivinhar linhas inicialmente. Testar se continuidade incremental deve preservar trechos já obtidos, pois o seletor parcial atual do piloto pode trocá-los quando o teto muda. Não alterar ReviewAlternatives para acomodar esses resultados.

## Reprodução

Na raiz, Go conforme go.mod e Python 3, com saída nova:

```bash
GOCACHE=/tmp/bateia-alinhamento-go-cache go build -o /tmp/bateia-directed-locator ./lab/bancada/insights/directed-context-pilot
GOCACHE=/tmp/bateia-alinhamento-go-cache go build -o /tmp/bateia-directed-baseline ./04_wiring
PYTHONDONTWRITEBYTECODE=1 python3 lab/bancada/insights/directed-context-pilot/evaluate.py \
  --locator /tmp/bateia-directed-locator --bateia /tmp/bateia-directed-baseline \
  --output /tmp/bateia-directed-replay.json
```

`measurement.json` é a primeira execução completa, sem reparo ou ajuste posterior. A admissão confronta os arquivos atuais com seus hashes/âncoras e com o blob registrado antes de chamar qualquer braço medido. Saída existente é recusada. Manter originais e usar `/tmp` na reprodução.
