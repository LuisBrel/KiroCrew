"""Base types and interfaces for content fetchers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class FetchedItem:
    """A single raw item from any content source.

    This is untrusted content that MUST go through the quarantine pipeline
    before entering the orchestrator (SI-1).
    """

    source_type: str  # "rss", "hackernews", "arxiv"
    source_ref: str  # URL or unique id
    title: str = ""
    text: str = ""
    links: list[tuple[str, str]] = field(default_factory=list)
    raw: dict[str, object] | None = None  # original parsed data for debugging

    @property
    def display_title(self) -> str:
        return self.title or self.source_ref


class Fetcher(Protocol):
    """Protocol for content fetchers."""

    def fetch(self) -> list[FetchedItem]:
        """Return raw untrusted items from the source."""
        ...
