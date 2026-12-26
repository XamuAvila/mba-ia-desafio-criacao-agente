#!/usr/bin/env bash
# Passos 1 a 14 do avaliador via Bruno, com Ctrl+C de verdade na API entre o 12 e o 13.
# Uso: scripts/fluxo_avaliador.sh [falso]   ("falso" troca o Gemini pelo dublê dos testes)
# PORTA=8010 troca a porta, se a 8000 estiver ocupada por outro programa.
set -euo pipefail
cd "$(dirname "$0")/.."
porta="${PORTA:-8000}"
base="http://localhost:$porta"

if [ "${1:-}" = falso ]; then
    export AURORA_VAR="${AURORA_VAR:-$(mktemp -d)}"
    subir="uv run uvicorn tests.servidor_falso:criar --factory --port $porta"
else
    subir="uv run uvicorn aurora.api.app:criar_api --factory --port $porta --env-file .env"
fi
saida=$(mktemp -d)
sessao_tmux="aurora-$$"
log="$saida/api.log"

porta_em_uso() { (exec 3<>"/dev/tcp/127.0.0.1/$porta") 2>/dev/null; }
api_no_ar() { curl -sf -o /dev/null "$base/apartamentos/101/reservas"; }

subir_api() {
    if porta_em_uso; then
        echo "Já há um programa na porta $porta; pare-o ou rode com PORTA=<outra>." >&2
        exit 1
    fi
    tmux new-session -d -s "$sessao_tmux" \
        "AURORA_VAR='${AURORA_VAR:-}' $subir 2>&1 | tee -i -a '$log'"
    for _ in $(seq 60); do
        tmux has-session -t "$sessao_tmux" 2>/dev/null || break
        api_no_ar && return
        sleep 0.5
    done
    cat "$log" >&2
    exit 1
}

parar_api() {
    tmux send-keys -t "$sessao_tmux" C-c
    for _ in $(seq 60); do
        tmux has-session -t "$sessao_tmux" 2>/dev/null || return 0
        sleep 0.5
    done
    echo "A API não parou com Ctrl+C." >&2
    exit 1
}
trap 'tmux kill-session -t "$sessao_tmux" 2>/dev/null || true' EXIT

bruno() { (cd bruno && bru run "$1" -r --env local --env-var "base=$base" "${@:2}"); }

uv run python -m aurora.restaurar
subir_api
bruno antes-do-reinicio --reporter-json "$saida/antes.json"
read -r -a variaveis <<<"$(uv run python scripts/estado_bruno.py "$saida/antes.json")"
parar_api
echo "API parada com Ctrl+C; subindo de novo, sem restaurar."
subir_api
bruno depois-do-reinicio "${variaveis[@]}"
parar_api
echo "Fluxo completo. Log da API: $log"
