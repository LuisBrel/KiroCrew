"""Guarded repair for the Cadence display-name drift caused by Buzz's editor.

This guard changes exactly one runnable Protocol instance name.  It identifies
the row by the existing persona UUID, requires the pre-save unqualified name,
and never copies or exposes identity material.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import stat
import tempfile
from typing import Any


CONFIRMATION = "REPAIR-PROTOCOL-CADENCE-NAME"
CADENCE_PERSONA_ID = "9ece65cf-e445-4d70-bb84-b14fed096bb9"
CURRENT_NAME = "Cadence · Health and Energy Steward"
EXPECTED_NAME = "Cadence · Health and Energy Steward [HLT-01]"


def _load(path: Path) -> list[dict[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError("managed agent store must be a list of objects")
    return value


def inspect_store(path: Path) -> dict[str, Any]:
    rows = _load(path)
    targets = [
        (index, row)
        for index, row in enumerate(rows)
        if row.get("persona_id") == CADENCE_PERSONA_ID
    ]
    definitions = [
        (index, row)
        for index, row in enumerate(rows)
        if row.get("slug") == CADENCE_PERSONA_ID and not row.get("pubkey")
    ]
    exact_shape = (
        len(targets) == 1
        and len(definitions) == 1
        and targets[0][1].get("name") == CURRENT_NAME
        and definitions[0][1].get("name") == CURRENT_NAME
        and targets[0][1].get("start_on_app_launch") is not True
    )
    return {
        "store_exists": path.is_file(),
        "target_instance_count": len(targets),
        "target_definition_count": len(definitions),
        "exact_drift_shape": exact_shape,
        "raw_values_exposed": False,
    }


def apply(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    if report.get("exact_drift_shape") is not True:
        raise ValueError("managed store is not the exact Cadence name-drift shape")
    rows = _load(path)
    changed = 0
    for row in rows:
        if row.get("persona_id") == CADENCE_PERSONA_ID:
            row["name"] = EXPECTED_NAME
            changed += 1
    if changed != 1:
        raise ValueError("exactly one runnable Cadence row must be repaired")
    mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as handle:
        temporary = Path(handle.name)
        json.dump(rows, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temporary, mode)
    os.replace(temporary, path)
    return {"changed_instance_records": changed, "raw_values_exposed": False}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Repair one Protocol Cadence name drift")
    parser.add_argument("base", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    args = parser.parse_args(argv)
    path = args.base / "agents" / "managed-agents.json"
    try:
        report = inspect_store(path)
        if not args.apply:
            print(json.dumps(report, sort_keys=True))
            return 0 if report["exact_drift_shape"] else 78
        if args.confirm != CONFIRMATION:
            raise ValueError(f"name repair requires --confirm {CONFIRMATION}")
        print(json.dumps(apply(path, report), sort_keys=True))
        return 0
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
        print(json.dumps({"code": "PERSONA_NAME_GUARD_BLOCKED", "raw_values_exposed": False}, sort_keys=True))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
