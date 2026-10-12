"""RSS feed fetcher.

Parses RSS/Atom feeds via ``feedparser``. Every item goes through
the quarantine pipeline before touching the orchestrator (SI-1).

Live fetching uses httpx; tests use recorded fixture payloads.
"""

from __future__ import annotations

from typing import Any

from engine.brief.fetchers.base import FetchedItem
from engine.brief.published import published_iso
from engine.brief.textutil import strip_html


def _feedparser() -> Any:
    """Import feedparser on first use, so modules that never parse RSS load without it."""
    try:
        import feedparser
    except ImportError as exc:  # stated, never a silent empty feed
        raise RuntimeError("feedparser is not installed; the briefing interpreter needs it for RSS/Atom") from exc
    return feedparser


def _published_at(entry: Any) -> str | None:
    """The entry's publish date as UTC ISO, or None.

    RSS ``pubDate`` and Atom ``published`` first, else ``updated`` (feedparser
    files RSS ``dc:date`` and Atom ``updated`` there). Unreadable or missing is
    None -- never the raw text and never the fetch time.
    """
    for key in ("published", "updated"):
        stamp = published_iso(entry.get(f"{key}_parsed")) or published_iso(entry.get(key))
        if stamp:
            return stamp
    return None


def _parse_feed(raw_xml: str, label: str, max_items: int = 30, feed_url: str | None = None,
                category: str | None = None) -> list[FetchedItem]:
    """Parse raw RSS/Atom XML into a bounded FetchedItem list."""
    parsed: Any = _feedparser().parse(raw_xml)
    items: list[FetchedItem] = []
    for entry in parsed.entries[:max_items]:
        title = strip_html(entry.get("title", "") or "")
        link = str(entry.get("link", "") or "").strip()
        summary = strip_html(entry.get("summary", "") or entry.get("description", "") or "")
        items.append(
            FetchedItem(
                source_type="rss",
                source_ref=link,
                title=title,
                text=f"{title}\n\n{summary}",
                links=[(title, link)] if link else [],
                raw={"published_at": _published_at(entry), "feed_url": feed_url, "category": category},
            )
        )
    return items


def fetch_rss_from_xml(
    raw_xml: str,
    label: str = "rss",
    max_items: int = 30,
    category: str | None = None,
) -> list[FetchedItem]:
    """Fetch RSS items from raw XML string (offline / fixture path).

    This is the primary entry point for tests and offline brief-data.
    """
    return _parse_feed(raw_xml, label, max_items, category=category)


# Live path (not called in tests)
async def fetch_rss_live(
    url: str,
    label: str = "rss",
    max_items: int = 30,
    category: str | None = None,
    user_agent: str | None = None,
) -> list[FetchedItem]:
    """Fetch and parse a bounded live RSS feed.

    ``user_agent`` overrides the project User-Agent for one feed (the feed
    entry's ``user_agent`` key): Mozilla Hacks 403s the library default, while
    CISA 403s custom bot-style UAs and wants "python-httpx". Redirects are
    followed -- The Guardian's /business/rss 302s to /uk/business/rss.
    """
    import httpx

    headers = {"User-Agent": user_agent or "personal-crew-briefing/1.0"}
    async with httpx.AsyncClient(timeout=30, headers=headers, follow_redirects=True) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        return _parse_feed(resp.text, label, max_items, feed_url=url, category=category)
