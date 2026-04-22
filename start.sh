#!/usr/bin/env bash
# Civ AI — The Grand Strategist
# Launch script for the Civilization VI AI Advisor

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"

# Create venv if it doesn't exist
if [ ! -d "$VENV_DIR" ]; then
    echo "⚔️  Setting up virtual environment …"
    python3 -m venv "$VENV_DIR"
    source "$VENV_DIR/bin/activate"
    pip install -q -r "$SCRIPT_DIR/requirements.txt"
else
    source "$VENV_DIR/bin/activate"
fi

# Pass all arguments through (e.g. --skip-game)
exec python -u -m src.main "$@"
