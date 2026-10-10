from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_provider_binary_guard import (
    CODEX_BINARY_PATH,
    SAFE_WRAPPER,
    apply_binary_path,
    inspect_store,
)


def _write_store(tmp_path: Path) -> Path:
    codes = ("PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01")
    rows = [
        {
            "name": f"Role [{code}]",
            "persona_id": f"persona-{code}",
            "runtime": "protocol-safe-acp-v2",
            "agent_command": "/bin/sh",
            "agent_args": [SAFE_WRAPPER],
            "model": "gpt-5.6-luna",
            "provider_binary_path": None,
            "start_on_app_launch": False,
        }
        for code in codes
    ]
    rows.extend({"name": f"Other {index}", "persona_id": f"other-{index}"} for index in range(29))
    path = tmp_path / "managed-agents.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows), encoding="utf-8")
    return path


def test_binary_guard_requires_exact_protocol_shape(tmp_path: Path) -> None:
    report = inspect_store(_write_store(tmp_path))
    assert report["exact_binary_shape"] is True
    assert report["protocol_rows_with_codex_binary"] == 0


def test_binary_guard_changes_only_protocol_binary_field(tmp_path: Path, monkeypatch) -> None:
    path = _write_store(tmp_path)
    monkeypatch.setattr(
        "personal.protocol.runtime.protocol_provider_binary_guard.Path.is_file",
        lambda self: True,
    )
    report = inspect_store(path)
    result = apply_binary_path(path, report)
    rows = json.loads(path.read_text(encoding="utf-8"))

    assert result["changed_records"] == 10
    assert all(row["provider_binary_path"] == CODEX_BINARY_PATH for row in rows[:10])
    assert all("provider_binary_path" not in row for row in rows[10:])
