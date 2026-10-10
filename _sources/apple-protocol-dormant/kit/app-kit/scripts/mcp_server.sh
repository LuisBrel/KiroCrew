#!/bin/bash
# Local-only launcher. It does not install or update anything. It fails closed: the server
# starts only after scripts/mcp_pin.py confirms the reviewed version, the recorded binary
# hash and the reviewed project profile (config/toolchain-lock.json). --show-pins prints
# the values to review and record, and never starts the server.
set -euo pipefail
if [[ "$(uname -s)" != Darwin ]]; then echo "XcodeBuildMCP must run on the authorized Mac." >&2; exit 2; fi
MODE=check
if [[ "${1:-}" == --show-pins ]]; then MODE=show; shift; fi
if [[ $# -ne 1 || ! -d "$1" ]]; then echo "Usage: mcp_server.sh [--show-pins] /absolute/selected/repo" >&2; exit 2; fi
case "$1" in /*) ;; *) echo "Repository path must be absolute." >&2; exit 2;; esac
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
BIN="${XCODEBUILDMCP_BIN:-xcodebuildmcp}"
if ! BIN_PATH="$(command -v "$BIN")"; then echo "Reviewed XcodeBuildMCP binary not installed; no auto-install performed." >&2; exit 2; fi
if ! command -v python3 >/dev/null 2>&1; then echo "python3 is required for the pin check; refusing to start unpinned." >&2; exit 2; fi
python3 -B "$KIT/scripts/mcp_pin.py" "$MODE" --repo "$1" --bin "$BIN_PATH"
if [[ "$MODE" == show ]]; then exit 0; fi
cd "$1"
# Inherited XCODEBUILDMCP_* settings could override the reviewed profile: drop them all.
while IFS= read -r name; do unset "$name"; done < <(compgen -e | grep '^XCODEBUILDMCP_' || true)
export XCODEBUILDMCP_CWD="$PWD"
export XCODEBUILDMCP_SENTRY_DISABLED=true
exec "$BIN_PATH" mcp
