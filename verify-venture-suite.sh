#!/usr/bin/env bash
# Compatibility entry point: now verifies ONE source package, not three apps.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
# Same interpreter rule as the other repo scripts: PYTHON overrides, python3 otherwise.
"${PYTHON:-python3}" "$root/tools/verify_single_venture.py" --root "$root" --require-build "$@"
