"""AI-lab news index collector (G10). Status: CANDIDATE.

For a lab whose news has no feed (Anthropic's ``/news``, for example), read the
public index page with ONE plain GET (no login, no cookies, rule W9-D2 with the
S4 note) and keep the links whose path matches the source's ``link_pattern``
from ``config/source-registry.yaml``.

**The page shape is NOT verified.** ``link_pattern`` is written offline; the
source stays ``candidate`` until ``scripts/capture_live_fixture.py capture
<id>`` saves the live page on the Mac with Luis present and
``tests/test_live_fixtures.py`` finds items in it. A page the pattern does not
match yields no items, never invented ones.

The index carries no reliable dates, so only the first ``max_items`` links are
kept (index pages list newest first) and run_brief's 7-day history hides
repeats. Each item is anchored to the lab's own domain (tier 1) and still has to
pass page verification before it can publish.

Untrusted content: every item goes through quarantine (SI-1).
"""

from __future__ import annotations

import html as html_lib
import re
from urllib.parse import urljoin, urlsplit

from engine.brief.fetchers.base import FetchedItem

_ANCHOR_RE = re.compile(r"<a\b([^>]*)>(.*?)</a>", re.S | re.I)
_HREF_RE = re.compile(r"""\bhref\s*=\s*["']([^"']+)["']""", re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_MIN_TITLE = 8


def _text(fragment: str) -> str:
    return " ".join(html_lib.unescape(_TAG_RE.sub(" ", fragment or "")).split())


def parse_news_index(page: str, *, base_url: str, link_pattern: str, label: str,
                     max_items: int = 5) -> list[FetchedItem]:
    """Links on ``page`` whose same-host path matches ``link_pattern``. Never raises."""
    try:
        pattern = re.compile(link_pattern)
    except (re.error, TypeError):
        return []
    base_host = (urlsplit(base_url).hostname or "").casefold()
    items: list[FetchedItem] = []
    seen: set[str] = set()
    for attrs, inner in _ANCHOR_RE.findall(page or ""):
        href_match = _HREF_RE.search(attrs)
        if not href_match:
            continue
        url = urljoin(base_url, html_lib.unescape(href_match.group(1).strip()))
        parts = urlsplit(url)
        if parts.scheme != "https" or (parts.hostname or "").casefold() != base_host:
            continue
        if not pattern.search(parts.path) or url in seen:
            continue
        title = _text(inner)
        if len(title) < _MIN_TITLE:
            continue
        seen.add(url)
        items.append(FetchedItem(
            source_type="web",
            source_ref=url,
            title=title,
            text=title,
            links=[(label, url)],
            raw={"provider": "lab_news", "category": "ai", "feed_url": base_url, "feed_label": label},
        ))
        if len(items) >= max(0, max_items):
            break
    return items
