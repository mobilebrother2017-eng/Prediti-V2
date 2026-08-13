#!/bin/bash
# SDRM Prediction System v2 - Shell Wrapper
# Usage:
#   ./sdrm.sh                    # Interactive mode
#   ./sdrm.sh <gameId>           # Direct prediction
#   ./sdrm.sh --json <gameId>    # JSON output

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ "$1" = "--json" ] && [ -n "$2" ]; then
    python3 "$SCRIPT_DIR/sdrm_predictor.py" "$2" --json
elif [ -n "$1" ]; then
    python3 "$SCRIPT_DIR/sdrm.py" "$1"
else
    python3 "$SCRIPT_DIR/sdrm.py"
fi
