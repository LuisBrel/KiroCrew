"""Reject registration of the retired Protocol MCP-dependent harness.

This compatibility entrypoint performs no file, provider, or credential effects.
It must not emit an empty MCP field that a host could interpret as inheritance.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "runtime" / "protocol_safe_harness.json"
REASON = "required_protocol_mcp_transport_retired"


def render(output: Path, *, template: Path = TEMPLATE) -> dict[str, Any]:
    raise ValueError(REASON)


def main(argv: list[str] | None = None) -> int:
    print(json.dumps({"status": "blocked", "reason": REASON,
                      "registration_written": False, "host_activated": False}))
    return 78


if __name__ == "__main__":
    raise SystemExit(main())
