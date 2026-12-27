## 38-LCD · Primeira linha 0x5A · 2026-12-26 BRT

Nas APPs 2.0, 2.6 e 2.7 a injeção de índices BE após dois bytes descartados reproduziu RAM16[0x80080000 + 2*x] = palavra[(x+4) mod 400] em 1.200 destinos. Medida em RAM emulada até a borda do laço, só para a primeira linha.

- Arquivos — patches/navigation/line.{py,csv}, logs/38-line.log
- Próxima ação — Medir latência e fase da saída TX no modelo v0.7.
