"""Guarded cleanup of Buzz's stale same-name Protocol agent rows.

This is intentionally narrower than a generic agent delete operation. It can
remove only rows that have all of these properties:

* the display name ends in a Protocol agent code such as ``[PPL-01]``;
* ``persona_id`` is absent or empty;
* the row has never started and cannot start on app launch;
* the managed store has exactly the expected 39-row / 20-Protocol-row shape;
* every one of the ten Protocol identities has exactly one persona-backed row
  and one matching legacy row.

No credential values are printed. The operation is atomic and requires both
``--apply`` and the exact confirmation phrase.
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from typing import Any, Mapping


CONFIRMATION = "DELETE-LEGACY-PROTOCOL-ROWS"
PROTOCOL_NAME = re.compile(r"^(?P<label>.+) \[(?P<code>[A-Z]{3}-\d{2})\]$")
EXPECTED_CODES = frozenset({
    "PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01",
    "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01",
})


def _load(path: Path) -> list[dict[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError("managed agent store must be a list of objects")
    return value


def _protocol_code(row: Mapping[str, Any]) -> str | None:
    name = row.get("name")
    if not isinstance(name, str):
        return None
    match = PROTOCOL_NAME.fullmatch(name)
    return match.group("code") if match else None


def inspect_store(path: Path) -> dict[str, Any]:
    rows = _load(path)
    protocol = [(index, row, _protocol_code(row)) for index, row in enumerate(rows)]
    protocol = [(index, row, code) for index, row, code in protocol if code in EXPECTED_CODES]
    names = Counter(row.get("name") for _, row, _ in protocol)
    persona_rows = [row for _, row, _ in protocol if isinstance(row.get("persona_id"), str) and row["persona_id"]]
    legacy = [
        (index, row, code)
        for index, row, code in protocol
        if not (isinstance(row.get("persona_id"), str) and row["persona_id"])
    ]
    legacy_codes = [code for _, _, code in legacy]
    legacy_safe = all(
        row.get("start_on_app_launch") is not True
        and row.get("last_started_at") in (None, "")
        and row.get("last_stopped_at") in (None, "")
        for _, row, _ in legacy
    )
    exact_shape = (
        len(rows) == 39
        and len(protocol) == 20
        and len(persona_rows) == 10
        and len(legacy) == 10
        and set(legacy_codes) == EXPECTED_CODES
        and all(count == 2 for count in names.values())
        and len(names) == 10
        and legacy_safe
    )
    return {
        "store_exists": path.is_file(),
        "total_records": len(rows),
        "protocol_records": len(protocol),
        "persona_backed_protocol_records": len(persona_rows),
        "legacy_protocol_records": len(legacy),
        "legacy_protocol_codes": sorted(legacy_codes),
        "legacy_row_indices": [index for index, _, _ in legacy],
        "exact_cleanup_shape": exact_shape,
        "raw_values_exposed": False,
    }


def apply_cleanup(path: Path, report: Mapping[str, Any]) -> dict[str, Any]:
    if report.get("exact_cleanup_shape") is not True:
        raise ValueError("provider inventory is not the exact approved cleanup shape")
    rows = _load(path)
    targets = set(report["legacy_row_indices"])
    kept = [row for index, row in enumerate(rows) if index not in targets]
    mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
        delete=False,
    ) as handle:
        temporary = Path(handle.name)
        json.dump(kept, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temporary, mode)
    os.replace(temporary, path)
    return {
        "removed_records": len(targets),
        "remaining_records": len(kept),
        "raw_values_exposed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Guarded cleanup of stale Protocol agent rows")
    parser.add_argument("base", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    args = parser.parse_args(argv)
    path = args.base / "agents" / "managed-agents.json"
    try:
        report = inspect_store(path)
        if not args.apply:
            print(json.dumps(report, sort_keys=True))
            return 0 if report["exact_cleanup_shape"] else 78
        if args.confirm != CONFIRMATION:
            raise ValueError(f"destructive cleanup requires --confirm {CONFIRMATION}")
        result = apply_cleanup(path, report)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"code": "PROVIDER_CLEANUP_BLOCKED", "reason": type(exc).__name__}))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
