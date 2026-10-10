#!/usr/bin/env bash
set -euo pipefail

# Skill-local enrollment helper. Values are entered through macOS's hidden
# prompt and are never accepted as arguments or printed.
readonly ACCOUNT="${USER:?USER is required}"
readonly LOGIN_KEYCHAIN="$HOME/Library/Keychains/login.keychain-db"

service_for() {
  case "$1" in
    LIFEOS_DB_PASSPHRASE) printf '%s\n' 'agents/lifeos-db-passphrase' ;;
    PROTOCOL_SCHOLARLY_GRANT_ID) printf '%s\n' 'agents/protocol-scholarly-grant' ;;
    PROTOCOL_CODEX_MODEL_GRANT_ID) printf '%s\n' 'agents/protocol-codex-model-grant' ;;
    BUZZ_PRIVATE_KEY) printf '%s\n' 'agents/buzz-private-key' ;;
    *) return 1 ;;
  esac
}

if [[ "${1:-}" == "--help" || "$#" -eq 0 ]]; then
  printf 'Usage: %s LIFEOS_DB_PASSPHRASE [PROTOCOL_SCHOLARLY_GRANT_ID] [PROTOCOL_CODEX_MODEL_GRANT_ID] [BUZZ_PRIVATE_KEY]\n' "$0"
  exit 0
fi

default_keychain="$(security default-keychain -d user | sed -e 's/^[[:space:]]*//' -e 's/^"//' -e 's/"$//')"
if [[ "$default_keychain" != "$LOGIN_KEYCHAIN" ]]; then
  printf 'Refusing enrollment: default keychain is not the local login keychain.\n' >&2
  exit 3
fi

for variable in "$@"; do
  if ! service="$(service_for "$variable")"; then
    printf 'Unknown or disallowed secret variable: %s\n' "$variable" >&2
    exit 2
  fi
  printf 'Enter value for %s (stored as %s):\n' "$variable" "$service"
  security add-generic-password -U -a "$ACCOUNT" -s "$service" -w
  value="$(security find-generic-password -a "$ACCOUNT" -s "$service" -w "$LOGIN_KEYCHAIN" 2>/dev/null)" || {
    unset value
    printf 'Enrollment failed for %s.\n' "$variable" >&2
    exit 4
  }
  bytes="$(printf '%s' "$value" | LC_ALL=C wc -c | tr -d '[:space:]')"
  unset value
  if [[ "$variable" == "LIFEOS_DB_PASSPHRASE" && "$bytes" -lt 12 ]]; then
    security delete-generic-password -a "$ACCOUNT" -s "$service" "$LOGIN_KEYCHAIN" >/dev/null 2>&1 || true
    unset bytes
    printf 'Enrollment failed: LIFEOS_DB_PASSPHRASE must contain at least 12 UTF-8 bytes.\n' >&2
    exit 4
  fi
  unset bytes
  printf 'Stored %s.\n' "$variable"
done
