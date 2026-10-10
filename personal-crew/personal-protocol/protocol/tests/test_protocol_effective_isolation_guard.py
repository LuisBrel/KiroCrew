from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_effective_isolation_guard import (
    NO_TOOLS_COMMAND,
    SAFE_CODEX_CONFIG,
    SAFE_WRAPPER,
    inspect_store,
)


_CODES = ("PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01")


def _store(path: Path, *, mcp: str = "") -> None:
    rows = []
    for code in _CODES:
        rows.append(
            {
                "name": f"Protocol [{code}]",
                "persona_id": f"persona-{code}",
                "runtime": "protocol-safe-acp",
                "agent_args": [SAFE_WRAPPER],
                "mcp_command": mcp,
                "env_vars": {
                    "CODEX_CONFIG": SAFE_CODEX_CONFIG,
                    "BUZZ_ACP_PERMISSION_MODE": "plan",
                    "BUZZ_ACP_NO_MEMORY": "true",
                    "PROTOCOL_AGENT_CODE": code,
                },
                "start_on_app_launch": False,
            }
        )
        rows.append(
            {
                "name": f"Protocol [{code}]",
                "persona_id": None,
                "pubkey": "",
                "slug": f"persona-{code}",
                "runtime": "protocol-safe-acp",
                "agent_args": [SAFE_WRAPPER],
                "mcp_command": NO_TOOLS_COMMAND,
                "env_vars": {
                    "CODEX_CONFIG": SAFE_CODEX_CONFIG,
                    "BUZZ_ACP_PERMISSION_MODE": "plan",
                    "BUZZ_ACP_NO_MEMORY": "true",
                    "PROTOCOL_AGENT_CODE": code,
                },
                "start_on_app_launch": False,
                "auto_restart_on_config_change": False,
            }
        )
    path.write_text(json.dumps(rows), encoding="utf-8")


def _receipt(path: Path) -> None:
    path.write_text(
        json.dumps(
            {
                "schema": "protocol.effective-isolation-receipt.v1",
                "issuer": "buzz-provider",
                "provenance": "provider-issued",
                "scope": "protocol-agent-process",
                "agents_started": 0,
                "inherited_mcp_count": 0,
                "inherited_tool_count": 0,
                "side_effect_count": 0,
                "raw_values_exposed": False,
            }
        ),
        encoding="utf-8",
    )


def test_stored_policy_without_independent_receipt_is_not_effective_proof(tmp_path: Path) -> None:
    store = tmp_path / "managed-agents.json"
    _store(store)
    report = inspect_store(store)
    assert report["stored_policy_proven"] is False
    assert report["inherited_mcp_records"] == 10
    assert report["effective_receipt_proven"] is False
    assert report["effective_isolation_proven"] is False
    assert report["activation_allowed"] is False


def test_rehydrated_global_mcp_is_detected_and_blocks(tmp_path: Path) -> None:
    store = tmp_path / "managed-agents.json"
    _store(store, mcp="buzz-dev-mcp")
    receipt = tmp_path / "receipt.json"
    _receipt(receipt)
    report = inspect_store(store, receipt)
    assert report["inherited_mcp_records"] == 10
    assert report["stored_policy_proven"] is False
    assert report["effective_isolation_proven"] is False


def test_empty_mcp_field_never_satisfies_effective_isolation_receipt(tmp_path: Path) -> None:
    store = tmp_path / "managed-agents.json"
    _store(store, mcp="")
    receipt = tmp_path / "receipt.json"
    _receipt(receipt)

    report = inspect_store(store, receipt)

    assert report["effective_receipt_proven"] is True
    assert report["inherited_mcp_records"] == 10
    assert report["stored_policy_proven"] is False
    assert report["effective_isolation_proven"] is False


def test_exact_receipt_is_still_gated_by_stored_policy(tmp_path: Path) -> None:
    store = tmp_path / "managed-agents.json"
    _store(store, mcp=NO_TOOLS_COMMAND)
    receipt = tmp_path / "receipt.json"
    _receipt(receipt)
    report = inspect_store(store, receipt)
    assert report["effective_receipt_proven"] is True
    assert report["effective_isolation_proven"] is True


def test_fixed_no_tools_server_is_a_stored_policy_not_a_live_proof(tmp_path: Path) -> None:
    store = tmp_path / "managed-agents.json"
    _store(store, mcp=NO_TOOLS_COMMAND)
    report = inspect_store(store)
    assert report["safe_mcp_records"] == 20
    assert report["inherited_mcp_records"] == 0
    assert report["stored_policy_proven"] is True
    assert report["effective_isolation_proven"] is False
