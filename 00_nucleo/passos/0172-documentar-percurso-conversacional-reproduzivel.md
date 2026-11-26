# 0172 — Documentar percurso conversacional reproduzível (F1)

## Intenção ex-ante

Materializar a fatia **F1** do [plano de alinhamento ao produto](../relatorios/alinhamento-produto-2026-11-16.md#f1--percurso-conversacional-reproduzível-p0-próxima-entrega-documental), derivada do [contrato de produto v1](../contratos/produto-bateia-v1.md#jornada-conversacional-desejada).

- **Capacidade e camada:** procedimento operacional declarativo em **L0** (`00_nucleo/documentacao/investigar-software.md`) para condução assistida por agente, do pedido aberto ("investigue melhorias neste projeto") até uma entrega mínima verificável. Nenhum código produtivo em L1–L4, prompt ativo ou formato público é alterado.
- **Consumidores:** pessoas que usam o Bateia em conversa com agentes de IA e agentes que operam a CLI existente (`discover`, `expand`, `explore`, `evidence collect --question`, `deepen`, `review`, `formulate`).
- **Observáveis e aceite:**
  1. A pessoa fornece apenas projeto/objetivo (e restrições conhecidas), sem precisar antecipar a arquitetura completa ou hipóteses técnicas.
  2. O agente reconstrói e declara a baseline atual antes de buscar referências, distinguindo fatos documentados de inferências; usa artefatos Tekt como contexto opcional quando presentes, sem exigi-los em projetos que não adotam Tekt.
  3. Ambiguidades recuperáveis são resolvidas por leitura; dúvidas irrecuperáveis que afetem a investigação são perguntadas com origem clara.
  4. O procedimento orienta a escolha entre os comandos existentes (`discover`, `expand`, `collect --question`, `explore`, `deepen`, `review`, `formulate`) sem obrigar `analyze`/`compare` como porta de entrada.
  5. A entrega mínima inclui baseline, fontes lidas vs. catálogo, perdas/descartes, comparação por oportunidade, classificação explícita (oportunidade testável, `ALREADY_PRESENT`/manter, rejeição ou lacuna), escopo de verificação e próximo passo ou razão de parada.
- **Limites:** este passo documenta o procedimento de colaboração agente + binário; não afirma análise semântica automática, não executa o ensaio comparativo de utilidade (F6) nem altera o projeto alvo sem autorização.

## Materialização e verificação

A seção [Percurso conversacional assistido](../documentacao/investigar-software.md#percurso-conversacional-assistido) foi adicionada ao guia de investigação e referenciada em [README.md](../../README.md), [documentacao/README.md](../documentacao/README.md) e [passos/README.md](README.md).

Os nomes dos comandos citados foram conferidos diretamente contra `02_shell/cli/idea_insights.go`. Os exemplos conservam os formatos públicos, não exigem Tekt para projetos externos e não promovem integridade de citação ou sucesso operacional a suporte semântico ou efeito medido. O próximo trabalho natural de validação desta fatia é exercitar o percurso em um projeto sem Tekt (registrando trabalho manual e eventuais atritos) antes de propor qualquer fachada nova no binário.
