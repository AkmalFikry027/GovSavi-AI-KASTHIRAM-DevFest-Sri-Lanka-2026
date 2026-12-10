#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

if [[ -x "$repo_root/backend/.venv/Scripts/python.exe" ]]; then
  backend_root="$(cygpath -w "$repo_root/backend")"
  test_command="cd /d \"$backend_root\" && \".venv\\Scripts\\python.exe\" -m pytest tests\\integration\\test_catalog_firestore_emulator.py -q"
else
  test_command="cd '$repo_root/backend' && .venv/bin/python -m pytest tests/integration/test_catalog_firestore_emulator.py -q"
fi

export GOVSAVI_RUN_CATALOG_EMULATOR_TESTS=1
export GOOGLE_CLOUD_PROJECT=demo-govsavi-catalog
export FIRESTORE_EMULATOR_HOST=127.0.0.1:18180

firebase emulators:exec \
  --only firestore \
  --project "$GOOGLE_CLOUD_PROJECT" \
  --config infrastructure/firebase/emulator/firebase.json \
  "$test_command"
