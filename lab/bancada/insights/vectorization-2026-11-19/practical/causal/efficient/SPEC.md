# Reutilização do traçado na seleção Inkvec

A bancada testa duas formas de evitar conversões redundantes. O SVG sem reconstrução de traços deve partir da mesma geometria ajustada da versão com traços. O original pode ser dispensado quando as duas regras de limpeza produzem os mesmos rótulos em cada chamada, ou quando o fluxo não passa pelo código alterado. Sem evidência para dispensar um candidato, a bancada o executa.

Critério de aceitação: comparar bytes com os três candidatos independentes, a escolha final e o tempo de ponta a ponta nas 32 entradas já congeladas e em logos adicionais com cores diversas. A métrica e a ordem de desempate seguem a guarda anterior. A taxa de rejeição da otimização e o custo da segunda emissão entram nas medições. O escopo é o binário experimental, na bancada.
