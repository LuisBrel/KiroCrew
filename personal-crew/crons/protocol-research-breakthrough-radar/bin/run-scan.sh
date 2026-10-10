#!/usr/bin/env bash
set -euo pipefail

# The host scheduler owns the schedule. This script is the only launch boundary for the
# Protocol research engine bundled in this same app (personal-crew/personal-protocol/lifeos-engine).
# Every path is resolved from this script's own location, never from the environment:
# the launcher injects Keychain secrets into the engine, so the engine path stays fixed.
readonly SKILL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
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

select_codex() {
  local candidate
  if [[ -n "${PROTOCOL_CODEX_EXECUTABLE:-}" ]]; then
    candidate="$PROTOCOL_CODEX_EXECUTABLE"
    if [[ -x "$candidate" && -f "$candidate" ]]; then
      printf '%s' "$candidate"
      return 0
    fi
    return 1
  fi
  for candidate in \
    "$(command -v codex 2>/dev/null || true)" \
    "$HOME/.local/bin/codex" \
    "$HOME/.codex/packages/standalone/current/bin/codex"; do
    if [[ -x "$candidate" && -f "$candidate" ]]; then
      printf '%s' "$candidate"
      return 0
    fi
  done
  return 1
}

if ! CODEX_BIN="$(select_codex)"; then
  printf 'Research Breakthrough Radar blocked: the local Codex CLI is unavailable for abstract analysis.\n' >&2
  exit 78
fi
export PROTOCOL_CODEX_EXECUTABLE="$CODEX_BIN"
# The pin is never taken from the binary found here (that would trust whatever
# `codex` is first on PATH). Without a reviewed pin the run stops; the value to
# review and set comes from bin/codex-machine-profile.sh (R14-X1-D1).
if [[ -z "${PROTOCOL_CODEX_EXECUTABLE_SHA256:-}" ]]; then
  printf 'Research Breakthrough Radar blocked: Codex executable pin PROTOCOL_CODEX_EXECUTABLE_SHA256 is not set; review the sha256 that bin/codex-machine-profile.sh prints and set it.\n' >&2
  exit 78
fi
CODEX_BIN_SHA256="$(shasum -a 256 "$CODEX_BIN" | awk '{print $1}')"
if [[ ! "$PROTOCOL_CODEX_EXECUTABLE_SHA256" =~ ^[0-9a-fA-F]{64}$ || "$PROTOCOL_CODEX_EXECUTABLE_SHA256" != "$CODEX_BIN_SHA256" ]]; then
  printf 'Research Breakthrough Radar blocked: Codex executable hash does not match the local reviewed pin.\n' >&2
  exit 78
fi

if [[ ! -f "$ENGINE_ROOT/tools/lifeos_local.py" ]]; then
  printf 'Research Breakthrough Radar blocked: canonical Protocol engine is unavailable.\n' >&2
  exit 78
fi
if [[ ! -x "$KEYCHAIN_HELPER" ]]; then
  printf 'Research Breakthrough Radar blocked: Keychain helper is unavailable.\n' >&2
  exit 78
fi

mkdir -p "$STATE_ROOT" "$EXPORT_ROOT"
chmod 700 "$STATE_ROOT" "$EXPORT_ROOT"
export LIFEOS_DATA_DIR="$STATE_ROOT"
export LIFEOS_RESEARCH_EXPORT_ROOT="$EXPORT_ROOT"

# A deployment file is machine-local state, not shared configuration. When
# present, discover the default state-local file; an explicit environment
# value still wins for operators using a custom location.
if [[ -z "${PROTOCOL_RADAR_DEPLOYMENT_CONFIG:-}" && -f "$STATE_ROOT/buzz-deployment.json" ]]; then
  export PROTOCOL_RADAR_DEPLOYMENT_CONFIG="$STATE_ROOT/buzz-deployment.json"
fi

KEYCHAIN_VARIABLES=(
  LIFEOS_DB_PASSPHRASE
  PROTOCOL_SCHOLARLY_GRANT_ID
  PROTOCOL_CODEX_MODEL_GRANT_ID
)

# External delivery is opt-in through an explicit owner-only deployment
# override. Only then does the trusted launcher resolve the Buzz identity from
# Keychain. The MCP boundary never forwards BUZZ_PRIVATE_KEY from the host environment.
external_delivery_enabled=0
if [[ -n "${PROTOCOL_RADAR_DEPLOYMENT_CONFIG:-}" && -f "$PROTOCOL_RADAR_DEPLOYMENT_CONFIG" ]]; then
  if "$PYTHON_BIN" -c 'import json, sys; payload=json.load(open(sys.argv[1], encoding="utf-8")); delivery=payload.get("delivery", {}); raise SystemExit(0 if delivery.get("mode") == "buzz_cli" and delivery.get("external_delivery_enabled") is True else 1)' "$PROTOCOL_RADAR_DEPLOYMENT_CONFIG" >/dev/null 2>&1; then
    external_delivery_enabled=1
  fi
fi

if [[ "$external_delivery_enabled" -eq 1 ]]; then
  if ! buzz_policy="$("$PYTHON_BIN" -c 'import json, sys; delivery=json.load(open(sys.argv[1], encoding="utf-8"))["delivery"]; channels=delivery.get("allowed_channel_ids") or []; relays=delivery.get("allowed_relay_urls") or []; valid=len(channels) == 1 and len(relays) == 1 and all(isinstance(value, str) and value.strip() and "\n" not in value for value in (channels + relays)); valid or sys.exit(1); print(channels[0]); print(relays[0])' "$ENGINE_ROOT/config/scholarly_breakthrough_portfolio.json" 2>/dev/null)"; then
    printf 'Research Breakthrough Radar blocked: Buzz policy must contain exactly one reviewed channel and relay.\n' >&2
    exit 78
  fi
  buzz_channel_id="${buzz_policy%%$'\n'*}"
  buzz_relay_url="${buzz_policy#*$'\n'}"
  if [[ -z "$buzz_channel_id" || -z "$buzz_relay_url" || "$buzz_channel_id" == *$'\n'* || "$buzz_relay_url" == *$'\n'* ]]; then
    printf 'Research Breakthrough Radar blocked: Buzz policy output was malformed.\n' >&2
    exit 78
  fi
  export BUZZ_SCHOLARLY_CHANNEL_ID="$buzz_channel_id"
  export BUZZ_RELAY_URL="$buzz_relay_url"
  export PROTOCOL_RADAR_BUZZ_KEYCHAIN=1
  KEYCHAIN_VARIABLES+=(BUZZ_PRIVATE_KEY)
fi

exec "$KEYCHAIN_HELPER" \
  "${KEYCHAIN_VARIABLES[@]}" -- \
  "$PYTHON_BIN" "$ENGINE_ROOT/tools/lifeos_local.py" \
  --root "$ENGINE_ROOT" \
  --storage-backend encrypted_memory \
  --db-passphrase-env LIFEOS_DB_PASSPHRASE \
  --allow-live-research-network \
  --enable-research-provider https_readonly \
  --enable-scholarly-provider arxiv_api \
  --allow-live-model-network \
  --enable-codex-model \
  scholarly scheduled-scan \
  --provider-id arxiv_api
