# Comparar revisão dirigida e aprofundamento puro — 0171

Protocolo anterior à execução da bancada. Produto implementado conforme RDI, sem modelo no núcleo. Comparação usa o mesmo binário atual: deepen é a linha de base, cujo código existente deve permanecer byte a byte igual ao inventário; review é o novo coordenador serial. Não comparar com ausência de ferramenta como se fosse uma melhora de seleção semântica.

Casos: (1) normalizador já conhecido com Context antigo intacto,2chamadas/4KiB; (2) Commit/Release de localReservation, funções não recuperadas nos pilotos anteriores, e controle de uma terceira chamada worker; (3) ExtractGoSymbols no arquivo ast_analyzer.go, outra definição não recuperada nos pilotos. Fontes por git show de commit imutável, alvos/ordem declarados; curadoria e julgamento do mesmo agente, sem holdout ou randomização. Testes unitários incluem ainda cotas entre lacunas, incerteza, citações inválidas e citações válidas mas semanticamente fracas.

Para cada chamada autorizada, executar o pedido nativo produzido por prepare via deepen como linha de base e via dispatch/execute da revisão. Comparar exatamente relatório/Context/payload, prefixos e débito; diferenças de recuperação são inesperadas, pois o seletor é compartilhado. Registrar separadamente o trabalho de admissão adicional da revisão, sem anunciar ganho de latência/tokens.

Controle negativo de limite: após duas chamadas de duas lacunas, uma terceira lacuna pede worker. Review deve devolver STOP/CALL_LIMIT antes de recuperar. O mesmo pedido nativo, executado deliberadamente como probe fora da política de revisão, pode ser aceito por deepen porque a API não possui orçamento de ciclo. Isso demonstra a garantia nova, não um defeito do contrato antigo nem erro que uma linha de base manual correta necessariamente cometeria.

Critérios de melhoria mecânica: arquivo original/Context preservados, avaliações atribuídas registradas, orçamento compartilhado aplicado pelo produto, ausência de nova recuperação após limite/suficiência, despachos e débitos idempotentes. Critérios de não comprovação: qualidade semântica do julgamento, ganho geral no produto, relevância de citação válida e concorrência global entre processos. O binário não identifica lacunas semanticamente; fornece instruções versionadas e verifica passos fornecidos pelo agente.

Congelar protocolo, runner e especificação antes dos casos. Salvar somente artefatos novos no Lab. Rodar schema, testes novos/consumidores, make verify e auditoria de preservação. Nenhum recibo antigo regenerado e nenhum gate selado promovido.
