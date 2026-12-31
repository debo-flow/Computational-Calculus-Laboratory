#!/usr/bin/env bash
set -euo pipefail
export MPLBACKEND=Agg
python3 app.py "$@"
