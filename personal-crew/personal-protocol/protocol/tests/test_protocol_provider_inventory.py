from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_provider_inventory import audit_managed_agent_inventory
from personal.protocol.runtime.protocol_provider_inventory import SAFE_NO_TOOLS_MCP_COMMAND


def _write_store(tmp_path: Path, rows: list[dict[str, object]]) -> Path:
    base = tmp_path / "buzz"
    (base / "agents").mkdir(parents=True)
    (base / "agents" / "managed-agents.json").write_text(json.dumps(rows), encoding="utf-8")
    return base


def test_duplicate_protocol_rows_are_not_admissible(tmp_path: Path) -> None:
    base = _write_store(
        tmp_path,
        [
            {"name": "Northstar · Personal Protocol Lead [PPL-01]", "persona_id": "one", "mcp_command": "buzz-dev-mcp"},
            {"name": "Northstar · Personal Protocol Lead [PPL-01]", "persona_id": "two", "mcp_command": ""},
            {"name": "Fizz", "persona_id": "builtin:fizz", "mcp_command": ""},
        ],
    )

    result = audit_managed_agent_inventory(base / "agents" / "managed-agents.json")

    assert result["duplicate_protocol_display_names"] == {
        "Northstar · Personal Protocol Lead [PPL-01]": 2
    }
    assert result["record_deduplication_proven"] is False
    assert result["admissible_for_activation"] is False
    assert result["raw_values_exposed"] is False


def test_unique_stopped_protocol_rows_are_admissible_for_inventory(tmp_path: Path) -> None:
    base = _write_store(
        tmp_path,
        [
            {
                "name": "Northstar · Personal Protocol Lead [PPL-01]",
                "persona_id": "one",
                "mcp_command": SAFE_NO_TOOLS_MCP_COMMAND,
                "start_on_app_launch": False,
            },
            {
                "name": "Fizz",
                "persona_id": "builtin:fizz",
                "mcp_command": SAFE_NO_TOOLS_MCP_COMMAND,
                "start_on_app_launch": False,
            },
        ],
    )

    result = audit_managed_agent_inventory(base / "agents" / "managed-agents.json")

    assert result["duplicate_protocol_display_names"] == {}
    assert result["record_deduplication_proven"] is True
    assert result["admissible_for_activation"] is True


def test_runtime_inventory_requires_matching_definition_backing_row(tmp_path: Path) -> None:
    base = _write_store(
        tmp_path,
        [
            {
                "name": "Northstar · Personal Protocol Lead [PPL-01]",
                "persona_id": "persona-ppl",
                "runtime": "protocol-safe-acp-v2",
                "mcp_command": SAFE_NO_TOOLS_MCP_COMMAND,
                "start_on_app_launch": False,
            },
            {
                "name": "Northstar · Personal Protocol Lead",
                "slug": "persona-ppl",
                "runtime": "protocol-safe-acp-v2",
                "mcp_command": SAFE_NO_TOOLS_MCP_COMMAND,
                "start_on_app_launch": False,
            },
        ],
    )

    result = audit_managed_agent_inventory(base / "agents" / "managed-agents.json")

    assert result["protocol_instance_records"] == 1
    assert result["protocol_definition_records"] == 1
    assert result["protocol_backing_rows"] == 2
    assert result["protocol_backing_shape_proven"] is False
    assert result["admissible_for_activation"] is False


def test_runtime_inventory_rejects_partial_definition_backing_shape(tmp_path: Path) -> None:
    base = _write_store(
        tmp_path,
        [
            {
                "name": "Northstar · Personal Protocol Lead [PPL-01]",
                "persona_id": "persona-ppl",
                "runtime": "protocol-safe-acp-v2",
                "mcp_command": SAFE_NO_TOOLS_MCP_COMMAND,
                "start_on_app_launch": False,
            },
        ],
    )

    result = audit_managed_agent_inventory(base / "agents" / "managed-agents.json")

    # A runtime-backed store must contain the full ten-persona definition /
    # instance set; one row cannot be admissible merely because its own fields
    # look safe.
    assert result["protocol_backing_shape_proven"] is False
    assert result["record_deduplication_proven"] is False
