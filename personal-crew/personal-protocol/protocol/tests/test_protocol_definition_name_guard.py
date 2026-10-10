from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_definition_name_guard import apply, inspect_store


def _write_store(tmp_path: Path) -> Path:
    rows = []
    codes = ("PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01")
    for index, code in enumerate(codes):
        persona_id = f"persona-{index}"
        base = f"Role {index}"
        rows.append({"name": f"{base} [{code}]", "persona_id": persona_id, "pubkey": f"pubkey-{index}", "start_on_app_launch": False})
        rows.append({"name": base, "display_name": base, "slug": persona_id, "pubkey": "", "persona_id": None, "start_on_app_launch": False})
    path = tmp_path / "managed-agents.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    return path


def test_definition_name_guard_detects_unqualified_cards(tmp_path: Path) -> None:
    path = _write_store(tmp_path)
    report = inspect_store(path)
    assert report["exact_shape"] is True
    assert report["definition_rows_with_visible_code"] == 0

    result = apply(path, report)

    assert result["changed_definition_records"] == 10
    repaired = json.loads(path.read_text(encoding="utf-8"))
    definitions = [row for row in repaired if row.get("slug")]
    assert all("[" in row["name"] and row["display_name"] == row["name"] for row in definitions)


def test_definition_name_guard_is_idempotent(tmp_path: Path) -> None:
    path = _write_store(tmp_path)
    report = inspect_store(path)
    apply(path, report)
    repaired = inspect_store(path)
    assert repaired["already_repaired"] is True
