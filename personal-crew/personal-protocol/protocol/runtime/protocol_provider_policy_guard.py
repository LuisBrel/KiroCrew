"""Guarded application of the fixed, non-secret Protocol Codex policy.

The policy is stored in Buzz's supported per-agent ``env_vars`` field. It does
not create a harness reference or alter unrelated provider fields. The value
contains no credentials: read-only mode, never approve, no MCP servers, and no
memories.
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


CONFIRMATION = "APPLY-PROTOCOL-CODEX-POLICY"
PROTOCOL_NAME = re.compile(r"\[[A-Z]{3}-\d{2}\]$")
EXPECTED_CODES = frozenset({
    "PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01",
    "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01",
})
SAFE_CODEX_CONFIG = json.dumps(
    {
        "approval_policy": "never",
        "sandbox_mode": "read-only",
        "mcp_servers": {},
        "features": {"memories": False},
    },
    separators=(",", ":"),
)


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
    # A coded keyless row is a persona definition, not a second runnable
    # agent. Only persona-backed rows receive the runnable policy check.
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
        # Current Buzz inventory contains ten stopped Protocol instances and
        # twenty-nine unrelated records. Keep unrelated rows out of the
        # mutation while validating the complete live inventory shape.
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
        "protocol_rows_with_safe_policy": sum(
            isinstance(row.get("env_vars"), dict)
            and row["env_vars"].get("CODEX_CONFIG") == SAFE_CODEX_CONFIG
            for _, row, _ in persona_backed
        ),
        "exact_policy_shape": exact_shape,
        "raw_values_exposed": False,
    }


def apply_policy(path: Path, report: Mapping[str, Any]) -> dict[str, Any]:
    if report.get("exact_policy_shape") is not True:
        raise ValueError("provider inventory is not the exact approved policy shape")
    rows = _load(path)
    changed = 0
    kept: list[dict[str, Any]] = []
    for row in rows:
        if _code(row) in EXPECTED_CODES and isinstance(row.get("persona_id"), str) and row["persona_id"]:
            env_vars = dict(row.get("env_vars") or {})
            if env_vars.get("CODEX_CONFIG") != SAFE_CODEX_CONFIG:
                env_vars["CODEX_CONFIG"] = SAFE_CODEX_CONFIG
                row = dict(row)
                row["env_vars"] = env_vars
                changed += 1
        kept.append(row)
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
    return {"changed_records": changed, "policy_records": 10, "raw_values_exposed": False}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Guarded Protocol Codex policy application")
    parser.add_argument("base", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    args = parser.parse_args(argv)
    path = args.base / "agents" / "managed-agents.json"
    try:
        report = inspect_store(path)
        if not args.apply:
            print(json.dumps(report, sort_keys=True))
            return 0 if report["exact_policy_shape"] else 78
        if args.confirm != CONFIRMATION:
            raise ValueError(f"policy application requires --confirm {CONFIRMATION}")
        print(json.dumps(apply_policy(path, report), sort_keys=True))
        return 0
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
        print(json.dumps({"code": "PROVIDER_POLICY_GUARD_BLOCKED", "raw_values_exposed": False}, sort_keys=True))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
