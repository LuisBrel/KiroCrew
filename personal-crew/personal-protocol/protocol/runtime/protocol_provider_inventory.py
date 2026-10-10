"""Redaction-safe audit of Buzz's managed agent inventory.

The provider may render one agent card while retaining multiple backing rows.
That ambiguity is unsafe at activation time because a stale row can carry a
different MCP command, identity, or harness. This module reports counts and
boolean properties only; it never returns keys, tokens, public keys, persona
IDs, prompts, or other record contents.
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
from typing import Any, Mapping

try:
    from .protocol_runtime_paths import protocol_path, protocol_path_aliases
except ImportError:  # standalone harness invocation
    from protocol_runtime_paths import protocol_path, protocol_path_aliases


PROTOCOL_NAME = re.compile(r"\[[A-Z]{3}-\d{2}\]$")
SAFE_NO_TOOLS_MCP_COMMAND = str(protocol_path("runtime/protocol_no_mcp_server.sh"))
SAFE_NO_TOOLS_MCP_COMMANDS = protocol_path_aliases("runtime/protocol_no_mcp_server.sh")
SAFE_RUNTIME_IDS = {"protocol-safe-acp", "protocol-safe-acp-v2"}
EXPECTED_CODES = frozenset({
    "PPL-01", "ADM-01", "SOC-01", "HLT-01", "LRN-01",
    "RES-01", "FIN-01", "MEM-01", "SAF-01", "SYS-01",
})


def _rows(value: Any) -> list[Mapping[str, Any]]:
    if isinstance(value, list):
        return [row for row in value if isinstance(row, Mapping)]
    if isinstance(value, Mapping):
        rows = value.get("agents", value.get("records", []))
        if isinstance(rows, Mapping):
            rows = list(rows.values())
        if isinstance(rows, list):
            return [row for row in rows if isinstance(row, Mapping)]
    raise ValueError("managed agent store must contain a list of records")


def audit_managed_agent_inventory(path: Path) -> dict[str, Any]:
    """Return provider inventory facts without exposing record contents."""

    document = json.loads(path.read_text(encoding="utf-8"))
    rows = _rows(document)
    protocol = [
        row for row in rows
        if isinstance(row.get("name"), str)
        and PROTOCOL_NAME.search(row["name"])
        and isinstance(row.get("persona_id"), str)
        and bool(row["persona_id"])
    ]
    names = Counter(row["name"] for row in protocol)
    duplicate_names = {
        name: count for name, count in sorted(names.items()) if count > 1
    }
    protocol_persona_rows = sum(
        isinstance(row.get("persona_id"), str) and bool(row["persona_id"])
        for row in protocol
    )
    protocol_mcp_rows = sum(
        isinstance(row.get("mcp_command"), str) and bool(row["mcp_command"])
        for row in protocol
    )
    safe_no_tools_rows = sum(
        row.get("mcp_command") in SAFE_NO_TOOLS_MCP_COMMANDS
        for row in protocol
    )
    protocol_start_on_launch = sum(row.get("start_on_app_launch") is True for row in protocol)

    # Buzz keeps one key-less persona-definition row plus one community-backed
    # instance row for each persona. The UI can collapse these into one card,
    # so checking only display-name duplication misses a mismatched definition
    # that can carry different runtime policy. Treat the pair as one explicit
    # backing shape and report it without exposing identifiers.
    instance_by_persona = {
        row.get("persona_id"): row
        for row in protocol
        if isinstance(row.get("persona_id"), str) and bool(row["persona_id"])
    }
    definition_rows = [
        row for row in rows
        if row.get("runtime") in SAFE_RUNTIME_IDS
        and isinstance(row.get("slug"), str)
        and bool(row["slug"])
        and not row.get("persona_id")
        and not row.get("pubkey")
    ]
    definition_slugs = [row["slug"] for row in definition_rows]
    definitions_by_slug = Counter(definition_slugs)
    definition_duplicate_slugs = {
        slug: count for slug, count in sorted(definitions_by_slug.items()) if count > 1
    }
    matched_definition_rows = [
        row for row in definition_rows if row.get("slug") in instance_by_persona
    ]
    backing_shape_required = any(row.get("runtime") in SAFE_RUNTIME_IDS for row in rows)
    backing_shape_proven = (
        not backing_shape_required
        or (
            len(protocol) == 10
            and len(instance_by_persona) == 10
            and {row["name"][-7:-1] for row in protocol} == EXPECTED_CODES
            and len(definition_rows) == 10
            and len(matched_definition_rows) == 10
            and len(definition_slugs) == len(set(definition_slugs))
            and not definition_duplicate_slugs
            and all(row.get("mcp_command") in SAFE_NO_TOOLS_MCP_COMMANDS for row in definition_rows)
        )
    )
    protocol_definition_safe_mcp_rows = sum(
        row.get("mcp_command") in SAFE_NO_TOOLS_MCP_COMMANDS
        for row in definition_rows
    )
    return {
        "store_exists": True,
        "total_records": len(rows),
        "protocol_records": len(protocol),
        "protocol_display_name_counts": dict(sorted(names.items())),
        "duplicate_protocol_display_names": duplicate_names,
        "protocol_rows_with_persona_id": protocol_persona_rows,
        "protocol_rows_without_persona_id": len(protocol) - protocol_persona_rows,
        "protocol_rows_with_mcp_command": protocol_mcp_rows,
        "protocol_rows_with_safe_no_tools_mcp_command": safe_no_tools_rows,
        "protocol_rows_start_on_launch": protocol_start_on_launch,
        "protocol_instance_records": len(protocol),
        "protocol_definition_records": len(definition_rows),
        "protocol_backing_rows": len(protocol) + len(definition_rows),
        "protocol_definition_rows_with_safe_no_tools_mcp_command": protocol_definition_safe_mcp_rows,
        "protocol_definition_duplicate_slugs": definition_duplicate_slugs,
        "protocol_backing_shape_proven": backing_shape_proven,
        "record_deduplication_proven": not duplicate_names and not definition_duplicate_slugs and backing_shape_proven,
        "admissible_for_activation": (
            not duplicate_names
            and not definition_duplicate_slugs
            and protocol_start_on_launch == 0
            and protocol_persona_rows == len(protocol)
            and safe_no_tools_rows == len(protocol)
            and backing_shape_proven
        ),
        "raw_values_exposed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Redaction-safe Buzz managed-agent inventory audit")
    parser.add_argument("base", type=Path)
    args = parser.parse_args(argv)
    try:
        result = audit_managed_agent_inventory(args.base / "agents" / "managed-agents.json")
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError):
        result = {
            "store_exists": False,
            "record_deduplication_proven": False,
            "admissible_for_activation": False,
            "raw_values_exposed": False,
        }
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get("admissible_for_activation") is True else 78


if __name__ == "__main__":
    raise SystemExit(main())
