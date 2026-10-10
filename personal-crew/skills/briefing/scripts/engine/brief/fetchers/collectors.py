"""Registry-driven collectors (G10 AI labs, G11 newsletters, G12 HF daily papers).

A source in ``config/source-registry.yaml`` that names a ``collector`` is read
by this module. Each collector is ONE plain read-only GET of the source's
``url`` plus an offline parser:

    rss              RSS/Atom feed (newsletters: substack ``/feed``, atom)
    hf_daily_papers  the Hugging Face daily-papers JSON
    hf_org           the Hugging Face /api/models listing for one lab's org
    lab_news         a lab's public news index page, filtered by ``link_pattern``

**Enabling rule.** A collector source may become ``status: enabled`` only after
``scripts/capture_live_fixture.py capture <id>`` has saved a live response to
``tests/fixtures/live/<id>.<ext>`` on the Mac, with Luis present, and
``tests/test_live_fixtures.py`` parses it into items. ``tests/test_source_registry.py``
fails on an enabled collector source with no live fixture, so no source is
switched on from a guessed shape.

``lead: true`` on a source sends its items to Leads (curated digests are tier 3,
``references/sources.md`` §3.9).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from engine.brief.fetchers.base import FetchedItem

COLLECTORS = ("rss", "hf_daily_papers", "hf_org", "lab_news")
FIXTURE_EXT = {"rss": "xml", "hf_daily_papers": "json", "hf_org": "json", "lab_news": "html"}
LIVE_FIXTURE_DIR = Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "live"
_CATEGORY = {"newsletters": "newsletters", "research": "research", "ai_labs": "ai"}


def fixture_path(source: dict[str, Any], root: Path = LIVE_FIXTURE_DIR) -> Path:
    """Where the live capture of ``source`` lives."""
    return Path(root) / f"{source['id']}.{FIXTURE_EXT[source['collector']]}"


def has_live_fixture(source: dict[str, Any], root: Path = LIVE_FIXTURE_DIR) -> bool:
    return source.get("collector") in FIXTURE_EXT and fixture_path(source, root).is_file()


def _tag(items: list[FetchedItem], source: dict[str, Any]) -> list[FetchedItem]:
    """Stamp registry provenance on every item; ``lead`` routes it to Leads."""
    for item in items:
        raw = dict(item.raw or {})
        raw["registry_id"] = str(source.get("id"))
        raw["lead"] = bool(source.get("lead"))
        raw.setdefault("feed_label", str(source.get("name") or source.get("id")))
        raw.setdefault("category", _CATEGORY.get(str(source.get("category")), str(source.get("category") or "")))
        if source.get("item_category"):  # a source Luis added (engine/brief/source_overrides.py)
            raw["category"] = str(source["item_category"])
            raw["user_added"] = True
        item.raw = raw
    return items


def parse(source: dict[str, Any], body: bytes, *, now: datetime | None = None,
          max_items: int | None = None) -> list[FetchedItem]:
    """Parse a captured or fetched body with the source's collector. Raises only
    for an unknown collector or a missing optional dependency (feedparser)."""
    collector = source.get("collector")
    limit = max_items if max_items is not None else int(source.get("max_items") or 10)
    url = str(source.get("url") or "")
    if collector == "rss":
        from engine.brief.fetchers.rss import _parse_feed

        items = _parse_feed(body.decode("utf-8", errors="replace"), str(source.get("name") or "rss"),
                            limit, feed_url=url, category=_CATEGORY.get(str(source.get("category"))))
    elif collector == "hf_daily_papers":
        from engine.brief.fetchers.hf_daily_papers import parse_daily_papers

        items = parse_daily_papers(body, feed_url=url, max_items=limit)
    elif collector == "hf_org":
        import json

        from engine.brief.fetchers.huggingface import parse_models_payload

        try:
            payload = json.loads(body)
        except ValueError:
            payload = None
        cutoff = (now or datetime.now(UTC)) - timedelta(days=int(source.get("since_days") or 30))
        items = parse_models_payload(payload, cutoff=cutoff, author=str(source.get("hf_author") or ""))[:limit]
        for item in items:
            item.raw = {**(item.raw or {}), "feed_url": url}
    elif collector == "lab_news":
        from engine.brief.fetchers.lab_news import parse_news_index

        items = parse_news_index(body.decode("utf-8", errors="replace"), base_url=url,
                                 link_pattern=str(source.get("link_pattern") or ""),
                                 label=str(source.get("name") or ""), max_items=limit)
    else:
        raise ValueError(f"unknown collector {collector!r}")
    return _tag(items, source)


async def fetch_live(source: dict[str, Any], client: Any) -> list[FetchedItem]:
    """One plain GET of ``source['url']`` with an ``httpx.AsyncClient``, then parse."""
    url = str(source.get("url") or "")
    if not url.startswith("https://"):
        raise ValueError("collector url must be https")
    resp = await client.get(url)
    resp.raise_for_status()
    return parse(source, resp.content)


def enabled_collector_sources(registry: dict[str, Any]) -> list[dict[str, Any]]:
    """Registry sources the live brief reads through a collector."""
    return [s for s in registry.get("sources") or []
            if isinstance(s, dict) and s.get("status") == "enabled" and s.get("collector") in COLLECTORS]
