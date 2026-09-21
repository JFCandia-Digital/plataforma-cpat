#!/usr/bin/env bash
# macOS Intel / Apple Silicon y Linux — mismo camino que scripts/dev_up.py
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if command -v python3.13 >/dev/null 2>&1; then
  exec python3.13 scripts/dev_up.py "$@"
fi
if command -v python3 >/dev/null 2>&1; then
  exec python3 scripts/dev_up.py "$@"
fi
if command -v python >/dev/null 2>&1; then
  exec python scripts/dev_up.py "$@"
fi
echo "No encuentro Python 3.13. Instala 3.13 (brew install python@3.13 / pyenv / deadsnakes)." >&2
exit 1
