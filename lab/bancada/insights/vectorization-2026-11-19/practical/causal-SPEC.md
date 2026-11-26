# Investigação causal Trazor planar × Inkvec

Pergunta: quais diferenças evitam as deformações em ring, rotated_rectangle e lucide_cpu, sem perder círculo, estrela, transparência e gradiente?

Escopo: investigação no Lab e protótipos em checkout temporário de Inkvec; sem alterar o produto Bateia nem publicar patches externos. Responsáveis observados: admissão/paleta, fronteiras subpixel, ajuste, reconstrução de strokes e emissão. Não atribuir um resultado global a cutout sem isolar o estágio.

Método ex-ante: conservar os binários/baselines e o corpus anterior; comparar ablações de estágio e opções existentes nos três casos deformados e nos quatro controles; localizar a primeira divergência relevante no código/diagnóstico; confirmar com intervenção e reversão, expandindo qualquer candidato aos 16 casos. Se houver patch, preservar diff e testar as bibliotecas afetadas. Inspecionar as saídas e as métricas branca/preta, geometria ampliada, silhueta e primitivas.

Aceitação limitada: melhora mensurável nos casos deformados, sem regressão nos quatro controles além de 0,05 nível RGB de MAE, e sem nova divergência de silhueta. Expandir o teste a modos de rasterização e imagens não usados no ajuste antes de recomendar mudança padrão. O corpus pequeno não prova ausência geral de regressões.
