#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
[ -x .venv/bin/python ] || { echo "Run this first: bash install.sh."; exit 1; }
exec .venv/bin/python -m streamlit run app.py
