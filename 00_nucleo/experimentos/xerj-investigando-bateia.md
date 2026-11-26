# XERJ investigando a seleção de contexto do Bateia

Intenção declarativa anterior à execução, regime Lab. Estudo guiado e diagnóstico, com conhecimento dos resultados anteriores; não é descoberta cega, comparação de superioridade, nem mudança produtiva. Preservar byte a byte todos os arquivos anteriores, incluindo corpora, rótulos, pilotos, registros e hashes. Sem commit/push implícitos. XERJ deve recuperar evidências do código Bateia; reprodução CLI e instrumentação conferem o comportamento. IA interpreta as passagens; XERJ não é autor independente das conclusões.

## Recorte congelado

Dois casos do conjunto text-splitter-new-targets, opções produtivas atuais windows/8/omit/diversity, máximo8cartões, familiaridade vazia, prefixo1024 e16linhas/2048bytes. Reusar cases e labels anteriores sem edição:

- new-0136-10: recuperado, NandhaKishorM/laya examples/hooks/README.md5–10, pergunta Which prediction hook examples avoid inference or remove personal data from state?
- new-0136-05: perdido, sourcegraph/conc pool/result_pool.go41–46, pergunta How is a result pool reset for reuse after waiting?

Ambos usam o corpus0136 completo e as identidades imutáveis já registradas. Não trocar alvos depois de executar. Reproduzir ambos pela CLI pública compilada da árvore atual e conferir cartões via bridge anterior text-splitter-ablation usando os spans windows8. Só IDs experimentais/method podem diferir, nunca os cartões/localizadores/fontes reais. O objetivo é explicar entrada→admissão/normalização→termos→geração de janelas→score local/desempate→diversidade/dedup global→cartão final. Busca e execução não promovem interpretação semântica a efeito verificado.

## Papéis Tekt

A implementa somente lab/bancada/insights/xerj-investigando-bateia/trace.py a partir deste prompt, sem acessar testes/raciocínio B antes de terminar. B escreve somente test_trace.py, independentemente da solução A e sem ler seus arquivos. C integra depois de ambos concluírem, executa testes/mutações, investiga pelo XERJ, reproduz a CLI e redige medição concisa. Sem nova materialização Go nem alteração dos adaptadores, produto ou contratos anteriores.

## API trace.py

Expor METRICS (evaluate_ablation.py anterior carregado por path), analyze(request,target,baseline,instrumented). Pureza: não executar processos, escrever arquivos, chamar rede ou alterar entradas no import/analyze. baseline é relatório real ExploreInsights completo (question_terms,familiar_approaches,cards); instrumented é saída candidate do bridge anterior com all_cards/local_cards/global_order/cards e mesmos termos/familiaridade. target tem repository,commit,path,start_line,end_line. Erros de contrato lançam ValueError; não produzir conclusão parcial.

Validar origem/identidade/linhas/excerpt/hash integral e tetos de target e cartões, por METRICS.OLD e measure_arm. Target deve ser legível, inteiro1-based dentro do prefixo e tetos, não vazio. Validar integridade dos cartões baseline, cap max_passages e equivalência dos cartões finais baseline/instrumented ignorando apenas IDs/method. Termos e familiaridade dos dois relatórios devem ser iguais. Validar que cada cartão pontua matches literais de termos, familiaridade normalizada como substring e número de palavras distintas com>=3runes, conforme categorias Go (letras/dígitos, delimitadores nos demais caracteres). Não chamar essa pontuação de relevância semântica. O bridge já foi admitido pela API real; analyze não substitui a admissão produtiva.

No arquivo do alvo, validar que local_cards tem exatamente o melhor candidato por [len(matches),-len(familiar),distinct_words], com desempate por início/fim canônicos; se não há candidato, não pode haver vencedor. Validar que todos os candidatos daquele arquivo foram fornecidos pela saída all_cards, sem spans repetidos. METRICS.measure_arm conserva invariantes de prefixo final, dedup e pertencimento entre estágios. Não implementar novo ranking global: registrar a ordem produzida pelo bridge e a etapa de perda por METRICS.trace_target.

Retornar dict {question,question_terms,familiar_approaches,target,trace,local_candidates,final_cards}. trace é o rastreio anterior (containing_candidates,local_winner,global_position,final_position,first_loss,target_file_selected). local_candidates é lista canônica por início/fim dos cartões do arquivo-alvo, cada item {span,score,matched_terms,familiar_matches,contains_target,is_local_winner,comparison_to_winner}. comparison_to_winner em winner/matched_terms/familiarity/distinct_words/canonical_tie indica primeiro critério que favoreceu o vencedor. Se score empata e candidato difere do vencedor, canonical_tie; nenhuma união de fragmentos conta cobertura. score é [matches,-familiaridade,riqueza]. final_cards contém exatamente os cartões reais do baseline, com IDs/bytes intactos. Ausência de cobertura não é erro; deve ser explicada como segmentation/local_ranking/global_ranking/selected.

## Investigação C com XERJ

Executar release oficial pinada em nó próprio em loopback, feedback desativado, sem modelos/embeddings/grafo, estado/índice/logs apenas RAM. Indexar cópia congelada do código produtivo L1–L4, testes e prompts proprietários; excluir Lab e relatórios anteriores da pesquisa para não responder só com conclusões prontas. Preservar caminhos relativos. Conferir arquivos/bytes indexados e limites; não alegar leitura integral onde houve skip/truncamento. Fixar a árvore/commit e explicitar arquivos fora do recorte.

Partir de perguntas sobre CLI/seleção de cartões e seguir símbolos retornados pelo XERJ. Guardar consultas/retornos apenas em RAM. C pode conferir literalmente cada passagem recuperada no snapshot para citações exatas, mas deve distinguir descoberta pela ferramenta de validação local. Não atribuir ao XERJ código achado apenas por rg/leitura direta. Não executar código do material indexado; só binários Bateia/XERJ autorizados e testes do projeto. Não enviar feedback, mensagens ou publicar. Encerrar somente o nó criado pela tarefa, sem sinalizar nós existentes.

## Verificação e entrega

B cobre selecionado/perdido, desempate e três critérios locais, Unicode/CRLF, hash integral adulterado, fonte/intervalo ausente, limites, scores falsos, vencedor incorreto, divergência baseline/instrumentação, termos/familiaridade divergentes, invariantes e imutabilidade. Casos sintéticos não precisam consultar XERJ. C aplica mutações dirigidas em validação, pontuação, cobertura e explicação. Executar testes anteriores e make verify com V0–V27 ativas; compilações, caches, outputs e mutantes exclusivamente em diretório da tarefa em /dev/shm. Remover somente esse diretório após conferir o inventário histórico. Persistir apenas trace.py, test_trace.py, este protocolo e README conciso com cadeia de código recuperada pelo XERJ, decisões numéricas reais e limitações; não versionar logs, JSON de execução, recibos ou manifestos de hashes.
