# Continuação com contexto preservado — ReviewAlternatives

**Resultado:** neste caso conhecido, preservar o contexto inicial e acrescentar até 2 KiB permitiu resolver a lacuna sem entregar a função inteira. Foram preservados os oito trechos/3.503 bytes iniciais e acrescentados quatro trechos/1.444 bytes; contexto acumulado de 4.947 bytes. A função permanece parcialmente lida. Não houve mudança no produto ou no piloto anterior.

[Protocolo e política ex-ante](../../../../00_nucleo/experimentos/continuidade-dirigida-2026-11-16.md), [medição nova](measurement.json), [código experimental e controles](evaluate.py), [fingerprints anteriores à medida](exante-sha256.json), [inventário inicial](inventario-inicial.json).

## Pedido e ponto de partida

Usamos o resultado congelado `review-known`, modo `symbol`, orçamento de 4.096 bytes do [piloto anterior](../directed-context-pilot/README.md). O resultado já continha o ramo `ReviewAlternatives` nas linhas 157–239, mas faltava o laço que preenche a saída inicial. Não regeneramos a seleção nem reordenamos ou reescrevemos os trechos iniciais. Um recibo SHA-256 da representação canônica liga a continuação ao contexto exato; não substitui os hashes históricos.

Pedido em inglês registrado antes da execução:

> Preserve every previously delivered excerpt. Recover omitted context immediately preceding the ReviewAlternatives branch already shown, so I can establish how the initial output was populated. Use only this file and snapshot; do not search other files or use labelled answer ranges. Report anything still omitted.

O agente indicou a relação **antes do ramo já mostrado**, sem fornecer linhas. O protótipo encontrou o anchor `if request.ReviewAlternatives {` no texto previamente entregue e examinou as omissões anteriores a ele, das mais próximas às mais distantes. Não recebeu os intervalos rotulados da resposta para fazer a seleção. O anchor é uma pista textual específica deste ensaio, não um resolvedor semântico geral ou nova interpretação AST.

## Orçamento e política congelados

- Rodada principal: até 2.048 bytes adicionais, quatro novos trechos, um arquivo/snapshot, acumulado até 6.144 bytes/12 trechos.
- Controle separado: até 512 bytes adicionais, partindo do mesmo contexto inicial, sem consumir sua saída na rodada principal ou aumentar automaticamente o limite.
- Admitir apenas intervalos omitidos inteiros que caibam; sem cortar linhas ou intervalos para caber. Saltar os que excedem o saldo. Não substituir trechos antigos.
- Fonte inteira limitada a 256 KiB, com hash conferido. Bytes examinados e bytes entregues são contadores diferentes; metadados/recibos/logs não entram no orçamento de trechos, que não equivale a tokens ou custo total.

## O que foi acrescentado

Os dois braços preservaram exatamente as linhas/trechos 157–239, 116, 140, 61, 50, 64, 126 e 67, na mesma ordem e com os mesmos bytes.

| Teto adicional | Novos intervalos | Bytes adicionais | Acumulado | Lacuna resolvida? |
| --- | --- | ---: | ---: | --- |
| 512 bytes | 127–139; 65–66 | 421 | 3.924 | Não: faltam o início e o fim do laço inicial |
| 2.048 bytes | 141–156; 127–139; 117–125; 65–66 | 1.444 | 4.947 | Sim, para a pergunta delimitada, sob leitura estática |

Na rodada principal, os intervalos 117–125, 127–139 e 141–156, unidos às linhas 126 e 140 já conservadas, recompõem integralmente o fluxo 117–156. Ele mostra saída inicialmente vazia, laço limitado por `MaxPassages`, seleção e append dos cartões iniciais. O ramo 157–239 já preservado mostra a inclusão posterior dos adicionais e o truncamento final que mantém o prefixo.

Portanto, a união permite responder: **se a seleção inicial já ocupa o teto, os adicionais não substituem seus cartões; são acrescentados depois e ficam fora do prefixo devolvido.** Isso é julgamento estático do agente sobre esse fluxo, não um veredito semântico do seletor ou nova execução de ReviewAlternatives. O teste de comportamento e a CLI comparativa de rodadas anteriores mantêm seus próprios registros; não atribuímos sua execução a este ensaio.

Os 29 bytes de 65–66 são uma fraqueza observada: depois de saltar uma omissão grande que não cabia, a política ocupou a quarta vaga com uma região mais distante e pouco útil à pergunta. Esse trecho não completa o raciocínio sobre o laço inicial. Não ajustamos o seletor após ver o resultado. **Somente regiões não vistas** não significa **somente regiões relevantes**.

## Por que a resposta basta, mas a função continua parcial

O critério da pergunta exige ligar seleção inicial, entrada da revisão, append e corte. A união mostra esses passos; não precisamos ler todo o seletor para responder a essa dúvida específica. Não permite concluir que a seleção inicial é pertinente, que a nova política melhora a investigação ou que todos os comportamentos da função foram compreendidos.

Persistem omissões em 37–49, 51–60, 62–63, 68–115 e 240–242. O resultado continua `PARTIAL`, embora o agente considere a evidência suficiente para esta pergunta. Não há estado automático de “resposta suficiente”. A leitura para aqui; o saldo adicional de 604 bytes não é obrigação de continuar.

**Métrica explícita:** nesta continuação a cobertura admite a união de linhas de trechos íntegros do mesmo arquivo/snapshot, conservando suas fronteiras. O piloto anterior exigia um único cartão por intervalo rotulado. Não apresentar os números como melhora sob a mesma métrica. Os rótulos foram consultados pelo auditor somente depois das duas seleções; nenhuma seleção recebeu esses intervalos.

## Custos e controles

O arquivo tem 9.757 bytes e foi examinado integralmente para a verificação de hash em cada braço. O protótipo reduz saída repetida; não demonstrou reduzir I/O, latência, tokens ou custo de modelo. O controle de 512 bytes e a rodada de 2 KiB são duas execuções independentes, não uma sessão com orçamento escalado.

Os 19 controles anteriores às medidas passaram: preservação e ausência de sobreposição; prioridade da omissão mais próxima; ausência de corte em intervalo grande; Unicode/CRLF; rejeição de orçamento zero/negativo, fonte alterada/ausente, recibo divergente, literal anterior falso e omissão anterior falsa; anchor ausente sem foco inventado; auditor recusa retenção, literal, sobreposição, contadores adicional/acumulado, omissão e estado de completude adulterados. Contadores, literais e omissões são recalculados pelo auditor. Código e auditor foram escritos pelo mesmo agente, sem independência de autoria ou julgamento.

O protocolo, o código e a medição de origem estão ligados pelos fingerprints ex-ante. A primeira execução do gate apontou V7 porque o novo protocolo Python estava na árvore de prompts verificada contra Go. O [registro de realocação](protocol-relocation.json) mapeia o caminho original do fingerprint para a pasta de experimentos, com texto e hash idênticos; não houve código Go artificial, exceção de lint, mudança de política ou repetição da medição. O [registro de verificação](verification.json) e a [conferência de preservação](preservation.json) registram os checks da edição e os arquivos iniciais. O [manifesto novo](manifest.json) não substitui recibos históricos. Gates selados com módulo próprio não são promovidos pela suíte raiz.

## Implicações para o contrato a discutir

1. Continuação recebe contexto anterior identificado e só acrescenta conteúdo da mesma identidade/snapshot; mudança de versão exige tratamento explícito.
2. Cobrança adicional e acumulada ficam separadas; proibir releitura na saída não impede trabalho de integridade sobre a fonte inteira.
3. Preservar trechos é diferente de conservar a contagem máxima de oito do modo antigo. Esta projeção acumulada é experimental, sem mudar schemas legados.
4. Relatar omissões e permitir foco em relação ao contexto existente pode evitar que o agente adivinhe linhas. A escolha do foco e da suficiência continua com o agente.
5. O seletor precisa explicitar quando apenas preenche vagas com trechos pouco pertinentes. Este caso não resolve essa questão nem prova detecção autônoma de lacunas.

É um ensaio guiado em projeto e pergunta conhecidos, sem generalização. Não há novo comando produtivo, alteração de defaults, integração ou adoção automática.

## Verificação desta edição

O gate canônico passou integralmente após a correção documental de V7: lint cristalino, auditorias de arquitetura, suíte raiz `go test ./...`, `go vet ./...`, build de `./04_wiring` em `/tmp` e diff-check. A primeira tentativa teve somente o lint reprovado pelo protocolo órfão; as demais etapas já tinham passado. Ambos os resultados e hashes dos logs estão no registro. Execução com loopback para httptest, cache normal de Go e assinatura Git de fixtures desativada apenas no processo pelo runner. Não reexecutamos os estudos antigos ou os módulos selados.

Foram conferidos os 7.088 arquivos preexistentes, sem alteração ou exclusão, incluindo todos os artefatos do piloto anterior e mudanças locais do usuário. HEAD preservado. As adições se limitam a esta bancada e ao protocolo declarativo novo em `00_nucleo/experimentos`. Sem commit ou push.

## Reprodução

Na raiz, com Python 3 e destino novo:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 lab/bancada/insights/directed-continuation-pilot/evaluate.py \
  --output /tmp/bateia-continuation-replay.json
```

O runner reutiliza por leitura a medição anterior e seu auditor, sem executar a antiga CLI, regravar saídas anteriores ou mudar fontes. Fonte/recibo/literal inválidos interrompem antes de publicar resultado útil. `measurement.json` é a primeira execução completa, sem reparo ou retuning posterior.
