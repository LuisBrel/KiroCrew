"""QuarantineCard pydantic schema (PLAN §10.1).

Every piece of untrusted content is reduced to a card before the orchestrator sees it.
Flagged cards (non-empty risk_flags) are never summarised into actions.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

SourceType = Literal["web", "email", "rss", "image", "message", "hackernews", "arxiv"]

MAX_SUMMARY_WORDS = 120


class QuarantineCard(BaseModel):
    """A sanitised, auditable representation of untrusted content (SI-1)."""

    id: str = Field(default_factory=lambda: f"qc_{uuid.uuid4().hex[:12]}")

    source_type: SourceType
    source_ref: str | None = None
    title: str = ""
    summary: str = ""
    key_facts: list[str] = Field(default_factory=list)
    links: list[str] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())

    @field_validator("summary")
    @classmethod
    def _summary_word_limit(cls, v: str) -> str:
        words = v.split()
        if len(words) > MAX_SUMMARY_WORDS:
            raise ValueError(f"summary must be ≤ {MAX_SUMMARY_WORDS} words, got {len(words)}")
        return v

    @property
    def is_flagged(self) -> bool:
        """True when any risk flag is present — the card must never produce actions."""
        return len(self.risk_flags) > 0

    @property
    def flag_label(self) -> str:
        """Human-readable flag for renderers."""
        if not self.is_flagged:
            return ""
        return "⚠ " + ", ".join(self.risk_flags)
