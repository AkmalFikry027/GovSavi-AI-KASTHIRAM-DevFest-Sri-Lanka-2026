#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="${1:-$PWD}"
cd "$ROOT_DIR"

required_dirs=(
  ".github/workflows"
  ".github/ISSUE_TEMPLATE"
  "apps/mobile/lib/app/config"
  "apps/mobile/lib/app/router"
  "apps/mobile/lib/app/theme"
  "apps/mobile/lib/core/constants"
  "apps/mobile/lib/core/errors"
  "apps/mobile/lib/core/network"
  "apps/mobile/lib/core/storage"
  "apps/mobile/lib/core/utils"
  "apps/mobile/lib/core/widgets"
)

features=(
  onboarding authentication home accessibility assistant voice services
  life_navigator journey_planner forms documents camera_assistant applications
  verification submission knowledge offline learning safety notifications
  profile support future_vision
)
for feature in "${features[@]}"; do
  required_dirs+=("apps/mobile/lib/features/$feature")
done

required_dirs+=(
  "apps/mobile/lib/l10n"
  "apps/mobile/lib/shared/models"
  "apps/mobile/lib/shared/providers"
  "apps/mobile/assets/images"
  "apps/mobile/assets/icons"
  "apps/mobile/assets/illustrations"
  "apps/mobile/assets/fonts"
  "apps/mobile/assets/audio"
  "apps/mobile/assets/data"
  "apps/mobile/test"
  "apps/mobile/integration_test"
  "backend/app/api/v1"
  "backend/app/core/config"
  "backend/app/core/security"
  "backend/app/core/logging"
  "backend/app/core/exceptions"
)

modules=(
  auth users assistant voice catalog journeys forms applications documents
  knowledge verification submission safety feedback audit
)
for module in "${modules[@]}"; do
  required_dirs+=("backend/app/modules/$module")
done

required_dirs+=(
  "backend/app/integrations/gemini"
  "backend/app/integrations/firebase"
  "backend/app/integrations/speech"
  "backend/app/integrations/government/demo"
  "backend/app/shared/schemas"
  "backend/app/shared/dependencies"
  "backend/app/shared/utils"
  "backend/tests/unit"
  "backend/tests/integration"
  "backend/scripts"
  "contracts/api"
  "contracts/schemas"
  "contracts/fixtures"
)

for service in immigration inland_revenue registrar_general pensions; do
  for language in en si ta; do
    required_dirs+=("data/knowledge/$service/$language")
  done
done

required_dirs+=(
  "data/forms/passport"
  "data/forms/tin"
  "data/forms/birth_certificate"
  "data/forms/pension"
  "data/services/catalog"
  "data/services/life_events"
  "data/services/journeys"
  "data/demo/documents"
  "data/demo/citizens"
  "data/demo/applications"
  "docs/architecture"
  "docs/requirements"
  "docs/development"
  "docs/api"
  "docs/research"
  "docs/testing"
  "docs/competition"
  "docs/roadmap"
  "design/wireframes"
  "design/mockups"
  "design/references"
  "design/branding"
  "infrastructure/firebase"
  "infrastructure/cloud-run"
  "infrastructure/docker"
  "scripts"
  "tests/integration"
  "tests/e2e"
)

for file in .gitignore README.md; do
  if [[ ! -f "$file" ]]; then
    echo "Missing required root file: $file" >&2
    exit 1
  fi
done

for directory in "${required_dirs[@]}"; do
  if [[ ! -d "$directory" ]]; then
    echo "Missing required directory: $directory" >&2
    exit 1
  fi
done

while IFS= read -r -d '' directory; do
  [[ "$directory" == "." ]] && continue

  has_subdirectories=0
  has_other_files=0
  [[ -n "$(find "$directory" -mindepth 1 -maxdepth 1 -type d -print -quit)" ]] && has_subdirectories=1
  [[ -n "$(find "$directory" -mindepth 1 -maxdepth 1 -type f ! -name '.gitkeep' -print -quit)" ]] && has_other_files=1

  if (( has_subdirectories == 0 && has_other_files == 0 )); then
    if [[ ! -f "$directory/.gitkeep" ]]; then
      echo "Empty leaf directory is missing .gitkeep: $directory" >&2
      exit 1
    fi
    if [[ -s "$directory/.gitkeep" ]]; then
      echo ".gitkeep must be empty: $directory/.gitkeep" >&2
      exit 1
    fi
  elif [[ -e "$directory/.gitkeep" ]]; then
    echo "Remove unnecessary .gitkeep from non-empty directory: $directory" >&2
    exit 1
  fi
done < <(find . \( -path './.git' -o -name '.venv' -o -name '.venv-backup' -o -name 'venv' -o -name '__pycache__' -o -name '.pytest_cache' -o -name '.mypy_cache' -o -name '.ruff_cache' -o -name '.dart_tool' -o -name '.pub-cache' -o -name '.gradle' -o -name '.kotlin' -o -name '.plugin_symlinks' -o -name '.symlinks' -o -name '.firebase' -o -name 'build' -o -name '.idea' -o -name '.vscode' \) -prune -o -type d -print0)

echo "Validated ${#required_dirs[@]} required directories and empty-directory placeholders."
