"""Validate the redaction-safe live Protocol dispatch receipt."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Any


EVENT_ID = re.compile(r"^[0-9a-f]{64}$")
REQUIRED = {
    "schema": "protocol.live-post-hardening-receipt.v1",
    "community": "protocol",
    "agent_id": "PPL-01",
    "channel": "verify",
    "channel_uuid": "b4896e60-08bf-4687-85b8-107d88bf1941",
    "relay_auth_accepted": True,
    "subscription_sent": True,
    "observer_code": "LIVE_VERIFIED_EVENT_OBSERVED",
    "route": "guarded-disposable-lima",
    "content_mode": "redacted",
    "worker_receipt_schema": "protocol-isolated-worker-receipt.v1",
    "worker_code": "VM_ISOLATED_WORKER_ACCEPTED",
    "worker_id": "protocol-safe-receiver",
    "effective_tools": [],
    "credentials_available": False,
    "outbound_network": False,
    "host_mounts": False,
    "side_effects": 0,
    "raw_content_exposed": False,
    "cleanup_confirmed": True,
    "protocol_agents_started": False,
    "buzz_acp_started": False,
}


def inspect_receipt(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        value = None
    valid = isinstance(value, dict) and all(
        value.get(key) == expected for key, expected in REQUIRED.items()
    )
    if valid:
        valid = (
            set(value) == set(REQUIRED) | {
                "captured_at",
                "event_id",
                "events_received",
                "events_verified",
                "redacted_content_bytes",
            }
            and isinstance(value.get("captured_at"), str)
            and isinstance(value.get("event_id"), str)
            and EVENT_ID.fullmatch(value["event_id"]) is not None
            and isinstance(value.get("events_received"), int)
            and value["events_received"] >= 1
            and isinstance(value.get("events_verified"), int)
            and value["events_verified"] == 1
            and isinstance(value.get("redacted_content_bytes"), int)
            and value["redacted_content_bytes"] > 0
        )
    return {
        "receipt_exists": Path(path).is_file(),
        "live_dispatch_proven": bool(valid),
        "activation_allowed": False,
        "raw_values_exposed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Protocol live dispatch receipt")
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args(argv)
    report = inspect_receipt(args.receipt)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["live_dispatch_proven"] else 78


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
