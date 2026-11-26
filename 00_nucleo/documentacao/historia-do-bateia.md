# História e evolução do Bateia

Síntese investigada em 2026-11-16. Reúne registros primários e distingue intenção, materialização e avaliação. O [contrato de produto](../contratos/produto-bateia-v1.md) consolida as responsabilidades atuais; esta história não muda o estado ou o conteúdo dos documentos citados.

## A primeira ideia que conseguimos recuperar

O registro mais antigo localizado descreve **um motor de busca de código para uso pessoal de pesquisa em arquitetura de software**. A pessoa faria uma pergunta, a ferramenta encontraria projetos, examinaria sua organização e devolveria exemplos estruturais referenciados. Havia três usos explícitos: copiar soluções exatas, encontrar abordagens alternativas e descobrir necessidades ainda não previstas, como camadas ou manifestos ausentes do plano inicial.

Perguntas ilustrativas eram como projetos reais organizam autenticação em Go e quais partes de uma arquitetura o usuário ainda não havia considerado. O percurso proposto era descoberta de repositórios, triagem por manifestos e árvore, extração limitada de arquivos e apresentação em Markdown pela CLI, com quotas, cache e falhas explícitas. A fonte é o [caso de uso v2](../caso-de-uso-motor-de-busca-v2.md).

Há uma limitação importante: esse documento já se chama **v2** e declara substituir a ideia inicial. A formulação anterior e a conversa original não foram localizadas no acervo consultado. Portanto, esta é a primeira ideia **documentada que conseguimos recuperar**, não uma reprodução garantida do primeiro pensamento do autor.

### Lembrança do autor acrescentada em 2026-11-16

Após esta reconstrução, o autor esclareceu que lembra a primeira proposta como semelhante à v2, tomando o GitDeepSearch como referência e percebendo suas limitações. A intenção era **procurar o que já existia para não reinventar a roda e, depois, abrir a visão do problema por diversos ângulos além do caminho inicialmente pensado**. O autor também distinguiu essa ideia da do XERJ, sem detalhar neste relato todas as diferenças entre os projetos.

Esse relato atual complementa os documentos antigos; não é uma transcrição da formulação original nem uma nova avaliação técnica do GitDeepSearch ou do XERJ. Ele esclarece que evitar reinvenção e ampliar perspectivas já eram intenções de origem. A formalização posterior da decisão de reúso não deve ser confundida com o nascimento dessa intenção.

Na sequência, o usuário explicitou o objetivo de **melhorar software gerado por IA** e descreveu seu uso: numa conversa, pede que o Bateia encontre melhorias para um projeto. Essa clarificação atual orienta a jornada do contrato de produto; não foi atribuída retroativamente aos documentos de julho. A abordagem existente deve ser investigada a partir do projeto e do contexto disponível, com inferências identificadas, sem depender de uma especificação técnica completa previamente escrita pela pessoa.

O [ADR-0001 revisado](../ADR/ADR-0001-revisada.md), ainda marcado como proposto, relata um predecessor chamado GitDeepSearch e dificuldades com quotas e frescor de busca. Sua revisão distingue buscar de baixar conteúdo e propõe múltiplos provedores. É o relato histórico do documento, sem nova reprodução do incidente. Afirmações antigas sobre serviços, quotas ou exclusividade não constituem informação atual verificada.

Esses dois documentos trazem data interna de 25 de julho de 2026, mas já estão no primeiro commit disponível, `491cba4`, datado de 24 de julho. Preservamos ambas as referências; essa diferença não permite reconstruir a hora ou a sequência exata da concepção.

## Marcos e mudanças de entendimento

As datas abaixo são as dos registros ou dos commits indicados, não uma garantia de quando toda a capacidade ficou operacional. Um desejo, um passo aprovado e um experimento bem-sucedido têm alcances diferentes.

| Período | Marco e fonte primária | O que mudou e o que não ficou demonstrado |
| --- | --- | --- |
| Julho de 2026 | [Caso de uso v2](../caso-de-uso-motor-de-busca-v2.md), [ADR-0001 revisado](../ADR/ADR-0001-revisada.md); commit inicial `491cba4` | Pesquisa arquitetural com exemplos, alternativas e necessidades ocultas. Não prometia compreensão semântica geral ou execução das soluções encontradas. |
| Final de julho e início de agosto | README introduzido em `351b2c7` e evolução do Git | O projeto passa a se apresentar como inteligência arquitetural multilíngue, ampliando manifestos, análise, relatórios e interfaces. A ampliação de recursos não demonstra, por si, utilidade da investigação. |
| 23 de agosto | [D-001: da ideia à decisão de reúso](../desejos/D-001-da-ideia-a-decisao-de-reuso.md), [passo 0001](../passos/0001-materializar-ideaspec-e-plano-de-expansao.md) | Explicita o objetivo de evitar começar do zero: decompor uma ideia e escolher um ponto de partida. Separa ideia, consultas e similaridade. D-001 deixa o uso de LLM e embeddings como decisão em aberto. |
| Agosto/setembro | [Passo 0015](../passos/0015-separar-catalogo-de-projetos-e-comprovacao-em-codigo.md) | Reconhece a confusão entre descobrir projetos e encontrar ocorrências no código. Catálogo e leitura têm papéis distintos, mesmo quando usam o mesmo fornecedor. Ocorrência não é teste de comportamento. |
| 31 de agosto, registro interno | [D-002: alternativas de software com evidência](../desejos/D-002-alternativas-de-software-com-evidencia.md) | Acrescenta uma jornada semelhante a um catálogo de alternativas, com capacidades, restrições e lacunas. Esse desejo não substitui sozinho o propósito inteiro do Bateia. |
| Início de setembro | [Passo 0021](../passos/0021-julgar-candidatos-com-ia-e-escalonamento-humano.md), [passo 0028](../passos/0028-extrair-mecanismos-e-formular-hipoteses-de-melhoria.md) | IA externa participa do julgamento; observação, mecanismo, hipótese e adoção ganham fronteiras explícitas. IA não é confirmação automática nem substitui as políticas determinísticas. |
| Setembro | [Passo 0023](../passos/0023-validar-funil-completo-para-decisoes-reais-de-reuso.md), [laudo 0029](../laudos/0029-medir-ganho-da-ia-usando-bateia.md), [laudo 0030](../laudos/0030-corrigir-teste-de-catalise-da-busca.md) | Descoberta aprovada não conclui validação downstream. Harness local pronto não mede ganho de produto; falha da intervenção impede estimar catálise da busca. |
| Setembro | [Passo 0037](../passos/0037-resposta-fundamentada-por-mecanismo.md), [passo 0043](../passos/0043-delimitar-promessas-e-planejar-buscas-verificaveis.md) | A resposta passa a exigir lastro localizado e promessas delimitadas. Observação estática, comportamento e necessidade de investigação adicional não podem ser confundidos. |
| 6 de outubro | [ADR-0008](../ADR/ADR-0008-hierarquia-de-arquiteturas-sob-tekt.md), [ADR-0010](../ADR/ADR-0010-investigacao-offline-de-insights.md), [passo 0105](../passos/0105-investigar-insights-sem-decisao-de-reuso.md) | Tekt governa o programa; insights podem ser investigados sem decisão de reúso. A jornada offline usa evidências e avaliações fornecidas, sem demonstrar benefício no alvo. |
| 28 de outubro e evoluções associadas | [Passo 0133](../passos/0133-priorizar-insights-de-engenharia.md), [passo 0136](../passos/0136-preparar-exploracao-criativa-para-ia.md), [ADR-0017](../ADR/ADR-0017-contexto-de-exploracao-para-ia.md) | O usuário prioriza aprender com outros softwares e ajudar a IA a considerar caminhos menos habituais. Contexto de exploração prepara exemplos e tarefas; não executa interpretação por modelo nem mede criatividade. |
| Final de outubro/início de novembro | [Passo 0141](../passos/0141-ampliar-possibilidades-com-perspectivas-e-trilhas.md), [visão atual](produto.md) | Descoberta, perspectivas, leituras e memória ampliam os caminhos investigáveis. Mais tentativas ou variedade estrutural não provam mais alternativas úteis. |
| 8–9 de novembro | [Passo 0155](../passos/0155-descobrir-principios-e-decisoes-no-xerj.md), [passo 0156](../passos/0156-demonstrar-bateia-e-xerj-sobre-postings.md); HEAD consultado `fa5edcfaebd176aee8ce03eecff5244567c08969` | Formulação conserva raciocínio declarado e fontes. O caso XERJ encontra uma hipótese condicional e uma solução já presente; não mede ganho de desempenho ou exclusividade das ferramentas. Correções posteriores preservam compatibilidade e integridade. |
| Estudos locais disponíveis nesta revisão | [Piloto splitter](../../lab/bancada/insights/text-splitter-pilot/README.md), [ablação](../../lab/bancada/insights/text-splitter-ablation/README.md), [alvos inéditos](../../lab/bancada/insights/text-splitter-new-targets/README.md), [XERJ investigando Bateia](../../lab/bancada/insights/xerj-investigando-bateia/README.md), [seleção local](../../lab/bancada/insights/local-selection-pilot/README.md) | Os estudos isolam perdas na seleção e no ranking. São artefatos locais presentes no workspace, ainda fora do histórico Git consultado; não representam mudanças promovidas ao produto. |

## O que as avaliações realmente disseram

O [laudo 0029](../laudos/0029-medir-ganho-da-ia-usando-bateia.md) registra infraestrutura local pronta com ressalvas arquiteturais, mas o experimento externo estava pendente e o produto não avaliado. O [laudo 0030](../laudos/0030-corrigir-teste-de-catalise-da-busca.md) registra três pares de sessões: nas três sessões de tratamento, `bateia_recommend` falhou por parâmetros inválidos antes de fornecer recomendações. O ganho de catálise ficou **não estimável**. Não é evidência de que a busca ou o LLM, isoladamente, resolvam ou prejudiquem o problema.

Os estudos recentes medem recuperação de passagens em bundles congelados, não qualidade completa de uma investigação:

- No piloto com 14 alvos conhecidos, janelas atuais e splitter terminaram com 9/14 recuperados. Houve menos cortes e bytes, sem ganho na contagem final.
- Em 24 alvos novos em relação àquele conjunto, a regra atual recuperou 4/24; splitter com sobreposição e variante lexical recuperaram 6/24 cada. O recorte é local e pequeno; não mede descoberta na rede ou melhoria de raciocínio.
- A investigação com XERJ rastreou um alvo perdido pelo Bateia: o trecho estava disponível, mas um empate na seleção local favoreceu uma janela anterior. Portanto, esse caso não era falta do arquivo ou incapacidade de coletá-lo.
- No piloto seguinte, com outros 24 alvos, IDF local passou de 8 para 9 recuperados localmente, mas o novo acerto ficou fora do corte global. Ambas as variantes terminaram em 8/24. Corrigir um controle conhecido não demonstrou ganho final nos inéditos.

Os corpora diferem: essas contagens não são uma série temporal de qualidade do produto. Não podem ser somadas, nem usadas para atribuir regressões entre versões sem condições comparáveis. As fontes, métodos e limitações completos estão nos READMEs de cada estudo.

## Continuidade e fronteiras recuperadas

A continuidade mais forte é **encontrar o que já existe para evitar reinvenção e ampliar a visão do problema além da solução inicialmente imaginada**. A lembrança do autor situa ambos os objetivos na origem; os registros posteriores formalizaram a decisão de reúso e reafirmaram insights como prioridade. Não há base para dizer que a primeira ideia exigia LLM, nem que se limitava a recomendar bibliotecas.

A separação que precisamos conservar é:

1. Busca fornece candidatos e conteúdo sob um recorte observável.
2. Pessoa ou LLM interpreta esse conteúdo e propõe explicações, comparações e hipóteses.
3. Verificação confere integridade, suporte, comportamento ou efeito, cada qual em seu escopo.
4. A investigação decide o próximo trabalho ou encerra com uma conclusão delimitada.

Misturar esses resultados produz expectativas difíceis de avaliar: pertinência lexical vira compreensão, citação vira prova e comando bem-sucedido vira benefício. Os próprios registros já identificavam partes desse problema. O contrato atual reúne essas fronteiras para orientar mudanças menores e avaliações que correspondam ao propósito.

## Como consultar sem reescrever o passado

A reconstrução usou o Git disponível, desejos, passos, ADRs, laudos e estudos locais. `git show 491cba4:00_nucleo/caso-de-uso-motor-de-busca-v2.md` recupera o primeiro registro citado; `git show 351b2c7:README.md` recupera a apresentação posterior. Datas de commit são evidência de versionamento, não de conclusão operacional de cada marco.

Há diferenças entre estados escritos em cabeçalhos e índices históricos, como nos passos 0015 e 0028. Não foram corrigidas retroativamente nem tratadas como prova de implementação. Esta síntese acrescenta contexto atual; não altera os documentos, resultados, recibos ou hashes de origem. A existência desta história e do contrato também não demonstra que o produto já cumpriu todas as suas intenções.
