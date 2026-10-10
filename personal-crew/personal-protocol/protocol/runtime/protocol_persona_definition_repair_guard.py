"""Restore one missing Protocol persona definition after a Buzz card edit.

This is a narrowly scoped companion to the initial ten-definition restore.
It accepts only the current 38-row shape: ten unique stopped Protocol
instances, nine matching definitions, and exactly one missing definition.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import stat
import tempfile
from typing import Any, Mapping


CONFIRMATION = "RESTORE-MISSING-PROTOCOL-DEFINITION"
EXPECTED_CODES = frozenset({
    "PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01",
    "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01",
})
SAFE_CODEX_CONFIG = json.dumps(
    {"approval_policy": "never", "sandbox_mode": "read-only", "mcp_servers": {}, "features": {"memories": False}},
    separators=(",", ":"),
)
PROTOCOL_ROOT = Path(__file__).resolve().parents[1]
NO_TOOLS_COMMAND = str(PROTOCOL_ROOT / "runtime" / "protocol_no_mcp_server.sh")
SAFE_RUNTIME_ID = "protocol-safe-acp-v2"


def _load(path: Path) -> list[dict[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError("managed agent store must be a list of objects")
    return value


def _code(name: Any) -> str | None:
    if not isinstance(name, str) or "[" not in name or not name.endswith("]"):
        return None
    code = name.rsplit("[", 1)[-1][:-1]
    return code if code in EXPECTED_CODES else None


def _instances(rows: list[dict[str, Any]]) -> list[tuple[int, dict[str, Any], str]]:
    return [
        (index, row, code)
        for index, row in enumerate(rows)
        for code in [_code(row.get("name"))]
        if code and isinstance(row.get("persona_id"), str) and row["persona_id"] and row.get("pubkey")
    ]


def inspect_store(path: Path) -> dict[str, Any]:
    rows = _load(path)
    instances = _instances(rows)
    ids = {row.get("persona_id") for _, row, _ in instances}
    definitions = [row for row in rows if row.get("slug") in ids and not row.get("pubkey")]
    present = {row.get("slug") for row in definitions}
    missing = sorted(ids - present)
    duplicate_ids = len(ids) != len(instances)
    valid_instances = all(
        row.get("model") == "gpt-5.6-luna"
        and row.get("start_on_app_launch") is not True
        and row.get("runtime") in {"codex", "protocol-safe-acp", SAFE_RUNTIME_ID}
        for _, row, _ in instances
    )
    exact_shape = (
        len(rows) == 38
        and len(instances) == 10
        and len(definitions) == 9
        and len(missing) == 1
        and not duplicate_ids
        and valid_instances
    )
    return {
        "store_exists": path.is_file(),
        "total_records": len(rows),
        "protocol_instance_records": len(instances),
        "persona_definitions_present": len(definitions),
        "missing_persona_definition_ids": missing,
        "exact_missing_definition_shape": exact_shape,
        "raw_values_exposed": False,
    }


def _definition(instance: Mapping[str, Any], template: Mapping[str, Any]) -> dict[str, Any]:
    row = copy.deepcopy(dict(template))
    display_name = str(instance.get("name", "")).rsplit(" [", 1)[0]
    persona_id = str(instance["persona_id"])
    row.update({
        "pubkey": "",
        "name": display_name,
        "persona_id": None,
        "private_key_nsec": "",
        "auth_tag": None,
        "relay_url": "",
        "acp_command": "buzz-acp",
        "agent_command": "",
        "agent_command_override": None,
        "agent_args": [],
        "mcp_command": NO_TOOLS_COMMAND,
        "model": "gpt-5.6-luna",
        "provider": None,
        "provider_binary_path": None,
        "env_vars": {"CODEX_CONFIG": SAFE_CODEX_CONFIG},
        "start_on_app_launch": False,
        "auto_restart_on_config_change": True,
        "runtime_pid": None,
        "backend": {"type": "local"},
        "backend_agent_id": None,
        "provider_policy_pending": False,
        "respond_to": "owner-only",
        "respond_to_allowlist": [],
        "display_name": display_name,
        "slug": persona_id,
        "runtime": SAFE_RUNTIME_ID,
        "is_builtin": False,
        "is_active": True,
        "shared": False,
        "source_team": None,
        "source_team_persona_slug": None,
        "system_prompt": instance.get("system_prompt") or "",
        "created_at": instance.get("created_at") or "",
        "updated_at": instance.get("updated_at") or "",
    })
    return row


def apply_repair(path: Path, report: Mapping[str, Any]) -> dict[str, Any]:
    if report.get("exact_missing_definition_shape") is not True:
        raise ValueError("managed store is not the exact approved missing-definition shape")
    rows = _load(path)
    instances = _instances(rows)
    ids = {row.get("persona_id") for _, row, _ in instances}
    definitions = [row for row in rows if row.get("slug") in ids and not row.get("pubkey")]
    missing = ids - {row.get("slug") for row in definitions}
    template = next((row for row in definitions if isinstance(row.get("slug"), str)), None)
    instance = next((row for _, row, _ in instances if row.get("persona_id") in missing), None)
    if template is None or instance is None:
        raise ValueError("missing definition repair lacks a safe template or instance")
    backup = path.with_name(path.name + ".pre-missing-persona-definition.bak")
    if backup.exists():
        for suffix in range(2, 100):
            candidate = path.with_name(path.name + f".pre-missing-persona-definition-{suffix}.bak")
            if not candidate.exists():
                backup = candidate
                break
        else:
            raise ValueError("no unused backup path available")
    mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=f".{path.name}.", suffix=".bak", delete=False) as handle:
        handle.write(path.read_bytes())
        handle.flush()
        os.fsync(handle.fileno())
        temporary_backup = Path(handle.name)
    os.chmod(temporary_backup, mode)
    os.replace(temporary_backup, backup)
    output = [_definition(instance, template)] + rows
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False) as handle:
        temporary = Path(handle.name)
        json.dump(output, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temporary, mode)
    os.replace(temporary, path)
    return {"backup_created": True, "created_definitions": 1, "total_records": len(output), "raw_values_exposed": False}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Restore one missing Protocol persona definition")
    parser.add_argument("base", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    args = parser.parse_args(argv)
    path = args.base / "agents" / "managed-agents.json"
    try:
        report = inspect_store(path)
        if not args.apply:
            print(json.dumps(report, sort_keys=True))
            return 0 if report["exact_missing_definition_shape"] else 78
        if args.confirm != CONFIRMATION:
            raise ValueError(f"repair requires --confirm {CONFIRMATION}")
        print(json.dumps(apply_repair(path, report), sort_keys=True))
        return 0
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"code": "MISSING_DEFINITION_REPAIR_BLOCKED", "reason": type(exc).__name__}, sort_keys=True))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
