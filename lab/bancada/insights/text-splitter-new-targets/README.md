# Avaliação com novos alvos do text-splitter

**Resultado: ambos os candidatos cobriram 6/24 alvos, contra 4/24 das janelas atuais.** Cada um ganhou dois casos e não perdeu nenhum frente às janelas, mas os ganhos são diferentes. A cobertura absoluta continua baixa: 18/24 alvos não foram recuperados por cada candidato. O principal gargalo observado é a escolha local do melhor trecho por arquivo.

## Amostra prospectiva e políticas fixas

Medição de 16/11/2026. Foram congelados 24 novos pares pergunta/alvo antes da primeira execução de baseline ou candidato: 12 por corpus, oito de código e quatro de documentação em cada um, em 22 identidades repo@commit/path distintas. A implementação foi concluída sem acesso aos novos alvos; sua autoria e os testes foram independentes. Depois dos resultados, apenas testes de proteção foram acrescentados; nenhuma pergunta, âncora, política ou fonte foi ajustada.

[targets.py](targets.py) contém os alvos e confere âncoras literais, hashes integrais, quotas, identidades e limites. IDs, perguntas normalizadas e âncoras não repetem os 14 casos anteriores; intervalos não se sobrepõem aos antigos nem entre novos alvos da mesma fonte. Cada pergunta tem um alvo inteiro de até 16 linhas/2048 bytes, dentro das primeiras 1024 linhas. Cada braço recebe o corpus completo, sem filtragem por alvo.

As fontes continuam sendo os bundles históricos [0136](../0136/exploration-bundles.json) e [XERJ](../xerj-2026-11-08/exploration-bundles.json), já conhecidos nos pilotos anteriores. São **alvos inéditos em corpora conhecidos**, não um holdout independente de repositório. Há concentração de alvos no mesmo projeto (os oito alvos de código de 0136 são de sourcegraph/conc). A amostra é pequena, manual e correlacionada; não sustenta significância, generalização ou novidade semântica.

| Braço | Configuração anterior reutilizada |
|---|---|
| Janelas atuais | windows/8/omit/diversity; seleção conferida contra ExploreInsights real nos 24 casos |
| Splitter com sobreposição | splitter/8/omit/diversity; suplemento de contexto nas fronteiras, não overlap nativo da biblioteca |
| Splitter com ranking lexical | splitter/0/omit/lexical; sem suplemento, alterando o ranking global; seleção local original |

Adaptador, pontes, dependências e parâmetros permanecem os da [ablação anterior](../text-splitter-ablation/README.md), sem edição. Resgate desligado, familiaridade vazia, modos adicionais desligados, máximo de oito cartões e um vencedor por arquivo. Os limites de saída e o prefixo são iguais; a suplementação conserva os candidatos originais e acrescenta janelas nas fronteiras. Nenhuma instrução dos textos foi executada.

## Resultado agregado

| Medida | Janelas atuais | Splitter + sobreposição | Splitter + lexical |
|---|---:|---:|---:|
| Cobertura integral em um único cartão | 4/24 (16,67%) | 6/24 (25,00%) | 6/24 (25,00%) |
| Arquivo-alvo presente | 23/24 | 21/24 | 22/24 |
| Bytes UTF-8 dos trechos | 183.543 | 180.139 | 162.492 |
| Variação de bytes frente às janelas | — | −1,85% | −11,47% |
| Cortes AST de declarações curtas | 31/56 (55,36%) | 20/53 (37,74%) | 0/34 (0,00%) |
| Cartões finais íntegros | 192/192 | 192/192 | 192/192 |
| Repositórios distintos por resposta, média | 3,000 | 3,000 | 1,875 |
| Tipos de evidência por resposta, média | 3,000 | 3,000 | 2,333 |

A verificação também cobriu fonte, hash integral, linhas, trecho, tetos e invariantes em todos os estágios intermediários. Os 72 resultados finais somam 576/576 cartões íntegros. Não houve trechos finais exatamente repetidos dentro da mesma resposta.

Bytes são proxy de contexto, **não tokens**. O denominador AST continua sendo cartão×declaração curta intersectante (incluindo aninhadas), limitado às unidades Go/Python/Rust que cabem nos tetos. Denominadores diferentes não medem a retenção de toda a fonte; zero neste recorte não significa ausência universal de cortes. Perguntas de documentação também podem selecionar cartões de código. Presença do arquivo não equivale a recuperar o alvo.

| Recorte | Janelas atuais | Splitter + sobreposição | Splitter + lexical |
|---|---:|---:|---:|
| Corpus 0136 | 2/12 | 3/12 | 2/12 |
| Corpus XERJ | 2/12 | 3/12 | 4/12 |
| Alvos de código | 0/16 | 2/16 | 1/16 |
| Alvos de documentação | 4/8 | 4/8 | 5/8 |

## Ganhos, perdas e gargalos

Os dois candidatos tiveram dois ganhos, zero perdas e 22 empates frente às janelas; os empates incluem falhas compartilhadas. O ganho é de dois alvos, ou 8,33 pontos percentuais, e não demonstra melhora semântica de insights.

- Sobreposição: `new-0136-05` (reset de ResultPool após Wait) e `new-xerj-2026-11-08-14` (cadência de atualização do catálogo).
- Lexical sem suplemento: `new-xerj-2026-11-08-19` (normalização/deduplicação de tokens de identidade) e `new-xerj-2026-11-08-24` (workflows e proveniência dos resultados).

| Estágio do alvo | Janelas atuais | Splitter + sobreposição | Splitter + lexical |
|---|---:|---:|---:|
| Inteiro em algum candidato | 22/24 | 23/24 | 23/24 |
| Inteiro no vencedor local do arquivo | 4/24 | 6/24 | 6/24 |
| Inteiro entre os cartões finais | 4/24 | 6/24 | 6/24 |
| Primeira perda na segmentação | 2 | 1 | 1 |
| Primeira perda na seleção local | 18 | 17 | 17 |
| Primeira perda na seleção global | 0 | 0 | 0 |

Todos os vencedores locais que continham o alvo entraram no resultado final. **Nesta amostra, o ranking global não foi o gargalo de cobertura.** Portanto os ganhos da configuração lexical frente às janelas não podem ser atribuídos isoladamente à retirada da diversidade: ela também usa candidatos do splitter sem suplemento. A menor diversidade de suas respostas é uma troca real, ainda que a cobertura agregada empate com o outro candidato.

O alvo `new-0136-02` (distribuição de índices no iterador) estava disponível nas janelas, mas não inteiro nos candidatos de ambos os splitters. Já os alvos 19 e 24 do XERJ não estavam inteiros nas janelas, mas estavam nos candidatos de ambos os splitters. Mesmo assim, o suplemento introduziu concorrentes que ganharam localmente; apenas a configuração sem suplemento os entregou. Isso reforça a interação entre fronteiras e seleção local.

Exemplos rastreados, scores [matches,−familiaridade,palavras distintas]:

- `new-0136-05`, alvo 41–46: as janelas escolhem 9–24 ([3,0,38]); o suplemento escolhe 33–48 ([3,0,38]), cobrindo o alvo, em 7º no resultado. A escolha muda com os candidatos disponíveis e o desempate canônico; o rank global não recupera um alvo já perdido localmente.
- `new-xerj-2026-11-08-14`, alvo 56–61: janelas escolhem 42–56 ([4,0,62]); suplemento escolhe 54–69 ([4,0,63]) e entrega o alvo em 1º.
- `new-xerj-2026-11-08-19`, alvo 656–671: a configuração lexical escolhe exatamente esse intervalo ([3,0,29]), em 1º; o suplemento conserva esse candidato, mas escolhe 496–511 ([3,0,49]), sem o alvo.
- `new-xerj-2026-11-08-24`, alvo 45–58: a configuração lexical escolhe exatamente esse intervalo ([4,0,83]), em 1º; o suplemento conserva o candidato, mas escolhe 51–66 ([5,0,140]), que corta o início do alvo.

Cobertura e primeira etapa por caso: S = selecionado; L = perda local; G = perda na segmentação (não ranking global).

| Caso congelado | Arquivo e alvo | Janelas | Sobreposição | Lexical |
|---|---|---:|---:|---:|
| new-0136-01 | waitgroup.go:28–34 | L | L | L |
| new-0136-02 | iter/iter.go:65–78 | L | G | G |
| new-0136-03 | iter/map.go:26–32 | L | L | L |
| new-0136-04 | pool/error_pool.go:35–48 | L | L | L |
| new-0136-05 | pool/result_pool.go:41–46 | L | S | L |
| new-0136-06 | pool/result_error_pool.go:24–31 | L | L | L |
| new-0136-07 | panics/panics.go:26–31 | L | L | L |
| new-0136-08 | pool/pool.go:91–98 | L | L | L |
| new-0136-09 | examples/README.md:3–8 | L | L | L |
| new-0136-10 | examples/hooks/README.md:5–10 | S | S | S |
| new-0136-11 | engines/README.md:19–25 | L | L | L |
| new-0136-12 | integrations/generic/README.md:10–15 | S | S | S |
| new-xerj-2026-11-08-13 | engine/crates/xerj-common/src/hub.rs:51–58 | L | L | L |
| new-xerj-2026-11-08-14 | engine/crates/xerj-hub/src/build_catalogue.rs:56–61 | L | S | L |
| new-xerj-2026-11-08-15 | engine/crates/xerj-hub/src/build_catalogue.rs:735–740 | L | L | L |
| new-xerj-2026-11-08-16 | engine/crates/xerj-hub/src/pack.rs:244–252 | L | L | L |
| new-xerj-2026-11-08-17 | engine/crates/xerj-hub/src/pack.rs:603–612 | L | L | L |
| new-xerj-2026-11-08-18 | engine/crates/xerj-hub/src/lockfile.rs:98–107 | L | L | L |
| new-xerj-2026-11-08-19 | engine/crates/xerj-hub/src/router.rs:656–671 | G | L | S |
| new-xerj-2026-11-08-20 | tools/xerj-code/hub/candidates/owner_overrides.py:49–60 | L | L | L |
| new-xerj-2026-11-08-21 | tools/xerj-code/hub/CONTRIBUTING.md:90–94 | S | S | S |
| new-xerj-2026-11-08-22 | tools/xerj-code/hub/PROGRAM-100.md:89–96 | S | S | S |
| new-xerj-2026-11-08-23 | README.md:36–40 | L | L | L |
| new-xerj-2026-11-08-24 | README.md:45–58 | G | L | S |

## Critério e interpretação

O critério anterior aos resultados exigia cobertura estritamente maior, integridade de 100% em todos os estágios, taxa AST conhecida sem piora e custo final de no máximo 110% do baseline. Ambos receberam `extend_pilot`: **somente investigar mais, nunca promover ao produto**. A baixa recuperação absoluta, especialmente de código, continua uma limitação material.

A sobreposição manteve a variedade média de repositórios/tipos das janelas, com pequeno ganho de custo. A configuração lexical foi mais econômica, mas reduziu a variedade média de fontes e tipos. Empatar em seis alvos não torna as configurações equivalentes: elas cobrem alvos diferentes. O próximo problema de pesquisa é a seleção local baseada em palavras e riqueza lexical; qualquer mudança precisa de contrato e nova avaliação, sem retunar estes alvos agora utilizados.

## Reprodução

Na raiz do repositório, Python3 e Go do go.mod:

```bash
NEW_SAMPLE_RAM=$(mktemp -d /dev/shm/bateia-new-sample.XXXXXX)
mkdir -p "$NEW_SAMPLE_RAM/tmp" "$NEW_SAMPLE_RAM/go-cache"
export TMPDIR="$NEW_SAMPLE_RAM/tmp" GOCACHE="$NEW_SAMPLE_RAM/go-cache"
export PIP_CACHE_DIR="$NEW_SAMPLE_RAM/pip-cache" PYTHONDONTWRITEBYTECODE=1
python3 -m pip install --only-binary=:all: --target "$NEW_SAMPLE_RAM/pydeps" -r lab/bancada/insights/text-splitter-pilot/requirements.txt
export PYTHONPATH="$NEW_SAMPLE_RAM/pydeps"
go build -o "$NEW_SAMPLE_RAM/bridge" ./lab/bancada/insights/text-splitter-ablation/bridge
python3 -m unittest discover -s lab/bancada/insights/text-splitter-new-targets -p 'test_*.py'
python3 lab/bancada/insights/text-splitter-new-targets/evaluate_new_targets.py --repo-root "$PWD" --bridge "$NEW_SAMPLE_RAM/bridge" --output "$NEW_SAMPLE_RAM/measurement.json"
```

A saída deve ser um arquivo novo; a CLI não sobrescreve arquivo existente, inclusive se ele surgir durante a avaliação. Dados inválidos, fonte ausente/corrompida, falha de execução ou divergência do baseline interrompem sem resultado parcial de sucesso. O JSON reproduzível contém agregados, ganhos/perdas/empates e rastreio de cada alvo; mantê-lo apenas em RAM e remover somente o diretório criado ao terminar.

[Protocolo declarativo anterior à execução](../../../../00_nucleo/experimentos/text-splitter-novos-alvos.md). [Piloto original preservado](../text-splitter-pilot/README.md). [Ablação preservada](../text-splitter-ablation/README.md).
