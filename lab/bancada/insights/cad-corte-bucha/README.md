# Corte em SVG de uma bucha genérica

O recorte p129-b007 é identificado pelo texto da edição de origem como um esquema de espoleta de projétil. As páginas de origem 128 a 131 disponíveis no Decalque e o raster da figura não oferecem um conjunto confirmado de cotas da peça e vistas ortogonais correspondentes. Um valor de calibre citado para o projétil não resolve a geometria da peça representada. A bancada conserva a comparação histórica em 2D, sem reconstruir esse mecanismo.

Para medir a alternativa 3D, este ensaio cria uma bucha genérica com parâmetros arbitrários, sem ler as imagens ou dimensões da p129-b007. O programa exporta uma malha OBJ, intersecta suas faces com um plano e fecha os dois contornos resultantes. O SVG usa um único padrão de hachura para as duas regiões cortadas. O mesmo SVG é renderizado e fornecido ao Inkvec 0.3.1 no modo Quality para comparação em 360 × 188.

| Saída | Bytes | Sobreposição com o raster do corte |
|---|---:|---:|
| Corte direto da malha | 545 | 1,000 por definição |
| Inkvec sobre o raster do corte | 6.469 | 0,901 |

O erro médio em cinza do Inkvec foi 2,57 na escala 0–255. A comparação verifica o retrabalho causado por partir dos pixels quando o modelo já existe. O SVG direto é a fonte do raster de teste e o tamanho inclui a diferença entre formatos de emissão. O ensaio não mede tempo de reconstrução manual nem recuperação 3D de uma digitalização.

A execução offline do Bateia seleciona trechos de quatro arquivos do Inkvec fixados no commit `0633985`. Essa exploração esclarece o que a saída vetorial representa. A avaliação das páginas é feita a partir da edição local existente no Decalque.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 lab/bancada/insights/cad-corte-bucha/ensaio.py \
  --repo /path/to/inkvec --inkvec /path/to/inkvec-0.3.1 \
  --bateia /path/to/bateia --output /tmp/bateia-corte-bucha
```

[Malha OBJ](bucha.obj) · [Corte SVG](corte.svg) · [SVG do Inkvec](inkvec.svg) · [Métricas](metrics.json) · [Bancada 2D da p129-b007](../vectorization-2026-11-21-technical/ink-cutout/README.md)
