from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_provider_cleanup import (
    apply_cleanup,
    inspect_store,
)


def _store(tmp_path: Path) -> Path:
    rows: list[dict[str, object]] = []
    codes = ("PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01")
    for code in codes:
        name = f"Role [{code}]"
        rows.extend([
            {"name": name, "persona_id": f"persona-{code}", "start_on_app_launch": False},
            {"name": name, "persona_id": "", "start_on_app_launch": False, "last_started_at": None, "last_stopped_at": None},
        ])
    rows.extend({"name": f"Other {index}", "persona_id": f"other-{index}"} for index in range(19))
    path = tmp_path / "managed-agents.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows), encoding="utf-8")
    return path


def test_cleanup_rejects_unexpected_shape(tmp_path: Path) -> None:
    report = inspect_store(_store(tmp_path))
    assert report["exact_cleanup_shape"] is True

    path = _store(tmp_path / "unexpected")
    rows = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(rows[:-1]), encoding="utf-8")
    assert inspect_store(path)["exact_cleanup_shape"] is False


def test_cleanup_removes_only_legacy_rows(tmp_path: Path) -> None:
    path = _store(tmp_path)
    report = inspect_store(path)

    result = apply_cleanup(path, report)
    rows = json.loads(path.read_text(encoding="utf-8"))

    assert result == {"removed_records": 10, "remaining_records": 29, "raw_values_exposed": False}
    protocol_rows = [row for row in rows if isinstance(row.get("name"), str) and "[" in row["name"]]
    assert len(protocol_rows) == 10
    assert all(row.get("persona_id") for row in protocol_rows)


def test_cleanup_does_not_target_started_legacy_row(tmp_path: Path) -> None:
    path = _store(tmp_path)
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows[1]["last_started_at"] = "2026-08-22T00:00:00Z"
    path.write_text(json.dumps(rows), encoding="utf-8")

    report = inspect_store(path)

    assert report["exact_cleanup_shape"] is False
