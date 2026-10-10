"""Hacker News API fetcher.

Uses the official HN Firebase API (free, no key).
Every item goes through the quarantine pipeline (SI-1).
Tests use recorded fixture payloads.
"""

from __future__ import annotations

from typing import Any

from engine.brief.fetchers.base import FetchedItem

HN_TOP_STORIES_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
HN_ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{id}.json"


def _parse_hits(
    items_json: list[dict[str, Any]],
    max_items: int = 30,
    keywords: list[str] | None = None,
) -> list[FetchedItem]:
    """Parse HN items and keep stories matching configured interests."""
    results: list[FetchedItem] = []
    for hit in items_json:
        title = hit.get("title", "") or ""
        url = hit.get("url", "") or f"https://news.ycombinator.com/item?id={hit.get('id', '')}"
        text = title
        if hit.get("text"):
            text += f"\n\n{hit['text']}"
        if keywords:
            haystack = text.casefold()
            if not any(str(keyword).casefold() in haystack for keyword in keywords):
                continue
        results.append(
            FetchedItem(
                source_type="hackernews",
                source_ref=url,
                title=title,
                text=text,
                links=[(title, url)] if url else [],
                raw=hit,
            )
        )
        if len(results) >= max_items:
            break
    return results


def fetch_hn_from_json(
    items_json: list[dict[str, Any]],
    max_items: int = 30,
    keywords: list[str] | None = None,
) -> list[FetchedItem]:
    """Fetch HN items from pre-fetched JSON (offline / fixture path)."""
    return _parse_hits(items_json, max_items, keywords)


async def fetch_hn_live(
    max_items: int = 30,
    scan_items: int | None = None,
    keywords: list[str] | None = None,
) -> list[FetchedItem]:
    """Fetch live HN top stories and keep configured topic matches."""
    import httpx

    scan_limit = max(max_items, min(scan_items or max_items, 100))
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(HN_TOP_STORIES_URL)
        resp.raise_for_status()
        ids: list[int] = resp.json()[:scan_limit]

        items: list[dict[str, Any]] = []
        for item_id in ids:
            ir = await client.get(HN_ITEM_URL.format(id=item_id))
            if ir.status_code == 200:
                items.append(ir.json())
        return _parse_hits(items, max_items, keywords)
