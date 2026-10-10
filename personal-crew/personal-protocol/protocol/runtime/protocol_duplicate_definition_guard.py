"""Remove one exact duplicate Protocol persona-definition row from Buzz.

This is intentionally narrower than generic agent deletion. It removes only
key-less, never-started definition rows whose name duplicates an existing
persona-backed Protocol instance and whose slug equals that instance's
persona ID. A backup is created before the atomic rewrite.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
from typing import Any, Mapping


CONFIRMATION = "DELETE-PROTOCOL-DUPLICATE-DEFINITION"
EXPECTED_CODES = frozenset({"PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01"})
NAME_RE = re.compile(r"\[(?P<code>[A-Z]{3}-\d{2})\]$")


def _load(path: Path) -> list[dict[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError("managed agent store must be a list of objects")
    return value


def _code(row: Mapping[str, Any]) -> str | None:
    match = NAME_RE.search(str(row.get("name") or ""))
    code = match.group("code") if match else None
    return code if code in EXPECTED_CODES else None


def inspect_store(path: Path) -> dict[str, Any]:
    rows = _load(path)
    instances = {
        _code(row): row
        for row in rows
        if _code(row) in EXPECTED_CODES and row.get("persona_id")
    }
    candidates = []
    for index, row in enumerate(rows):
        code = _code(row)
        if code not in EXPECTED_CODES or row.get("persona_id") or code not in instances:
            continue
        instance = instances[code]
        if (
            row.get("slug") == instance.get("persona_id")
            and row.get("pubkey", "") == ""
            and row.get("agent_command", "") == ""
            and row.get("runtime") == "codex"
            and row.get("runtime_pid") in (None, "")
            and row.get("last_started_at") in (None, "")
            and row.get("last_stopped_at") in (None, "")
            and row.get("start_on_app_launch") is not True
        ):
            candidates.append(index)
    return {
        "store_exists": path.is_file(),
        "total_records": len(rows),
        "persona_instances": len(instances),
        "duplicate_definition_indices": candidates,
        "exact_shape": len(instances) == 10 and len(candidates) == 1,
        "raw_values_exposed": False,
    }


def apply(path: Path, report: Mapping[str, Any]) -> dict[str, Any]:
    if report.get("exact_shape") is not True:
        raise ValueError("managed store does not contain exactly one approved duplicate definition")
    rows = _load(path)
    target = int(report["duplicate_definition_indices"][0])
    backup = path.with_name(f"{path.name}.pre-protocol-duplicate-definition.bak")
    if not backup.exists():
        shutil.copy2(path, backup)
        os.chmod(backup, stat.S_IMODE(path.stat().st_mode))
    kept = [row for index, row in enumerate(rows) if index != target]
    mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as handle:
        temporary = Path(handle.name)
        json.dump(kept, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temporary, mode)
    os.replace(temporary, path)
    return {"removed_records": 1, "remaining_records": len(kept), "backup_created": backup.exists(), "raw_values_exposed": False}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Guarded Protocol duplicate-definition cleanup")
    parser.add_argument("base", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    args = parser.parse_args(argv)
    path = args.base / "agents" / "managed-agents.json"
    try:
        report = inspect_store(path)
        if not args.apply:
            print(json.dumps(report, sort_keys=True))
            return 0 if report["exact_shape"] else 78
        if args.confirm != CONFIRMATION:
            raise ValueError(f"duplicate cleanup requires --confirm {CONFIRMATION}")
        print(json.dumps(apply(path, report), sort_keys=True))
        return 0
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
        print(json.dumps({"code": "DUPLICATE_DEFINITION_GUARD_BLOCKED", "raw_values_exposed": False}, sort_keys=True))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
