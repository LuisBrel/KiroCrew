#!/usr/bin/env bash
set -euo pipefail

# Explicit user-approved archive boundary. This never approves a card and never
# accepts a grant ID as an argument; the Keychain helper injects it only into
# the child process.
readonly SKILL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# The engine bundled in this same app, resolved from this script's own location.
readonly ENGINE_ROOT="$SKILL_ROOT/../../personal-protocol/lifeos-engine"
readonly REPO_ROOT="$(cd "$SKILL_ROOT/../.." && pwd)"
# Defaults live under the app's data/, which a KiroCrew app update keeps.
readonly STATE_ROOT="${LIFEOS_DATA_DIR:-$REPO_ROOT/data/protocol-research-breakthrough-radar/state}"
readonly EXPORT_ROOT="${LIFEOS_RESEARCH_EXPORT_ROOT:-$REPO_ROOT/data/protocol-research-breakthrough-radar/exports}"
readonly KEYCHAIN_HELPER="$SKILL_ROOT/bin/with-keychain-env.sh"

select_python() {
  local candidate
  if [[ -n "${PROTOCOL_RADAR_PYTHON:-}" ]]; then
    candidate="$PROTOCOL_RADAR_PYTHON"
    if [[ -x "$candidate" ]] && "$candidate" -c 'import cryptography, jsonschema' >/dev/null 2>&1; then
      printf '%s' "$candidate"
      return 0
    fi
    return 1
  fi
  for candidate in \
    "$(command -v python3 2>/dev/null || true)" \
    /opt/homebrew/bin/python3 /opt/anaconda3/bin/python \
    /usr/local/bin/python3 /usr/bin/python3; do
    if [[ -x "$candidate" ]] && "$candidate" -c 'import cryptography, jsonschema' >/dev/null 2>&1; then
      printf '%s' "$candidate"
      return 0
    fi
  done
  return 1
}

if ! PYTHON_BIN="$(select_python)"; then
  printf 'Research Breakthrough Radar blocked: Python with cryptography and jsonschema is unavailable.\n' >&2
  exit 78
fi

if [[ "$#" -lt 2 ]]; then
  printf 'Usage: %s CARD_ID "WHY_THIS_PAPER_WAS_APPROVED"\n' "$0" >&2
  exit 2
fi

readonly CARD_ID="$1"
readonly WHY_ARCHIVED="$2"

if [[ ! -f "$ENGINE_ROOT/tools/lifeos_local.py" || ! -x "$KEYCHAIN_HELPER" ]]; then
  printf 'Research Breakthrough Radar blocked: archive runtime is unavailable.\n' >&2
  exit 78
fi

mkdir -p "$STATE_ROOT" "$EXPORT_ROOT"
chmod 700 "$STATE_ROOT" "$EXPORT_ROOT"
export LIFEOS_DATA_DIR="$STATE_ROOT"
export LIFEOS_RESEARCH_EXPORT_ROOT="$EXPORT_ROOT"

exec "$KEYCHAIN_HELPER" \
  LIFEOS_DB_PASSPHRASE PROTOCOL_SCHOLARLY_GRANT_ID -- \
  "$PYTHON_BIN" "$ENGINE_ROOT/tools/lifeos_local.py" \
  --root "$ENGINE_ROOT" \
  --storage-backend encrypted_memory \
  --db-passphrase-env LIFEOS_DB_PASSPHRASE \
  --allow-live-research-network \
  --enable-research-provider https_pdf_readonly \
  scholarly paper-archive "$CARD_ID" \
  --grant-id-env PROTOCOL_SCHOLARLY_GRANT_ID \
  --provider-id https_pdf_readonly \
  --why "$WHY_ARCHIVED"
