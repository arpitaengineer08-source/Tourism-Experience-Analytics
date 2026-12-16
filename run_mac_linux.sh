#!/usr/bin/env bash
# One-click setup + launch for macOS / Linux.  Run:  bash run_mac_linux.sh
set -e
cd "$(dirname "$0")"
PY=$(command -v python3 || command -v python || true)
[ -z "$PY" ] && { echo "Python 3.9+ not found."; exit 1; }
"$PY" scripts/setup_and_run.py "$@"
