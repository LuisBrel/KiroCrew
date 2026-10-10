"""GitHub trending fetcher.

Two modes, chosen by ``feeds.github_trending.mode`` in interests.yaml:

* ``stars_gained`` (default) -- the public github.com/trending page, which ranks
  repositories by stars GAINED in the period (today / this week / this month),
  whatever their age. This is what "trending" means to Luis.
* ``new_repos`` -- the public Search API (`/search/repositories`, no key, low
  unauthenticated rate limit): repositories CREATED in the window, sorted by
  total stars. That is "popular new repositories", not trending, and items are
  labelled that way.

There is no official trending API or feed, so ``stars_gained`` reads the public
HTML page with one plain GET (no login, no cookies). The parser is built
against the page's documented ``article.Box-row`` shape; a page it cannot parse
yields no items and a warning, never invented rows.

Every item goes through the quarantine pipeline (SI-1); the description is
untrusted content and is treated as data, never instructions.
"""

from __future__ import annotations

import html as html_lib
import json
import re
from datetime import UTC, datetime, timedelta
from typing import Any

from engine.brief.fetchers.base import FetchedItem

GITHUB_SEARCH_URL = "https://api.github.com/search/repositories"
TRENDING_PAGE_URL = "https://github.com/trending{language}?since={since}"
TRENDING_PERIODS = {"daily": "today", "weekly": "this week", "monthly": "this month"}

_ARTICLE_RE = re.compile(r"<article\b[^>]*\bBox-row\b[^>]*>(.*?)</article>", re.S | re.I)
_REPO_HREF_RE = re.compile(r"<h2\b[^>]*>.*?<a\b[^>]*href=\"/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)\"", re.S | re.I)
_DESC_RE = re.compile(r"<p\b[^>]*>(.*?)</p>", re.S | re.I)
_LANG_RE = re.compile(r"itemprop=\"programmingLanguage\"[^>]*>(.*?)<", re.S | re.I)
_GAINED_RE = re.compile(r"([\d,]+)\s+stars?\s+(today|this week|this month)", re.I)
_TOTAL_RE = re.compile(r"href=\"/[^\"]+/stargazers\"[^>]*>(.*?)</a>", re.S | re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_LANG_SLUG_RE = re.compile(r"^[a-z0-9+#.-]{1,40}$")


def _text(fragment: str) -> str:
    return " ".join(html_lib.unescape(_TAG_RE.sub(" ", fragment or "")).split())


def _int(value: str) -> int:
    digits = re.sub(r"[^\d]", "", value or "")
    return int(digits) if digits else 0


def trending_page_url(since: str = "daily", language: str = "") -> str:
    """URL of the public trending page; rejects unknown periods and odd language slugs."""
    if since not in TRENDING_PERIODS:
        raise ValueError(f"since must be one of {sorted(TRENDING_PERIODS)}: {since!r}")
    lang = (language or "").strip().casefold()
    if lang and not _LANG_SLUG_RE.match(lang):
        raise ValueError(f"not a trending language slug: {language!r}")
    return TRENDING_PAGE_URL.format(language=f"/{lang}" if lang else "", since=since)


def parse_trending_html(page: str, since: str = "daily", max_items: int = 25) -> list[FetchedItem]:
    """Parse github.com/trending HTML into items ordered by stars gained. Never raises."""
    period = TRENDING_PERIODS.get(since, "today")
    items: list[FetchedItem] = []
    for block in _ARTICLE_RE.findall(page or ""):
        repo_match = _REPO_HREF_RE.search(block)
        if not repo_match:
            continue
        repo = repo_match.group(1)
        gained_match = _GAINED_RE.search(_text(block))
        gained = _int(gained_match.group(1)) if gained_match else 0
        desc_match = _DESC_RE.search(block)
        desc = _text(desc_match.group(1)) if desc_match else ""
        lang_match = _LANG_RE.search(block)
        lang = _text(lang_match.group(1)) if lang_match else ""
        total_match = _TOTAL_RE.search(block)
        total = _int(_text(total_match.group(1))) if total_match else 0
        url = f"https://github.com/{repo}"
        why = desc or "No description provided by the repository."
        meta = f"Trending on GitHub: +{gained} stars {period}"
        if total:
            meta += f", {total} in total"
        if lang:
            meta += f", primary language {lang}"
        items.append(
            FetchedItem(
                source_type="rss",
                source_ref=url,
                title=repo,
                text=f"{repo}\n\n{why} {meta}.",
                links=[(repo, url)],
                raw={
                    "provider": "github_trending",
                    "mode": "stars_gained",
                    "period": since,
                    "stars_gained": gained,
                    "stars_total": total,
                    "language": lang,
                    "category": "github",
                    "curated_anchor": "github",
                },
            )
        )
    items.sort(key=lambda item: int((item.raw or {}).get("stars_gained") or 0), reverse=True)
    return items[: max(0, max_items)]


def merge_trending(pages: list[list[FetchedItem]], max_items: int) -> list[FetchedItem]:
    """Merge several trending pages (e.g. per language), one row per repo, most stars gained first."""
    best: dict[str, FetchedItem] = {}
    for page in pages:
        for item in page:
            current = best.get(item.title)
            gained = int((item.raw or {}).get("stars_gained") or 0)
            if current is None or gained > int((current.raw or {}).get("stars_gained") or 0):
                best[item.title] = item
    ranked = sorted(best.values(), key=lambda i: int((i.raw or {}).get("stars_gained") or 0), reverse=True)
    return ranked[: max(0, max_items)]


async def fetch_github_trending_page_live(
    since: str = "daily",
    languages: list[str] | None = None,
    max_items: int = 15,
) -> list[FetchedItem]:
    """Fetch the public trending page(s); requires network, never called in tests."""
    import httpx

    pages: list[list[FetchedItem]] = []
    headers = {"User-Agent": "briefings-skill", "Accept": "text/html"}
    async with httpx.AsyncClient(timeout=30, follow_redirects=True, headers=headers) as client:
        for language in languages or [""]:
            resp = await client.get(trending_page_url(since, language))
            resp.raise_for_status()
            pages.append(parse_trending_html(resp.text, since, max_items))
    return merge_trending(pages, max_items)


def _parse_repos(payload: dict[str, Any], max_items: int = 15) -> list[FetchedItem]:
    """Parse a GitHub search-repositories JSON payload into FetchedItem list."""
    items: list[FetchedItem] = []
    for repo in (payload.get("items") or [])[:max_items]:
        if not isinstance(repo, dict):
            continue
        name = str(repo.get("full_name", "") or "").strip()
        url = str(repo.get("html_url", "") or "").strip()
        desc = str(repo.get("description", "") or "").strip()
        stars = repo.get("stargazers_count", 0)
        lang = str(repo.get("language", "") or "").strip()
        if not name:
            continue
        # Body is prose the digest can summarise; stars/lang give the "why".
        why = f"{desc}" if desc else "No description provided by the repository."
        meta = f"New repository (created in the window) with {stars} stars"
        if lang:
            meta += f", primary language {lang}"
        meta += "."
        items.append(
            FetchedItem(
                source_type="rss",  # ranked/quarantined like any text source
                source_ref=url,
                title=name,
                text=f"{name}\n\n{why} {meta}",
                links=[(name, url)] if url else [],
                raw={"curated_anchor": "github", "published_at": repo.get("created_at"),
                     "provider": "github_trending", "mode": "new_repos", "category": "github"},
            )
        )
    return items


def fetch_github_trending_from_json(raw_json: str, max_items: int = 15) -> list[FetchedItem]:
    """Parse GitHub search JSON (offline / fixture path)."""
    payload = json.loads(raw_json)
    if not isinstance(payload, dict):
        return []
    return _parse_repos(payload, max_items)


async def fetch_github_trending_live(
    since_days: int = 7,
    min_stars: int = 50,
    max_items: int = 15,
) -> list[FetchedItem]:
    """Fetch recent, popular repositories (requires network — not called in tests)."""
    from urllib.parse import urlencode

    import httpx

    since = (datetime.now(UTC) - timedelta(days=max(1, since_days))).strftime("%Y-%m-%d")
    query = f"created:>{since} stars:>={max(0, min_stars)}"
    params = {"q": query, "sort": "stars", "order": "desc", "per_page": max_items}
    url = f"{GITHUB_SEARCH_URL}?{urlencode(params)}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "briefings-skill",
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(url, headers=headers)
        resp.raise_for_status()
        return _parse_repos(resp.json(), max_items)
