#!/usr/bin/env bash
set -euo pipefail
printf 'Host: '; uname -sm
command -v swift >/dev/null && swift --version || true
if [[ "$(uname -s)" != "Darwin" ]]; then
  echo 'Apple build/device tests NOT AVAILABLE on this host. Portable swift test may run.'
  exit 2
fi
sw_vers
xcode-select -p
xcodebuild -version
xcrun --sdk iphoneos --show-sdk-version
if command -v xcodegen >/dev/null; then xcodegen --version; else echo 'XcodeGen not installed; follow setup guide.'; fi
