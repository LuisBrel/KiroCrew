from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_duplicate_definition_guard import apply, inspect_store


def test_guard_removes_only_keyless_duplicate_definition(tmp_path: Path) -> None:
    path = tmp_path / "managed-agents.json"
    instance = {
        "name": "Atlas [RES-01]", "persona_id": "persona-res", "slug": None,
        "pubkey": "pub", "runtime": "protocol-safe-acp", "agent_command": "codex-acp",
        "runtime_pid": None, "last_started_at": None, "last_stopped_at": None,
        "start_on_app_launch": False,
    }
    definition = {
        "name": "Atlas [RES-01]", "persona_id": None, "slug": "persona-res",
        "pubkey": "", "runtime": "codex", "agent_command": "", "runtime_pid": None,
        "last_started_at": None, "last_stopped_at": None, "start_on_app_launch": False,
    }
    rows = [instance]
    for code in ("PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01"):
        rows.append({"name": f"Agent [{code}]", "persona_id": f"persona-{code}", "pubkey": "pub", "runtime": "codex", "agent_command": "codex-acp", "start_on_app_launch": False})
    rows.append(definition)
    path.write_text(json.dumps(rows), encoding="utf-8")
    report = inspect_store(path)
    assert report["exact_shape"] is True
    assert apply(path, report)["removed_records"] == 1
    assert len(json.loads(path.read_text(encoding="utf-8"))) == 10
