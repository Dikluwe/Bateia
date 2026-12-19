# Passo 0173 — Tornar a identidade do replay portável

O contrato [DOS-03](../contratos/integridade-de-entradas-e-replay-v1.md#dos-03--identidade-portátil-do-replay)
atribui a L1 a identidade do replay e a versão causal. A CLI resolve o diretório
para ler o snapshot e os bundles, cujos hashes representam as fontes de replay.

A regra `content-sha256-v2` aplica-se a novas execuções. O manifesto registra a
versão e a retomada exige compatibilidade. Os hashes publicados ficam vinculados
à fórmula que os produziu. O teste verifica o golden histórico, o RunID e os
hashes de duas cópias do dossiê, além da sensibilidade aos bytes de cada fonte.
