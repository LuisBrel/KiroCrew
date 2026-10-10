#!/usr/bin/env bash
set -euo pipefail

# Create the optional owner-only, machine-local Buzz deployment file. This
# file contains no credentials and is intentionally not tracked by Git.
readonly SKILL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly APP_ROOT="$(cd "$SKILL_ROOT/../.." && pwd)"
readonly STATE_ROOT="${LIFEOS_DATA_DIR:-$APP_ROOT/data/protocol-research-breakthrough-radar/state}"
readonly KEYCHAIN_HELPER="$SKILL_ROOT/bin/with-keychain-env.sh"
readonly OVERRIDE_PATH="$STATE_ROOT/buzz-deployment.json"

usage() {
  printf 'Usage: %s --enable-external-buzz\n' "$0"
  printf '       %s --status\n' "$0"
}

if [[ "${1:-}" == "--help" || "$#" -eq 0 ]]; then
  usage
  exit 0
fi
if [[ "$#" -ne 1 || ("$1" != "--enable-external-buzz" && "$1" != "--status") ]]; then
  usage >&2
  exit 2
fi

if [[ "$1" == "--status" ]]; then
  if [[ -f "$OVERRIDE_PATH" ]]; then
    printf '{"deployment_override":"%s","status":"configured"}\n' "$OVERRIDE_PATH"
  else
    printf '{"deployment_override":"%s","status":"local_outbox_only"}\n' "$OVERRIDE_PATH"
  fi
  exit 0
fi

if [[ "$(uname -s)" != "Darwin" ]]; then
  printf 'Machine setup blocked: external Buzz identity setup currently requires macOS Keychain.\n' >&2
  exit 78
fi
if [[ ! -x "$KEYCHAIN_HELPER" ]]; then
  printf 'Machine setup blocked: Keychain helper is unavailable.\n' >&2
  exit 78
fi

select_python() {
  local candidate
  if [[ -n "${PROTOCOL_RADAR_PYTHON:-}" ]]; then
    candidate="$PROTOCOL_RADAR_PYTHON"
    [[ -x "$candidate" ]] || return 1
    printf '%s' "$candidate"
    return 0
  fi
  for candidate in \
    "$(command -v python3 2>/dev/null || true)" \
    /usr/bin/python3 /opt/homebrew/bin/python3 /opt/anaconda3/bin/python \
    /usr/local/bin/python3; do
    if [[ -x "$candidate" ]]; then
      printf '%s' "$candidate"
      return 0
    fi
  done
  return 1
}

if ! PYTHON_BIN="$(select_python)"; then
  printf 'Machine setup blocked: Python is unavailable.\n' >&2
  exit 78
fi

# The helper validates that the identity exists in this Mac's login Keychain.
# The child only checks presence; it never prints or persists the value.
"$KEYCHAIN_HELPER" BUZZ_PRIVATE_KEY -- "$PYTHON_BIN" -c \
  'import os, sys; sys.exit(0 if os.environ.get("BUZZ_PRIVATE_KEY") else 1)'

resolve_path() {
  "$PYTHON_BIN" - "$1" <<'PY'
from pathlib import Path
import sys

try:
    print(Path(sys.argv[1]).expanduser().resolve(strict=True))
except (OSError, RuntimeError):
    raise SystemExit(1)
PY
}

BUZZ_CANDIDATES=()
if [[ -n "${BUZZ_CLI_PATH:-}" ]]; then
  BUZZ_CANDIDATES+=("$BUZZ_CLI_PATH")
fi
if command -v buzz >/dev/null 2>&1; then
  BUZZ_CANDIDATES+=("$(command -v buzz)")
fi
BUZZ_CANDIDATES+=(
  /Applications/Buzz.app/Contents/MacOS/buzz
  "$HOME/Applications/Buzz.app/Contents/MacOS/buzz"
)

BUZZ_CLI_PATH=""
for candidate in "${BUZZ_CANDIDATES[@]}"; do
  [[ -e "$candidate" ]] || continue
  if resolved="$(resolve_path "$candidate")" && [[ -f "$resolved" && -x "$resolved" ]]; then
    BUZZ_CLI_PATH="$resolved"
    break
  fi
done
if [[ -z "$BUZZ_CLI_PATH" ]]; then
  printf 'Machine setup blocked: could not find an executable Buzz CLI.\n' >&2
  exit 78
fi

BUZZ_CLI_SHA256="$(shasum -a 256 "$BUZZ_CLI_PATH" | awk '{print $1}')"
mkdir -p "$STATE_ROOT"
chmod 700 "$STATE_ROOT"

"$PYTHON_BIN" - "$OVERRIDE_PATH" "$BUZZ_CLI_PATH" "$BUZZ_CLI_SHA256" <<'PY'
import json
import os
import sys
from pathlib import Path

path = Path(sys.argv[1])
payload = {
    "version": 1,
    "delivery": {
        "mode": "buzz_cli",
        "external_delivery_enabled": True,
        "buzz_cli_path": sys.argv[2],
        "buzz_cli_sha256": sys.argv[3],
    },
}
temporary = path.with_name(path.name + ".tmp")
temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
os.chmod(temporary, 0o600)
os.replace(temporary, path)
os.chmod(path, 0o600)
print(json.dumps({
    "deployment_override": str(path),
    "buzz_cli_path": sys.argv[2],
    "buzz_cli_sha256": sys.argv[3],
    "external_delivery_enabled": True,
    "status": "configured",
}, separators=(",", ":")))
PY
