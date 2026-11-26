# Redução do custo da guarda de qualidade do Inkvec

Esta rodada testa o custo de conservar os mesmos três candidatos da investigação anterior. O experimento usa o commit Inkvec `063398552190e9e8a1077338d6cbc4e902c387ed` e a correção de fragmentos pequenos que considera a cor. O plano de comparação está em [SPEC.md](SPEC.md).

O primeiro atalho reusa o traçado com correção de cor para emitir um SVG adicional com contornos preenchidos. O ajuste geométrico ocorre antes de decidir se uma face vira um traço. Se nenhuma face vira traço, os dois candidatos compartilham o mesmo SVG. Se o processo adiciona uma borda temporária ou muda a apresentação após traçar, o script executa a variante independente. A primeira versão do experimento escreveu o candidato antes da etapa que acrescenta os metadados. A comparação byte a byte detectou a diferença e o protótipo passou a aplicar a mesma finalização antes de entregá-lo.

O segundo atalho compara o mapa de rótulos de cada chamada de limpeza. As duas regras recebem os mesmos rótulos iniciais. Se ambos os resultados coincidem em todas as chamadas, a conversão original é redundante. O fluxo de transparência nativa dispensa a variante original quando declara que não usa essa limpeza. Se faltam evidências de equivalência, o script executa a conversão original. SVGs idênticos são renderizados uma só vez. A ordenação e o desempate da guarda anterior foram preservados.

A guarda usa somente o raster de entrada. Preservar os bytes dos candidatos e a escolha final demonstra equivalência com a guarda anterior nas entradas exercitadas. Para os nove casos novos, essa equivalência mede o efeito da otimização de execução. Ela não avalia se a saída eleita é melhor que a de outros vetorizadores.

O corpus reúne as 16 entradas anteriores, as 16 rasterizações Lucide da validação anterior e nove entradas sintéticas novas, incluindo logos coloridos a 128 e 512 px com interseções, transparência, gradientes e arte tocando a borda. Os renders novos e seus vetores mestres podem ser reproduzidos com [fixtures.py](fixtures.py). Cada entrada roda três vezes por método, alternando a ordem dos métodos, no mesmo binário release e com o mesmo renderizador. O cronômetro inclui leitura da entrada, processos Inkvec, renderização e pontuação. A execução independente renderiza os três candidatos. Os tempos são locais, em AMD Ryzen 7 5800H e librsvg 2.62.1.

O patch e o script implementam um protocolo de bancada com caminhos temporários e mensagens no stderr. O experimento opera em modo quality, restauração e super-resolução desligadas. O patch inclui a correção de cor e a chave de ablação de extremos do protótipo anterior. A ablação permanece desligada no ensaio. Quanto à integração, vale extrair as duas emissões para dentro da mesma API de conversão e representar o resultado da comparação de rótulos sem interpretar logs.

Para reproduzir, aplique [shared-trace.patch](shared-trace.patch) sobre o commit citado em um checkout separado. Compile com `CARGO_PROFILE_RELEASE_LTO=false CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16 cargo build --release --locked -p inkvec-cli`. Na pasta da bancada, execute `python3 fixtures.py`, `python3 compare.py /caminho/para/inkvec` e `python3 summarize.py`. O script compara hashes dos candidatos e detecção de diferenças com a execução independente.

## Resultado

| Entradas | Mediana anterior | Mediana com reaproveitamento |
| --- | ---: | ---: |
| 16 originais | 595 ms | 335 ms |
| 16 variantes Lucide | 872 ms | 505 ms |
| 9 casos multicoloridos | 1.038 ms | 494 ms |
| 41 no total | 707 ms | 388 ms |

A mediana geral caiu 45%. O método fez uma conversão em 19 casos e duas em 22. Fez uma renderização em 16 casos, duas em 18 e três em sete. As medianas por imagem caíram nos 41 casos. Nas três repetições, os três candidatos conservaram seus bytes e a seleção final coincidiu com a execução independente em todas as entradas. A conferência também verificou 96 hashes de SVGs preservados da rodada anterior. Os tempos e os motivos de reaproveitamento por caso estão em [results.json](results.json) e [summary.json](summary.json).

Para os nove casos novos, também comparei a saída escolhida com o SVG mestre a 1024 px depois da escolha. Sete mantiveram o original. Em `ribbon-512-lanczos`, o erro RGB médio sobre branco contra o mestre caiu de 0,564 para 0,180. Em `ribbon-128-direct`, subiu de 0,233 para 0,244, mesmo tendo melhor pontuação contra a entrada raster. Isso mostra um limite da métrica da guarda que permanece com o reaproveitamento. A auditoria e os SVGs usados nela estão em [new-masters-results.json](new-masters-results.json) e `new-outputs/`. Para reproduzir essa etapa, execute `python3 audit_masters.py /caminho/para/inkvec`.

Os testes Go, o vet e o build do Bateia passaram. O lint canônico voltou a apontar o V17 no `planar.rs` externo congelado. O binário global também acusou divergências em arquivos existentes. As saídas da verificação estão em `verification/`.

No binário experimental, as suítes Rust de CLI e traçado somaram 650 testes aprovados e seis ignorados. O caso com arte tocando a borda acionou o fallback e também conservou os três candidatos byte a byte.

A rodada seguinte comparou MAE com distância de bordas em 65 entradas e preparou um relato de bug para o Inkvec. [Ensaio da métrica de seleção](geometry/README.md).
