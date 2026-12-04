"""Reddit keyless fetcher (subreddit listings).

Reddit's ``.json`` endpoints return 403 without a key, but the public Atom
listings still serve data:

    https://www.reddit.com/r/<sub>/top.rss?t=day&limit=N

A browser-like User-Agent is required (a generic one gets 429). Requests are
sequential and spaced, because the keyless lane rate-limits aggressively.

Every item is untrusted content and goes through the quarantine pipeline (SI-1).
No key, no cookies, no writes.
"""

from __future__ import annotations

import asyncio
import html
import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from typing import Any, Callable

from engine.brief.fetchers.base import FetchedItem

LISTING_URL = "https://www.reddit.com/r/{sub}/{listing}.rss?t={window}&limit={limit}"
_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)
_NS = {"a": "http://www.w3.org/2005/Atom"}
_TAG_RE = re.compile(r"<[^>]+>")
_ENTRY_ID_RE = re.compile(r"(t3_[A-Za-z0-9]+)")
_ALLOWED_LISTINGS = {"top", "hot", "new", "rising"}
_ALLOWED_WINDOWS = {"hour", "day", "week", "month", "year", "all"}
_INTER_REQUEST_DELAY = 2.5  # be gentle with the keyless lane
_RETRY_STATUSES = {503}  # A 429 is a rate-limit signal; wait for the next run.
_MAX_RETRIES = 2


def _strip_html(value: str) -> str:
    return html.unescape(_TAG_RE.sub(" ", value or "")).strip()


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        return (parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)).isoformat()
    except ValueError:
        return None


def listing_url(subreddit: str, listing: str = "top", window: str = "day", limit: int = 10) -> str:
    listing = listing if listing in _ALLOWED_LISTINGS else "top"
    window = window if window in _ALLOWED_WINDOWS else "day"
    return LISTING_URL.format(sub=subreddit.lstrip("r/").strip("/"), listing=listing,
                              window=window, limit=max(1, min(int(limit), 100)))


def _parse_rss(xml_bytes: bytes, subreddit: str, feed_url: str, max_items: int = 10) -> list[FetchedItem]:
    """Parse a subreddit Atom listing into FetchedItems (offline / live)."""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return []
    items: list[FetchedItem] = []
    for entry in root.findall("a:entry", _NS)[:max_items]:
        title = (entry.findtext("a:title", "", _NS) or "").strip()
        link_el = entry.find("a:link", _NS)
        href = (link_el.get("href") if link_el is not None else "") or ""
        entry_id = (entry.findtext("a:id", "", _NS) or "").strip()
        match = _ENTRY_ID_RE.search(entry_id)
        post_id = match.group(1) if match else entry_id
        published = _iso(entry.findtext("a:updated", "", _NS) or entry.findtext("a:published", "", _NS))
        content = _strip_html(entry.findtext("a:content", "", _NS) or "")
        author = (entry.findtext("a:author/a:name", "", _NS) or "").strip()
        if not title or not href:
            continue
        body = title
        if content:
            body += f"\n\n{content}"
        if author:
            body += f"\n\nPosted by {author} in r/{subreddit}."
        items.append(
            FetchedItem(
                source_type="reddit",
                source_ref=href,
                title=title,
                text=body,
                links=[(f"r/{subreddit}", href)],
                raw={
                    "provider": "reddit",
                    "subreddit": subreddit,
                    "post_id": post_id,
                    "author": author,
                    "published_at": published,
                    "curated_anchor": "reddit",
                    "feed_url": feed_url,
                    "feed_entry_id": post_id,
                    "feed_verified": bool(feed_url),
                },
            )
        )
    return items


def fetch_reddit_from_xml(xml_bytes: bytes, subreddit: str = "all", feed_url: str = "https://www.reddit.com",
                          max_items: int = 10) -> list[FetchedItem]:
    """Parse a subreddit listing from bytes (offline / fixture path)."""
    return _parse_rss(xml_bytes, subreddit, feed_url, max_items)


async def fetch_reddit_live(
    subreddits: list[str],
    listing: str = "top",
    window: str = "day",
    max_items: int = 10,
    on_subreddit: Callable[[str, str], None] | None = None,
) -> list[FetchedItem]:
    """Fetch the latest posts from each subreddit via the keyless Atom lane.

    Sequential with a delay between subreddits; failed sources do not prevent
    other sources from contributing. Report sanitized outcomes to the caller.
    """
    import httpx

    out: list[FetchedItem] = []
    async with httpx.AsyncClient(follow_redirects=True, timeout=30, headers={"User-Agent": _UA}) as client:
        for index, subreddit in enumerate(subreddits):
            if index:
                await asyncio.sleep(_INTER_REQUEST_DELAY)
            sub = str(subreddit).lstrip("r/").strip("/")
            if not sub:
                continue
            url = listing_url(sub, listing, window, max_items)
            for attempt in range(_MAX_RETRIES + 1):
                try:
                    resp = await client.get(url)
                except Exception as exc:
                    if on_subreddit:
                        on_subreddit(sub, f"error:{type(exc).__name__}")
                    break
                if resp.status_code == 200:
                    try:
                        root = ET.fromstring(resp.content)
                        if root.tag != f"{{{_NS['a']}}}feed":
                            raise ValueError("not an Atom feed")
                    except (ET.ParseError, ValueError):
                        if on_subreddit:
                            on_subreddit(sub, "error:invalid_feed")
                        break
                    out.extend(_parse_rss(resp.content, sub, url, max_items))
                    if on_subreddit:
                        on_subreddit(sub, "ok")
                    break
                if resp.status_code in _RETRY_STATUSES and attempt < _MAX_RETRIES:
                    # A temporary service failure can be retried with backoff.
                    await asyncio.sleep(_INTER_REQUEST_DELAY * (attempt + 2))
                    continue
                if on_subreddit:
                    on_subreddit(sub, f"error:http_{resp.status_code}")
                break
    return out
