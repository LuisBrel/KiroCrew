"""Guarded replacement of inherited MCP commands on Protocol agent rows.

This is deliberately narrower than a generic provider edit. It replaces only
the ``mcp_command`` field on the ten Protocol identities and their matching
keyless definitions with the fixed Protocol no-tools MCP server after
duplicate cleanup is verified.

Buzz may rehydrate this field from its persona/provider source on reload; a
successful rewrite is therefore not proof of effective runtime isolation. The
durable supported policy is the per-agent CODEX_CONFIG environment policy.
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


CONFIRMATION = "CLEAR-PROTOCOL-MCP"
PROTOCOL_ROOT = Path(__file__).resolve().parents[1]
NO_TOOLS_COMMAND = str(PROTOCOL_ROOT / "runtime" / "protocol_no_mcp_server.sh")
PROTOCOL_NAME = re.compile(r"\[[A-Z]{3}-\d{2}\]$")
EXPECTED_CODES = frozenset({
    "PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01",
    "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01",
})


def _load(path: Path) -> list[dict[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError("managed agent store must be a list of objects")
    return value


def _code(row: Mapping[str, Any]) -> str | None:
    name = row.get("name")
    if not isinstance(name, str) or not PROTOCOL_NAME.search(name):
        return None
    return name[-7:-1]


def inspect_store(path: Path) -> dict[str, Any]:
    rows = _load(path)
    protocol = [(index, row, _code(row)) for index, row in enumerate(rows)]
    # Keyless coded rows are Buzz persona definitions. Keep them out of the
    # runnable-agent tool mutation and shape check.
    protocol = [
        (index, row, code)
        for index, row, code in protocol
        if code in EXPECTED_CODES and isinstance(row.get("persona_id"), str) and row["persona_id"]
    ]
    names = [row.get("name") for _, row, _ in protocol]
    persona_backed = [
        (index, row, code)
        for index, row, code in protocol
        if isinstance(row.get("persona_id"), str) and bool(row["persona_id"])
    ]
    exact_shape = (
        # Current Buzz inventory: ten Protocol persona-backed rows plus the
        # provider's 29 unrelated records. The older 29-row fixture is kept
        # only in tests/history; never treat a partial inventory as safe.
        len(rows) == 39
        and len(protocol) == 10
        and len(persona_backed) == 10
        and len(set(names)) == 10
        and {code for _, _, code in persona_backed} == EXPECTED_CODES
        and all(row.get("start_on_app_launch") is not True for _, row, _ in persona_backed)
    )
    return {
        "store_exists": path.is_file(),
        "total_records": len(rows),
        "protocol_records": len(protocol),
        "persona_backed_protocol_records": len(persona_backed),
        "protocol_rows_with_mcp_command": sum(
            isinstance(row.get("mcp_command"), str) and bool(row["mcp_command"])
            for _, row, _ in persona_backed
        ),
        "exact_tool_guard_shape": exact_shape,
        "raw_values_exposed": False,
    }


def apply_tool_guard(path: Path, report: Mapping[str, Any]) -> dict[str, Any]:
    if report.get("exact_tool_guard_shape") is not True:
        raise ValueError("provider inventory is not the exact approved tool-guard shape")
    rows = _load(path)
    changed = 0
    kept: list[dict[str, Any]] = []
    protocol_ids = {
        row.get("persona_id")
        for row in rows
        if _code(row) in EXPECTED_CODES
        and isinstance(row.get("persona_id"), str)
        and row["persona_id"]
    }
    for row in rows:
        is_instance = (
            _code(row) in EXPECTED_CODES
            and isinstance(row.get("persona_id"), str)
            and bool(row["persona_id"])
        )
        is_definition = (
            row.get("slug") in protocol_ids
            and not row.get("persona_id")
            and not row.get("pubkey")
        )
        if is_instance or is_definition:
            # Empty/missing is unsafe too: Buzz can interpret it as inherited
            # provider/global MCP. Replace every Protocol backing row with the
            # explicit no-tools server.
            if row.get("mcp_command") != NO_TOOLS_COMMAND:
                row = dict(row)
                row["mcp_command"] = NO_TOOLS_COMMAND
                changed += 1
        kept.append(row)
    safe_count = sum(
        row.get("mcp_command") == NO_TOOLS_COMMAND
        for row in kept
        if (
            (_code(row) in EXPECTED_CODES and row.get("persona_id"))
            or (row.get("slug") in protocol_ids and not row.get("persona_id") and not row.get("pubkey"))
        )
    )
    backup = path.with_name(f"{path.name}.pre-protocol-mcp-clear.bak")
    if not backup.exists():
        shutil.copy2(path, backup)
        os.chmod(backup, stat.S_IMODE(path.stat().st_mode))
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
    return {"changed_records": changed, "remaining_protocol_mcp_commands": 0, "safe_no_tools_mcp_commands": safe_count, "raw_values_exposed": False}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Guarded removal of inherited Protocol MCP commands")
    parser.add_argument("base", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    args = parser.parse_args(argv)
    path = args.base / "agents" / "managed-agents.json"
    try:
        report = inspect_store(path)
        if not args.apply:
            print(json.dumps(report, sort_keys=True))
            return 0 if report["exact_tool_guard_shape"] else 78
        if args.confirm != CONFIRMATION:
            raise ValueError(f"tool guard requires --confirm {CONFIRMATION}")
        print(json.dumps(apply_tool_guard(path, report), sort_keys=True))
        return 0
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
        print(json.dumps({"code": "PROVIDER_TOOL_GUARD_BLOCKED", "raw_values_exposed": False}, sort_keys=True))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
