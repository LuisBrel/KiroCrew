from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_safe_harness_guard import (
    SAFE_CODEX_CONFIG,
    SAFE_WRAPPER,
    NO_TOOLS_COMMAND,
    apply,
    inspect_store,
)


def _store(path: Path) -> None:
    rows = []
    for code in ("PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01"):
        rows.append({
            "name": f"Protocol [{code}]",
            "persona_id": f"persona-{code}",
            "runtime": "codex",
            "agent_command": "codex-acp",
            "agent_args": [],
            "mcp_command": "buzz-dev-mcp",
            "env_vars": {
                "CODEX_CONFIG": SAFE_CODEX_CONFIG,
                "BUZZ_ACP_PERMISSION_MODE": "plan",
                "BUZZ_ACP_NO_MEMORY": "true",
                "PROTOCOL_AGENT_CODE": code,
            },
            "start_on_app_launch": False,
            "auto_restart_on_config_change": True,
        })
    rows.extend({
        "name": f"Role [{code}]",
        "persona_id": None,
        "pubkey": "",
        "slug": f"persona-{code}",
        "runtime": "codex",
        "agent_command": "codex-acp",
        "agent_args": [],
        "mcp_command": "buzz-dev-mcp",
        "env_vars": {"CODEX_CONFIG": SAFE_CODEX_CONFIG},
        "start_on_app_launch": False,
        "auto_restart_on_config_change": True,
    } for code in ("PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01"))
    path.write_text(json.dumps(rows), encoding="utf-8")


def test_guard_assigns_only_the_fixed_wrapper(tmp_path: Path) -> None:
    path = tmp_path / "managed-agents.json"
    _store(path)
    report = inspect_store(path)
    assert report["structural_shape"] is True
    assert report["exact_shape"] is False
    result = apply(path, report)
    assert result["changed_records"] == 10
    rows = json.loads(path.read_text(encoding="utf-8"))
    assert all(row["agent_args"] == [SAFE_WRAPPER] for row in rows)
    assert all(row["mcp_command"] == NO_TOOLS_COMMAND for row in rows)
    assert all(row["start_on_app_launch"] is False for row in rows)
    assert all(row["auto_restart_on_config_change"] is False for row in rows)
    assert (tmp_path / "managed-agents.json.pre-protocol-safe-harness.bak").is_file()
