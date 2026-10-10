"""Hugging Face daily papers collector (G12). Status: CANDIDATE.

    https://huggingface.co/api/daily_papers

The community's daily paper shortlist. Each paper becomes an item anchored to
its arXiv abstract page (tier 0, a primary source); the Hugging Face paper page
rides along as a second link.

**The response shape is NOT verified.** It was written offline, defensively:
it accepts a list whose elements carry the paper either nested under ``paper``
or at the top level, and it keeps only entries with a well-formed arXiv id and a
title. The source stays ``candidate`` in ``config/source-registry.yaml`` until
``scripts/capture_live_fixture.py capture hf-daily-papers`` saves a live
response on the Mac, with Luis present, and ``tests/test_live_fixtures.py``
passes against it. Popularity (upvotes) is kept as data, never as signal
(``references/sources.md`` §3.1).

Untrusted content: every item goes through quarantine (SI-1).
"""

from __future__ import annotations

import json
import re
from typing import Any

from engine.brief.fetchers.base import FetchedItem
from engine.brief.textutil import strip_html

API_URL = "https://huggingface.co/api/daily_papers"
_ARXIV_ID_RE = re.compile(r"^\d{4}\.\d{4,5}(?:v\d+)?$")


def _first(*values: object) -> str:
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def parse_daily_papers(body: bytes | str, *, feed_url: str = API_URL, max_items: int = 20) -> list[FetchedItem]:
    """Parse the daily-papers JSON into items. Never raises; an unknown shape yields []."""
    try:
        payload: Any = json.loads(body)
    except (TypeError, ValueError):
        return []
    if isinstance(payload, dict):
        payload = payload.get("papers") or payload.get("items") or []
    if not isinstance(payload, list):
        return []
    items: list[FetchedItem] = []
    seen: set[str] = set()
    for entry in payload:
        if not isinstance(entry, dict):
            continue
        paper = entry.get("paper") if isinstance(entry.get("paper"), dict) else entry
        arxiv_id = _first(paper.get("id"), entry.get("id"))
        title = strip_html(_first(paper.get("title"), entry.get("title")))
        if not _ARXIV_ID_RE.match(arxiv_id) or not title or arxiv_id in seen:
            continue
        seen.add(arxiv_id)
        summary = strip_html(_first(paper.get("summary"), entry.get("summary")))
        published = _first(paper.get("publishedAt"), entry.get("publishedAt")) or None
        upvotes = paper.get("upvotes", entry.get("upvotes"))
        url = f"https://arxiv.org/abs/{arxiv_id}"
        hf_url = f"https://huggingface.co/papers/{arxiv_id}"
        items.append(FetchedItem(
            source_type="arxiv",
            source_ref=url,
            title=title,
            text=f"{title}\n\n{summary}" if summary else title,
            links=[(f"arXiv {arxiv_id}", url), ("Hugging Face papers", hf_url)],
            raw={
                "provider": "hf_daily_papers",
                "arxiv_id": arxiv_id,
                "published_at": published,
                "upvotes": upvotes if isinstance(upvotes, int) else None,
                "category": "research",
                "curated_anchor": "arxiv",
                "feed_url": feed_url,
            },
        ))
        if len(items) >= max(0, max_items):
            break
    return items
