# Lab — Arena e Bancada do Bateia

`lab/` é o regime de baixo custo e alta entropia definido pelo Tekt. Nada no sistema
produtivo (`01_core` a `04_wiring`) pode importar deste diretório. O Lab não é um
depósito permanente de toda execução: conserva apenas verificadores ativos e o recorte
histórico ainda ligado ao estado declarado do produto.

## Conteúdo público

O [gate de desenvolvimento](ferramentas/README.md) usa a ferramenta fixada,
os verificadores de arquitetura, os testes de concorrência, os gates do módulo
raiz e as [fixtures históricas](bancada/history/benchmarks/README.md).
Os [gates selados](bancada/gates/sealed/README.md) têm módulo e revisão próprios.

A bancada também contém código de experimentos e documentação técnica.
Relatórios brutos, sessões, avaliações cegas, fontes coletadas, imagens,
dossiês e registros de execução ficam locais. Referências históricas a esses
materiais em passos, laudos e scripts podem exigir o acervo original.
O CI não depende desse acervo.

## Como adicionar uma fixture

Os dados em `bancada/` são ignorados por padrão. Revise o conteúdo, a origem
e a necessidade de publicação. Para uma entrada indispensável, declare o
caminho em [.gitignore](../.gitignore), preserve os bytes e hashes históricos
e valide `make verify` em um checkout limpo. O CI rejeita arquivos ignorados
que tenham sido incluídos à força.

## Dados locais

Guarde material privado em uma pasta `private/` dentro do Lab. Mapas cegos
(`*.private.*` e `*-private.*`), o inventário `local-sources.json` e o arquivo
`local-sources.tar.gz` ficam fora do Git. Ensaios que dependem desses arquivos
exigem cópias locais. O gate `make verify` deve funcionar sem elas.
