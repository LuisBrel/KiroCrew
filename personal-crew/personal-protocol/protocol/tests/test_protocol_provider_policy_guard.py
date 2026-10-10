from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_provider_policy_guard import (
    SAFE_CODEX_CONFIG,
    apply_policy,
    inspect_store,
)


def _write_store(tmp_path: Path) -> Path:
    codes = ("PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01")
    rows = [
        {
            "name": f"Role [{code}]",
            "persona_id": f"persona-{code}",
            "env_vars": {},
            "start_on_app_launch": False,
        }
        for code in codes
    ]
    rows.extend({"name": f"Other {index}", "persona_id": f"other-{index}"} for index in range(29))
    path = tmp_path / "managed-agents.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows), encoding="utf-8")
    return path


def test_policy_guard_requires_exact_unique_protocol_shape(tmp_path: Path) -> None:
    report = inspect_store(_write_store(tmp_path))
    assert report["exact_policy_shape"] is True
    assert report["protocol_rows_with_safe_policy"] == 0


def test_policy_guard_applies_to_all_ten_protocol_rows_only(tmp_path: Path) -> None:
    path = _write_store(tmp_path)
    report = inspect_store(path)

    result = apply_policy(path, report)
    rows = json.loads(path.read_text(encoding="utf-8"))

    assert result == {"changed_records": 10, "policy_records": 10, "raw_values_exposed": False}
    assert all(row.get("env_vars", {}).get("CODEX_CONFIG") == SAFE_CODEX_CONFIG for row in rows[:10])
    assert all("env_vars" not in row for row in rows[10:])


def test_policy_guard_rejects_auto_start_protocol_row(tmp_path: Path) -> None:
    path = _write_store(tmp_path)
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows[0]["start_on_app_launch"] = True
    path.write_text(json.dumps(rows), encoding="utf-8")

    assert inspect_store(path)["exact_policy_shape"] is False
