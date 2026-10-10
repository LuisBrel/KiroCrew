from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_persona_definition_repair_guard import apply_repair, inspect_store


def _store(tmp_path: Path) -> Path:
    rows: list[dict[str, object]] = []
    codes = ("PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01")
    for index, code in enumerate(codes):
        persona = f"persona-{code}"
        rows.append({"name": f"Role [{code}]", "persona_id": persona, "pubkey": f"pub-{code}", "runtime": "protocol-safe-acp" if code == "RES-01" else "codex", "model": "gpt-5.6-luna", "start_on_app_launch": False})
        if code != "RES-01":
            rows.append({"slug": persona, "pubkey": "", "name": "Role", "runtime": "codex"})
    rows.extend({"name": f"Other {index}"} for index in range(19))
    path = tmp_path / "agents" / "managed-agents.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(rows), encoding="utf-8")
    return path


def test_repair_accepts_one_missing_definition(tmp_path: Path) -> None:
    report = inspect_store(_store(tmp_path))
    assert report["exact_missing_definition_shape"] is True


def test_repair_adds_only_the_missing_definition(tmp_path: Path) -> None:
    path = _store(tmp_path)
    result = apply_repair(path, inspect_store(path))
    rows = json.loads(path.read_text(encoding="utf-8"))
    assert result["created_definitions"] == 1
    assert result["total_records"] == 39
    assert sum(row.get("slug") == "persona-RES-01" for row in rows) == 1
    definition = next(row for row in rows if row.get("slug") == "persona-RES-01")
    assert definition["runtime"] == "protocol-safe-acp-v2"


def test_repair_rejects_more_than_one_missing_definition(tmp_path: Path) -> None:
    path = _store(tmp_path)
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows = [row for row in rows if row.get("slug") != "persona-ADM-01"]
    path.write_text(json.dumps(rows), encoding="utf-8")
    assert inspect_store(path)["exact_missing_definition_shape"] is False
