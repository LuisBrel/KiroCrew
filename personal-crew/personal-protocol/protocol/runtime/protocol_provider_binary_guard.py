"""Guarded binding of the Protocol Codex CLI binary in Buzz.

Buzz keeps the ACP adapter command and the vendor CLI path as separate
configuration fields.  The ten Protocol records already use ``codex-acp``;
this guard fills only the existing ``provider_binary_path`` field so Buzz can
resolve the Codex provider without changing global defaults or other agents.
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

try:
    from .protocol_runtime_paths import protocol_path, protocol_path_aliases
except ImportError:  # standalone harness invocation
    from protocol_runtime_paths import protocol_path, protocol_path_aliases


CONFIRMATION = "APPLY-PROTOCOL-CODEX-BINARY"
CODEX_BINARY_PATH = "/Applications/ChatGPT.app/Contents/Resources/codex"
SAFE_WRAPPER = str(protocol_path("runtime/protocol_safe_agent_exec.sh"))
SAFE_WRAPPER_PATHS = protocol_path_aliases("runtime/protocol_safe_agent_exec.sh")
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
    protocol = [
        (index, row, _code(row))
        for index, row in enumerate(rows)
        if _code(row) in EXPECTED_CODES
        and isinstance(row.get("persona_id"), str)
        and row["persona_id"]
    ]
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
        and len({row.get("name") for _, row, _ in protocol}) == 10
        and {code for _, _, code in persona_backed} == EXPECTED_CODES
        and all(row.get("runtime") == "protocol-safe-acp-v2" for _, row, _ in persona_backed)
        and all(row.get("agent_command") == "/bin/sh" for _, row, _ in persona_backed)
        and all(
            isinstance(row.get("agent_args"), list)
            and len(row["agent_args"]) == 1
            and row["agent_args"][0] in SAFE_WRAPPER_PATHS
            for _, row, _ in persona_backed
        )
        and all(row.get("model") == "gpt-5.6-luna" for _, row, _ in persona_backed)
        and all(row.get("start_on_app_launch") is not True for _, row, _ in persona_backed)
    )
    return {
        "store_exists": path.is_file(),
        "total_records": len(rows),
        "protocol_records": len(protocol),
        "persona_backed_protocol_records": len(persona_backed),
        "protocol_rows_with_codex_binary": sum(
            row.get("provider_binary_path") == CODEX_BINARY_PATH
            for _, row, _ in persona_backed
        ),
        "codex_binary_present": Path(CODEX_BINARY_PATH).is_file(),
        "exact_binary_shape": exact_shape,
        "raw_values_exposed": False,
    }


def apply_binary_path(path: Path, report: Mapping[str, Any]) -> dict[str, Any]:
    if report.get("exact_binary_shape") is not True:
        raise ValueError("provider inventory is not the exact approved binary shape")
    if Path(CODEX_BINARY_PATH).is_file() is not True:
        raise ValueError("installed Codex CLI binary is not present")

    rows = _load(path)
    changed = 0
    kept: list[dict[str, Any]] = []
    for row in rows:
        if _code(row) in EXPECTED_CODES and isinstance(row.get("persona_id"), str) and row["persona_id"]:
            if row.get("provider_binary_path") != CODEX_BINARY_PATH:
                row = dict(row)
                row["provider_binary_path"] = CODEX_BINARY_PATH
                changed += 1
        kept.append(row)

    backup = path.with_name(f"{path.name}.pre-codex-binary-path.bak")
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
    return {
        "changed_records": changed,
        "binary_records": 10,
        "backup_created": backup.exists(),
        "raw_values_exposed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Guarded Protocol Codex binary binding")
    parser.add_argument("base", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    args = parser.parse_args(argv)
    path = args.base / "agents" / "managed-agents.json"
    try:
        report = inspect_store(path)
        if not args.apply:
            print(json.dumps(report, sort_keys=True))
            return 0 if report["exact_binary_shape"] else 78
        if args.confirm != CONFIRMATION:
            raise ValueError(f"binary binding requires --confirm {CONFIRMATION}")
        print(json.dumps(apply_binary_path(path, report), sort_keys=True))
        return 0
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
        print(json.dumps({"code": "PROVIDER_BINARY_GUARD_BLOCKED", "raw_values_exposed": False}, sort_keys=True))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
