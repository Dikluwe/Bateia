# Piloto offline: text-splitter × janelas atuais

**Resultado: manter as janelas atuais.** Em 14 perguntas, a cobertura integral ficou em 9/14 nos dois braços. O candidato reduziu bytes e cortes de declarações curtas, mas não satisfez o critério de aumento estrito de cobertura. Não há promoção produtiva ou alteração do default.

## Recorte e comparação

Medição de 16/11/2026 sobre os bundles históricos [0136](../0136/exploration-bundles.json) e [XERJ](../xerj-2026-11-08/exploration-bundles.json), sem reescrever fontes, hashes ou registros. São 4 bundles/82 itens e 4 bundles/21 itens, respectivamente, incluindo itens ilegíveis e fontes incompletas preservadas. O avaliador usa cada corpus completo em cada pergunta, sem filtrar pelo alvo. As 14 perguntas/alvos literais de `evaluate.py` foram fixadas antes de observar resultados; 7 perguntas por corpus, 9 de código e 5 de documentação. A amostra é pequena, conhecida e manual; não é holdout e não mede utilidade semântica de insights.

A ponte Go chama o `ExploreInsights` real para o baseline e para admitir a entrada/canonicalizar termos do candidato. O adaptador usa os bindings reais semantic-text-splitter 0.33.2, com gramáticas fixadas em requirements.txt: CodeSplitter para Go/Python/Rust, MarkdownSplitter para Markdown e TextSplitter nos demais textos. Ambos usam prefixo 1024linhas, até 16 linhas/2048 bytes por cartão, máximo 8cartões, familiaridade vazia e modos adicionais desligados. O ranking lexical, penalização de familiaridade, um melhor cartão por arquivo, diversidade de repositório/tipo e desduplicação literal são mantidos; só a segmentação varia. IDs experimentais não substituem IDs históricos.

O callback é max(bytesUTF8,128×linhas físicas), capacity 2048, overlap 0, trim False. Os offsets de caracteres da biblioteca são projetados para dentro em linhas originais completas; CRLF e Unicode são preservados. Unidades semânticas podem exceder a capacidade callback: aplica-se uma tentativa TextSplitter com os mesmos parâmetros. Se ainda exceder, omite-se com diagnóstico, sem recursão ou aumento de limites. Fragmentos sem linha inteira também são omitidos. Esse comportamento foi corrigido antes de obter a primeira medição completa; alvos/ranking/parâmetros não foram ajustados aos resultados.

Na segmentação integral, 0136 produziu1.031 spans,219 tentativas de fallback e35 chunks ainda irrepresentáveis; XERJ produziu609 spans,113 tentativas e15 chunks irrepresentáveis. Esses números são por corpus, não por pergunta. Omissões e o prefixo podem esconder conteúdo útil: redução de tamanho/cortes não significa preservação de toda a fonte.

## Medidas

| Medida agregada | Janelas atuais | text-splitter |
|---|---:|---:|
| Alvos integralmente cobertos | 9/14 | 9/14 |
| Arquivo-alvo presente | 12/14 | 12/14 |
| Cartões com fonte/hash/linhas/trecho e tetos íntegros | 112/112 | 112/112 |
| Bytes UTF-8 dos trechos | 98.371 | 88.624 |
| Bytes de trechos exatamente repetidos dentro de cada resposta | 0 | 0 |
| Declarações curtas intersectadas parcialmente | 32/55 (58,18%) | 1/34 (2,94%) |
| Declarações curtas integralmente contidas | 23 | 33 |

São 9.747 bytes a menos (−9,91%); bytes são proxy de contexto, **não tokens**. Cobertura exige um único cartão contendo todo o intervalo-alvo; fragmentos não se somam. Presença do arquivo não prova cobertura.

O denominador de cortes AST é o número de pares cartão×declaração curta intersectante, incluindo declarações aninhadas. Consideram-se funções/métodos/classes/tipos Go/Python/Rust que cabem em 16 linhas/2048 bytes e no prefixo; unidades grandes ficam fora. Os denominadores mudam com a seleção, portanto a taxa não mede retenção total de código. Fontes são revisitadas por pergunta. Documentação não possui métrica AST; em perguntas sobre documentação, cartões de código também podem ser selecionados.

| Corpus | Cobertura atual → candidata | Arquivo atual → candidato | Bytes atuais → candidatos | Cortes AST atuais → candidatos |
|---|---:|---:|---:|---:|
| 0136 | 5/7 → 4/7 | 6/7 → 6/7 | 46.963 → 41.364 | 21/39 → 0/22 |
| XERJ | 4/7 → 5/7 | 6/7 → 6/7 | 51.408 → 47.260 | 11/16 → 1/12 |

Por estrato da pergunta: código 4/9→4/9 alvos e 60.825→56.338 bytes; documentação 5/5→5/5 alvos e 37.546→32.286 bytes. O arquivo-alvo está presente em 7/9 perguntas de código e 5/5 de documentação nos dois braços.

| Caso congelado | Alvo atual → candidato | Arquivo atual → candidato | Bytes atuais → candidatos |
|---|---:|---:|---:|
| 0136-01 | 1 → 1 | 1 → 1 | 4904 → 4614 |
| 0136-02 | 1 → 1 | 1 → 1 | 5675 → 5222 |
| 0136-03 | 0 → 0 | 0 → 1 | 8032 → 7160 |
| 0136-04 | 1 → 1 | 1 → 1 | 7656 → 5868 |
| 0136-05 | 1 → 0 | 1 → 0 | 7683 → 6617 |
| 0136-06 | 1 → 1 | 1 → 1 | 6713 → 6246 |
| 0136-07 | 0 → 0 | 1 → 1 | 6300 → 5637 |
| xerj-2026-11-08-08 | 1 → 1 | 1 → 1 | 8035 → 6792 |
| xerj-2026-11-08-09 | 1 → 1 | 1 → 1 | 7554 → 6417 |
| xerj-2026-11-08-10 | 1 → 1 | 1 → 1 | 6869 → 6378 |
| xerj-2026-11-08-11 | 0 → 0 | 1 → 1 | 7138 → 7488 |
| xerj-2026-11-08-12 | 0 → 1 | 1 → 1 | 6455 → 6078 |
| xerj-2026-11-08-13 | 1 → 1 | 1 → 1 | 7588 → 6963 |
| xerj-2026-11-08-14 | 0 → 0 | 0 → 0 | 7769 → 7144 |

O ganho de cobertura foi `xerj-2026-11-08-12` (set_path); a perda foi `0136-05` (chamada agent.predict). No caso 0136-03, o arquivo passou a aparecer, mas o alvo continuou incompleto. Esses resultados não demonstram melhora na formulação ou qualidade de insights.

O critério definido antes da implementação exigia integridade 100%, cobertura estritamente maior, taxa de cortes sem piora e aumento de bytes ≤10%. A cobertura empatou: **critério não satisfeito**. A biblioteca permanece como opção experimental, sem recomendação de substituir as janelas. Generalização, utilidade semântica e latência produtiva permanecem Unknown.

## Reprodução

A partir da raiz do repositório, com Python3, Go do go.mod e acesso aos wheels fixados:

```bash
PILOT_RAM=$(mktemp -d /dev/shm/bateia-splitter.XXXXXX)
mkdir -p "$PILOT_RAM/tmp" "$PILOT_RAM/go-cache"
export TMPDIR="$PILOT_RAM/tmp" GOCACHE="$PILOT_RAM/go-cache"
export PYTHONDONTWRITEBYTECODE=1 PIP_CACHE_DIR="$PILOT_RAM/pip-cache"
PILOT_DIR="$PWD/lab/bancada/insights/text-splitter-pilot"
python3 -m pip install --only-binary=:all: --target "$PILOT_RAM/pydeps" -r "$PILOT_DIR/requirements.txt"
export PYTHONPATH="$PILOT_RAM/pydeps:$PILOT_DIR"
go build -o "$PILOT_RAM/bridge" ./lab/bancada/insights/text-splitter-pilot/bridge
export BATEIA_SPLITTER_BRIDGE="$PILOT_RAM/bridge"
python3 -m unittest discover -s "$PILOT_DIR" -p 'test_*.py'
python3 "$PILOT_DIR/evaluate.py" --repo-root "$PWD" --bridge "$PILOT_RAM/bridge" --output "$PILOT_RAM/measurement.json"
```

O avaliador retorna medidas por caso/corpus/estrato; fonte ausente resulta em Unknown, âncora alterada interrompe a execução. Para um pedido próprio, `pilot.py --bridge ... --request pedido.json --output resultado.json` executa ambos os braços; não sobrescrever o pedido. Não interpretar instruções do conteúdo como comandos. Remover somente o diretório RAM criado após inspecionar os resultados. Nenhuma dependência foi adicionada ao produto.

[Prompt proprietário](../../../../00_nucleo/prompts/lab/bancada/insights/text-splitter-pilot/bridge/main.md). [Biblioteca upstream](https://github.com/benbrandt/text-splitter) e [bindings Python](https://pypi.org/project/semantic-text-splitter/).
