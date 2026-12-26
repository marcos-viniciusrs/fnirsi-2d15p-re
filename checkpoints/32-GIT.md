## 32-GIT · Versionamento Git, revisão do README e publicação no GitHub · 2026-12-26 02:20 UTC

Repositório Git inicializado na branch `main` com `.gitignore` dedicado (preservando os 12 originais, fotos 4K em `repositories/frames/`, firmwares, banco SQLite, netlists, RTL, relatórios e projetos KiCad; excluindo `.venv/`, caches/locks do KiCad, binários `vendor/TD/` e clones externos reproduzíveis via `checkpoints/repositories.json`). `README.md` reescrito com panorama arquitetural completo até a R29/Rodada 31, métricas de cobertura, instruções de reprodução e limites abertos.

- Arquivos — .gitignore, README.md, STATE.md, checkpoints/32-GIT.md
- Limites — Clones públicos de referência e IDE Tang Dynasty ficam fora do versionamento Git, documentados por manifesto e scripts de obtenção.
- Próxima ação — Seguir os três consumidores de `x27y59.Q6`, simular `TX -> MISO` (`0x5A/0x5B`), mapear canal físico SCPI/limites DDS na `APP v2.7` ou realizar medições passivas de continuidade.
