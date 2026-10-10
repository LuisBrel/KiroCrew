from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_persona_definition_guard import (
    SAFE_CODEX_CONFIG,
    apply_persona_definitions,
    inspect_store,
)


def _write_store(tmp_path: Path) -> Path:
    template = {
        "pubkey": "",
        "name": "Template",
        "persona_id": None,
        "slug": "builtin:template",
        "system_prompt": "built-in",
        "display_name": "Template",
        "runtime": None,
        "model": None,
        "env_vars": {},
    }
    codes = ("PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01")
    rows = [template]
    rows.extend(
        {
            "name": f"Role [{code}]",
            "persona_id": f"persona-{code}",
            "pubkey": f"pubkey-{code}",
            "system_prompt": f"prompt-{code}",
            "runtime": "codex",
            "model": "gpt-5.6-luna",
            "env_vars": {"CODEX_CONFIG": SAFE_CODEX_CONFIG},
            "start_on_app_launch": False,
            "created_at": "2026-08-22T00:00:00Z",
            "updated_at": "2026-08-22T00:00:00Z",
        }
        for code in codes
    )
    rows.extend({"name": f"Other {index}", "pubkey": f"other-{index}"} for index in range(18))
    path = tmp_path / "managed-agents.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    return path


def test_persona_guard_detects_missing_definitions(tmp_path: Path) -> None:
    report = inspect_store(_write_store(tmp_path))
    assert report["exact_persona_shape"] is True
    assert report["missing_persona_definitions"] == 10


def test_persona_guard_restores_only_protocol_definitions(tmp_path: Path) -> None:
    path = _write_store(tmp_path)
    result = apply_persona_definitions(path, inspect_store(path))
    rows = json.loads(path.read_text(encoding="utf-8"))
    definitions = [row for row in rows if row.get("slug", "").startswith("persona-")]

    assert result["created_definitions"] == 10
    assert len(rows) == 39
    assert len(definitions) == 10
    assert all(row["pubkey"] == "" for row in definitions)
    assert all(row["runtime"] == "codex" for row in definitions)
    assert all(row["model"] == "gpt-5.6-luna" for row in definitions)
    assert all("persona_id" not in row or row["persona_id"] is None for row in definitions)
