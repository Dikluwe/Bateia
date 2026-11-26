# Testes do caso de uso offline

Contrato normativo: [O1–O7](../../../contratos/aprofundamento-dirigido-offline-v1.md); [schema declarativo](../../../../lab/bancada/insights/directed-context-offline-spec/schema.json). Estado: intenção publicada antes da materialização, passo 0170.

**Arquivo proprietário:** `00_nucleo/prompts/01_core/usecase/insight_directed_context_test.md` → `01_core/usecase/insight_directed_context_test.go`. Oráculos são schema e O1–O6, com dados sintéticos/bytes/faixas fixados antes do código, não os resultados retornados pela implementação.

1. Start sem seed e com seed externo; seed conserva conteúdo/ordem/origin_id e conta no total inicial, sem ser cobrado como recuperação. Recusar seed sobreposto, fora de scope, com hash/literal falso ou excedendo sessão. Não aceitar renomeação de relatório legado como Context v1.
2. Cadeia com 14 trechos antigos mais três adicionais preserva todos e deriva cobertura completa; teto de registros menor para essa sessão deve parar, nunca descartar passado. Testar cada teto O3 em limite, +1, zero/null/ausente, inclusive bytes multibyte/envelope/metadados e frame que não cabe.
3. start/read/extend: read range contido, scope completo sem delta, relative before/after em trecho antigo, anchor ambíguo/ausente/forjado, range fora de scope pedindo extensão. Nenhuma busca pelo texto do anchor em fonte não entregue.
4. Unidade grande localizada mas sem lacuna inteira que caiba retorna scope parcial e zero payload com diagnóstico. Contexto novo não significa suficiência. Faixa cruzando conteúdo anterior só adiciona partes faltantes, sem duplicar posições; scopes sobrepostos não duplicam débito. Dois arquivos com texto igual conservam origens/contadores previstos, sem dedup textual oculta.
5. Extend dois símbolos sob saldo único; segundo ausente/ambíguo/work-limit conserva progresso do primeiro e alvos não tentados explícitos. Ordem inversa pode alterar resultado/ID, sem violar prioridade. Repetir unidade já coberta não muda sua identidade.
6. Revalidar cadeia: parent/index/id/request/hash/pool/limites/pergunta/scopes/contador adulterados falham; mudança de snapshot não é rehash. Contexto autocoerente não recebe garantia de autoria passada. Testar no-op repetido até teto de rodadas, cancelamento e imutabilidade do caller em sucesso/erro.
7. Conferir contadores de bytes/cobertura com verificador simples de posições, não copiando o seletor; conferir C1 contra vetores literais. Trabalho de fonte acontece mesmo com zero payload. Sem múltiplas cobranças de parse do mesmo arquivo dentro da chamada. Se limite impede validar previous, não emitir resultado útil.
8. Sem IO: não usar discos/modelo/Git/rede/relógio nos testes L1; fixtures inline, não imports do Lab. Replays legados pertencem aos consumidores correspondentes e não podem ser regravados para acomodar esta fatia.

Cobrir ADI-T01–19 por observáveis, com controles negativos. Modelar status por alvo e execução/coverage separadamente; não testar um bool de “suficiência”. A avaliação de utilidade em projetos inéditos fica fora desses testes técnicos.
