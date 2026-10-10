from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_provider_tool_guard import (
    NO_TOOLS_COMMAND,
    apply_tool_guard,
    inspect_store,
)


def _write_store(tmp_path: Path) -> Path:
    base = tmp_path / "buzz"
    (base / "agents").mkdir(parents=True)
    codes = ("PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01")
    rows = [
        {
            "name": f"Role [{code}]",
            "persona_id": f"persona-{code}",
            "mcp_command": "buzz-dev-mcp",
            "start_on_app_launch": False,
        }
        for code in codes
    ]
    rows.extend(
        {"name": f"Other {index}", "persona_id": f"other-{index}", "mcp_command": "other-mcp", "start_on_app_launch": False}
        for index in range(29)
    )
    path = base / "agents" / "managed-agents.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    return path


def test_tool_guard_requires_exact_provider_shape(tmp_path: Path) -> None:
    report = inspect_store(_write_store(tmp_path))
    assert report["exact_tool_guard_shape"] is True


def test_tool_guard_changes_only_protocol_mcp_field(tmp_path: Path) -> None:
    path = _write_store(tmp_path)
    report = inspect_store(path)

    result = apply_tool_guard(path, report)
    rows = json.loads(path.read_text(encoding="utf-8"))

    assert result == {
        "changed_records": 10,
        "remaining_protocol_mcp_commands": 0,
        "safe_no_tools_mcp_commands": 10,
        "raw_values_exposed": False,
    }
    assert all(row["mcp_command"] == NO_TOOLS_COMMAND for row in rows[:10])
    assert all(row["mcp_command"] == "other-mcp" for row in rows[10:])


def test_tool_guard_rejects_auto_start_protocol_row(tmp_path: Path) -> None:
    path = _write_store(tmp_path)
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows[0]["start_on_app_launch"] = True
    path.write_text(json.dumps(rows), encoding="utf-8")

    assert inspect_store(path)["exact_tool_guard_shape"] is False


def test_tool_guard_replaces_empty_protocol_mcp_field(tmp_path: Path) -> None:
    path = _write_store(tmp_path)
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows[0]["mcp_command"] = ""
    path.write_text(json.dumps(rows), encoding="utf-8")

    result = apply_tool_guard(path, inspect_store(path))
    updated = json.loads(path.read_text(encoding="utf-8"))

    assert result["changed_records"] == 10
    assert updated[0]["mcp_command"] == NO_TOOLS_COMMAND
