#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

source .venv/bin/activate
pip install -q -r requirements.txt

# Keep Streamlit config/cache inside the project (avoids ~/.streamlit permission issues)
export STREAMLIT_CONFIG_DIR="$ROOT/.streamlit"
export STREAMLIT_HOME="$ROOT/.streamlit-home"
mkdir -p "$STREAMLIT_CONFIG_DIR" "$STREAMLIT_HOME/.streamlit"

PORT=8501
if lsof -ti :"$PORT" >/dev/null 2>&1; then
  echo "Stopping existing dashboard on port $PORT..."
  lsof -ti :"$PORT" | xargs kill -9 2>/dev/null || true
  sleep 1
fi

echo "Starting dashboard at http://localhost:$PORT"
exec streamlit run dashboard_app.py --server.port "$PORT"
