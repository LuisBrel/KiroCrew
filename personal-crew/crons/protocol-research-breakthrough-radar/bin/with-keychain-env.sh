#!/usr/bin/env bash
set -euo pipefail

# Run one process with explicitly selected Keychain values. Never source this
# file from a shell startup file: the point is to keep credentials scoped to a
# single process tree.
#
# Only the VARIABLES named on the command line are fetched and exported; the
# service_for() table below is a capability map, not a load list. A caller
# that needs fewer secrets simply names fewer variables (the radar's own
# call sites request 2-3 each, plus BUZZ_PRIVATE_KEY only when external
# delivery is opted in).

readonly ACCOUNT="${USER:?USER is required}"
readonly LOGIN_KEYCHAIN="$HOME/Library/Keychains/login.keychain-db"

service_for() {
  case "$1" in
    OPENAI_API_KEY) printf '%s\n' 'agents/openai' ;;
    ANTHROPIC_API_KEY) printf '%s\n' 'agents/anthropic' ;;
    GOOGLE_API_KEY) printf '%s\n' 'agents/gemini' ;;
    GEMINI_API_KEY) printf '%s\n' 'agents/gemini' ;;
    DEEPSEEK_API_KEY) printf '%s\n' 'agents/deepseek' ;;
    BAILIAN_TOKEN_PLAN_API_KEY) printf '%s\n' 'agents/alibaba-token-plan' ;;
    OPENROUTER_API_KEY) printf '%s\n' 'agents/openrouter' ;;
    LM_API_TOKEN) printf '%s\n' 'agents/lmstudio' ;;
    BUZZ_TRANSLATION_API_KEY) printf '%s\n' 'agents/buzz-translation' ;;
    GITHUB_TOKEN) printf '%s\n' 'agents/github' ;;
    LIFEOS_DB_PASSPHRASE) printf '%s\n' 'agents/lifeos-db-passphrase' ;;
    PROTOCOL_SCHOLARLY_GRANT_ID) printf '%s\n' 'agents/protocol-scholarly-grant' ;;
    PROTOCOL_CODEX_MODEL_GRANT_ID) printf '%s\n' 'agents/protocol-codex-model-grant' ;;
    BUZZ_PRIVATE_KEY) printf '%s\n' 'agents/buzz-private-key' ;;
    *) return 1 ;;
  esac
}

require_local_login_keychain() {
  local default_keychain
  default_keychain="$(security default-keychain -d user | sed -e 's/^[[:space:]]*//' -e 's/^"//' -e 's/"$//')"
  if [[ "$default_keychain" != "$LOGIN_KEYCHAIN" ]]; then
    printf 'Refusing credential lookup: default keychain is not the local login keychain.\n' >&2
    exit 3
  fi
}

usage() {
  cat <<'EOF'
Usage:
  with-keychain-env.sh VARIABLE [VARIABLE ...] -- COMMAND [ARG ...]

Example:
  with-keychain-env.sh LM_API_TOKEN -- python3 client.py
EOF
}

if [[ "$#" -eq 0 || "${1:-}" == "--help" ]]; then
  usage
  exit 0
fi

variables=()
while [[ "$#" -gt 0 && "$1" != "--" ]]; do
  variables+=("$1")
  shift
done

if [[ "$#" -eq 0 ]]; then
  printf 'Missing -- separator before command.\n' >&2
  usage >&2
  exit 2
fi
shift
if [[ "$#" -eq 0 ]]; then
  printf 'Missing command.\n' >&2
  usage >&2
  exit 2
fi

require_local_login_keychain

for variable in "${variables[@]}"; do
  if ! service="$(service_for "$variable")"; then
    printf 'Unknown or disallowed secret variable: %s\n' "$variable" >&2
    exit 2
  fi

  value="$(security find-generic-password -a "$ACCOUNT" -s "$service" -w "$LOGIN_KEYCHAIN" 2>/dev/null)" || {
    printf 'No Keychain item found for %s (%s). Run keychain-enroll.sh first.\n' "$variable" "$service" >&2
    exit 4
  }
  if [[ -z "$value" ]]; then
    printf 'Keychain item is empty for %s (%s).\n' "$variable" "$service" >&2
    exit 4
  fi
  export "$variable=$value"
  unset value
done

exec "$@"
