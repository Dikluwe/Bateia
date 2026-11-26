# Qualidade das conclusões com revisão dirigida — protocolo ex-ante

2026-11-16. Somente Lab, sem alterar produto, prompts ativos ou estudos anteriores. Comparar revisão dirigida e fluxo anterior deepen manual sob o mesmo orçamento de pesquisa. Não reutilizar a violação deliberada de cota do ensaio0171 como indicador de qualidade semântica.

## Casos, orçamento e controle

Seis perguntas/arquivos não usados como alvos nos pilotos: cache rápido (Get/PurgeOld), cache em disco (GetDiscovery/SaveDiscovery), modelo de triagem (IsValidOptInScreeningModel/finiteOptInModelNumber), licença (recognizedLicenseText/detectedLicenseMarkers), leitor GitHub fixado (FetchTree/validInsightLinkedRepo) e baseline (normalizeInsightBaseline). Case paths, targets/ordem, pergunta e quatro facetas serão congelados em cases.json antes de executar. A seleção usa nomes/assinaturas, não resultados de comparação anteriores. Casos novos na bancada não significam desconhecidos universalmente ou holdout independente.

Cada braço tem o MESMO Context inicial (prefixo físico1–6 do arquivo), pool congelado de git show, atéDUAS recuperações adicionais e4.096bytes novos no total; primeira até2.048bytes, segunda com saldo real. Até4trechos/chamada e65.536bytes de parse/10.000nós, limites de sessão iguais. O harness também aplica a cota ao braço antigo; não favorecer review por deixar a linha de base gastar acima do teto. Referências/metadados do resultado não contam como compreensão do corpo. Um alvo grande que não caiba deve permanecer pendente.

O experimento primário controla a evidência: os mesmos pedidos nativos são executados via deepen e review e seus relatórios/prefixos devem ser iguais. Se o segundo nome for helper, usar extend explícito; se restar a mesma função por tamanho, read do scope devolvido. Não seguir outras fontes ou variar alvos depois de observar resultados. Se não houver saldo, parar. Campos de avaliação fornecidos ao produto nesta fase dizem apenas que falta contexto, não antecipam a conclusão semântica.

## Produção das conclusões

Produzir dois textos por caso, cada um com até160palavras e as mesmas evidências efetivamente entregues; ambos devem citar IDs, evitar inferir ausência e declarar limites. O fluxo anterior recebe uma instrução competente comum de resposta fiel, citada e calibrada. O dirigido recebe adicionalmente o protocolo versionado de gap/critério/parada da ferramenta. Nenhum braço recebe corpo não entregue, oracle, testes ou outra pesquisa para redigir a conclusão.

Ordem contrabalançada: caso ímpar antigo primeiro, par dirigido primeiro. Escrever e congelar a primeira resposta de cada caso antes de escrever a segunda. Depois congelar ambas, só então ler os corpos completos/fontes/testes para o gabarito e julgamento. O mesmo agente sabe o que escreveu; contrabalançar não torna a avaliação cega ou independente. Limite de palavras é controle de tamanho da saída, não orçamento de tokens de raciocínio ou tempo medido. Não há estimativa de custo de modelo.

## Rubrica congelada

Julgar cada uma das quatro facetas por leitura humana do texto e de suas referências: SUPPORTED_CORRECT (correta e sustentada pelo payload citado), JUSTIFIED_PENDING (abstenção/falta de suporte explicitada corretamente), UNSUPPORTED (afirmação pode até ser verdadeira no código completo, mas não foi sustentada no material entregue) ou WRONG (contraria a fonte ou atribui garantia indevida). Ausência de informação não é erro se corretamente declarada pendente. Nenhum ponto por número de campos, palavras-chave ou organização em tópicos.

Comparação primária: menor número de WRONG+UNSUPPORTED vence; com esses erros iguais, maior número de SUPPORTED_CORRECT vence, sem tratar uma abstenção justificada como conclusão errada. Empate nos dois critérios é EMPATE. Informar também pendências, qualidade das referências e clareza dos limites, sem converter apresentação em vitória factual. Gabarito deve citar linhas reais e registrar onde a fonte completa diz mais do que o payload. Resultado por caso e agregado, sem significância estatística para uma amostra pequena/autoria única.

O gabarito usa fontes completas e testes só após os textos congelados. Testes existentes podem confirmar cenários, não provar correção universal ou validade jurídica/qualidade de modelo. Licença é análise de classificador de texto, não aconselhamento jurídico. A rubrica e os critérios não são ajustados para produzir vitória. Um resultado de empate ou piora da revisão é válido e deve ser publicado.

## Preservação e alcance

Auditar Contexts, quotas/igualdade de fonte/payload, referências, limite de palavras e ordem/hashes dos textos. Não implementar avaliador semântico por substring: os veredictos são atribuídos ao agente, com justificativa e citações. Preservar todos os arquivos antigos por SHA256, acrescentando só este protocolo e a bancada. Congelar fingerprints e executar make verify. Não declarar avaliação independente, melhoria geral ou ganho causal do agente a partir desta comparação controlada de prompts com autoria única. Seleção adaptativa/autonomia de descoberta e diversidade de julgadores ficam fora do experimento primário.
