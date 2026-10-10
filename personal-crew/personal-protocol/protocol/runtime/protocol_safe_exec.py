"""Retained pure Protocol environment policy; the execution route is retired.

The public main entrypoint is an unconditional blocked result. It never inspects
credentials or launches ACP. The historical environment helper remains available
for independent policy tests, not as activation authority.
"""

from __future__ import annotations

import os
import sys
from typing import Mapping


ACP_PATH = "/Applications/Buzz.app/Contents/MacOS/buzz-acp"
REQUIRED = frozenset({"BUZZ_RELAY_URL", "BUZZ_PRIVATE_KEY", "BUZZ_AUTH_TAG", "CODEX_CONFIG"})
OPTIONAL = frozenset({"BUZZ_ACP_AGENT_OWNER"})
FIXED_ENV = {
    # buzz-acp receives only explicit identity/config inputs and an empty
    # non-writable home. This prevents the provider child from resolving the
    # user's ~/.codex/config.toml or other personal application state.
    "PATH": "/usr/bin:/bin:/Applications/ChatGPT.app/Contents/Resources",
    "HOME": "/var/empty",
    "TMPDIR": "/var/empty",
    "XDG_CONFIG_HOME": "/var/empty",
    "XDG_DATA_HOME": "/var/empty",
    "XDG_CACHE_HOME": "/var/empty",
    "LANG": "C",
    "LC_ALL": "C",
}


def build_child_environment(source: Mapping[str, str]) -> dict[str, str]:
    """Build the exact child environment without returning excluded values."""

    missing = [key for key in REQUIRED if not source.get(key)]
    if missing:
        raise ValueError("required managed environment is missing")
    child = dict(FIXED_ENV)
    child.update({key: source[key] for key in REQUIRED})
    for key in OPTIONAL:
        value = source.get(key)
        if value:
            child[key] = value
    return child


def main(argv: list[str] | None = None) -> int:
    # The no-tools transport is retired. No environment or provider is opened.
    print("Protocol launch disabled: required MCP safety transport was retired.", file=sys.stderr)
    return 78


if __name__ == "__main__":
    raise SystemExit(main())
