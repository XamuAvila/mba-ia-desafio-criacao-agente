#!/usr/bin/env bash
# Todas as verificações determinísticas do projeto, num comando só.
set -euo pipefail
cd "$(dirname "$0")/.."

uv run ruff check .
uv run ruff format --check .
uv run lint-imports
uv run pytest -q
scripts/fluxo_avaliador.sh falso
