"""Fail-closed boundary for finance actions that spend or change a contract.

The finance engine has no implementation of these actions. This module exists so
future code cannot mistake a command-line confirmation latch for owner approval.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

from . import core

MAX_APPROVAL_AGE = timedelta(minutes=15)
MAX_CLOCK_SKEW = timedelta(seconds=60)


class RiskError(core.FinanceError):
    """A high-risk action lacks a current, exact owner approval receipt."""


def policy() -> dict:
    return {
        "schema": 1,
        "actions": [
            {
                "id": action_id,
                **definition,
                "requires_separate_exact_owner_approval": True,
                "confirm_flag_is_not_approval": True,
                "implemented": False,
            }
            for action_id, definition in core.HIGH_RISK_ACTIONS.items()
        ],
        "boundary": (
            "No payment, complaint submission, inspection acceptance, tariff or "
            "power change, debt or credit application, or bank change is executed "
            "by this app. Each requires fresh owner approval for that exact action."
        ),
    }


def action_scope_sha256(action_id: str, details: dict) -> str:
    if action_id not in core.HIGH_RISK_ACTIONS:
        raise RiskError("unsupported high-risk action")
    if not isinstance(details, dict):
        raise RiskError("action details must be an object")
    encoded = json.dumps(
        {"action_id": action_id, "details": details},
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def require_owner_receipt(
    action_id: str,
    details: dict,
    receipt: object,
    *,
    now: datetime | None = None,
) -> dict:
    """Validate a receipt before a future executor is allowed to act.

    A caller must still obtain the receipt from the owner immediately before the
    exact action. ``confirm``, ``approved`` and boolean flags are rejected.
    """
    if action_id not in core.HIGH_RISK_ACTIONS:
        raise RiskError("unsupported high-risk action")
    if not isinstance(receipt, dict):
        raise RiskError(
            "a --confirm/--approved latch is not owner approval; a fresh exact receipt is required"
        )
    if (
        ("confirm" in receipt or "approved" in receipt)
        and receipt.get("owner_approved") is not True
    ):
        raise RiskError(
            "a --confirm/--approved latch is not owner approval; a fresh exact receipt is required"
        )
    expected_scope = action_scope_sha256(action_id, details)
    if (
        receipt.get("owner_approved") is not True
        or receipt.get("action_id") != action_id
        or receipt.get("scope_sha256") != expected_scope
    ):
        raise RiskError("owner receipt does not match this exact action")
    try:
        approved_at = datetime.fromisoformat(
            str(receipt.get("approved_at") or "").replace("Z", "+00:00")
        )
    except ValueError:
        raise RiskError("owner receipt has no valid approval time") from None
    if approved_at.tzinfo is None:
        approved_at = approved_at.replace(tzinfo=timezone.utc)
    current = now or datetime.now(timezone.utc)
    if approved_at.astimezone(timezone.utc) > current + MAX_CLOCK_SKEW:
        raise RiskError("owner approval time is in the future")
    if current - approved_at.astimezone(timezone.utc) > MAX_APPROVAL_AGE:
        raise RiskError("owner approval is no longer current for this action")
    return {
        "ok": True,
        "action_id": action_id,
        "scope_sha256": expected_scope,
        "approved_at": approved_at.isoformat(timespec="seconds"),
        "execution_implemented": False,
    }
