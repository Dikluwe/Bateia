# Continuação dirigida em outros recortes do Bateia — 2026-11-16

**Resultado:** manter os trechos anteriores funcionou nos cinco casos; isso não implicou continuar lendo em todos. Dois casos já tinham evidência local suficiente e pararam sem novos trechos; a comparação resolveu sua lacuna com 1.933 bytes adicionais; o checkpoint resolveu somente a dúvida sobre precondições; a pergunta ampla de cancelamento exigiu outro escopo.

Tudo permanece no Lab, sem alteração do produto, de schemas/defaults ou de registros anteriores. [Protocolo anterior às execuções](../../../../00_nucleo/experimentos/continuacao-dirigida-outros-casos-2026-11-16.md), [pesquisa local](research.json), [perguntas novas congeladas](new-cases.json), [contextos iniciais novos](new-initial.json), [pedidos em inglês](requests.json), [medição](measurement.json), [código e controles](evaluate.py).

## Origem dos casos e ordem das decisões

Os contextos symbol/2 KiB de metadados, comparação e expansão vêm do [piloto dirigido](../directed-context-pilot/README.md); não foram regenerados. O caso ReviewAlternatives já foi tratado no [ensaio de continuação](../directed-continuation-pilot/README.md) e não entrou de novo no agregado.

Para pesquisar outras partes do Bateia, consultamos o mapa de responsabilidades, os prompts proprietários, código e testes de duas capacidades:

| Parte pesquisada | Pergunta em inglês usada com a CLI real do Bateia | Intenção e testes pertinentes |
| --- | --- | --- |
| Elegibilidade de checkpoint — L1 | How does EvaluateEvidenceCheckpoint reject causal changes before reading only the required artifacts and returning the first impediment? | [Prompt](../../../../00_nucleo/prompts/01_core/usecase/evidence_checkpoint.md), [implementação](../../../../01_core/usecase/evidence_checkpoint.go), [testes](../../../../01_core/usecase/evidence_checkpoint_test.go) |
| Cancelamento de fila — L3 | Does LocalQueue Cancel immediately free queued capacity and guarantee that a running handler has stopped before returning? | [Prompt](../../../../00_nucleo/prompts/03_infra/runworker/local_queue.md), [implementação](../../../../03_infra/runworker/local_queue.go), [testes de cancelamento](../../../../03_infra/runworker/local_queue_step0026_r2_test.go) |

Foi pesquisa no repositório, sem busca externa na web. A CLI `idea insights explore` real admitiu um bundle do arquivo e forneceu os termos da pergunta em inglês. O localizador experimental anterior recebeu esses termos, arquivo e símbolo, com teto inicial de 1 KiB. A resposta inicial foi preservada. A CLI serviu à admissão/termos; o modo por símbolo é do Lab, não um comando do produto. Os dois arquivos foram conferidos com hashes/âncoras e blobs do HEAD do inventário.

As novas perguntas/rótulos e o protocolo foram congelados ANTES das seleções iniciais em [initial-exante-sha256.json](initial-exante-sha256.json). Após ler os contextos efetivamente entregues, o agente escreveu os pedidos dirigidos e os congelou ANTES de qualquer continuação em [continuation-exante-sha256.json](continuation-exante-sha256.json). Essa adaptação ao contexto inicial é parte da investigação; não houve ajuste depois dos resultados da continuação. Rótulos não são entregues à seleção.

O mesmo agente fez curadoria, implementação e julgamento, tendo lido fontes na preparação. Não é descoberta cega, holdout independente de projeto ou medida de utilidade geral. Leituras de curadoria não são contadas como contexto entregue nos braços; o experimento mede composição e limites, não o custo total dessa investigação.

## Orçamento e política

Cada caso conserva integralmente o contexto anterior, com recibo/hash/localizadores. Uma rodada principal tem teto adicional de 2.048 bytes e quatro novos trechos; acumulado até 6.144 bytes/12 trechos. Arquivo até 256 KiB, mesma versão. Nos casos com pedido de leitura, o controle de 512 bytes parte separadamente do MESMO contexto inicial, sem somar tentativas ou aumentar automaticamente o teto.

O agente pode declarar parada com razão explícita. Isso não é um classificador semântico do binário. Caso peça leitura, fornece uma linha já entregue como anchor e uma direção before/after; a política considera somente intervalos omitidos inteiros desse lado, dos mais próximos aos mais distantes. Não divide intervalos grandes nem busca outro símbolo. Generalizamos apenas anchor/direção e a parada declarada, sem modificar o piloto anterior.

Hash e recibo são conferidos mesmo nas paradas sem trecho novo: zero bytes entregues não significa zero trabalho. O orçamento mede trechos UTF-8; pedidos, metadados, testes e custo de modelo não foram medidos.

## Resultado principal por caso

| Caso | Inicial | Adicional consumido, teto 2 KiB | Resultado e razão para parar |
| --- | ---: | ---: | --- |
| Seleção contextual de metadados | 1.970 bytes | 0 | O contexto já mostra zero-match → continue e a precedência lexical sobre cobertura/autor. Encerrar a dúvida local; função continua parcial |
| Estado da comparação | 2.047 bytes | 1.933 | Recuperou inicialização/limitações antes do laço de tipos. Agora há suporte para separar BOTH_DECLARED/estado PARTIAL de efeito UNVERIFIED; encerrar a dúvida local |
| Ordem da expansão | 1.639 bytes | 0 | Função inteira já mostra fronteira → fila de aprofundamento → conclusão. Encerrar essa pergunta; não inferir comportamento dos delegados |
| Checkpoint de evidência | 485 bytes | 1.659 | Recuperou guardas anteriores ao registro de artefatos. Falta o fluxo posterior de leitura/erros para responder à pergunta ampla; rodada encerrada com pendência |
| Cancelamento de fila | 326 bytes | 0 | Cancel está inteiro, mas a pergunta de capacidade/terminação exige Reserve e worker fora do escopo admitido. Parar e propor uma extensão explícita de escopo |

Não somar casos de parada já suficiente com casos resolvidos pela recuperação para anunciar taxa de ganho. Os três contextos antigos começam com teto 2 KiB; os dois novos com 1 KiB. São condições diferentes, não um benchmark agregado de eficiência.

### Comparação: uma lacuna resolvida

Pedido em inglês: preservar os trechos e ler o que antecede `for _, kind := range kinds {` para conferir a inicialização do relatório antes de BOTH_DECLARED alterar seu status. A linha está no contexto inicial. O seletor não recebe números de linha ou os intervalos esperados.

A continuação principal recuperou o intervalo que contém `EffectState: "UNVERIFIED"`, as limitações e o início dos loops. A parte anterior já mostrava `BOTH_DECLARED` levando a `ImprovementPartial`, além de lacunas semânticas por linha. Juntas, essas peças sustentam a interpretação local de que disponibilidade de declarações não promove efeito nem equivalência. O resultado estrutural continua PARTIAL: não lemos toda a função.

O controle de 512 bytes acrescentou 338 bytes, mas saltou o intervalo maior que continha a inicialização. A lacuna persistiu. Não houve nova tentativa automática a partir desse controle.

### Checkpoint: uma dúvida local resolvida, pergunta ampla pendente

O contexto inicial mostrava o registro dos artefatos obrigatórios e fragmentos da consulta ao leitor, mas omitia as validações causais e o tratamento dos erros.

Pedido: preservar tudo e ler antes de `required := map[string]bool{...}`, linha já entregue, para estabelecer quais guardas precedem as leituras. Com 2 KiB adicionais, apareceram os checks de status/schema/hashes/modelo/versões e leitor. Esse material sustenta que essas rejeições ocorrem antes das consultas aos artefatos.

**Ainda não basta para a pergunta ampla sobre primeiro impedimento nas leituras.** O foco before não busca o bloco posterior de retorno em erro de leitura ou hash divergente. Próximo pedido justificável, não executado neste ensaio: usar como anchor a chamada ao leitor já mostrada e pedir as omissões posteriores dentro do mesmo símbolo, com orçamento próprio. Não afirmar a ordem completa só porque várias precondições foram recuperadas.

No controle de 512 bytes, só couberam 3 bytes: uma chave/linha sem contribuição para a dúvida. É um resultado negativo da política de intervalos inteiros; conteúdo novo não equivale a progresso investigativo. Não alteramos a política para melhorar esse caso.

### Fila: definição completa não responde ao sistema inteiro

O corpo de Cancel mostra marcar jobQueued como jobCancelled ou chamar a função de cancelamento de um jobRunning, retornando em seguida. Mas não mostra como a fila conta capacidade ou quando o estado é removido.

O agente declarou `SCOPE_EXTENSION_REQUIRED` antes de solicitar trechos: a seleção atual admite apenas Cancel. O próximo pedido proposto identifica Reserve e worker no mesmo arquivo/snapshot; não inventa linhas e não amplia o escopo silenciosamente.

Na leitura de curadoria, fora do contexto medido, encontramos os pontos relevantes: Reserve usa reserved+len(states), o worker ignora/remove queued cancelado e limpa o estado do ativo após o handler. Esses achados orientam o pedido seguinte, mas **não são atribuídos ao pacote de continuação que ficou restrito a Cancel**. O contrato do prompt distingue sinalizar cancelamento de publicar estado ou concluir execução. Comportamento concorrente precisa dos testes apropriados, sem transformar chamada a cancel() em garantia de término síncrono do handler.

## Verificação, limites e preservação

Os 26 controles passaram: 19 herdados de retenção/integridade/orçamento e sete novos cobrindo direção before/after, parada declarada sem texto novo, anchor ausente, intervalo que não cabe e direção inválida. O auditor recalcula bytes, literais, omissões, sobreposição e recibo. Foram validadas sete saídas: dois controles de 512 bytes, duas rodadas principais de leitura e três paradas declaradas.

A cobertura usa união das linhas do mesmo snapshot, como no ensaio anterior de continuação. Nos rótulos: metadados e expansão já estavam cobertos; comparação passou de um intervalo ausente a todos cobertos; checkpoint passou de nenhum a dois dos três grupos; Cancel permaneceu um dos três. Esses números não substituem julgamento de suporte ou medição dinâmica. A suficiência/parada é decisão atribuída ao agente, congelada nos pedidos e explicada aqui, não resultado automático de um campo COMPLETE.

Os registros [verification.json](verification.json), [preservation.json](preservation.json) e [manifest.json](manifest.json) conservam verificação e identidade da entrega. Nenhum manifesto anterior é substituído. Gates selados com módulo próprio continuam fora da suíte raiz. Não houve commit ou push.

`make verify` passou: lint cristalino sem violações, auditorias 0129/0131/0145, suíte raiz Go (inclui os testes existentes dos recortes pesquisados), vet, build em `/tmp` e diff-check. A execução usou cache normal de Go e permissão de loopback para httptest; assinatura de fixtures desativada somente no processo pelo runner. Logs em `/tmp/bateia-transfer-verification`, identificados por hash no registro. Os 26 controles Python e as sete saídas experimentais foram executados/conferidos nesta rodada. Não houve reexecução de módulos selados ou estudos anteriores.

O inventário final conferiu os 7.098 arquivos preexistentes: nenhuma alteração ou exclusão, HEAD preservado. As únicas adições são esta bancada e o novo protocolo em `00_nucleo/experimentos`. Os dois conjuntos de fingerprints ex-ante continuam idênticos, sem retuning.

## Reprodução

A execução principal usa os contextos iniciais congelados e não precisa regenerá-los:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 lab/bancada/insights/directed-continuation-transfer/evaluate.py \
  --output /tmp/bateia-continuation-transfer-replay.json
```

Destino existente é recusado. Arquivos atuais precisam corresponder aos hashes dos contextos iniciais; derivações ou recibos inválidos interrompem antes de publicar. `measurement.json` é a primeira execução completa, sem reparo ou ajuste posterior da política.
