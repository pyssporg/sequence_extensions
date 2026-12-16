#!/usr/bin/env bash
# Create the venv at the repository root and install every workspace package
# editable, plus the dev and GUI extras. Idempotent: safe to re-run.
set -euo pipefail
cd "$(dirname "$0")"

PY=python3.11
VENV=.venv

if [ ! -d "$VENV" ]; then
  "$PY" -m venv "$VENV"
fi

"$VENV/bin/python" -m pip install --upgrade pip
"$VENV/bin/python" -m pip install \
  pytest "pytest-cov>=5,<7" "ruff>=0.16.10,<0.17" "jsonschema>=4.21,<5" "httpx>=0.27,<1"
"$VENV/bin/python" -m pip install \
  -e packages/ext \
  -e packages/futures \
  -e packages/flow \
  -e packages/runner \
  -e packages/gui \
  -e packages/umbrella

"$VENV/bin/python" -c "import seq_ext_gui, sequence_extensions, sequence_extensions.flow"  # smoke check

echo
echo "Venv ready: $(cd "$VENV" && pwd)"
echo "  source .venv/bin/activate"
echo "  flow-runner --help"
echo "  seq-ext-gui --project-root packages/gui/examples/imaginary_flow"
