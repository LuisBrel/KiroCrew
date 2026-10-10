from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_provider_stale_row_guard import apply_cleanup, inspect_store


def _store(tmp_path: Path) -> Path:
    rows: list[dict[str, object]] = []
    codes = ("PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01")
    for code in codes:
        name = f"Role [{code}]"
        rows.append({"name": name, "persona_id": f"persona-{code}", "start_on_app_launch": False, "runtime": "codex", "model": "gpt-5.6-luna"})
    rows.append({"name": "Role [RES-01]", "persona_id": "", "start_on_app_launch": False, "last_started_at": None, "last_stopped_at": None, "runtime": "protocol-safe-acp", "model": "gpt-5.6-luna", "mcp_command": ""})
    rows.extend({"name": f"Other {index}", "persona_id": f"other-{index}"} for index in range(28))
    path = tmp_path / "agents" / "managed-agents.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(rows), encoding="utf-8")
    return path


def test_guard_accepts_only_the_exact_test_residue_shape(tmp_path: Path) -> None:
    report = inspect_store(_store(tmp_path), "RES-01")
    assert report["exact_stale_safe_acp_shape"] is True


def test_guard_removes_only_the_keyless_stale_row(tmp_path: Path) -> None:
    path = _store(tmp_path)
    report = inspect_store(path, "RES-01")
    result = apply_cleanup(path, report)
    rows = json.loads(path.read_text(encoding="utf-8"))
    assert result["removed_records"] == 1
    assert result["remaining_records"] == 38
    assert sum(row.get("persona_id") == "persona-RES-01" for row in rows) == 1
    assert not any(row.get("runtime") == "protocol-safe-acp" and not row.get("persona_id") for row in rows)


def test_guard_rejects_started_stale_row(tmp_path: Path) -> None:
    path = _store(tmp_path)
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows[10]["last_started_at"] = "2026-08-22T00:00:00Z"
    path.write_text(json.dumps(rows), encoding="utf-8")
    assert inspect_store(path, "RES-01")["exact_stale_safe_acp_shape"] is False
