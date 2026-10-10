"""Remove one exact, never-started stale Safe ACP test row.

Buzz 0.5.18 can leave a same-name, keyless managed row when a custom harness
is selected from a persona-backed card. This guard is deliberately narrower
than the historical ten-row cleanup: it removes only one keyless row for the
requested Protocol code when the store has exactly ten persona rows plus that
single test residue. It never targets a persona-backed row.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from typing import Any, Mapping


CONFIRMATION = "DELETE-STALE-SAFE-ACP-ROW"
PROTOCOL_NAME = re.compile(r"^(?P<label>.+) \[(?P<code>[A-Z]{3}-\d{2})\]$")
EXPECTED_CODES = frozenset({
    "PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01",
    "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01",
})
SAFE_RUNTIME_IDS = {"protocol-safe-acp", "protocol-safe-acp-v2"}


def _load(path: Path) -> list[dict[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError("managed agent store must be a list of objects")
    return value


def _code(row: Mapping[str, Any]) -> str | None:
    name = row.get("name")
    if not isinstance(name, str):
        return None
    match = PROTOCOL_NAME.fullmatch(name)
    return match.group("code") if match else None


def inspect_store(path: Path, code: str) -> dict[str, Any]:
    if code not in EXPECTED_CODES:
        raise ValueError("unknown Protocol code")
    rows = _load(path)
    protocol = [(index, row, _code(row)) for index, row in enumerate(rows)]
    protocol = [(index, row, row_code) for index, row, row_code in protocol if row_code in EXPECTED_CODES]
    persona = [
        (index, row, row_code) for index, row, row_code in protocol
        if isinstance(row.get("persona_id"), str) and row["persona_id"]
    ]
    stale = [
        (index, row, row_code) for index, row, row_code in protocol
        if row_code == code and not (isinstance(row.get("persona_id"), str) and row["persona_id"])
    ]
    safe_stale = len(stale) == 1 and all(
        row.get("start_on_app_launch") is not True
        and row.get("last_started_at") in (None, "")
        and row.get("last_stopped_at") in (None, "")
        and row.get("runtime") in SAFE_RUNTIME_IDS
        and row.get("model") == "gpt-5.6-luna"
        and row.get("mcp_command") in (None, "")
        for _, row, _ in stale
    )
    matching_persona = [row for _, row, row_code in persona if row_code == code]
    exact_shape = (
        len(rows) == 39
        and len(protocol) == 11
        and len(persona) == 10
        and len(matching_persona) == 1
        and safe_stale
    )
    return {
        "store_exists": path.is_file(),
        "requested_code": code,
        "total_records": len(rows),
        "protocol_records": len(protocol),
        "persona_backed_protocol_records": len(persona),
        "stale_row_indices": [index for index, _, _ in stale],
        "exact_stale_safe_acp_shape": exact_shape,
        "raw_values_exposed": False,
    }


def apply_cleanup(path: Path, report: Mapping[str, Any]) -> dict[str, Any]:
    if report.get("exact_stale_safe_acp_shape") is not True:
        raise ValueError("managed store is not the exact approved stale-row shape")
    rows = _load(path)
    targets = set(report["stale_row_indices"])
    if len(targets) != 1:
        raise ValueError("exactly one stale row is required")
    backup = path.with_name(path.name + ".pre-stale-safe-acp-row.bak")
    if backup.exists():
        raise ValueError("refusing to overwrite an existing backup")
    mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=f".{path.name}.", suffix=".bak", delete=False) as handle:
        handle.write(path.read_bytes())
        handle.flush()
        os.fsync(handle.fileno())
        temporary_backup = Path(handle.name)
    os.chmod(temporary_backup, mode)
    os.replace(temporary_backup, backup)
    kept = [row for index, row in enumerate(rows) if index not in targets]
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False) as handle:
        temporary = Path(handle.name)
        json.dump(kept, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temporary, mode)
    os.replace(temporary, path)
    return {
        "backup_created": True,
        "removed_records": 1,
        "remaining_records": len(kept),
        "raw_values_exposed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Remove one exact stale Protocol Safe ACP test row")
    parser.add_argument("base", type=Path)
    parser.add_argument("--code", required=True, choices=sorted(EXPECTED_CODES))
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    args = parser.parse_args(argv)
    path = args.base / "agents" / "managed-agents.json"
    try:
        report = inspect_store(path, args.code)
        if not args.apply:
            print(json.dumps(report, sort_keys=True))
            return 0 if report["exact_stale_safe_acp_shape"] else 78
        if args.confirm != CONFIRMATION:
            raise ValueError(f"cleanup requires --confirm {CONFIRMATION}")
        print(json.dumps(apply_cleanup(path, report), sort_keys=True))
        return 0
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"code": "STALE_ROW_GUARD_BLOCKED", "reason": type(exc).__name__}, sort_keys=True))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
