"""Restore the Atlas key-less persona definition required by Buzz's UI.

The runnable Atlas persona and the Buzz definition are distinct records. This
guard restores only the missing definition, normalizing its display name so it
does not become a duplicate Protocol agent in inventory reports.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
from typing import Any


CONFIRMATION = "RESTORE-PROTOCOL-ATLAS-DEFINITION"
ATLAS_CODE = "RES-01"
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


def inspect_store(path: Path) -> dict[str, Any]:
    rows = _load(path)
    instance = next(
        (row for row in rows if row.get("persona_id") and str(row.get("name", "")).endswith(f"[{ATLAS_CODE}]")),
        None,
    )
    definitions = [row for row in rows if row.get("slug") == (instance or {}).get("persona_id")]
    missing = instance is not None and not definitions
    return {
        "store_exists": path.is_file(),
        "total_records": len(rows),
        "atlas_instance_present": instance is not None,
        "atlas_definition_count": len(definitions),
        "missing_atlas_definition": missing,
        "raw_values_exposed": False,
    }


def _definition(instance: dict[str, Any], template: dict[str, Any]) -> dict[str, Any]:
    row = copy.deepcopy(template)
    name = str(instance.get("name", "")).rsplit(" [", 1)[0]
    row.update(
        {
            "pubkey": "",
            "name": name,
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
            "display_name": name,
            "slug": str(instance["persona_id"]),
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


def apply(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    if report.get("missing_atlas_definition") is not True:
        raise ValueError("Atlas definition is not uniquely missing")
    rows = _load(path)
    instance = next(row for row in rows if row.get("persona_id") and str(row.get("name", "")).endswith(f"[{ATLAS_CODE}]"))
    template = next((row for row in rows if row.get("slug")), None)
    if template is None:
        raise ValueError("no Buzz persona definition template exists")
    definition = _definition(instance, template)
    backup = path.with_name(f"{path.name}.pre-protocol-atlas-definition.bak")
    if not backup.exists():
        shutil.copy2(path, backup)
        os.chmod(backup, stat.S_IMODE(path.stat().st_mode))
    output = [definition, *rows]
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
    return {"created_definitions": 1, "total_records": len(output), "backup_created": backup.exists(), "raw_values_exposed": False}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Restore the missing Protocol Atlas definition")
    parser.add_argument("base", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    args = parser.parse_args(argv)
    path = args.base / "agents" / "managed-agents.json"
    try:
        report = inspect_store(path)
        if not args.apply:
            print(json.dumps(report, sort_keys=True))
            return 0 if report["missing_atlas_definition"] else 78
        if args.confirm != CONFIRMATION:
            raise ValueError(f"definition restoration requires --confirm {CONFIRMATION}")
        print(json.dumps(apply(path, report), sort_keys=True))
        return 0
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
        print(json.dumps({"code": "ATLAS_DEFINITION_GUARD_BLOCKED", "raw_values_exposed": False}, sort_keys=True))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
