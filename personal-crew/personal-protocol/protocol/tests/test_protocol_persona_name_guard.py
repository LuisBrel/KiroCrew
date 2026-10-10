import json
from pathlib import Path

from personal.protocol.runtime.protocol_persona_name_guard import apply, inspect_store


def test_cadence_name_guard_repairs_only_the_runnable_instance(tmp_path: Path) -> None:
    store = tmp_path / "managed-agents.json"
    rows = [
        {
            "name": "Cadence · Health and Energy Steward",
            "persona_id": "9ece65cf-e445-4d70-bb84-b14fed096bb9",
            "start_on_app_launch": False,
        },
        {
            "name": "Cadence · Health and Energy Steward",
            "slug": "9ece65cf-e445-4d70-bb84-b14fed096bb9",
            "pubkey": "",
        },
        {"name": "unrelated"},
    ]
    store.write_text(json.dumps(rows), encoding="utf-8")

    report = inspect_store(store)
    assert report["exact_drift_shape"] is True
    result = apply(store, report)
    assert result["changed_instance_records"] == 1
    repaired = json.loads(store.read_text(encoding="utf-8"))
    assert repaired[0]["name"].endswith("[HLT-01]")
    assert repaired[1]["name"] == "Cadence · Health and Energy Steward"
    assert repaired[2] == {"name": "unrelated"}
