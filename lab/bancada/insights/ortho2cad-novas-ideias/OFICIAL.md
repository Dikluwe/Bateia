# Ensaio com o checkpoint SFT oficial

Este ensaio compara o checkpoint SFT DeepCAD publicado pelos autores, com os pesos bfloat16 e o processador visual do próprio pacote, à rodada anterior com o GGUF comunitário Q4 e um projetor visual público separado. A comparação mede as duas configurações completas. Inclui diferenças de processador visual, precisão e motor de inferência.

As entradas são os mesmos recortes p201-b005 e p214-b006 do Decalque e o mesmo PNG de controle em três vistas. O script usa o prompt anterior e o mesmo limite de saída por caso, 880 tokens no controle e 1.100 nos recortes. A geração é determinística por seleção gulosa. A validação usa as mesmas famílias de verificações para todas as respostas, incluindo sintaxe, operações CadQuery permitidas e validade dos sólidos. Para o controle, a proporção esperada é 0,24 : 0,60 : 1 e a fração de volume é 0,8974. Nos dois desenhos do livro, a ausência de STEP de referência limita o juízo à geometria visível.

[Distribuição oficial SFT e RL](https://huggingface.co/AdityaJoglekar/Ortho2CAD_SFT_RL) · [Resultado quantizado anterior](README.md)

## Reproduzir a inferência

Extrair o pacote oficial `SFT_DeepCAD_qwen3vl8b_5epoch.zip` e apontar `--weights` para a pasta com `config.json` e os quatro arquivos safetensors. O script usa PyTorch 2.8 e Transformers 4.57.6. A opção `--gpu-layers 13` move treze camadas de texto para CUDA e mantém o restante em CPU. A opção `--batch` roda as três entradas juntas e aplica o limite de cada caso individualmente. A geração abre o modelo apenas dos arquivos locais.

```sh
D=lab/bancada/insights/ortho2cad-novas-ideias
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 python3 "$D/official_inference.py" \
  --weights /path/to/SFT_DeepCAD_qwen3vl8b_5epoch \
  --drawings /path/to/decalque/output/diagrams/novas-ideias-ocr-v01/novos/technical \
  --control "$D/results/controle.png" --output /tmp/ortho2cad-sft --gpu-layers 13 --batch
python3 "$D/validate_cad.py" /tmp/ortho2cad-sft
```

O gerador preserva a resposta de texto e registra identificação da imagem, contagem de tokens e condição de parada. O avaliador usa uma lista explícita de operações CadQuery. A placa de referência programada em CadQuery passou pelo mesmo avaliador, com dimensões de 50 × 30 × 12 e fração de volume de 0,89737464.

## Resultado integral

O SFT e o Q4 produziram zero respostas integrais capazes de gerar CAD válido. As três respostas do SFT atingiram os respectivos limites no meio de uma instrução Python.

| Entrada | Tokens SFT | Última instrução da resposta SFT |
| --- | ---: | --- |
| Controle | 880 | Chamada `lineTo` aberta no terceiro esboço |
| p201-b005 | 1.100 | Construtor de plano aberto no terceiro esboço |
| p214-b006 | 1.100 | Atribuição incompleta no quarto esboço |

A inferência SFT levou cerca de 28 minutos em lote, após carregar os pesos. O controle na rodada Q4 usou CPU e as duas pranchas usaram GPU, portanto o tempo não constitui um benchmark comparável.

[Validação integral do SFT](results/oficial-sft/validation.json)

## Controle em três vistas

A resposta oficial percorreu os 880 tokens e terminou dentro de uma chamada ao esboçar a terceira versão da placa. A resposta Q4 também atingiu o limite e encadeou referências a laços que o código nunca definiu. O prefixo oficial até a segunda operação booleana exportou um sólido válido com furo passante. A segunda extrusão repete a primeira, e a união preserva as dimensões.

| Medida relativa ao comprimento | Referência | STEP parcial SFT |
| --- | ---: | ---: |
| Espessura | 24,00% | 0,85% |
| Largura | 60,00% | 74,77% |
| Diâmetro do furo | 28,00% | 33,68% |
| Fração de volume ocupada | 89,74% | 88,08% |

O STEP parcial confirmou um furo cilíndrico ao longo de toda a espessura. A distância do centro do furo ao centro da placa no plano do esboço é aproximadamente 0,53% do comprimento.

[Resposta do controle](results/oficial-sft/controle.txt) · [Medição do furo no STEP](results/oficial-sft/prefixos/controle-furo.json)

## Pranchas reais

| Entrada | Geometria recuperada do SFT | Geometria recuperada do Q4 |
| --- | --- | --- |
| p201-b005 | Uma casca em torno de uma cavidade arredondada. O corte de 0,6797 unidades deixa uma parede de fundo fina e o sólido ocupa 10,76% da sua caixa. | Um perfil em L com arredondamento, visualmente mais próximo da seção hachurada. A profundidade é uma hipótese. |
| p214-b006 | Um corte por dois arcos remove material e divide a peça em dois sólidos. O corte subsequente repete o contorno original e elimina os sólidos. | Uma união gera um sólido, mas a forma não reproduz o canal curvo. |

Os STEP parciais oficiais correspondem ao último prefixo consecutivo que atribuiu um resultado a `solid` e passou na validação da geometria. Os comandos geométricos vêm da resposta. As duas pranchas têm apenas uma imagem cada, portanto a comparação visual usa o perfil em L e o canal curvo, sem tolerâncias dimensionais.

[Comparação de imagens](results/oficial-sft/comparacao.png) · [Medições dos prefixos oficiais](results/oficial-sft/prefixos/validation.json) · [Revalidação das respostas Q4](results/oficial-sft/q4-revalidacao.json)

O build, o vet e os testes Go do Bateia passaram. O lint canônico sinalizou, entre outros achados fora deste ensaio, a importação L2 → L3 em `02_shell/cli/host_integration_test.go`.
