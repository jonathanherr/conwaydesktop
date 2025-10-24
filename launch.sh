#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

LOGDIR="logs"
mkdir -p "$LOGDIR"

# Prefer system python with system cairo; allow override via $PYTHON
PYTHON_BIN="${PYTHON:-/usr/bin/python3}"

# Optional: activate venv if present and desired
if [[ -n "${USE_VENV:-}" && -d ".venv" ]]; then
  source .venv/bin/activate
  PYTHON_BIN="python3"
fi

echo "Starting Conway Desktop with $PYTHON_BIN"
echo "Logs: $LOGDIR/run.log and $LOGDIR/app.log"

exec "$PYTHON_BIN" src/main.py "$@" 2>&1 | tee -a "$LOGDIR/run.log"
