## 41-IDX · Limites da aritmética original · 2026-12-26 BRT

540 casos em 2.0/2.6/2.7. A diferença recebe no máximo 41 incrementos de 50.000 e a soma no máximo 40 reduções. A=B=0 resulta em 49.999 e 0. A=50.000 e B=0 produz 0 e 49.999. A=2.050.001 e B=0 produz 0xFFFFFFFE e 50.000 fora de Roll. São estímulos sintéticos, sem prova de alcance normal. Nenhuma dependência da profundidade nesses casos.

- Arquivos — patches/navigation/indices.{py,csv}, logs/41-index.log
- Próxima ação — Identificar os bits repetidos de 0x8C e testar extensão de sinal.
