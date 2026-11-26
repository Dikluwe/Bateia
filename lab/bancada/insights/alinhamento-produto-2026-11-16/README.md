# Evidências da leitura de alinhamento — 2026-11-16

Esta bancada registra a investigação documental e uma execução offline do próprio Bateia; não é benchmark novo de relevância, experimento de ganho ou gate selado. A [síntese e plano](../../../../00_nucleo/relatorios/alinhamento-produto-2026-11-16.md) distinguem fatos, inferências e trabalho futuro.

- `inventario-inicial.json`: HEAD, status e SHA-256/tamanho dos 7.067 arquivos presentes antes das adições, excluindo `.git`. Inclui estudos/documentos não rastreados. Não autentica suas afirmações.
- `protocolo.json`: pergunta e limites registrados antes de executar `explore`.
- `bundles-bateia.json`: 18 arquivos escolhidos manualmente, 88.166 bytes de conteúdo, conferidos contra blobs de `fa5edcfaebd176aee8ce03eecff5244567c08969`. Bundle incompleto de projeto único; não inclui os documentos locais de produto alterados.
- `explore-bateia.json`: saída do binário compilado do checkout, sem busca remota/modelo interno.
- `conferencia-explore.json`: oito cartões com hash integral, linhas, literal e quotas conferidos independentemente; contexto preparado, dez tarefas, novidade não avaliada e efeito não verificado.

O agente escolheu o corpus após ler o código. Não é amostra cega nem mede se o Bateia encontra sozinho seus prompts. A execução não reconstrói vínculos Tekt nem julga intenção. Não se executaram os projetos das referências externas.

Comando executado na raiz (binário em destino temporário autorizado):

```bash
GOCACHE=/tmp/bateia-alinhamento-go-cache go build -o /tmp/bateia-alinhamento ./04_wiring
/tmp/bateia-alinhamento idea insights explore \
  --question 'How do question terms, passage selection and target comparison preserve evidence and avoid redundant improvement proposals?' \
  --bundles lab/bancada/insights/alinhamento-produto-2026-11-16/bundles-bateia.json \
  --algorithm-ideas --max-passages 8 --output /tmp/bateia-alinhamento-replay.json
```

A saída original foi publicada em `explore-bateia.json`; usar destino novo para reprodução, sem sobrescrevê-la. O pacote é snapshot passivo, não fonte produtiva nem dependência de L1–L4.

## Verificação da edição

[`verificacao.json`](verificacao.json) registra os comandos e códigos de saída de duas execuções de `make verify`. A primeira passou lint, arquitetura, vet, build e diff, mas a suíte raiz falhou em quatro pacotes por bloqueio de sockets de loopback no sandbox. A repetição com permissão de loopback passou todas as etapas: lint cristalino sem violações, auditorias 0129/0131/0145, `go test ./...`, `go vet ./...`, build de `./04_wiring` e `git diff --check`. A suíte usa o cache normal de Go. Assinatura Git de fixtures foi desativada somente no processo pelo runner canônico, sem alteração persistente. O binário foi escrito em `/tmp`, substituindo o destino `/dev/shm` pelo destino autorizado.

Foram conferidos 138 links locais de Markdown nos quatro documentos desta entrega/navegação, sem destinos ausentes, e os oito cartões do ensaio. A [conferência final de preservação](preservacao-final.json) compara todos os arquivos iniciais: nenhuma exclusão ou mudança inesperada; somente dois índices receberam os acréscimos de navegação. A remoção exata desses acréscimos recupera os hashes iniciais dos índices, incluindo as alterações locais anteriores do usuário. HEAD permaneceu igual. O [manifesto novo](manifesto-entrega.json) identifica os artefatos desta entrega; não substitui qualquer manifesto histórico.

Logs completos permanecem em `/tmp/bateia-alinhamento-verificacao` e `/tmp/bateia-alinhamento-verificacao-loopback`; hashes desses logs constam do registro. Não foram reexecutados estudos splitter/IDF/XERJ, gates selados com módulo próprio ou projetos externos. A suíte raiz inclui seus gates ativos, com seu escopo próprio. Aprovação técnica não demonstra utilidade comparativa do produto.
