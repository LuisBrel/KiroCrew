"""Approval objects and parsing for outbound side-effect gates (SI-3).

This module deliberately contains no transport code. The iMessage gateway will
read replies/tapbacks later; here we only persist approval state and parse safe
offline fixtures.
"""

from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Literal, cast

from core.audit import record, result_hash

ApprovalStatus = Literal["pending", "approved", "denied", "expired"]
ApprovalDecision = Literal["approved", "denied"]

_APPROVAL_ID_RE = re.compile(r"(?i)\bapproval\s*#?(\d+)\b|#(\d+)\b")
_KEYWORD_RE = re.compile(
    r"(?i)^\s*(yes|y|approve|approved|ok|no|n|deny|denied|reject|rejected)\s+#?(\d+)\b"
)

# iMessage associated_message_type values for tapbacks. Only unambiguous owner
# reactions resolve approvals; laughter/emphasis/question require explicit text.
_TAPBACK_DECISIONS: dict[int, ApprovalDecision] = {
    2000: "approved",  # love
    2001: "approved",  # thumbs up
    2002: "denied",  # thumbs down
}


@dataclass(frozen=True)
class Approval:
    id: int
    user_id: int
    action_type: str
    payload: dict[str, Any]
    status: ApprovalStatus
    requested_via: str | None
    requested_at: datetime
    expires_at: datetime | None
    decided_at: datetime | None
    decided_by_user_id: int | None
    executed_at: datetime | None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> Approval:
        return cls(
            id=int(row["id"]),
            user_id=int(row["user_id"]),
            action_type=str(row["action_type"]),
            payload=json.loads(str(row["payload_json"])),
            status=_status(str(row["status"])),
            requested_via=_optional_str(row["requested_via"]),
            requested_at=_parse_dt(str(row["requested_at"])),
            expires_at=_parse_dt(row["expires_at"]) if row["expires_at"] is not None else None,
            decided_at=_parse_dt(row["decided_at"]) if row["decided_at"] is not None else None,
            decided_by_user_id=(
                int(row["decided_by_user_id"]) if row["decided_by_user_id"] is not None else None
            ),
            executed_at=_parse_dt(row["executed_at"]) if row["executed_at"] is not None else None,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "action_type": self.action_type,
            "payload": self.payload,
            "status": self.status,
            "requested_via": self.requested_via,
            "requested_at": _format_dt(self.requested_at),
            "expires_at": _format_dt(self.expires_at) if self.expires_at else None,
            "decided_at": _format_dt(self.decided_at) if self.decided_at else None,
            "decided_by_user_id": self.decided_by_user_id,
            "executed_at": _format_dt(self.executed_at) if self.executed_at else None,
        }


class ApprovalStore:
    """SQLite-backed approval store with audit rows for every state transition."""

    def __init__(self, conn: sqlite3.Connection, *, actor: str = "agent") -> None:
        self._conn = conn
        self._actor = actor

    def create_approval(
        self,
        user_id: int,
        action_type: str,
        payload: dict[str, Any],
        ttl_seconds: int,
        *,
        requested_via: str = "executor",
        now: datetime | None = None,
    ) -> Approval:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        requested_at = _utc(now)
        expires_at = requested_at + timedelta(seconds=ttl_seconds)
        payload_json = _canonical_payload(payload)
        cur = self._conn.execute(
            "INSERT INTO approvals "
            "(user_id, action_type, payload_json, status, requested_via, requested_at, expires_at) "
            "VALUES (?, ?, ?, 'pending', ?, ?, ?)",
            (
                user_id,
                action_type,
                payload_json,
                requested_via,
                _format_dt(requested_at),
                _format_dt(expires_at),
            ),
        )
        self._conn.commit()
        approval_id = cur.lastrowid
        assert approval_id is not None
        approval = self.get(int(approval_id))
        assert approval is not None
        self._audit(
            "approvals.create",
            {
                "approval_id": approval.id,
                "user_id": user_id,
                "action_type": action_type,
                "payload_hash": result_hash(payload),
                "expires_at": _format_dt(expires_at),
            },
            {"status": "pending"},
        )
        return approval

    def resolve(
        self,
        approval_id: int,
        decision: ApprovalDecision,
        *,
        deciding_user_id: int,
        now: datetime | None = None,
    ) -> Approval | None:
        if deciding_user_id <= 0:
            raise ValueError("deciding_user_id must be positive")
        decided_at = _utc(now)
        approval = self.get(approval_id)
        if approval is None:
            return None
        if approval.user_id != deciding_user_id:
            self._audit(
                "approvals.resolve_ignored",
                {
                    "approval_id": approval_id,
                    "decision": decision,
                    "deciding_user_id": deciding_user_id,
                    "reason": "wrong_user",
                },
                {"status": approval.status},
            )
            return None
        if approval.status == "pending" and _is_expired(approval, decided_at):
            expired = self._mark_expired(approval, decided_at)
            self._audit(
                "approvals.resolve_ignored",
                {"approval_id": approval_id, "decision": decision, "reason": "expired"},
                {"status": expired.status},
            )
            return expired
        if approval.status != "pending":
            self._audit(
                "approvals.resolve_ignored",
                {"approval_id": approval_id, "decision": decision, "reason": approval.status},
                {"status": approval.status},
            )
            return approval
        self._conn.execute(
            "UPDATE approvals SET status = ?, decided_at = ?, decided_by_user_id = ? "
            "WHERE id = ? AND user_id = ? AND status = 'pending'",
            (decision, _format_dt(decided_at), deciding_user_id, approval_id, deciding_user_id),
        )
        self._conn.commit()
        resolved = self.get(approval_id)
        assert resolved is not None
        self._audit(
            "approvals.resolve",
            {
                "approval_id": approval_id,
                "decision": decision,
                "deciding_user_id": deciding_user_id,
            },
            {"status": resolved.status},
        )
        return resolved

    def expire_stale(self, now: datetime | None = None) -> list[Approval]:
        cutoff = _utc(now)
        rows = self._conn.execute(
            "SELECT * FROM approvals "
            "WHERE status = 'pending' AND expires_at IS NOT NULL AND expires_at <= ? "
            "ORDER BY id",
            (_format_dt(cutoff),),
        ).fetchall()
        expired: list[Approval] = []
        for row in rows:
            approval = Approval.from_row(row)
            expired.append(self._mark_expired(approval, cutoff))
        return expired

    def get(self, approval_id: int) -> Approval | None:
        row = self._conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone()
        if row is None:
            return None
        return Approval.from_row(row)

    def consume(self, approval_id: int, *, now: datetime | None = None) -> Approval | None:
        """Mark an approved live approval as consumed after successful execution."""
        executed_at = _utc(now)
        approval = self.get(approval_id)
        if approval is None:
            return None
        if approval.status != "approved":
            self._audit(
                "approvals.consume_ignored",
                {"approval_id": approval_id, "reason": approval.status},
                {"status": approval.status},
            )
            return approval
        if approval.executed_at is not None:
            self._audit(
                "approvals.consume_ignored",
                {"approval_id": approval_id, "reason": "already_executed"},
                {"status": approval.status},
            )
            return approval
        if _is_expired(approval, executed_at):
            self._audit(
                "approvals.consume_ignored",
                {"approval_id": approval_id, "reason": "expired"},
                {"status": approval.status},
            )
            return approval

        self._conn.execute(
            "UPDATE approvals SET executed_at = ? "
            "WHERE id = ? AND status = 'approved' AND executed_at IS NULL",
            (_format_dt(executed_at), approval_id),
        )
        self._conn.commit()
        consumed = self.get(approval_id)
        assert consumed is not None
        self._audit(
            "approvals.consume",
            {"approval_id": approval_id, "action_type": consumed.action_type},
            {"status": consumed.status, "executed_at": _format_dt(executed_at)},
        )
        return consumed

    def claim_for_execution(
        self,
        approval_id: int,
        *,
        user_id: int,
        action_type: str,
        payload: dict[str, Any],
        now: datetime | None = None,
    ) -> Approval | None:
        """Atomically consume one user-bound approval before a live handler runs.

        The conditional update is the at-most-once boundary. A successful claim
        is permanent even if the downstream handler fails or the process exits.
        """
        if user_id <= 0:
            raise ValueError("user_id must be positive")
        claimed_at = _utc(now)
        payload_json = _canonical_payload(payload)
        cur = self._conn.execute(
            "UPDATE approvals SET executed_at = ? "
            "WHERE id = ? AND user_id = ? AND decided_by_user_id = ? "
            "AND action_type = ? AND payload_json = ? AND status = 'approved' "
            "AND executed_at IS NULL AND (expires_at IS NULL OR expires_at > ?)",
            (
                _format_dt(claimed_at),
                approval_id,
                user_id,
                user_id,
                action_type,
                payload_json,
                _format_dt(claimed_at),
            ),
        )
        if cur.rowcount != 1:
            self._conn.commit()
            self._audit(
                "approvals.claim_ignored",
                {
                    "approval_id": approval_id,
                    "user_id": user_id,
                    "action_type": action_type,
                    "reason": "not_claimable",
                },
                {"claimed": False},
            )
            return None

        claimed = self.get(approval_id)
        assert claimed is not None
        self._audit(
            "approvals.claim_execution",
            {
                "approval_id": approval_id,
                "user_id": user_id,
                "action_type": action_type,
                "payload_hash": result_hash(payload),
            },
            {"claimed": True, "executed_at": _format_dt(claimed_at)},
        )
        return claimed

    def fail_execution(self, approval_id: int) -> Approval | None:
        """Terminally hold a claimed approval after a known handler failure.

        A claim prevents concurrent execution while a live handler is running.
        Once that handler explicitly fails, the approval must not remain marked
        as executed or be replayable.  The existing ``denied`` terminal state
        is used so a fresh action needs a fresh approval; the audit log records
        that this was execution failure, not a human denial.
        """
        approval = self.get(approval_id)
        if approval is None:
            return None
        if approval.status != "approved" or approval.executed_at is None:
            self._audit(
                "approvals.execution_failure_ignored",
                {"approval_id": approval_id, "reason": "not_claimed"},
                {"status": approval.status},
            )
            return approval
        self._conn.execute(
            "UPDATE approvals SET status = 'denied', executed_at = NULL "
            "WHERE id = ? AND status = 'approved' AND executed_at IS NOT NULL",
            (approval_id,),
        )
        self._conn.commit()
        failed = self.get(approval_id)
        assert failed is not None
        self._audit(
            "approvals.execution_failed",
            {"approval_id": approval_id, "action_type": failed.action_type},
            {"status": failed.status, "executed_at": None},
        )
        return failed

    def _mark_expired(self, approval: Approval, when: datetime) -> Approval:
        self._conn.execute(
            "UPDATE approvals SET status = 'expired', decided_at = ? "
            "WHERE id = ? AND status = 'pending'",
            (_format_dt(when), approval.id),
        )
        self._conn.commit()
        expired = self.get(approval.id)
        assert expired is not None
        self._audit("approvals.expire", {"approval_id": approval.id}, {"status": expired.status})
        return expired

    def _audit(self, tool: str, args: dict[str, Any], result: dict[str, Any]) -> None:
        record(self._conn, actor=self._actor, tool=tool, args=args, result=result)


def format_approval_request(approval: Approval) -> str:
    """Render a compact approval request for a human owner."""
    preview = _payload_preview(approval.payload)
    expiry = f" Expires: {_format_dt(approval.expires_at)}." if approval.expires_at else ""
    return (
        f"Approval #{approval.id}: {approval.action_type}\n"
        f"Payload preview (data only): {preview}\n"
        f"Reply 'yes {approval.id}' to approve or 'no {approval.id}' to deny.{expiry}"
    )


def parse_approval_response(
    *,
    text: str | None = None,
    associated_message_type: int | None = None,
    associated_message_text: str | None = None,
) -> tuple[int, ApprovalDecision] | None:
    """Parse offline approval responses from keywords or iMessage tapback metadata."""
    if associated_message_type is not None:
        tapback_decision = _TAPBACK_DECISIONS.get(associated_message_type)
        if tapback_decision is None or associated_message_text is None:
            return None
        approval_id = _extract_approval_id(associated_message_text)
        if approval_id is None:
            return None
        return approval_id, tapback_decision

    if text is None:
        return None
    match = _KEYWORD_RE.match(text)
    if match is None:
        return None
    word = match.group(1).lower()
    keyword_decision: ApprovalDecision = (
        "denied" if word in {"no", "n", "deny", "denied", "reject", "rejected"} else "approved"
    )
    return int(match.group(2)), keyword_decision


def _extract_approval_id(text: str) -> int | None:
    match = _APPROVAL_ID_RE.search(text)
    if match is None:
        return None
    value = match.group(1) or match.group(2)
    return int(value)


def _payload_preview(payload: dict[str, Any], *, max_chars: int = 240) -> str:
    rendered = _canonical_payload(payload)
    if len(rendered) <= max_chars:
        return rendered
    return f"{rendered[: max_chars - 1]}…"


def _canonical_payload(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _status(value: str) -> ApprovalStatus:
    if value not in {"pending", "approved", "denied", "expired"}:
        raise ValueError(f"unknown approval status: {value}")
    return cast(ApprovalStatus, value)


def _optional_str(value: object) -> str | None:
    if value is None:
        return None
    return str(value)


def _parse_dt(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _format_dt(value: datetime) -> str:
    return _utc(value).isoformat(timespec="seconds")


def _utc(value: datetime | None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _is_expired(approval: Approval, now: datetime) -> bool:
    return approval.expires_at is not None and approval.expires_at <= now
