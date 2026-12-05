#!/usr/bin/env bash
# LiteMatic Gallery — macOS / Linux launcher
cd "$(dirname "$0")" || exit 1
PY="$(command -v python3 || command -v python)"
if [ -z "$PY" ]; then
  echo "Python 3 not found. Install it from https://www.python.org/downloads/ and try again."
  exit 1
fi
exec "$PY" serve.py "$@"
