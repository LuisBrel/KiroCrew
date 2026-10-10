"""Deterministic and provenance-aware review scheduling."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from .store import utc_now

INTERVALS = {
    "exposed": 1,
    "recognizes": 2,
    "recalls": 4,
    "explains": 7,
    "applies_guided": 10,
    "applies_independently": 21,
    "transfers": 45,
    "teaches_derives_builds": 90,
}


class ReviewManager:
    def __init__(self, store) -> None:
        self.store = store

    def schedule(
        self,
        target_id: str,
        *,
        review_type: str = "retrieval",
        level: str = "exposed",
        due_at: str | None = None,
        actor: str = "system",
        source_session_id: str | None = None,
        source_attempt_id: str | None = None,
        source_evaluation_id: str | None = None,
        adaptive_reason: str | None = None,
        interval_days: int | None = None,
        supersedes_review_id: str | None = None,
        evidence_ids: list[str] | None = None,
        attempt_number: int | None = None,
    ) -> str:
        if not self.store.get(target_id, include_sealed=True):
            raise ValueError("review target not found")
        if interval_days is not None:
            interval_days = max(0, min(3650, int(interval_days)))
        default_days = INTERVALS.get(level, 7)
        effective_days = default_days if interval_days is None else interval_days
        due_at = due_at or (
            datetime.now(timezone.utc) + timedelta(days=effective_days)
        ).isoformat()
        payload: dict[str, Any] = {
            "target_id": target_id,
            "review_type": review_type,
            "level": level,
            "due_at": due_at,
            "status": "scheduled",
            "created_at": utc_now(),
            "completed_at": None,
            "result": None,
            "source_session_id": source_session_id,
            "source_attempt_id": source_attempt_id,
            "source_evaluation_id": source_evaluation_id,
            "adaptive_reason": adaptive_reason,
            "interval_days": effective_days,
            "supersedes_review_id": supersedes_review_id,
            "evidence_ids": sorted(set(evidence_ids or [])),
            "attempt_number": attempt_number,
        }
        oid = self.store.put(
            "review_schedule", payload, sensitivity="ordinary", actor=actor
        )
        self.store.link(target_id, oid, "produced", actor=actor)
        for source_id in [source_session_id, source_attempt_id, source_evaluation_id]:
            if source_id and self.store.get(source_id, include_sealed=True):
                self.store.link(source_id, oid, "produced", actor=actor)
        if supersedes_review_id and self.store.get(supersedes_review_id, include_sealed=True):
            self.store.link(supersedes_review_id, oid, "superseded_by", actor=actor)
        return oid

    def due(self, at: str | None = None) -> list[dict[str, Any]]:
        now = at or utc_now()
        return [
            row for row in self.store.query(
                ["review_schedule"], max_sensitivity="private", limit=1000
            )
            if row["payload"].get("status") == "scheduled"
            and row["payload"].get("due_at", "") <= now
        ]
