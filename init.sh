#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$SCRIPT_DIR/.venv"

if [ ! -d "$VENV" ]; then
    echo "Creating virtual environment at $VENV"
    python3 -m venv "$VENV"
fi

echo "Installing dependencies"
"$VENV/bin/python" -m pip install --upgrade pip -q
"$VENV/bin/python" -m pip install -r "$SCRIPT_DIR/requirements.txt" -q

if [ ! -f "$SCRIPT_DIR/.env" ]; then
    echo "No .env file found — copying .env.example to .env"
    cp "$SCRIPT_DIR/.env.example" "$SCRIPT_DIR/.env"
    echo "Edit .env and set your GOTIFY_URL and GOTIFY_TOKEN before running the monitor."
fi

echo ""
echo "Setup complete."
echo "Python: $VENV/bin/python"
echo "Run the monitor with: $VENV/bin/python monitor.py"
