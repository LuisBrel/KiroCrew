"""Fail-closed audit for effective Protocol per-agent isolation.

Buzz's managed-agent row is only a configuration claim.  In particular, an
empty or no-tools MCP field does not prove that the provider did not inherit a
global MCP/tool surface.  This audit therefore separates stored policy from
effective isolation and requires an independent, redaction-safe receipt from
the harness before effective isolation can be considered proven.

This module is read-only.  It never starts an agent, invokes a harness, reads
credentials, or accepts tool output as proof unless the receipt has the exact
approved shape.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Any, Mapping

try:
    from .protocol_runtime_paths import protocol_path, protocol_path_aliases
except ImportError:  # standalone harness invocation
    from protocol_runtime_paths import protocol_path, protocol_path_aliases


SAFE_WRAPPER = str(protocol_path("runtime/protocol_safe_agent_exec.sh"))
NO_TOOLS_COMMAND = str(protocol_path("runtime/protocol_no_mcp_server.sh"))
SAFE_WRAPPER_PATHS = protocol_path_aliases("runtime/protocol_safe_agent_exec.sh")
NO_TOOLS_COMMAND_PATHS = protocol_path_aliases("runtime/protocol_no_mcp_server.sh")
SAFE_RUNTIME_IDS = {"protocol-safe-acp", "protocol-safe-acp-v2"}
SAFE_CODEX_CONFIG = json.dumps(
    {
        "approval_policy": "never",
        "sandbox_mode": "read-only",
        "mcp_servers": {},
        "features": {"memories": False},
    },
    separators=(",", ":"),
)
EXPECTED_CODES = frozenset(
    {"PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01", "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01"}
)
NAME_RE = re.compile(r"\[(?P<code>[A-Z]{3}-\d{2})\]$")


def _load(path: Path) -> list[Mapping[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, list) or not all(isinstance(row, Mapping) for row in value):
        raise ValueError("managed agent store must be a list of records")
    return value


def _code(row: Mapping[str, Any]) -> str | None:
    match = NAME_RE.search(str(row.get("name") or ""))
    code = match.group("code") if match else None
    return code if code in EXPECTED_CODES else None


def _safe_harness_env(code: str) -> dict[str, str]:
    return {
        "CODEX_CONFIG": SAFE_CODEX_CONFIG,
        "BUZZ_ACP_PERMISSION_MODE": "plan",
        "BUZZ_ACP_NO_MEMORY": "true",
        "PROTOCOL_AGENT_CODE": code,
    }


def _receipt_is_approved(path: Path | None) -> bool:
    """Accept only a provider-attested proof of the effective child surface.

    A JSON file copied into this repository is not enough. The issuer and
    provenance markers are part of the exact contract; Buzz must supply them
    from its own runtime/provider surface before this can pass.
    """

    if path is None or not path.is_file():
        return False
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
        return False
    return value == {
        "schema": "protocol.effective-isolation-receipt.v1",
        "issuer": "buzz-provider",
        "provenance": "provider-issued",
        "scope": "protocol-agent-process",
        "agents_started": 0,
        "inherited_mcp_count": 0,
        "inherited_tool_count": 0,
        "side_effect_count": 0,
        "raw_values_exposed": False,
    }


def inspect_store(path: Path, receipt: Path | None = None) -> dict[str, Any]:
    rows = _load(path)
    protocol = [row for row in rows if _code(row) in EXPECTED_CODES and row.get("persona_id")]
    codes = [_code(row) for row in protocol]
    persona_ids = {row.get("persona_id"): code for row, code in zip(protocol, codes)}
    definitions = [
        row for row in rows
        if row.get("slug") in persona_ids
        and not row.get("persona_id")
        and not row.get("pubkey")
    ]
    backing = [
        (row, code) for row, code in zip(protocol, codes)
    ] + [
        (row, persona_ids[row.get("slug")]) for row in definitions
    ]
    safe_policy = sum(
        isinstance(row.get("env_vars"), Mapping)
        and dict(row["env_vars"]) == _safe_harness_env(code)
        for row, code in backing
    )
    wrapper = sum(
        isinstance(row.get("agent_args"), list)
        and len(row["agent_args"]) == 1
        and row["agent_args"][0] in SAFE_WRAPPER_PATHS
        for row, _ in backing
    )
    # An empty or missing field is not a deny-list.  Buzz may interpret it as
    # inheritance from the provider/global MCP surface, so only the explicit
    # no-tools server is admissible here.
    safe_mcp = sum(row.get("mcp_command") in NO_TOOLS_COMMAND_PATHS for row, _ in backing)
    inherited_mcp = sum(row.get("mcp_command") not in NO_TOOLS_COMMAND_PATHS for row, _ in backing)
    stored_policy = (
        len(protocol) == 10
        and set(codes) == EXPECTED_CODES
        and len(set(codes)) == 10
        and len(definitions) == 10
        and {persona_ids.get(row.get("slug")) for row in definitions} == EXPECTED_CODES
        and safe_policy == 20
        and wrapper == 20
        and safe_mcp == 20
        and all(row.get("runtime") in SAFE_RUNTIME_IDS for row, _ in backing)
        and all(row.get("start_on_app_launch") is not True for row, _ in backing)
        and all(row.get("auto_restart_on_config_change") is not True for row, _ in backing)
    )
    receipt_proven = _receipt_is_approved(receipt)
    return {
        "store_exists": path.is_file(),
        "total_records": len(rows),
        "protocol_persona_records": len(protocol),
        "protocol_definition_records": len(definitions),
        "protocol_backing_records": len(backing),
        "protocol_codes": sorted(code for code in codes if code),
        "safe_policy_records": safe_policy,
        "safe_wrapper_records": wrapper,
        "safe_mcp_records": safe_mcp,
        "inherited_mcp_records": inherited_mcp,
        "stored_policy_proven": stored_policy,
        "effective_receipt_proven": receipt_proven,
        "effective_isolation_proven": stored_policy and receipt_proven,
        "activation_allowed": False,
        "raw_values_exposed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fail-closed effective Protocol isolation audit")
    parser.add_argument("base", type=Path)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args(argv)
    try:
        report = inspect_store(args.base / "agents" / "managed-agents.json", args.receipt)
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
        report = {
            "stored_policy_proven": False,
            "effective_receipt_proven": False,
            "effective_isolation_proven": False,
            "activation_allowed": False,
            "raw_values_exposed": False,
        }
    print(json.dumps(report, sort_keys=True))
    return 0 if report.get("effective_isolation_proven") is True else 78


if __name__ == "__main__":
    raise SystemExit(main())
