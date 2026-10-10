from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "runtime" / "protocol_env_preflight.py"
OWNER = "b" * 64
SIG = "c" * 128


def _run(**updates: str) -> subprocess.CompletedProcess[str]:
    env = {
        "BUZZ_RELAY_URL": "wss://protocol.communities.buzz.xyz",
        "BUZZ_PRIVATE_KEY": "a" * 64,
        "BUZZ_AUTH_TAG": f'["auth","{OWNER}","","{SIG}"]',
    }
    env.update(updates)
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_preflight_accepts_scoped_shape_without_output() -> None:
    result = _run()

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


def test_preflight_rejects_wrong_scope_or_mcp_override() -> None:
    assert _run(BUZZ_RELAY_URL="wss://other.example").returncode == 78
    assert _run(BUZZ_ACP_MCP_COMMAND="buzz-dev-mcp").returncode == 78
    assert _run(MCP_HOOK_SERVERS="unsafe").returncode == 78


def test_preflight_rejects_malformed_identity_material() -> None:
    assert _run(BUZZ_PRIVATE_KEY="not-a-key").returncode == 78
    assert _run(BUZZ_AUTH_TAG="[\"auth\"]").returncode == 78
