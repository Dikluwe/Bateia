# Verificação da consolidação contratual — 2026-11-16

Entrega exclusivamente documental: [contrato proposto](../../../../00_nucleo/contratos/aprofundamento-dirigido-v1.md), [aceitação proposta](../../../../00_nucleo/contratos/aprofundamento-dirigido-aceitacao-v1.md) e acréscimo de navegação no índice de contratos. Não editamos prompts proprietários, código, ensaios anteriores ou registros de execução. Os nomes de novos prompts no mapa são propostas, não arquivos materializados ou comandos disponíveis.

O [inventário inicial](inventario-inicial.json) registra HEAD/status e hashes dos 7.134 arquivos preexistentes. A conferência final deve admitir somente o acréscimo localizado ao índice e os novos documentos/registros desta tarefa, sem reescrever os experimentos. Os arquivos anteriores do usuário, incluindo o índice já modificado antes desta tarefa, são a referência de preservação, não HEAD.

Os ensaios que fundamentam a proposta não foram reexecutados. A matriz de aceitação não é teste produtivo aprovado: indica evidência de Lab e cobertura futura separadamente. A consolidação distingue os limites observados de requisitos novos como desambiguação de anchors, união sem repetição e tetos de metadados/trabalho.

[verification.json](verification.json) registra comandos/códigos/logs do gate e a checagem de links. [preservation.json](preservation.json) compara o inventário inicial. [manifest.json](manifest.json) identifica apenas esta entrega e a versão final do índice de navegação; não substitui manifestos históricos.

Sem commit/push ou implementação funcional. Aprovação técnica de documentação não demonstra ganho de investigação ou cobertura da capacidade proposta. Gates selados com módulo próprio não são promovidos pela suíte raiz.

O gate canônico passou: lint cristalino sem violações, auditorias 0129/0131/0145, suíte raiz Go, vet, build de `./04_wiring` em `/tmp` e diff-check. Execução com loopback para httptest e cache normal de Go; assinatura de fixtures desativada apenas no processo pelo runner. Logs em `/tmp/bateia-directed-contract-verification`, identificados por hash no registro. Conferimos 41 links locais e os 20 IDs distintos da matriz; não executamos testes de uma API de aprofundamento que ainda não existe.

O inventário final encontrou 7.133 arquivos preexistentes idênticos e apenas o índice de contratos alterado pelo acréscimo de “Propostas em discussão”. Removendo exatamente esse acréscimo, recupera-se seu hash inicial; assim, suas alterações locais anteriores foram preservadas. Nenhuma exclusão e HEAD inalterado. Adições restritas aos dois contratos propostos e a esta bancada de verificação.
