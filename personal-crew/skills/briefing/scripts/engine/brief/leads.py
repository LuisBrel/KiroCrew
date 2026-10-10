"""Leads: forum threads and other tier-3 items, kept out of the news ranking.

`references/sources.md` §3.9 and §4: aggregation and social sources are
**leads only**. They may point at an artifact, they may never be cited, and they
can never count as corroboration. Before R13 (R12-B-D4) Reddit threads were
ranked and published as news.

An item is a lead when:

* it came from the Reddit fetcher, or
* its own URL is a discussion thread on a forum host (Reddit, a Hacker News
  ``item?id=`` page, a Lobsters ``/s/`` page; an aggregator item that links to
  the article itself is the article, not a lead), or
* its source is marked ``lead: true`` (a curated newsletter digest, for example).

Leads still go through quarantine (SI-1). They are returned under ``leads`` in
the brief JSON and shown in the dashboard artifact's Leads section. They never enter the
composed brief markdown: a lead is where to look, not what to say.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from engine.brief.fetchers.base import FetchedItem

LEAD_SOURCE_TYPES = frozenset({"reddit"})
_REDDIT_HOSTS = ("reddit.com", "redd.it")


def _host_path(url: str) -> tuple[str, str]:
    try:
        parts = urlsplit(url or "")
    except ValueError:
        return "", ""
    return (parts.hostname or "").casefold().removeprefix("www."), parts.path or ""


def is_forum_thread(url: str) -> bool:
    """True when the URL is a discussion thread, not the artifact it discusses."""
    host, path = _host_path(url)
    if any(host == h or host.endswith("." + h) for h in _REDDIT_HOSTS):
        return True
    if host == "news.ycombinator.com":
        return path.startswith("/item")
    if host == "lobste.rs":
        return path.startswith("/s/")
    return False


def is_lead(item: FetchedItem) -> bool:
    """True when the item must go to Leads instead of the news ranking."""
    raw = item.raw or {}
    if item.source_type in LEAD_SOURCE_TYPES or raw.get("provider") == "reddit":
        return True
    if raw.get("lead") is True:
        return True
    return is_forum_thread(item.source_ref)


def split_leads(items: list[FetchedItem]) -> tuple[list[FetchedItem], list[FetchedItem]]:
    """(news candidates, leads), each in input order."""
    news: list[FetchedItem] = []
    leads: list[FetchedItem] = []
    for item in items:
        (leads if is_lead(item) else news).append(item)
    return news, leads


def lead_label(item: FetchedItem) -> str:
    """Where the lead was seen, for the Leads section: ``r/LocalLLaMA``, ``news.ycombinator.com``."""
    raw = item.raw or {}
    if raw.get("subreddit"):
        return f"r/{raw['subreddit']}"
    if raw.get("feed_label"):
        return str(raw["feed_label"])
    host, _path = _host_path(item.source_ref)
    return host or item.source_type
