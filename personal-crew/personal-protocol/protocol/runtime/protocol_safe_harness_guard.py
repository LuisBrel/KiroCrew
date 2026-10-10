"""Guarded assignment of the fixed Protocol child launcher to Buzz personas.

 Buzz does not expose a durable per-agent MCP allow-list. The supported
 ``agent_args`` field is therefore used to invoke the fixed Protocol child
 launcher, while both the runnable rows and their matching key-less persona
 definitions receive the explicit Protocol no-tools MCP command. This guard
 changes only the ten stopped Protocol personas and their definitions and
 never prints credential values.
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


CONFIRMATION = "APPLY-PROTOCOL-SAFE-AGENT-HARNESS"
RUNTIME_ID = "protocol-safe-acp-v2"
PROTOCOL_ROOT = Path(__file__).resolve().parents[1]
SAFE_WRAPPER = str(PROTOCOL_ROOT / "runtime" / "protocol_safe_agent_exec.sh")
NO_TOOLS_COMMAND = str(PROTOCOL_ROOT / "runtime" / "protocol_no_mcp_server.sh")
CODEX_BINARY = "/Applications/ChatGPT.app/Contents/Resources/codex"
SAFE_CODEX_CONFIG = json.dumps(
    {
        "approval_policy": "never",
        "sandbox_mode": "read-only",
        "mcp_servers": {},
        "features": {"memories": False},
    },
    separators=(",", ":"),
)
SAFE_HARNESS_ENV = {
    "CODEX_CONFIG": SAFE_CODEX_CONFIG,
    "BUZZ_ACP_PERMISSION_MODE": "plan",
    "BUZZ_ACP_NO_MEMORY": "true",
}
EXPECTED_CODES = frozenset(
    {"PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01"}
)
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


def _safe_harness_env(code: str) -> dict[str, str]:
    env = dict(SAFE_HARNESS_ENV)
    env["PROTOCOL_AGENT_CODE"] = code
    return env


def inspect_store(path: Path) -> dict[str, Any]:
    rows = _load(path)
    protocol = [
        (index, row, _code(row))
        for index, row in enumerate(rows)
        if _code(row) in EXPECTED_CODES and row.get("persona_id")
    ]
    codes = [code for _, _, code in protocol]
    protocol_ids = {row.get("persona_id"): code for _, row, code in protocol}
    definitions = [
        (index, row, protocol_ids[row.get("slug")])
        for index, row in enumerate(rows)
        if row.get("slug") in protocol_ids
        and not row.get("persona_id")
        and not row.get("pubkey")
    ]
    backing = protocol + definitions
    safe_policy = sum(
        isinstance(row.get("env_vars"), dict)
        and row["env_vars"] == _safe_harness_env(code)
        for _, row, code in backing
    )
    assigned = sum(row.get("agent_args") == [SAFE_WRAPPER] for _, row, _ in backing)
    structural_shape = (
        len(protocol) == 10
        and set(codes) == EXPECTED_CODES
        and len(set(codes)) == 10
        and len(definitions) == 10
        and {code for _, _, code in definitions} == EXPECTED_CODES
        and all(row.get("start_on_app_launch") is not True for _, row, _ in backing)
    )
    exact_shape = (
        structural_shape
        and all(row.get("mcp_command") == NO_TOOLS_COMMAND for _, row, _ in backing)
        and all(row.get("agent_command") == "/bin/sh" for _, row, _ in backing)
        and all(row.get("agent_args") == [SAFE_WRAPPER] for _, row, _ in backing)
        and all(row.get("auto_restart_on_config_change") is not True for _, row, _ in backing)
    )
    return {
        "store_exists": path.is_file(),
        "total_records": len(rows),
        "protocol_persona_records": len(protocol),
        "protocol_definition_records": len(definitions),
        "protocol_backing_records": len(backing),
        "protocol_codes": sorted(codes),
        "protocol_rows_with_no_tools_mcp": sum(row.get("mcp_command") == NO_TOOLS_COMMAND for _, row, _ in backing),
        "protocol_rows_with_safe_policy": safe_policy,
        "protocol_rows_with_safe_wrapper": assigned,
        "all_stopped_and_no_start_on_launch": all(
            row.get("start_on_app_launch") is not True for _, row, _ in backing
        ),
        "structural_shape": structural_shape,
        "exact_shape": exact_shape,
        "raw_values_exposed": False,
    }


def apply(path: Path, report: Mapping[str, Any]) -> dict[str, Any]:
    if report.get("structural_shape") is not True:
        raise ValueError("managed store is not the approved ten-persona Protocol shape")
    rows = _load(path)
    changed = 0
    changed_definitions = 0
    protocol_ids = {
        row.get("persona_id"): code
        for _, row, code in [
            (index, row, _code(row))
            for index, row in enumerate(rows)
            if _code(row) in EXPECTED_CODES and row.get("persona_id")
        ]
        if isinstance(row.get("persona_id"), str) and row.get("persona_id")
    }
    for row in rows:
        code = _code(row)
        if code in EXPECTED_CODES and row.get("persona_id"):
            desired = dict(row)
            desired["runtime"] = RUNTIME_ID
            desired["agent_command"] = "/bin/sh"
            desired["agent_args"] = [SAFE_WRAPPER]
            desired["mcp_command"] = NO_TOOLS_COMMAND
            desired["provider_binary_path"] = CODEX_BINARY
            desired["env_vars"] = _safe_harness_env(code)
            desired["start_on_app_launch"] = False
            desired["runtime_pid"] = None
            desired["last_error"] = None
            desired["last_error_code"] = None
            desired["last_exit_code"] = None
            desired["auto_restart_on_config_change"] = False
            if desired != row:
                row.clear()
                row.update(desired)
                changed += 1
        elif (
            isinstance(row.get("slug"), str)
            and row.get("slug") in protocol_ids
            and not row.get("pubkey")
        ):
            code = protocol_ids[row["slug"]]
            desired = dict(row)
            desired["runtime"] = RUNTIME_ID
            desired["agent_command"] = "/bin/sh"
            desired["agent_args"] = [SAFE_WRAPPER]
            desired["mcp_command"] = NO_TOOLS_COMMAND
            desired["provider_binary_path"] = CODEX_BINARY
            desired["env_vars"] = _safe_harness_env(code)
            desired["start_on_app_launch"] = False
            desired["runtime_pid"] = None
            desired["last_error"] = None
            desired["last_error_code"] = None
            desired["last_exit_code"] = None
            desired["auto_restart_on_config_change"] = False
            if desired != row:
                row.clear()
                row.update(desired)
                changed_definitions += 1

    backup = path.with_name(f"{path.name}.pre-protocol-safe-harness.bak")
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
        "changed_records": changed,
        "changed_definition_records": changed_definitions,
        "safe_wrapper_records": 10,
        "backup_created": backup.exists(),
        "start_on_launch_enabled": False,
        "raw_values_exposed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Guarded Protocol Safe ACP assignment")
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
            raise ValueError(f"safe harness assignment requires --confirm {CONFIRMATION}")
        print(json.dumps(apply(path, report), sort_keys=True))
        return 0
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
        print(json.dumps({"code": "SAFE_HARNESS_GUARD_BLOCKED", "raw_values_exposed": False}, sort_keys=True))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
