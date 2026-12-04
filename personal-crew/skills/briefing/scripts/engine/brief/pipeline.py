"""Brief pipeline: fetch → quarantine → embed → rank → output.

Orchestrates the morning-brief data collection (PLAN §10.2).
All untrusted content flows through quarantine (SI-1);
flagged items are excluded from ranking.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

from engine.brief.digest import build_digest
from engine.brief.embedder import EmbedClient, create_embed_client
from engine.brief.fetchers.arxiv import fetch_arxiv_from_xml
from engine.brief.fetchers.base import FetchedItem
from engine.brief.fetchers.hackernews import fetch_hn_from_json
from engine.brief.fetchers.rss import fetch_rss_from_xml
from engine.brief.leads import lead_label, split_leads
from engine.brief.published import parse_published, published_iso
from engine.brief.ranker import RankedItem, RankerConfig, TopicConfig, rank_items, _matching_topics, _score_against_topics
from engine.brief.verification import (
    has_curated_anchor,
    is_primary_source,
    source_domain,
    title_similarity,
    trusted_domains_from_feed_urls,
    verify_item,
)
from engine.brief.weather import NamedWeatherReport, WeatherReport, fetch_weather_from_json
from engine.planner.day import (
    DayPlanInput,
    DayPlanner,
    DayRecommendation,
    OfflineDayPlanner,
    PlannerNewsItem,
)
from quarantine.card import QuarantineCard
from quarantine.heuristics import SimpleSource
from quarantine.quar import run_quarantine

# Skill-local ranking config (moved from the agents repository's configs/).
INTERESTS_PATH = Path(__file__).resolve().parents[3] / "config" / "interests.yaml"
MAX_LEADS = 20


@dataclass
class BriefOutput:
    weather: WeatherReport | None = None
    weather_comparison: list[NamedWeatherReport] = field(default_factory=list)
    source_counts: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    news: list[RankedItem] = field(default_factory=list)
    recommendations: list[DayRecommendation] = field(default_factory=list)
    saved_papers: list[SavedPaper] = field(default_factory=list)
    # Tier-3 forum threads and digests (leads.py): quarantined, never ranked or cited.
    leads: list[dict[str, Any]] = field(default_factory=list)
    planner_source: str = "none"
    verification: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(
            {
                "weather": (
                    {
                        "location": self.weather.location,
                        "one_liner": self.weather.one_liner,
                        "current_temp_c": self.weather.current_temp_c,
                        "high_c": self.weather.high_c,
                        "low_c": self.weather.low_c,
                        "rain_windows": [
                            {"start": rw.start, "end": rw.end, "max_mm": rw.max_precipitation_mm}
                            for rw in self.weather.rain_windows
                        ],
                    }
                    if self.weather
                    else None
                ),
                "weather_comparison": [
                    {
                        "city": named.city,
                        "location": named.report.location,
                        "current_weather": named.report.current_weather,
                        "current_temp_c": named.report.current_temp_c,
                        "high_c": named.report.high_c,
                        "low_c": named.report.low_c,
                        "rain_windows": [
                            {"start": rw.start, "end": rw.end, "max_mm": rw.max_precipitation_mm}
                            for rw in named.report.rain_windows
                        ],
                    }
                    for named in self.weather_comparison
                ],
                "source_counts": self.source_counts,
                "warnings": self.warnings,
                "verification": self.verification,
                "news": [
                    {
                        "card_id": n.card_id,
                        "source_type": n.source_type,
                        "source_ref": n.source_ref,
                        "title": n.title,
                        "summary": n.summary,
                        "score": round(n.score, 3),
                        "matched_topics": list(n.matched_topics),
                        "verification": n.verification,
                        "category": str(getattr(n, "category", "") or ""),
                        "published_at": getattr(n, "published_at", None),
                    }
                    for n in self.news
                ],
                "recommendations": [
                    {"title": r.title, "rationale": r.rationale} for r in self.recommendations
                ],
                "saved_papers": [
                    {
                        "arxiv_id": paper.arxiv_id,
                        "title": paper.title,
                        "status": paper.status,
                    }
                    for paper in self.saved_papers
                ],
                "leads": self.leads,
                "planner_source": self.planner_source,
                "errors": self.errors,
            },
            indent=2,
            ensure_ascii=False,
        )


@dataclass(frozen=True)
class SavedPaper:
    arxiv_id: str
    title: str
    status: str


def _load_ranker_config(path: Path | None = None) -> RankerConfig:
    """Load interests.yaml and build RankerConfig."""
    p = path or INTERESTS_PATH
    if not p.exists():
        return RankerConfig()
    with open(p) as f:
        data: dict[str, Any] = yaml.safe_load(f) or {}

    topics_raw = data.get("topics", [])
    topics = [
        TopicConfig(name=t["name"], weight=float(t["weight"]), keywords=t.get("keywords", []))
        for t in topics_raw
    ]
    ranking = data.get("ranking", {})
    feed_urls = [
        str(feed.get("url"))
        for feed in (data.get("feeds", {}).get("rss", []) if isinstance(data.get("feeds"), dict) else [])
        if isinstance(feed, dict) and isinstance(feed.get("url"), str)
    ]
    return RankerConfig(
        topics=topics,
        top_n=int(ranking.get("top_n", 10)),
        cosine_threshold=float(ranking.get("dedupe", {}).get("cosine_threshold", 0.85)),
        freshness_hours=max(1, min(int(ranking.get("freshness_hours", 72)), 168)),
        muted_terms=data.get("muted_terms", []),
        curated_domains=tuple(sorted(trusted_domains_from_feed_urls(feed_urls))),
        allow_single_curated_source=bool(ranking.get("allow_single_curated_source", True)),
    )


def _quarantine_item(item: FetchedItem, quar_client: Any) -> QuarantineCard:
    """Run a single fetched item through quarantine heuristics + QUAR model."""
    from quarantine.card import SourceType

    # Normalise source_type: map to valid SourceType literal
    valid_types: dict[str, SourceType] = {
        "rss": "rss",
        "hackernews": "hackernews",
        "arxiv": "arxiv",
        "web": "web",
        "email": "email",
        "message": "message",
        "image": "image",
    }
    st = valid_types.get(item.source_type, "web")
    source = SimpleSource(text=item.text, links=item.links)
    return run_quarantine(
        client=quar_client,
        source=source,
        source_type=st,
        source_ref=item.source_ref,
    )
def _verify_ranked_news(
    ranked: list[RankedItem],
    items: list[FetchedItem],
    cards: list[QuarantineCard],
    config: RankerConfig,
) -> tuple[list[RankedItem], dict[str, Any]]:
    """Verify candidates and use independent sources when one source is weak."""
    item_by_ref = {item.source_ref: item for item in items if item.source_ref}
    card_by_ref = {card.source_ref: card for card in cards if card.source_ref and not card.is_flagged}
    item_list = list(item_by_ref.values())
    verification_cache: dict[str, Any] = {}
    verified: list[RankedItem] = []
    failures: dict[str, int] = {}
    cross_checked = 0
    primary_verified = 0
    curated_feed_verified = 0
    provider_feed_verified = 0
    ego_visible_page_verified = 0

    for candidate in ranked:
        related = [
            item for item in item_list
            if title_similarity(candidate.title, item.title) >= 0.45
        ]
        if not related and candidate.source_ref in item_by_ref:
            related = [item_by_ref[candidate.source_ref]]
        passing: list[tuple[FetchedItem, Any]] = []
        for item in related:
            if not item.source_ref:
                continue
            if item.source_ref not in verification_cache:
                verification_cache[item.source_ref] = verify_item(
                    item, trusted_domains=set(config.curated_domains)
                )
            result = verification_cache[item.source_ref]
            if result.ok:
                passing.append((item, result))

        domains = {source_domain(item.source_ref) for item, _result in passing}
        primary = [(item, result) for item, result in passing if is_primary_source(item.source_ref)]
        if primary:
            chosen, _result = next(
                ((item, result) for item, result in primary if item.source_ref == candidate.source_ref),
                primary[0],
            )
            status = "verified_primary_source"
            primary_verified += 1
        elif len(domains) >= 2:
            chosen, _result = next(
                ((item, result) for item, result in passing if item.source_ref == candidate.source_ref),
                passing[0],
            )
            status = "cross_checked"
            cross_checked += 1
        elif config.allow_single_curated_source and any(
            has_curated_anchor(item, set(config.curated_domains)) for item, _result in passing
        ):
            chosen, chosen_result = next(
                ((item, result) for item, result in passing if item.source_ref == candidate.source_ref),
                passing[0],
            )
            if getattr(chosen_result, "reason", "") == "verified_provider_feed":
                # youtube / reddit: the evidence is membership in the provider
                # feed, never a page-verified claim. Keep the label honest.
                status = "verified_provider_feed"
                provider_feed_verified += 1
            elif getattr(chosen_result, "reason", "") == "verified_ego_visible_page":
                status = "verified_ego_visible_page"
                ego_visible_page_verified += 1
            else:
                status = "verified_curated_feed"
                curated_feed_verified += 1
        else:
            reason = "needs_independent_corroboration" if passing else "no_source_evidence"
            failures[reason] = failures.get(reason, 0) + 1
            continue

        card = card_by_ref.get(chosen.source_ref)
        if card is None:
            failures["missing_verified_card"] = failures.get("missing_verified_card", 0) + 1
            continue
        chosen_item = item_by_ref.get(chosen.source_ref)
        chosen_raw = (chosen_item.raw if chosen_item is not None else None) or {}
        verified.append(replace(
            candidate,
            source_ref=chosen.source_ref,
            title=card.title,
            summary=card.summary,
            score=_score_against_topics(f"{card.title} {card.summary}", config.topics),
            matched_topics=sorted({name for name, _keyword, _weight in _matching_topics(f"{card.title} {card.summary}", config.topics)}),
            verification=status,
            category=str(chosen_raw.get("category") or ""),
        ))
        if len(verified) >= config.top_n:
            break

    return verified, {
        "policy": (
            "primary source with claim evidence, or two independent supporting domains; "
            "a single page-verified source from a configured feed publishes as "
            "verified_curated_feed unless allow_single_curated_source is false; "
            "YouTube items use Ego Lite's verified visible-page row, not an API "
            "or provider feed; forum threads and digests are "
            "leads, never published or counted as corroboration"
        ),
        "verified": len(verified),
        "primary_verified": primary_verified,
        "cross_checked": cross_checked,
        "curated_feed_verified": curated_feed_verified,
        "provider_feed_verified": provider_feed_verified,
        "ego_visible_page_verified": ego_visible_page_verified,
        "dropped": len(ranked) - len(verified),
        "failure_reasons": failures,
    }




def _item_published_at(item: FetchedItem) -> datetime | None:
    raw = item.raw or {}
    return parse_published(raw.get("published_at") or raw.get("published") or raw.get("time"))


def _with_published(news: list[RankedItem], items: list[FetchedItem]) -> list[RankedItem]:
    """Give each story its source's publish date (UTC ISO); None when the source gave none."""
    by_ref = {item.source_ref: item for item in items if item.source_ref}
    return [
        replace(n, published_at=published_iso(_item_published_at(by_ref[n.source_ref])))
        if n.source_ref in by_ref else n
        for n in news
    ]


def _fresh_items(items: list[FetchedItem], freshness_hours: int) -> tuple[list[FetchedItem], int]:
    cutoff = datetime.now(UTC) - timedelta(hours=freshness_hours)
    fresh: list[FetchedItem] = []
    stale_count = 0
    for item in items:
        published = _item_published_at(item)
        if published is not None and published < cutoff:
            stale_count += 1
            continue
        fresh.append(item)
    return fresh, stale_count


def run_brief_pipeline(
    *,
    quar_client: Any,
    embed_client: EmbedClient | None = None,
    planner: DayPlanner | None = None,
    rss_fixtures: dict[str, str] | None = None,
    hn_fixture: list[dict[str, Any]] | None = None,
    arxiv_fixture: str | None = None,
    weather_fixture: str | None = None,
    fetched_items: list[FetchedItem] | None = None,
    weather_report: WeatherReport | None = None,
    weather_reports: list[NamedWeatherReport] | None = None,
    source_counts: dict[str, int] | None = None,
    initial_warnings: list[str] | None = None,
    initial_errors: list[str] | None = None,
    interests_path: Path | None = None,
    verified_only: bool = False,
) -> BriefOutput:
    """Run the full brief pipeline offline with fixtures."""
    output = BriefOutput(
        errors=list(initial_errors or []),
        warnings=list(initial_warnings or []),
        source_counts=dict(source_counts or {}),
    )
    ranker_config = _load_ranker_config(interests_path)
    emb = embed_client or create_embed_client()
    day_planner = planner or OfflineDayPlanner()

    # 1. Fetch
    all_items: list[FetchedItem] = []
    if fetched_items:
        all_items.extend(fetched_items)
    if rss_fixtures:
        for label, xml in rss_fixtures.items():
            all_items.extend(fetch_rss_from_xml(xml, label))
    if hn_fixture:
        all_items.extend(fetch_hn_from_json(hn_fixture))
    if arxiv_fixture:
        all_items.extend(fetch_arxiv_from_xml(arxiv_fixture))

    # 2. Drop stale feed entries before quarantine and ranking.
    all_items, stale_count = _fresh_items(all_items, ranker_config.freshness_hours)
    if stale_count:
        output.warnings.append(f"stale_items_dropped:{stale_count}")

    # 3. Quarantine every fresh item
    cards: list[QuarantineCard] = []
    for item in all_items:
        try:
            card = _quarantine_item(item, quar_client)
            if not card.is_flagged and item.title:
                # Deterministic fallback digest — built from already-quarantined
                # content, no model/tools (SI-1/SI-2). Only fills gaps the QUAR
                # model left empty; a real model summary is never overwritten.
                fallback_summary = card.summary or build_digest(item.title, item.text)
                card = card.model_copy(update={
                    "title": card.title or item.title,
                    "summary": fallback_summary or item.title,
                })
            cards.append(card)
        except Exception as exc:
            # Only the exception TYPE — its message can embed untrusted content (SI-1/SI-6).
            output.errors.append(f"quarantine failed for {item.source_ref}: {type(exc).__name__}")

    # 3. Separate flagged from clean, then leads from news. Leads are tier 3
    # (references/sources.md §3.9): never ranked, never cited, and never counted
    # as corroboration, so they are also kept out of verification below.
    clean_cards = [c for c in cards if not c.is_flagged]
    news_items, lead_items = split_leads(all_items)
    lead_by_ref = {item.source_ref: item for item in lead_items if item.source_ref}
    lead_cards = [c for c in clean_cards if c.source_ref in lead_by_ref]
    clean_cards = [c for c in clean_cards if c.source_ref not in lead_by_ref]
    output.leads = [
        {
            "source_ref": card.source_ref,
            "title": card.title,
            "summary": card.summary,
            "seen_on": lead_label(lead_by_ref[card.source_ref]),
            "source_type": lead_by_ref[card.source_ref].source_type,
            "published_at": str((lead_by_ref[card.source_ref].raw or {}).get("published_at") or ""),
            "use": "lead only: find the artifact it points at before citing anything",
        }
        for card in lead_cards
    ][:MAX_LEADS]

    # 4. Embed clean news cards
    texts = [f"{c.title} {c.summary}" for c in clean_cards]
    embeddings = emb.embed(texts) if texts else []

    # 5. Rank + dedupe. Live verified runs inspect a wider candidate pool so a
    # failed source check can be replaced by the next relevant story.
    selection_config = (
        replace(ranker_config, top_n=max(ranker_config.top_n * 3, ranker_config.top_n))
        if verified_only
        else ranker_config
    )
    ranked = rank_items(clean_cards, embeddings, selection_config)
    if verified_only:
        verified_news, verification = _verify_ranked_news(
            ranked, news_items, clean_cards, ranker_config
        )
        output.news = verified_news
        output.verification = verification
        if verification["dropped"]:
            output.warnings.append(f"verification_dropped:{verification['dropped']}")
    else:
        output.news = ranked
        output.verification = {
            "policy": "verification not enabled for offline pipeline run",
            "verified": 0,
            "dropped": 0,
        }
    output.news = _with_published(output.news, all_items)

    # 6. Weather
    if weather_report is not None:
        output.weather = weather_report
    elif weather_fixture:
        try:
            output.weather = fetch_weather_from_json(weather_fixture)
        except Exception as exc:
            output.errors.append(f"weather parse failed: {type(exc).__name__}")
    if weather_reports:
        output.weather_comparison = list(weather_reports)
    elif output.weather is not None:
        output.weather_comparison = [NamedWeatherReport(city="Barcelona", report=output.weather)]

    # 7. Planner pass (fake ORCH offline by default; real ORCH only when caller opts in)
    try:
        output.recommendations = day_planner.plan(_planner_input(output))
        output.planner_source = day_planner.source
    except Exception as exc:
        output.errors.append(f"planner failed: {type(exc).__name__}")

    return output


def _planner_input(output: BriefOutput) -> DayPlanInput:
    weather = output.weather.one_liner if output.weather is not None else None
    rain_windows = (
        tuple(f"{rw.start[11:16]}-{rw.end[11:16]}" for rw in output.weather.rain_windows)
        if output.weather is not None
        else ()
    )
    news = tuple(
        PlannerNewsItem(
            card_id=item.card_id,
            title=item.title,
            summary=item.summary,
            score=item.score,
        )
        for item in output.news
    )
    return DayPlanInput(
        weather=weather,
        rain_windows=rain_windows,
        news=news,
        errors=tuple(output.errors),
    )
