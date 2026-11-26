# Ortho2CAD no acervo de Novas Ideias

Ensaio exploratório em dois recortes civis do Decalque e um controle gerado. A imagem p201-b005 mostra um corte ou perfil em L. A p214-b006 mostra uma peça curva em perspectiva. Esses casos não fornecem o conjunto de vistas ortográficas e o STEP de referência usados no protocolo oficial, então suas saídas representam hipóteses. O controle é uma placa retangular com furo passante central, apresentada em três vistas. Suas proporções conhecidas, em ordem crescente e normalizadas pelo comprimento, são 0,24, 0,60 e 1,00. A fração de volume ocupada deve ser aproximadamente 0,8974.

## Configuração

- Modelo comunitário `nitinrathi/Ortho2CAD-Qwen3VL-8B-Q4_K_M-GGUF`.
- Projetor visual público Q8 do Qwen3-VL-8B-Instruct. A combinação é experimental. O GGUF comunitário contém apenas o arquivo do modelo e a execução não equivale a testar o checkpoint integral SFT ou RL dos autores.
- Inferência via llama.cpp em localhost, com temperatura zero. `local_inference.py` registra a resposta integral.
- `validate_cad.py` interpreta operações suportadas de uma lista explícita. Registra verificações da validade dos sólidos, dimensões, volume e arquivos exportados. Programas fora do subconjunto são sinalizados em vez de executados diretamente.

O Bateia analisou offline os arquivos de documentação, inferência e avaliação do código dos autores. O protocolo oficial avalia contra geometria STEP de referência. Para as duas ilustrações antigas, a avaliação possível nesta rodada é validade do sólido e comparação visual com as características observadas. Os recortes foram enviados somente à porta local da execução.

Fontes: [Projeto dos autores](https://github.com/AdityaJoglekar/Ortho2CAD) · [Pesos oficiais](https://huggingface.co/AdityaJoglekar/Ortho2CAD_SFT_RL) · [Versão quantizada](https://huggingface.co/nitinrathi/Ortho2CAD-Qwen3VL-8B-Q4_K_M-GGUF) · [Projetor Qwen](https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct-GGUF)

## Resultado da execução

| Entrada | Resposta integral | Forma parcial |
|---|---|---|
| Controle com três vistas | Atingiu 880 tokens, encadeou nomes `loop2`, `loop3` e outros sem definição e não apresentou um sólido verificável | Reconheceu uma silhueta retangular e um círculo. Sem sólido, as proporções esperadas não puderam ser verificadas. |
| p201-b005 | Atingiu 1.100 tokens e terminou em chamada incompleta após repetir o mesmo perfil | O primeiro bloco completo gera um sólido em L, com canto arredondado e profundidade assumida. |
| p214-b006 | Atingiu 1.100 tokens e terminou em chamada incompleta | Os dois primeiros blocos geram um sólido, mas a forma não reproduz o canal curvo da prancha. |

A rodada curta de 380 tokens também terminou no meio de uma operação nas duas pranchas. Os arquivos em `results/prefixos` isolam os blocos completos e nomeiam explicitamente o sólido retornado. Eles são resgates parciais, sem alteração nas operações geométricas dos blocos selecionados. O CadQuery confirma que os dois sólidos parciais são válidos. Validade geométrica não demonstra fidelidade à peça original.

A rodada final das duas pranchas usou GPU e o controle usou CPU. O hash do GGUF, `da748568711a7e50ee8dc837eea3c20eaed61ecf669f48492622ad7d2f51de4c`, coincidiu com o identificador LFS publicado no Hugging Face. O Bateia retornou oito cartões. O build e o vet do Bateia passaram. Os testes de integração com servidor HTTP local foram bloqueados pelo ambiente, e o lint canônico repetiu um aviso no snapshot anterior do Inkvec.

[Comparação visual](results/comparacao.png) · [Respostas integrais e validação](results/validation.json) · [Medições dos sólidos parciais](results/prefixos/validation.json)
