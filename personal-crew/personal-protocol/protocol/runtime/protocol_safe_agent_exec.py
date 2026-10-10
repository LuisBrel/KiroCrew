"""Retired launch route; historical pure configuration checks remain available."""

from __future__ import annotations

import os
import json
import platform
import re
import sys
from pathlib import Path
from typing import Mapping


_BUZZ_RUNTIME_ROOT = Path.home() / "Library" / "Application Support" / "Buzz"
_MACHINE = platform.machine().lower()
_RUNTIME_ARCH = {"arm64": "darwin-arm64", "x86_64": "darwin-x64"}.get(_MACHINE)
_NATIVE_TARGET = {"arm64": "aarch64-apple-darwin", "x86_64": "x86_64-apple-darwin"}.get(_MACHINE)
if _RUNTIME_ARCH is None or _NATIVE_TARGET is None:
    raise RuntimeError("unsupported macOS architecture for Buzz Codex ACP")
CODEX_PATH = str(_BUZZ_RUNTIME_ROOT / "node-tools" / "bin" / "codex-acp")
NODE_PATH = str(_BUZZ_RUNTIME_ROOT / "runtimes" / "node" / "v24.18.0" / _RUNTIME_ARCH / "bin" / "node")
CODEX_NATIVE_PATH = str(
    _BUZZ_RUNTIME_ROOT
    / "node-tools"
    / "lib"
    / "node_modules"
    / "@agentclientprotocol"
    / "codex-acp"
    / "node_modules"
    / "@openai"
    / "codex-darwin-arm64"
    / "vendor"
    / _NATIVE_TARGET
    / "bin"
    / "codex"
)
SANDBOX_EXEC = "/usr/bin/sandbox-exec"
STATE_ROOT = Path("/private/tmp/protocol-safe-codex")
REQUIRED = frozenset({"CODEX_CONFIG", "PROTOCOL_AGENT_CODE"})
AGENT_CODE = re.compile(r"^[A-Z]{3}-\d{2}$")
FIXED_ENV = {
    # The Codex child must not inherit the user's home, config, cache, or
    # package search paths. /var/empty is root-owned and non-writable on macOS;
    # failed writes are preferable to silently reaching personal state.
    "PATH": "/usr/bin:/bin:/Applications/ChatGPT.app/Contents/Resources",
    "HOME": "/var/empty",
    # Codex ACP needs a private state directory even when all agent-facing
    # filesystem and tool capabilities are disabled. This directory is
    # runtime scratch state, not a user workspace or a tool mount.
    "TMPDIR": "/var/empty",
    "XDG_CONFIG_HOME": "/var/empty",
    "XDG_DATA_HOME": "/var/empty",
    "XDG_CACHE_HOME": "/var/empty",
    "LANG": "C",
    "LC_ALL": "C",
}

_APPROVED_CODEX_CONFIG = {
    "approval_policy": "never",
    "sandbox_mode": "read-only",
    "mcp_servers": {},
    "features": {"memories": False},
}


def sandbox_profile() -> str:
    """Allow the ACP runtime but deny all descendant process execution.

    The model still needs the Node ACP process for normal text turns and its
    network connection to the configured provider.  It must not be able to
    turn a prompt-injection into a shell, browser, or arbitrary executable
    launch.  Read-only Codex policy and an empty MCP map remain separate
    controls; this profile is the host-level deny-exec layer.
    """

    return (
        "(version 1)"
        "(allow default)"
        "(deny process-exec)"
        f"(allow process-exec (literal {json.dumps(NODE_PATH)}))"
        f"(allow process-exec (literal {json.dumps(CODEX_NATIVE_PATH)}))"
    )


def build_child_environment(source: Mapping[str, str]) -> dict[str, str]:
    """Keep only Codex configuration and minimal runtime variables."""

    if any(not source.get(key) for key in REQUIRED):
        raise ValueError("Codex configuration is missing")
    try:
        config = json.loads(source["CODEX_CONFIG"])
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Codex configuration is invalid") from exc
    if config != _APPROVED_CODEX_CONFIG:
        raise ValueError("Codex configuration is not the approved Protocol policy")
    code = source["PROTOCOL_AGENT_CODE"]
    if not AGENT_CODE.fullmatch(code):
        raise ValueError("Protocol agent code is invalid")
    child = dict(FIXED_ENV)
    # Keep Codex state separate even if Buzz launches several Protocol agents
    # in one host process. The code is provider-assigned, not model-supplied.
    child["CODEX_HOME"] = f"/private/tmp/protocol-safe-codex/{code}"
    child["PROTOCOL_AGENT_CODE"] = code
    child["CODEX_CONFIG"] = source["CODEX_CONFIG"]
    return child


def prepare_state_directory(code: str) -> Path:
    """Create only the private, per-agent Codex scratch directory."""

    root = STATE_ROOT
    if root.exists() and root.is_symlink():
        raise ValueError("Protocol Codex state root must not be a symlink")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.stat().st_uid != os.getuid() or (root.stat().st_mode & 0o077):
        raise ValueError("Protocol Codex state root has unsafe ownership or mode")

    state = root / code
    if state.exists() and state.is_symlink():
        raise ValueError("Protocol Codex state directory must not be a symlink")
    state.mkdir(mode=0o700, exist_ok=True)
    os.chmod(state, 0o700)
    if state.stat().st_uid != os.getuid() or (state.stat().st_mode & 0o077):
        raise ValueError("Protocol Codex state directory has unsafe ownership or mode")
    return state


def main(argv: list[str] | None = None) -> int:
    # The no-tools transport is retired. No environment or provider is opened.
    print("Protocol launch disabled: required MCP safety transport was retired.", file=sys.stderr)
    return 78


if __name__ == "__main__":
    raise SystemExit(main())
