"""arXiv fetcher.

Primary source: the arXiv public API (free, no key). The API is historically
flaky -- it can 5xx or stop answering entirely -- so when it fails we fall
back to arXiv's own per-category RSS feeds (``rss.arxiv.org/rss/<category>``),
which carry the same announcements and paper links. Either way, every item
goes through the quarantine pipeline (SI-1).
Tests use recorded fixture payloads.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Any

from engine.brief.fetchers.base import FetchedItem
from engine.brief.published import published_iso

ARXIV_API_URL = "https://export.arxiv.org/api/query"
ARXIV_RSS_URL = "https://rss.arxiv.org/rss/{category}"
ARXIV_NS = "{http://www.w3.org/2005/Atom}"
# RSS titles carry a trailing identifier, e.g. "Title (arXiv:2609.00001v1 [cs.AI])".
_TITLE_ID_SUFFIX = re.compile(r"\s*\(arXiv:[^)]*\)\s*$")
# RSS descriptions open with "arXiv:<id> Announce Type: <type> " before the abstract.
_ANNOUNCE_PREFIX = re.compile(r"^\s*arXiv:\S+\s+Announce Type:\s*\S+\s*", re.IGNORECASE)


def _clean_rss_title(value: str) -> str:
    return _TITLE_ID_SUFFIX.sub("", value).strip()


def _clean_rss_summary(value: str) -> str:
    text = re.sub(r"\s+", " ", value or "").strip()
    text = _ANNOUNCE_PREFIX.sub("", text)
    if text.lower().startswith("abstract:"):
        text = text[len("abstract:") :].strip()
    return text


def _parse_arxiv(xml_text: str, max_results: int = 10) -> list[FetchedItem]:
    """Parse arXiv Atom XML into FetchedItem list."""
    root = ET.fromstring(xml_text)
    items: list[FetchedItem] = []
    for entry in root.findall(f"{ARXIV_NS}entry")[:max_results]:
        title_el = entry.find(f"{ARXIV_NS}title")
        summary_el = entry.find(f"{ARXIV_NS}summary")
        id_el = entry.find(f"{ARXIV_NS}id")
        link_el = entry.find(f"{ARXIV_NS}link")

        title = (title_el.text or "").strip() if title_el is not None else ""
        summary = (summary_el.text or "").strip() if summary_el is not None else ""
        published_el = entry.find(f"{ARXIV_NS}published")
        published_at = published_iso(published_el.text) if published_el is not None else None
        arxiv_id = (id_el.text or "").strip() if id_el is not None else ""
        link = link_el.attrib.get("href", arxiv_id) if link_el is not None else arxiv_id
        link = link.replace("http://arxiv.org/", "https://arxiv.org/")
        arxiv_id = arxiv_id.replace("http://arxiv.org/", "https://arxiv.org/")

        items.append(
            FetchedItem(
                source_type="arxiv",
                source_ref=link or arxiv_id,
                title=title,
                text=f"{title}\n\n{summary}",
                links=[(title, link)] if link else [],
                raw={"published_at": published_at, "curated_anchor": "arxiv"},
            )
        )
    return items


def _parse_arxiv_rss(xml_text: str, max_results: int = 10) -> list[FetchedItem]:
    """Parse an arXiv per-category RSS 2.0 feed into FetchedItem list."""
    root = ET.fromstring(xml_text)
    items: list[FetchedItem] = []
    for entry in root.findall(".//item")[:max_results]:
        title_el = entry.find("title")
        link_el = entry.find("link")
        desc_el = entry.find("description")
        date_el = entry.find("pubDate")

        title = _clean_rss_title((title_el.text or "").strip()) if title_el is not None else ""
        link = (link_el.text or "").strip() if link_el is not None else ""
        summary = _clean_rss_summary(desc_el.text or "") if desc_el is not None else ""
        published_at = published_iso(date_el.text) if date_el is not None else None
        if not link and not title:
            continue

        items.append(
            FetchedItem(
                source_type="arxiv",
                source_ref=link or title,
                title=title,
                text=f"{title}\n\n{summary}",
                links=[(title, link)] if link else [],
                raw={"published_at": published_at, "curated_anchor": "arxiv", "fetched_via": "rss"},
            )
        )
    return items


async def _fetch_arxiv_rss(client: Any, categories: list[str], max_results: int) -> list[FetchedItem]:
    """Fetch the per-category arXiv RSS feeds, merge, dedupe and cap.

    A dead or unparseable feed is skipped; only when every feed fails does the
    fallback raise, letting the caller surface the original API error instead.
    """
    merged: list[FetchedItem] = []
    seen: set[str] = set()
    failures = 0
    for category in categories:
        try:
            resp = await client.get(ARXIV_RSS_URL.format(category=category))
            resp.raise_for_status()
            parsed = _parse_arxiv_rss(resp.text, max_results)
        except Exception:  # noqa: BLE001 - one dead feed must not sink the fallback
            failures += 1
            continue
        for item in parsed:
            if item.source_ref in seen:
                continue
            seen.add(item.source_ref)
            merged.append(item)
    if not merged:
        raise RuntimeError(f"arxiv RSS fallback produced nothing ({failures} feeds failed)")
    merged.sort(key=lambda i: str((i.raw or {}).get("published_at") or ""), reverse=True)
    return merged[:max_results]


def fetch_arxiv_from_xml(xml_text: str, max_results: int = 10) -> list[FetchedItem]:
    """Fetch arXiv results from raw XML (offline / fixture path)."""
    return _parse_arxiv(xml_text, max_results)


async def fetch_arxiv_live(
    categories: list[str] | None = None,
    max_results: int = 10,
) -> list[FetchedItem]:
    """Fetch live arXiv results (requires network — not called in tests).

    Tries the API first; on any API failure (timeout, 5xx, unparseable body)
    falls back to the per-category RSS feeds. If the fallback also fails, the
    original API error is re-raised so the pipeline records the real cause.
    """
    from urllib.parse import urlencode

    import httpx

    cats = categories or ["cs.AI"]
    query = " OR ".join(f"cat:{c}" for c in cats)
    params: dict[str, Any] = {
        "search_query": query,
        "start": 0,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    url = f"{ARXIV_API_URL}?{urlencode(params)}"
    async with httpx.AsyncClient(timeout=45) as client:
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            items = _parse_arxiv(resp.text, max_results)
        except Exception as api_exc:  # noqa: BLE001 - any API failure falls back to RSS
            try:
                return await _fetch_arxiv_rss(client, cats, max_results)
            except Exception as rss_exc:
                # Name BOTH causes: on 2026-10-14 the morning run recorded
                # only the API ReadTimeout while the RSS leg's real
                # failure went unnamed.
                api_exc.add_note(
                    "the arXiv RSS fallback also failed: "
                    f"{type(rss_exc).__name__}: {rss_exc}"
                )
                raise api_exc from None
        return items
