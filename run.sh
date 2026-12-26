#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
command -v codex >/dev/null || { echo 'Instale e autentique o Codex CLI primeiro.' >&2; exit 1; }
exec codex 'Leia AGENTS.md, PROMPT.md e STATE.md. Execute agora a missão completa, começando pela reconstrução prática e mantendo checkpoints. Não apenas descreva um plano.'
