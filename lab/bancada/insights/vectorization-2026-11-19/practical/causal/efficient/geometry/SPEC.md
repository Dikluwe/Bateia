# Seleção pela posição de bordas no raster

Comparar MAE com MAE mais distância simétrica de bordas. A regra fixa usa gradientes de RGB pré-multiplicado e alfa, suavização de 0,6 px, limiar de 6/255 e distância limitada a 3 px. Cada pixel de distância soma quatro níveis de MAE. O seletor só recebe o raster e as imagens dos candidatos já renderizados para a guarda. O SVG mestre entra depois, na avaliação independente por área de desacordo de regiões dividida pelo comprimento das bordas de referência (geomatch do Inkvec).

Medir escolha e tempo de ponta a ponta na bancada anterior e numa amostra determinística do corpus do Inkvec, com 128 px e JPEG. Comparar execução independente por três conversões, guarda com reaproveitamento e MAE, e guarda com reaproveitamento e bordas. Um resultado promissor reduz o erro geométrico fora das imagens iniciais e mantém a maior parte da economia medida contra três conversões.
