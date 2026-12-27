## 40-NAV · Profundidade nas três APPs · 2026-12-26 BRT

Localizei e executei nove manipuladores. Na 2.7, 0x38B20, 0x38A90 e 0x38A00 escrevem 0, 1 e 2 em S+0 e solicitam 0x01 na fila simulada. Em 270 execuções de escala e deslocamento não houve leitura de S+0 nem mudança por profundidade nas filas, eventos, posição ou base resultante. Análise linear de referências incompleta para ponteiros indiretos. RTOS e UI interceptados.

- Arquivos — patches/navigation/{probe,depth_trace}.py, depth_{refs,nav}.csv, logs/40-depth.log
- Próxima ação — Delimitar o cálculo de índices e a largura efetiva dos dois operandos.
