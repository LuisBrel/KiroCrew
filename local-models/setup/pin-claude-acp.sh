#!/bin/bash
# Pin claude-agent-acp to the KiroCrew-tested 0.113.x line.
# 0.117.1 (current global) is outside the tested range; the app warns on
# every chat. Re-run after any npm/brew upgrade that bumps it.
set -euo pipefail
TARGET="${1:-0.113.0}"
echo "Installing @agentclientprotocol/claude-agent-acp@$TARGET (global)..."
npm i -g "@agentclientprotocol/claude-agent-acp@$TARGET"
echo "Verify: claude-agent-acp --version (then fully restart KiroCrew)"
