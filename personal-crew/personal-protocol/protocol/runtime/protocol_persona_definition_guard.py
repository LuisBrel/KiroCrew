"""Restore the ten missing Buzz persona definition records for Protocol.

Buzz stores one key-less persona definition (``slug`` set, empty ``pubkey``)
and one runnable instance (``persona_id`` pointing to that slug).  The
Protocol instances survived a prior cleanup, but their definitions did not.
This guard reconstructs only those definitions from the existing, stopped
Protocol instances and leaves every other managed record unchanged.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import stat
import shutil
import tempfile
from typing import Any, Mapping


CONFIRMATION = "RESTORE-PROTOCOL-PERSONA-DEFINITIONS"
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
PROTOCOL_ROOT = Path(__file__).resolve().parents[1]
NO_TOOLS_COMMAND = str(PROTOCOL_ROOT / "runtime" / "protocol_no_mcp_server.sh")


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
    result = []
    for index, row in enumerate(rows):
        code = _code(row.get("name"))
        if code and row.get("persona_id") and row.get("pubkey"):
            result.append((index, row, code))
    return result


def inspect_store(path: Path) -> dict[str, Any]:
    rows = _load(path)
    instances = _instances(rows)
    persona_ids = {row.get("persona_id") for _, row, _ in instances}
    definitions = [row for row in rows if row.get("slug") in persona_ids]
    exact_shape = (
        len(rows) == 29
        and len(instances) == 10
        and len({code for _, _, code in instances}) == 10
        and len(persona_ids) == 10
        and not definitions
        and all(row.get("runtime") == "codex" for _, row, _ in instances)
        and all(row.get("model") == "gpt-5.6-luna" for _, row, _ in instances)
        and all(row.get("start_on_app_launch") is not True for _, row, _ in instances)
        and all(
            isinstance(row.get("env_vars"), dict)
            and row["env_vars"].get("CODEX_CONFIG") == SAFE_CODEX_CONFIG
            for _, row, _ in instances
        )
    )
    return {
        "store_exists": path.is_file(),
        "total_records": len(rows),
        "protocol_instance_records": len(instances),
        "missing_persona_definitions": len(persona_ids - {row.get("slug") for row in rows}),
        "persona_definitions_present": len(definitions),
        "exact_persona_shape": exact_shape,
        "raw_values_exposed": False,
    }


def _definition_from_instance(instance: Mapping[str, Any], template: Mapping[str, Any]) -> dict[str, Any]:
    row = copy.deepcopy(dict(template))
    display_name = str(instance.get("name", "")).rsplit(" [", 1)[0]
    persona_id = str(instance["persona_id"])
    row.update(
        {
            "pubkey": "",
            "name": display_name,
            "persona_id": None,
            "private_key_nsec": "",
            "auth_tag": None,
            "relay_url": "",
            "avatar_url": instance.get("avatar_url"),
            "acp_command": "buzz-acp",
            "agent_command": "",
            "agent_command_override": None,
            "agent_args": [],
            "mcp_command": NO_TOOLS_COMMAND,
            "model": "gpt-5.6-luna",
            "provider": None,
            "provider_binary_path": None,
            "persona_source_version": None,
            "env_vars": {"CODEX_CONFIG": SAFE_CODEX_CONFIG},
            "start_on_app_launch": False,
            "auto_restart_on_config_change": True,
            "runtime_pid": None,
            "backend": {"type": "local"},
            "backend_agent_id": None,
            "provider_policy_pending": False,
            "respond_to": "owner-only",
            "respond_to_allowlist": [],
            "parallelism": instance.get("definition_parallelism") or instance.get("parallelism") or 10,
            "display_name": display_name,
            "slug": persona_id,
            "runtime": "codex",
            "is_builtin": False,
            "is_active": True,
            "shared": False,
            "source_team": None,
            "source_team_persona_slug": None,
            "system_prompt": instance.get("system_prompt") or "",
            "created_at": instance.get("created_at") or "",
            "updated_at": instance.get("updated_at") or "",
        }
    )
    return row


def apply_persona_definitions(path: Path, report: Mapping[str, Any]) -> dict[str, Any]:
    if report.get("exact_persona_shape") is not True:
        raise ValueError("provider inventory is not the exact approved persona shape")
    rows = _load(path)
    instances = _instances(rows)
    template = next((row for row in rows if isinstance(row.get("slug"), str)), None)
    if template is None:
        raise ValueError("no existing Buzz persona definition template found")

    definitions = [_definition_from_instance(row, template) for _, row, _ in instances]
    output = definitions + rows
    backup = path.with_name(f"{path.name}.pre-protocol-persona-definitions.bak")
    if not backup.exists():
        shutil.copy2(path, backup)
        os.chmod(backup, stat.S_IMODE(path.stat().st_mode))

    mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as handle:
        temporary = Path(handle.name)
        json.dump(output, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temporary, mode)
    os.replace(temporary, path)
    return {
        "created_definitions": len(definitions),
        "total_records": len(output),
        "backup_created": backup.exists(),
        "raw_values_exposed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Restore Protocol persona definitions")
    parser.add_argument("base", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    args = parser.parse_args(argv)
    path = args.base / "agents" / "managed-agents.json"
    try:
        report = inspect_store(path)
        if not args.apply:
            print(json.dumps(report, sort_keys=True))
            return 0 if report["exact_persona_shape"] else 78
        if args.confirm != CONFIRMATION:
            raise ValueError(f"persona restoration requires --confirm {CONFIRMATION}")
        print(json.dumps(apply_persona_definitions(path, report), sort_keys=True))
        return 0
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
        print(json.dumps({"code": "PERSONA_DEFINITION_GUARD_BLOCKED", "raw_values_exposed": False}, sort_keys=True))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
