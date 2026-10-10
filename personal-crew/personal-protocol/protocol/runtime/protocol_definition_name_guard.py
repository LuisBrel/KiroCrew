"""Guarded repair for visible codes on Protocol persona definitions.

Buzz keeps the user-visible card name on the key-less persona-definition row,
while the community-backed instance already carries the Protocol code. This
guard synchronizes those two names for exactly the ten stopped Protocol
personas. It never reads, prints, or changes credential material.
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
from typing import Any


CONFIRMATION = "APPLY-PROTOCOL-DEFINITION-CODES"
EXPECTED_CODES = frozenset({
    "PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01",
    "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01",
})
NAME_RE = re.compile(r"^(?P<base>.+) \[(?P<code>[A-Z]{3}-\d{2})\]$")


def _load(path: Path) -> list[dict[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError("managed agent store must be a list of objects")
    return value


def _instances(rows: list[dict[str, Any]]) -> dict[str, tuple[str, str]]:
    result: dict[str, tuple[str, str]] = {}
    for row in rows:
        name = row.get("name")
        persona_id = row.get("persona_id")
        match = NAME_RE.fullmatch(name) if isinstance(name, str) else None
        if match and isinstance(persona_id, str) and persona_id:
            code = match.group("code")
            if code in EXPECTED_CODES:
                if persona_id in result:
                    raise ValueError("duplicate Protocol persona instance")
                result[persona_id] = (match.group("base"), code)
    return result


def inspect_store(path: Path) -> dict[str, Any]:
    rows = _load(path)
    instances = _instances(rows)
    definitions = [
        row for row in rows
        if isinstance(row.get("slug"), str)
        and row.get("slug") in instances
        and not row.get("pubkey")
        and not row.get("persona_id")
    ]
    coded = 0
    exact = len(instances) == 10 and set(code for _, code in instances.values()) == EXPECTED_CODES
    for row in definitions:
        base, code = instances[row["slug"]]
        expected = f"{base} [{code}]"
        if row.get("name") == expected and row.get("display_name") == expected:
            coded += 1
    exact_shape = (
        exact
        and len(definitions) == 10
        and len({row["slug"] for row in definitions}) == 10
        and all(row.get("start_on_app_launch") is not True for row in definitions)
    )
    return {
        "store_exists": path.is_file(),
        "protocol_instance_records": len(instances),
        "protocol_definition_records": len(definitions),
        "definition_rows_with_visible_code": coded,
        "exact_shape": exact_shape,
        "already_repaired": exact_shape and coded == 10,
        "raw_values_exposed": False,
    }


def apply(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    if report.get("exact_shape") is not True:
        raise ValueError("managed store is not the exact ten-persona Protocol shape")
    rows = _load(path)
    instances = _instances(rows)
    changed = 0
    for row in rows:
        slug = row.get("slug")
        if slug not in instances or row.get("pubkey") or row.get("persona_id"):
            continue
        base, code = instances[slug]
        expected = f"{base} [{code}]"
        if row.get("name") != expected or row.get("display_name") != expected:
            row["name"] = expected
            row["display_name"] = expected
            changed += 1

    backup = path.with_name(f"{path.name}.pre-protocol-definition-codes.bak")
    if not backup.exists():
        shutil.copy2(path, backup)
        os.chmod(backup, stat.S_IMODE(path.stat().st_mode))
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
    return {
        "changed_definition_records": changed,
        "backup_created": backup.exists(),
        "raw_values_exposed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Guard visible Protocol definition codes")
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
            raise ValueError(f"definition code repair requires --confirm {CONFIRMATION}")
        print(json.dumps(apply(path, report), sort_keys=True))
        return 0
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
        print(json.dumps({"code": "PROTOCOL_DEFINITION_NAME_GUARD_BLOCKED", "raw_values_exposed": False}, sort_keys=True))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
