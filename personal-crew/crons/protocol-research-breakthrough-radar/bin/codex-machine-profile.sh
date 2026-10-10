#!/usr/bin/env bash
set -euo pipefail

# Print the non-secret Codex deployment values for this Mac. The output is
# intentionally JSON so it can be inspected before being placed in a local
# process environment; it does not modify shell startup files or the repo.
select_codex() {
  local candidate
  if [[ -n "${PROTOCOL_CODEX_EXECUTABLE:-}" ]]; then
    candidate="$PROTOCOL_CODEX_EXECUTABLE"
    [[ -x "$candidate" ]] && { printf '%s' "$candidate"; return 0; }
    return 1
  fi
  for candidate in \
    "$(command -v codex 2>/dev/null || true)" \
    "$HOME/.codex/packages/standalone/current/bin/codex"; do
    if [[ -x "$candidate" && -f "$candidate" ]]; then
      printf '%s' "$candidate"
      return 0
    fi
  done
  return 1
}

if ! CODEX_BIN="$(select_codex)"; then
  printf 'Codex deployment profile blocked: local Codex executable was not found.\n' >&2
  exit 78
fi
DIGEST="$(shasum -a 256 "$CODEX_BIN" | awk '{print $1}')"
printf '{"executable":"%s","sha256":"%s","executable_env":"PROTOCOL_CODEX_EXECUTABLE","sha256_env":"PROTOCOL_CODEX_EXECUTABLE_SHA256"}\n' \
  "${CODEX_BIN//\\/\\\\}" "${DIGEST}"
