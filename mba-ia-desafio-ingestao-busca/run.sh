#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [[ -x "./venv/bin/python" ]]; then
  PYTHON_BIN="./venv/bin/python"
elif [[ -x "./venv/Scripts/python.exe" ]]; then
  PYTHON_BIN="./venv/Scripts/python.exe"
else
  echo "Ambiente virtual 'venv' não encontrado. Crie com: python3 -m venv venv"
  exit 1
fi

MODE="${1:-}"
if [[ -z "$MODE" ]]; then
  echo ""
  echo "=== Ingestão e Busca Semântica (LangChain + pgVector + Gemini) ==="
  echo "Escolha como deseja executar:"
  echo "  [1] CLI obrigatório (docker compose -> ingest.py -> chat.py)"
  echo "  [2] Interface Web estilizada (upload de PDF + fallback + chat)"
  echo "  [3] Ambos (inicia Interface Web em segundo plano e abre o CLI)"
  echo "  [0] Sair"
  echo ""
  read -r -p "Opção: " choice
  case "$choice" in
    1) MODE="cli" ;;
    2) MODE="web" ;;
    3) MODE="both" ;;
    0) exit 0 ;;
    *) echo "Opção inválida."; exit 1 ;;
  esac
fi

echo "Subindo PostgreSQL + pgVector (docker compose up -d)..."
docker compose up -d

case "$MODE" in
  cli)
    "$PYTHON_BIN" src/ingest.py
    "$PYTHON_BIN" src/chat.py
    ;;
  web)
    echo "Interface Web disponível em http://127.0.0.1:8000"
    "$PYTHON_BIN" src/web.py
    ;;
  both)
    "$PYTHON_BIN" src/web.py &
    WEB_PID=$!
    trap 'kill "$WEB_PID" 2>/dev/null || true' EXIT
    echo "Interface Web iniciada em segundo plano (PID $WEB_PID): http://127.0.0.1:8000"
    "$PYTHON_BIN" src/ingest.py
    "$PYTHON_BIN" src/chat.py
    ;;
  *)
    echo "Modo inválido: $MODE. Use: cli, web ou both."
    exit 1
    ;;
esac
