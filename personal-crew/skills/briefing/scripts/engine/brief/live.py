"""Live input collection for the morning brief."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from core.config import Settings
from engine.brief import source_overrides, youtube_channels
from engine.brief.fetchers import collectors
from engine.brief.fetchers.arxiv import fetch_arxiv_live
from engine.brief.fetchers.base import FetchedItem
from engine.brief.fetchers.github_releases import fetch_github_releases_live
from engine.brief.fetchers.github_trending import fetch_github_trending_live, fetch_github_trending_page_live
from engine.brief.fetchers.hackernews import fetch_hn_live
from engine.brief.fetchers.huggingface import fetch_huggingface_live
from engine.brief.fetchers.reddit import fetch_reddit_live
from engine.brief.fetchers.rss import fetch_rss_live
from engine.brief.fetchers.youtube import fetch_youtube_live
from engine.brief.weather import NamedWeatherReport, WeatherReport, fetch_weather_live


@dataclass
class LiveBriefInputs:
    items: list[FetchedItem] = field(default_factory=list)
    weather: WeatherReport | None = None
    weather_reports: list[NamedWeatherReport] = field(default_factory=list)
    source_counts: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    # One entry per source attempted this run: "ok" (answered, even if empty) or
    # "error:<reason>". engine/brief/source_health.py turns 3 failed runs in a
    # row into a source_unavailable warning.
    source_outcomes: dict[str, str] = field(default_factory=dict)


async def collect_live_brief_inputs(
    *,
    settings: Settings,
    interests_path: Path,
    youtube_channels_path: Path | None = None,
    source_overrides_path: Path | None = None,
    include_youtube: bool = True,
) -> LiveBriefInputs:
    """Collect current RSS, HN, arXiv, GitHub, Hugging Face, YouTube, Reddit,
    registry collectors and weather, with sanitized failures.

    ``youtube_channels_path`` is the user's channel file
    (``<app>/data/briefing/youtube-channels.json``); None reads the registry
    defaults without writing anything. ``source_overrides_path`` is Luis's
    switches and added sources (``engine/brief/source_overrides.py``), merged in
    memory; None means registry defaults. Neither config file is ever changed.
    """
    output = LiveBriefInputs()
    registry_path = interests_path.parent / "source-registry.yaml"
    raw: dict[str, Any] = {}
    try:
        loaded = yaml.safe_load(interests_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            raw = loaded
    except (OSError, yaml.YAMLError) as exc:
        output.errors.append(f"interests_config:{type(exc).__name__}")
    registry: dict[str, Any] = {}
    try:
        loaded_registry = yaml.safe_load(registry_path.read_text(encoding="utf-8"))
        if isinstance(loaded_registry, dict):
            registry = loaded_registry
    except (OSError, yaml.YAMLError):
        pass  # as before: no registry means no collectors and no toggles
    overrides, override_warnings = source_overrides.load(source_overrides_path)
    raw, registry, merge_warnings = source_overrides.apply_overrides(raw, registry, overrides)
    output.warnings.extend(override_warnings + merge_warnings)

    feeds = raw.get("feeds", {})
    if not isinstance(feeds, dict):
        feeds = {}
    rss_feeds = feeds.get("rss", [])
    rss_max_items = _bounded_int(feeds.get("rss_max_items"), 30)
    if isinstance(rss_feeds, list):
        for index, feed in enumerate(rss_feeds):
            if not isinstance(feed, dict):
                continue
            url = feed.get("url")
            label = feed.get("label", "rss")
            if not isinstance(url, str) or not url.startswith("https://"):
                output.errors.append(f"rss_{index}:invalid_url")
                continue
            # a source Luis added is keyed by its id, so a rename keeps its health count
            source = f"rss:{feed['id']}" if feed.get("id") else f"rss:{label}"
            try:
                items = await fetch_rss_live(
                    url, str(label), max_items=rss_max_items,
                    category=(str(feed["category"]) if feed.get("category") else None),
                    user_agent=(str(feed["user_agent"]) if feed.get("user_agent") else None),
                )
                output.items.extend(source_overrides.tag_feed_items(items, feed))
                output.source_counts[source] = len(items)
                output.source_outcomes[source] = "ok"
                if not items:
                    output.warnings.append(f"source_empty:{source}")
            except Exception as exc:
                output.errors.append(f"rss_{index}:{label}:{type(exc).__name__}")
                output.source_outcomes[source] = f"error:{type(exc).__name__}"

    hn = feeds.get("hackernews", {})
    if not isinstance(hn, dict):
        hn = {}
    keywords_obj = hn.get("keywords", [])
    keywords = [str(value) for value in keywords_obj if isinstance(value, str)] if isinstance(keywords_obj, list) else []
    scan_items = _bounded_int(hn.get("scan_items"), _bounded_int(hn.get("max_items"), 30))
    if isinstance(hn, dict) and bool(hn.get("enabled", True)):
        try:
            items = await fetch_hn_live(
                max_items=_bounded_int(hn.get("max_items"), 30),
                scan_items=scan_items,
                keywords=keywords,
            )
            output.items.extend(items)
            output.source_counts["hackernews"] = len(items)
            output.source_outcomes["hackernews"] = "ok"
            if not items:
                output.warnings.append("source_empty:hackernews")
        except Exception as exc:
            output.errors.append(f"hackernews:{type(exc).__name__}")
            output.source_outcomes["hackernews"] = f"error:{type(exc).__name__}"

    arxiv = feeds.get("arxiv", {})
    if isinstance(arxiv, dict) and bool(arxiv.get("enabled", True)):
        categories_obj = arxiv.get("categories", ["cs.AI"])
        categories = (
            [str(value) for value in categories_obj if isinstance(value, str)]
            if isinstance(categories_obj, list)
            else ["cs.AI"]
        )
        try:
            items = await fetch_arxiv_live(
                categories=categories,
                max_results=_bounded_int(arxiv.get("max_results"), 10),
            )
            output.items.extend(items)
            output.source_counts["arxiv"] = len(items)
            output.source_outcomes["arxiv"] = "ok"
            if not items:
                output.warnings.append("source_empty:arxiv")
        except Exception as exc:
            output.errors.append(f"arxiv:{type(exc).__name__}")
            output.source_outcomes["arxiv"] = f"error:{type(exc).__name__}"

    gh = feeds.get("github_trending", {})
    if isinstance(gh, dict) and bool(gh.get("enabled", True)):
        mode = str(gh.get("mode", "stars_gained"))
        try:
            if mode == "new_repos":
                items = await fetch_github_trending_live(
                    since_days=_bounded_int(gh.get("since_days"), 7),
                    min_stars=max(0, int(gh.get("min_stars", 50)) if isinstance(gh.get("min_stars"), int) else 50),
                    max_items=_bounded_int(gh.get("max_items"), 15),
                )
            else:
                langs_obj = gh.get("languages", [""])
                languages = [str(v) for v in langs_obj if isinstance(v, str)] if isinstance(langs_obj, list) else [""]
                languages = languages or [""]
                # R12-B-D1 (Luis, 2026-10-01): ONE plain read-only GET of the public
                # page per run. Extra language pages would be extra GETs, so only the
                # first is read and the rest are named in a warning.
                if len(languages) > 1:
                    output.warnings.append(
                        f"github_trending_one_get_per_run:{len(languages) - 1}_extra_languages_ignored")
                items = await fetch_github_trending_page_live(
                    since=str(gh.get("since", "daily")),
                    languages=languages[:1],
                    max_items=_bounded_int(gh.get("max_items"), 15),
                )
            output.items.extend(items)
            output.source_counts["github_trending"] = len(items)
            output.source_outcomes["github_trending"] = "ok"
            if not items:
                output.warnings.append("source_empty:github_trending")
        except Exception as exc:
            output.errors.append(f"github_trending:{type(exc).__name__}")
            output.source_outcomes["github_trending"] = f"error:{type(exc).__name__}"

    rel = feeds.get("github_releases", {})
    if isinstance(rel, dict) and bool(rel.get("enabled", False)):
        repos_obj = rel.get("repos", [])
        repos = [str(r) for r in repos_obj if isinstance(r, str)] if isinstance(repos_obj, list) else []
        if repos:
            try:
                items, rel_errors = await fetch_github_releases_live(
                    repos, max_items_per_repo=_bounded_int(rel.get("max_items_per_repo"), 3))
                output.items.extend(items)
                output.errors.extend(rel_errors)
                output.source_counts["github_releases"] = len(items)
                failed = {e.split(":")[1]: e.split(":", 2)[2] for e in rel_errors if e.count(":") >= 2}
                for repo in repos:
                    output.source_outcomes[f"github_releases:{repo}"] = (
                        f"error:{failed[repo]}" if repo in failed else "ok")
                if not items:
                    output.warnings.append("source_empty:github_releases")
            except Exception as exc:
                output.errors.append(f"github_releases:{type(exc).__name__}")
                for repo in repos:
                    output.source_outcomes[f"github_releases:{repo}"] = f"error:{type(exc).__name__}"

    hf = feeds.get("huggingface", {})
    if isinstance(hf, dict) and bool(hf.get("enabled", False)):
        queries_obj = hf.get("queries", [])
        queries = [str(q) for q in queries_obj if isinstance(q, str)] if isinstance(queries_obj, list) else []
        if queries:
            try:
                items = await fetch_huggingface_live(
                    queries,
                    max_items=_bounded_int(hf.get("max_items"), 15),
                    since_days=_bounded_int(hf.get("since_days"), 30),
                )
                output.items.extend(items)
                output.source_counts["huggingface"] = len(items)
                output.source_outcomes["huggingface"] = "ok"
                if not items:
                    output.warnings.append("source_empty:huggingface")
            except Exception as exc:
                output.errors.append(f"huggingface:{type(exc).__name__}")
                output.source_outcomes["huggingface"] = f"error:{type(exc).__name__}"

    yt = feeds.get("youtube", {})
    if not include_youtube and isinstance(yt, dict) and bool(yt.get("enabled", False)):
        output.warnings.append("youtube_skipped:separate_radar_lane")
    if include_youtube and isinstance(yt, dict) and bool(yt.get("enabled", False)):
        # The channel list is the user's file (engine/brief/youtube_channels.py),
        # seeded once from the registry; interests.yaml keeps only the settings.
        try:
            channel_doc, channel_warnings = youtube_channels.load_channels(youtube_channels_path, registry_path)
        except (OSError, yaml.YAMLError) as exc:
            channel_doc = {"schema": youtube_channels.SCHEMA_VERSION, "channels": []}
            channel_warnings = [f"youtube_channels_unreadable:{type(exc).__name__}"]
        output.warnings.extend(channel_warnings)
        channels = youtube_channels.enabled_targets(channel_doc)
        # Keep health keys stable on configured handles. Ego rows are partial;
        # this collector does not infer or cache channel IDs from page markup.
        health_key = {
            str(e.get("channel_id") or e.get("handle")): str(e.get("handle") or e.get("channel_id"))
            for e in channel_doc.get("channels") or [] if isinstance(e, dict)
        }

        def on_channel(target: str, channel_id: str | None, outcome: str) -> None:
            output.source_outcomes[f"youtube:{health_key.get(target, target)}"] = outcome

        if bool(yt.get("transcripts", False)):
            output.warnings.append("youtube_transcripts_manual_only:open_video_in_ego_lite_or_supply_authorized_text")
        if channels:
            try:
                items = await fetch_youtube_live(
                    channels,
                    max_items=_bounded_int(yt.get("max_items"), 10),
                    fetch_transcripts=False,
                    on_channel=on_channel,
                )
                output.items.extend(items)
                output.source_counts["youtube"] = len(items)
                if not items:
                    output.warnings.append("source_empty:youtube")
            except Exception as exc:
                output.errors.append(f"youtube:{type(exc).__name__}")

    rd = feeds.get("reddit", {})
    if isinstance(rd, dict) and bool(rd.get("enabled", False)):
        subs_obj = rd.get("subreddits", [])
        subs = [str(s) for s in subs_obj if isinstance(s, str)] if isinstance(subs_obj, list) else []
        if subs:
            try:
                reddit_outcomes: dict[str, str] = {}
                items = await fetch_reddit_live(
                    subs,
                    listing=str(rd.get("listing", "top")),
                    window=str(rd.get("window", "day")),
                    max_items=_bounded_int(rd.get("max_items"), 10),
                    on_subreddit=lambda sub, outcome: reddit_outcomes.update({sub: outcome}),
                )
                output.items.extend(items)
                output.source_counts["reddit"] = len(items)
                failures = {sub: outcome for sub, outcome in reddit_outcomes.items() if outcome != "ok"}
                output.source_outcomes["reddit"] = "error:partial_or_unavailable" if failures else "ok"
                for sub, outcome in sorted(reddit_outcomes.items()):
                    output.source_outcomes[f"reddit:{sub}"] = outcome
                    if outcome != "ok":
                        output.warnings.append(f"reddit_unavailable:{sub}:{outcome}")
                if not items and not failures:
                    output.warnings.append("source_empty:reddit")
            except Exception as exc:
                output.errors.append(f"reddit:{type(exc).__name__}")
                output.source_outcomes["reddit"] = f"error:{type(exc).__name__}"

    await _collect_registry_sources(registry, output)

    weather_locations = _weather_locations(raw, settings)
    weather_results = await asyncio.gather(
        *(fetch_weather_live(latitude, longitude) for _, latitude, longitude in weather_locations),
        return_exceptions=True,
    )
    for (city, _latitude, _longitude), result in zip(weather_locations, weather_results):
        if isinstance(result, Exception):
            output.errors.append(f"weather_{_slug(city)}:{type(result).__name__}")
            output.source_outcomes[f"weather:{city}"] = f"error:{type(result).__name__}"
            continue
        output.source_outcomes[f"weather:{city}"] = "ok"
        named = NamedWeatherReport(city=city, report=result)
        output.weather_reports.append(named)
    if output.weather_reports:
        output.weather = output.weather_reports[0].report
    return output


async def _collect_registry_sources(registry: dict[str, Any], output: LiveBriefInputs) -> None:
    """Read every enabled collector source of the merged registry (G10-G12, and
    the ``web`` sources Luis added).

    A registry collector source with no live fixture is not fetched, even when
    enabled: its shape was never seen live, so it is named in a warning instead.
    A source Luis added on the panel is exempt; his click is the yes, and a page
    the parser does not match yields no items, never invented ones.
    """
    sources = collectors.enabled_collector_sources(registry if isinstance(registry, dict) else {})
    if not sources:
        return
    import httpx

    async with httpx.AsyncClient(timeout=30, follow_redirects=True,
                                 headers={"User-Agent": "briefings-skill"}) as client:
        for source in sources:
            key = f"collector:{source['id']}"
            if not source.get("user_added") and not collectors.has_live_fixture(source):
                output.warnings.append(f"collector_without_live_fixture:{source['id']}:not_fetched")
                continue
            try:
                items = await collectors.fetch_live(source, client)
            except Exception as exc:
                output.errors.append(f"{key}:{type(exc).__name__}")
                output.source_outcomes[key] = f"error:{type(exc).__name__}"
                continue
            output.items.extend(items)
            output.source_counts[key] = len(items)
            output.source_outcomes[key] = "ok"
            if not items:
                output.warnings.append(f"source_empty:{key}")


def _weather_locations(raw: dict[str, Any], settings: Settings) -> list[tuple[str, float, float]]:
    """Return the primary location plus configured comparison locations."""
    locations: list[tuple[str, float, float]] = [("Barcelona", settings.default_lat, settings.default_lon)]
    weather = raw.get("feeds", {}).get("weather", {})
    configured = weather.get("locations", []) if isinstance(weather, dict) else []
    if not isinstance(configured, list):
        return locations
    seen = {"barcelona"}
    for entry in configured:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("name", "")).strip()
        latitude = entry.get("latitude")
        longitude = entry.get("longitude")
        if not name or not isinstance(latitude, (int, float)) or not isinstance(longitude, (int, float)):
            continue
        key = name.casefold()
        if key in seen:
            continue
        seen.add(key)
        locations.append((name, float(latitude), float(longitude)))
    return locations


def _slug(value: str) -> str:
    return "".join(char.lower() if char.isalnum() else "_" for char in value).strip("_") or "location"


def _bounded_int(raw: object, default: int) -> int:
    value = raw if isinstance(raw, int) and not isinstance(raw, bool) else default
    return max(1, min(value, 50))
