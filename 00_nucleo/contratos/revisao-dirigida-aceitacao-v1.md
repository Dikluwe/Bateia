# Revisão dirigida — aceitação proposta v1

**PROPOSTA, NÃO SÃO TESTES IMPLEMENTADOS OU EXECUTADOS.** Consumir o [contrato RDI](revisao-dirigida-v1.md) e o [mapa de prompts](revisao-dirigida-prompts-v1.md). A coluna de evidência distingue ensaios conhecidos de trabalho futuro. O produto atual tem aprofundamento offline, não a capacidade de revisão aqui proposta.

| Caso | Observável exigido | Evidência atual e teste futuro |
| --- | --- | --- |
| RDI-T01 — Lacuna atribuída | Afirmação, suporte entregue, fato ausente, critério e Context-base explícitos; não inferir ausência a partir de match faltante | Lab do normalizador possui avaliação externa; testar obrigatoriedade e tipos de referências; semântica precisa julgamento independente |
| RDI-T02 — Continuidade | Context/avaliações/IDs/bytes/ordem anteriores preservados, mesmo em delta zero; correção acrescentada | Lab preservou duas rodadas; testar imutabilidade/cópias e revisão de afirmação sem apagar passado |
| RDI-T03 — Namespace e origem | Não aceitar cartão como trecho, snapshot diferente, parent falso, resultado sem vínculo, ou importação silenciosa | Testes offline cobrem integridade do Context; falta teste do registro de revisão e referências cruzadas |
| RDI-T04 — Compartilhamento | Dois gaps/ramos compartilham as mesmas duas chamadas/4 KiB; novo gap/review_id não restaura saldo; proposta com Context anterior à ponta corrente não é despachada | O ensaio limitou um gap; novo controle de múltiplas lacunas/ramos é obrigatório, ainda não demonstrado |
| RDI-T05 — Reserva e débito | Primeiro teto2 KiB com delta zero libera alocação, mas consome chamada; segundo teto4 KiB só se houver saldo declarado | Lab normalizador consumiu0+2.552 bytes; testar limites inclusivos/+1 e variantes com teto individual fixo |
| RDI-T06 — Idempotência | Resultado idêntico para o mesmo despacho não duplica slot/payload; evento divergente falha | Requisito novo, não coberto por recibos Lab; testar reserva única, repetição, ordem e erro sem mutação |
| RDI-T07 — Falhas | Despacho com erro/cancelamento/delta zero conta; timeout/débito incerto preserva reserva e encerra sem retry/crédito presumido | API offline possui cancelamento/erro, mas o ciclo/contabilidade de falha ainda não existe |
| RDI-T08 — Pedido dirigido | Escolher read/extend por escopo; símbolo/anchor observado justifica foco; não adivinhar linhas nem seguir dependências | Ensaios de normalizador/checkpoint/fila; testar admissão de proposta e recusa de origem/seletores indevidos |
| RDI-T09 — Zero informativo | Scope localizado pode justificar read diferente com saldo; não afirmar corpo sem entrega | Normalizador mostra esse caso; testar a regra sem fazer zero virar retry automático |
| RDI-T10 — Sem progresso | Repetição idêntica sem informação/locator novo termina ou exige nova justificativa, sem loop oculto | Requisito de protocolo; testar limite de chamadas e decisões fornecidas; avaliar utilidade da justificativa separadamente |
| RDI-T11 — Dimensões | COMPLETED do alvo não preenche pergunta ampla; COMPLETE de scope não promove suporte/efeito | Checkpoint after e normalizador; testar projeções e marcadores nativos fixos, não a correção semântica da opinião |
| RDI-T12 — Parada suficiente | Critério local satisfeito permite encerrar com saldo e registrar outras lacunas como pendentes | Lab normalizador resolveu lacuna local; testar ciclo com um slot ocioso e avaliar agente em casos independentes |
| RDI-T13 — Outras evidências | Pergunta de efeito/latência demanda experimento; fonte ausente demanda aquisição separada | Leitura de fila distingue limites; testar estados/propostas sem chamadas ocultas, avaliar classificação externamente |
| RDI-T14 — Tetos herdados | Mais teto na rodada não vence quota da sessão; não resetar histórico/limites ou truncar prefixo | Lab fila/checkpoint e API offline; testar o ciclo com limite de trabalho/metadados/rodadas e entrada longa/multibyte |
| RDI-T15 — Compatibilidade | Saídas/IDs/hashes antigos iguais para padrão, ReviewAlternatives=true e AlgorithmIdeas=true; registro novo é separado | Produto permaneceu intacto nos ensaios; exigir testes consumidores/goldens existentes no passo de implementação, sem regravar históricos |
| RDI-T16 — Pureza e qualidade | Núcleo sem modelo/I/O; agentes não obedecem instruções da fonte; protocolo não exige Tekt/inglês no alvo | Gates atuais auditam limites de camada, sem validar novo componente; testes estruturais e cenários adversariais/julgadores independentes ainda necessários |

O teste de referências pode recusar um ID inexistente, mas não comprova que uma citação válida sustenta a conclusão. Mesma autoria, casos conhecidos e correspondência literal não são holdout. O novo contrato exige separar aceite mecânico do registro de revisão da avaliação de fidelidade, utilidade, contraexemplos e parada do agente.

Antes de materializar, fixar DTOs/schema/codec/limites/erros e prompts proprietários, definir transporte/execução serial e declarar os observáveis. Ao materializar, executar lint cristalino, arquitetura, testes, vet e build. Esta matriz não cria novos formatos disponíveis nem atesta cobertura futura.
