#!/usr/bin/env bash
# Usage: bash install.sh [auto|cpu|cu126|cu128]
set -euo pipefail
cd "$(dirname "$0")"

build="${1:-auto}"
case "$build" in auto|cpu|cu126|cu128) ;; *) echo "Use: auto, cpu, cu126 or cu128"; exit 1 ;; esac

python=""
for candidate in python3.12 python3.11 python3.13 python3; do
  if command -v "$candidate" >/dev/null && "$candidate" -c 'import sys; sys.exit(not (3,11) <= sys.version_info[:2] <= (3,13))'; then
    python="$candidate"; break
  fi
done
[ -n "$python" ] || { echo "Python 3.11, 3.12 or 3.13 is needed: https://www.python.org/downloads/"; exit 1; }

"$python" -m venv .venv
.venv/bin/python -m pip install --upgrade pip

if [ "$(uname)" = "Linux" ]; then
  if [ "$build" = "auto" ]; then
    if command -v nvidia-smi >/dev/null && nvidia-smi >/dev/null 2>&1; then build=cu128; else build=cpu; fi
  fi
  echo "Installing the $build build of torch"
  .venv/bin/python -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url "https://download.pytorch.org/whl/$build"
fi
.venv/bin/python -m pip install -r requirements.txt -c constraints.txt

[ -f .env ] || cp .env.example .env
echo
echo "Done. Start the app with: bash run.sh"
