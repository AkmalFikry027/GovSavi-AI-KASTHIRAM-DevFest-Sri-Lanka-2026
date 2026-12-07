#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT_ID="demo-govsavi-step11"
AUTH_HOST="127.0.0.1:19099"
FIRESTORE_HOST="127.0.0.1:18180"
CONFIG="$ROOT_DIR/infrastructure/firebase/emulator/firebase.json"

export FIREBASE_CLI_DISABLE_UPDATE_CHECK=1
export XDG_CONFIG_HOME="${TMPDIR:-/tmp}/govsavi-firebase-cli-config"
export XDG_CACHE_HOME="${TMPDIR:-/tmp}/govsavi-firebase-cli-cache"
export FIREBASE_EMULATORS_PATH="${TMPDIR:-/tmp}/govsavi-firebase-emulators"
mkdir -p "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$FIREBASE_EMULATORS_PATH"

if ! command -v firebase >/dev/null 2>&1; then
  echo "Firebase CLI is required (firebase-tools 15.x)." >&2
  exit 2
fi
if ! command -v java >/dev/null 2>&1; then
  echo "Java is required by the Firebase emulators." >&2
  exit 2
fi

for endpoint in "$AUTH_HOST" "$FIRESTORE_HOST" "127.0.0.1:19150" "127.0.0.1:19440" "127.0.0.1:19450"; do
  host="${endpoint%:*}"
  port="${endpoint##*:}"
  if (echo >/dev/tcp/"$host"/"$port") >/dev/null 2>&1; then
    echo "Emulator port $endpoint is already in use; stop and identify its owner before retrying." >&2
    exit 2
  fi
done

cd "$ROOT_DIR"
firebase emulators:exec \
  --only auth,firestore \
  --project "$PROJECT_ID" \
  --config "$CONFIG" \
  "cd '$ROOT_DIR/backend' && env APP_ENV=testing FIREBASE_PROJECT_ID='$PROJECT_ID' GOOGLE_CLOUD_PROJECT='$PROJECT_ID' FIREBASE_AUTH_EMULATOR_HOST='$AUTH_HOST' FIRESTORE_EMULATOR_HOST='$FIRESTORE_HOST' DEMO_MODE=true DEMO_VERIFICATION_EVENT_RETENTION_DAYS=30 DEMO_VERIFICATION_IDEMPOTENCY_RETENTION_DAYS=30 GOVSAVI_RUN_FIREBASE_EMULATOR_TESTS=1 .venv/bin/pytest -m integration -q"
