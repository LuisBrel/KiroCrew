#!/usr/bin/env bash
# Host layout check for the AWS Operations runtime. Read-only: it inspects skill
# links and `kirocrew` registration state and makes no AWS call. The check itself
# lives in check_runtime_layout.py so it also runs on Windows:
#   python scripts/check_runtime_layout.py
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
exec "$(command -v python3 || command -v python)" "$here/check_runtime_layout.py" "$@"
