"""Narrow macOS Keychain fallback for the shared Agentic Voice gateway token."""

from __future__ import annotations

import os
import subprocess
import sys

try:  # POSIX only; the lookup below runs on macOS alone.
    import pwd
except ImportError:  # pragma: no cover - Windows test hosts
    pwd = None


KEYCHAIN_SERVICE = "Agentic Voice Gateway Token"


def get_agent_gateway_token() -> str:
    """Return the service value without logging, persisting, or raising it."""
    if sys.platform != "darwin" or pwd is None:
        return ""
    try:
        account = pwd.getpwuid(os.getuid()).pw_name
        result = subprocess.run(
            ["/usr/bin/security", "find-generic-password", "-a", account, "-s", KEYCHAIN_SERVICE, "-w"],
            check=False,
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (KeyError, OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""
