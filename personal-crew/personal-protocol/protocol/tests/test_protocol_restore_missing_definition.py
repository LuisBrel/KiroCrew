from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_restore_missing_definition import apply, inspect_store


def test_guard_restores_only_missing_atlas_definition(tmp_path: Path) -> None:
    path = tmp_path / "managed-agents.json"
    instance = {
        "name": "Atlas · Research and Decisions Desk [RES-01]",
        "persona_id": "atlas-id", "avatar_url": None, "parallelism": 10,
        "system_prompt": "bounded", "created_at": "", "updated_at": "",
    }
    template = {"slug": "other-id", "name": "Other", "persona_id": None}
    rows = [template, instance]
    for code in ("PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01"):
        rows.append({"name": f"Agent [{code}]", "persona_id": f"id-{code}"})
    path.write_text(json.dumps(rows), encoding="utf-8")
    report = inspect_store(path)
    assert report["missing_atlas_definition"] is True
    assert apply(path, report)["created_definitions"] == 1
    stored = json.loads(path.read_text(encoding="utf-8"))
    definition = next(row for row in stored if row.get("slug") == "atlas-id")
    assert definition["name"] == "Atlas · Research and Decisions Desk"
    assert definition["persona_id"] is None
