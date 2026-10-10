from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_live_dispatch_guard import inspect_receipt


ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / "live-post-hardening-receipt.v1.json"


def test_live_post_hardening_receipt_is_proven() -> None:
    result = inspect_receipt(RECEIPT)
    assert result == {
        "receipt_exists": True,
        "live_dispatch_proven": True,
        "activation_allowed": False,
        "raw_values_exposed": False,
    }


def test_live_receipt_rejects_raw_or_non_disposable_claims(tmp_path: Path) -> None:
    value = json.loads(RECEIPT.read_text(encoding="utf-8"))
    value["raw_content_exposed"] = True
    value["route"] = "persistent-lima-socket"
    candidate = tmp_path / "receipt.json"
    candidate.write_text(json.dumps(value), encoding="utf-8")
    assert inspect_receipt(candidate)["live_dispatch_proven"] is False
