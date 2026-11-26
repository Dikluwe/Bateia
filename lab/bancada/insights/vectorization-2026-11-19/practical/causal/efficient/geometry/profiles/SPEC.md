# Perfis assinados de borda

O seletor combina MAE com a diferença L1 entre derivadas assinadas do raster e do candidato. As derivadas horizontais e verticais incluem RGB pré-multiplicado e alfa, em duas escalas gaussianas de 0,65 e 1,5 px. Cada diferença é normalizada pela massa de gradiente da entrada na mesma escala e direção. O cálculo opera nas renderizações existentes da guarda e é pulado quando todos os SVGs têm bytes iguais.

Ajustar somente o peso nas primeiras 41 entradas, buscando o menor erro geométrico médio contra os mestres nessa rodada de calibração. A grade inclui zero para manter o MAE disponível. Congelar o peso e verificar nas 24 entradas do Inkvec. Comparar as escolhas pelo geomatch offline, contabilizar melhorias e regressões e medir três repetições alternadas por método na validação. Só recomendar mudança se houver ganho fora da calibração com custo de execução pequeno.

Se a calibração empatar com peso zero, usar MAE na validação principal e fazer uma auditoria exploratória com o maior peso da grade, 16. Medir também todas as alternativas distintas contra o mestre para estimar o teto de melhora possível apenas pela escolha. Esse teto usa informação indisponível na operação.

Após observar oportunidade em undo e book-heart, testar uma hipótese separada para JPEG opaco. Selecionar por MAE em RGB após suavização gaussiana de raio 2 px da entrada e dos candidatos na mesma escala, compondo o candidato sobre preto e branco. Fixar o raio sem olhar os resultados e selecionar por SHA-256 dois JPEGs por família cujos desenhos não entraram nas 65 imagens. Comparar às cegas e auditar com geomatch, medindo três repetições alternadas. A hipótese é reduzir a influência de artefatos de compressão, com possível perda de precisão nas quinas finas.
