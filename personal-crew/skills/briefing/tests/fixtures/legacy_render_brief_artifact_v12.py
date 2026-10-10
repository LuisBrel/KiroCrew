#!/usr/bin/env python3
"""Render the news-brief artifact in the v12 layout, plus a YouTube tab.

Keeps the v12 shell (hero, At-a-glance stats, Weather, tabbed panels with filter
pills and 2/3/4-column news cards) and adds:

  * a YouTube tab -- curated takeaways, links from the description, link-out only
  * Local / Economy / Needs-attention panels driven by real item categories
  * a Changes-since-previous tab from the brief payload
  * a Leads tab: forum threads and digests (tier 3), shown as pointers only,
    never ranked or cited as news (references/sources.md §3.9)

Takeaways come from ``engine.brief.curate.LocalCurator`` when a local model is
reachable (condense-only, no tools); otherwise from the deterministic
knowledge-scored extractor. "Why it matters" is only rendered when the curator
produced it -- nothing is invented to fill the slot.

Playback is not attempted: the dashboard strips <iframe> and restricts frame-src.
"""

from __future__ import annotations

import argparse
import asyncio
import html
import json
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

from app_paths import (  # noqa: E402
    INTERESTS_PATH, REGISTRY_PATH, SOURCE_OVERRIDES_PATH, YOUTUBE_CHANNELS_PATH, use_agent_core)

# Agent Core is optional here: it only supplies the local-model settings, and
# the brief JSON directory can be passed with --briefs-dir.
try:
    APP_ROOT = use_agent_core()
except RuntimeError:
    APP_ROOT = None

from engine.brief import youtube_channels  # noqa: E402
from engine.brief.curate import LocalCurator  # noqa: E402
from engine.brief.textutil import strip_html  # noqa: E402
from engine.brief.fetchers.rss import fetch_rss_live  # noqa: E402
from engine.brief.fetchers.youtube import (  # noqa: E402
    extract_highlights,
    fetch_transcript,
    fetch_youtube_live,
)
from engine.brief.interests import topic_keywords, transcript_langs  # noqa: E402

THEME = SCRIPTS_DIR.parent / "assets" / "brief-theme.css"

MOBILE_READER_CSS = """
@media(max-width:480px){
  .brief{padding:16px;font-size:16px;line-height:1.6}.brief h1{font-size:28px}.brief h2{font-size:19px;margin-top:22px}
  .tabs{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}.tabs::-webkit-scrollbar{display:none}
  .tab-btn{flex:0 0 auto;min-height:44px;white-space:nowrap}.toolbar{align-items:flex-start}.toolbar .spacer{display:none}
  .toolbar button{font-size:13px;min-height:44px}.toolbar #twoCols,.toolbar #threeCols,.toolbar #fourCols{display:none}
  .story summary{min-height:56px;padding:15px 14px}.story-title{font-size:16px;line-height:1.35}.story-body{padding:14px}
  .story-body p,.why{font-size:16px;line-height:1.6}.meta,.source{font-size:13px}
  .brief .yt-links{flex-wrap:nowrap;overflow-x:auto}.yt-links a{flex:0 0 auto}
}
"""

# Plain-language evidence labels -- they answer "how do we know this is real?"
# without leaking internal status codes into the card.
_EVIDENCE_GLOSS = {
    "verified_primary_source": "published by the source itself",
    "cross_checked": "confirmed by two independent sources",
    "verified_curated_feed": "from a trusted feed, page reachable",
    "verified_provider_feed": "from the provider's own feed",
    "unverified": "not independently confirmed",
}

_DOMAIN_CATEGORIES: list[tuple[tuple[str, ...], str]] = [
    (("barcelona.cat", "ajuntament.barcelona.cat", "aerobiologia.cat", "catalannews.com"), "local"),
    (("ecb.europa.eu", "democrata.es", "euronews.com", "ft.com", "bloomberg.com"), "economy"),
    (("krebsonsecurity.com", "bleepingcomputer.com", "therecord.media", "isc.sans.edu",
      "cisa.gov", "thehackernews.com"), "security"),
    (("kubernetes.io", "github.blog", "blog.rust-lang.org", "lobste.rs", "hnrss.org",
      "stackoverflow.blog", "hacks.mozilla.org", "blog.python.org"), "engineering"),
    (("openai.com", "research.google", "microsoft.com", "huggingface.co",
      "developer.nvidia.com", "arxiv.org"), "ai"),
    (("news.harvard.edu", "nutritionfacts.org"), "health"),
    (("warontherocks.com",), "geopolitics"),
    (("bbci.co.uk",), "world"),
    (("theguardian.com",), "world"),
]
_TITLE_CATEGORIES: list[tuple[tuple[str, ...], str]] = [
    (("cve", "vulnerab", "ransomware", "exploit", "breach", "patch", "zero-day"), "security"),
    (("kubernetes", "rust ", "python ", "compiler", "database", "sdk", "api ", "release of"), "engineering"),
    (("llm", "gpt", "model", "neural", "ai ", "deepmind", "gemini", "claude", "openai"), "ai"),
    (("ecb", "inflation", "rate", "market", "economy", "price", "stocks", "euro"), "economy"),
    (("barcelona", "catalonia", "spain"), "spain"),
    (("clinical", "health", "disease", "vaccine", "nutrition", "outbreak"), "health"),
    (("nato", "sanction", "ukraine", "russia", "china", "diplom", "geopolit"), "geopolitics"),
]
CATEGORY_LABELS = {
    "local": "Local", "economy": "Economy", "geopolitics": "Geopolitics", "europe": "Europe",
    "spain": "Spain", "world": "World", "health": "Health", "security": "Security",
    "engineering": "Engineering", "ai": "AI", "github": "GitHub", "releases": "Releases",
    "other": "Other",
}


# Takeaways are grouped under these sections, in this order, by keyword match.
_TAKEAWAY_SECTIONS: list[tuple[str, tuple[str, ...]]] = [
    ("Models & releases", ("release", "released", "launch", "shipped", "available",
                           "version", "rollout", "announc", "checkpoint", "weights")),
    ("Benchmarks & capability", ("benchmark", "score", "eval", "outperform", "state of the art",
                                 "sota", "leaderboard", "mmlu", "swe-bench", "performance")),
    ("Research & DeepMind", ("deepmind", "research", "paper", "recursive", "rsi", "study",
                             "published", "arxiv")),
    ("Open source & tooling", ("open source", "open-source", "github", "repo", "hugging face",
                               "license", "sdk", "api", "tool", "framework", "cli")),
    ("Business & funding", ("funding", "raise", "valuation", "revenue", "deal", "partner",
                            "acquisition", "ipo", "price", "cost", "subscription")),
    ("Safety & policy", ("safety", "regulat", "policy", "ban", "lawsuit", "alignment", "risk",
                         "ethic", "guardrail", "compliance")),
]
_TAKEAWAY_FALLBACK = "Other signals"


def _section_for(line: str) -> str:
    """The section whose keywords match a bullet most, not merely first.

    A single pass with first-match-wins let one broad keyword steal a bullet
    ("announced" sent a safety story to Models & releases). Scoring every
    section and taking the strongest match fixes that; ties keep the declared
    order, so the result stays deterministic.
    """
    low = line.casefold()
    best_name, best_score = _TAKEAWAY_FALLBACK, 0
    for label, keys in _TAKEAWAY_SECTIONS:
        score = sum(1 for key in keys if key in low)
        if score > best_score:
            best_name, best_score = label, score
    return best_name


def _group_highlights(highlights: list[str]) -> list[dict]:
    """Bucket takeaways into labelled sections, preserving first-seen order."""
    buckets: dict[str, list[str]] = {}
    order: list[str] = []
    for line in highlights:
        name = _section_for(line)
        if name not in buckets:
            buckets[name] = []
            order.append(name)
        buckets[name].append(line)
    preferred = [label for label, _ in _TAKEAWAY_SECTIONS if label in buckets]
    if _TAKEAWAY_FALLBACK in buckets:
        preferred.append(_TAKEAWAY_FALLBACK)
    return [{"name": name, "bullets": buckets[name]} for name in preferred]


def _esc(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def _domain(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").removeprefix("www.")
    except ValueError:
        return ""


def _category(item: dict) -> str:
    declared = str(item.get("category_hint") or item.get("category") or "").strip()
    if declared in CATEGORY_LABELS:
        return declared
    domain = _domain(str(item.get("url") or ""))
    for domains, slug in _DOMAIN_CATEGORIES:
        if any(domain == d or domain.endswith("." + d) for d in domains):
            return slug
    title = str(item.get("title") or "").casefold()
    for keys, slug in _TITLE_CATEGORIES:
        if any(k in title for k in keys):
            return slug
    return "other"


def _weather_emoji(text: str, *, rain: bool = False) -> str:
    t = (text or "").casefold()
    if "thunder" in t or "storm" in t:
        return "⛈️"
    if "snow" in t or "sleet" in t:
        return "🌨️"
    if "fog" in t or "mist" in t:
        return "🌫️"
    if rain or "rain" in t or "drizzle" in t or "shower" in t:
        return "🌧️"
    if "overcast" in t:
        return "☁️"
    if "partly" in t:
        return "⛅"
    if "mainly clear" in t or "mostly clear" in t:
        return "🌤️"
    if "clear" in t or "sunny" in t:
        return "☀️"
    if "cloud" in t:
        return "☁️"
    return "🌡️"


def _rain_line(windows: list[dict]) -> str:
    usable = [w for w in windows if isinstance(w, dict) and w.get("start")]
    if not usable:
        return "☀️ No rain window"
    best = max(usable, key=lambda w: float(w.get("max_mm") or 0))
    start = str(best.get("start") or "")[-5:]
    end = str(best.get("end") or "")[-5:]
    return f"🌧️ Rain {start}–{end}" if start and end else "🌧️ Rain later"


def _latest_brief(briefs_dir: Path) -> dict | None:
    if not briefs_dir.exists():
        return None
    candidates = []
    for path in briefs_dir.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data.get("brief"), dict):
                candidates.append((data.get("generated_at", ""), data))
        except (OSError, json.JSONDecodeError):
            continue
    return max(candidates, key=lambda row: row[0])[1] if candidates else None


def _news_rows(brief: dict, curator: LocalCurator | None) -> list[dict]:
    rows = []
    items = [i for i in brief.get("news", []) if isinstance(i, dict)]
    total = len(items)
    for pos, item in enumerate(items, 1):
        verification = str(item.get("verification") or "")
        row = {
            "title": strip_html(item.get("title")) or "untitled",
            "summary": strip_html(item.get("summary")),
            "url": str(item.get("source_ref") or ""),
            "source": _domain(str(item.get("source_ref") or "")),
            "change": str(item.get("change_status") or "new"),
            "evidence": _EVIDENCE_GLOSS.get(verification, verification or "unverified"),
            "why": "",
            "category_hint": str(item.get("category") or ""),
        }
        row["category"] = _category(row)
        if item.get("why_source") == "model" and item.get("why"):
            row["why"] = strip_html(item["why"])  # run_brief already asked the model
        elif curator is not None and curator.configured:
            row["why"] = curator.why_it_matters(row["title"], row["summary"]) or ""
        rows.append(row)
        if pos == 1 or pos % 5 == 0 or pos == total:
            print(f"[news] {pos}/{total} why-it-matters done", flush=True)
    return rows


def _interests() -> dict:
    path = INTERESTS_PATH
    try:
        import yaml

        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _category_feeds() -> dict[str, list[tuple[str, str]]]:
    """RSS feeds the run would read, grouped by their declared ``category``.

    Luis's switches and added sources apply here too (read-only), so a feed he
    turned off is not fetched by this fallback either.
    """
    from engine.brief import source_overrides

    raw, _registry, _warnings = source_overrides.effective_config(
        INTERESTS_PATH, REGISTRY_PATH, SOURCE_OVERRIDES_PATH)
    feeds = (raw.get("feeds") or {}).get("rss") or []
    out: dict[str, list[tuple[str, str]]] = {}
    if not isinstance(feeds, list):
        return out
    for feed in feeds:
        if not isinstance(feed, dict):
            continue
        category = str(feed.get("category") or "").strip()
        url = str(feed.get("url") or "").strip()
        if category and url.startswith("https://"):
            out.setdefault(category, []).append((str(feed.get("label") or category), url))
    return out


def _configured_channels() -> list[str]:
    """Enabled channels from the user's channel file (data/briefing/youtube-channels.json).

    Seeded once from the registry; a missing or invalid file falls back to the
    registry defaults with a printed notice, never a crash.
    """
    try:
        doc, warnings = youtube_channels.read_channels(YOUTUBE_CHANNELS_PATH, REGISTRY_PATH)
    except Exception as exc:  # noqa: BLE001 - the YouTube tab is optional
        print(f"[youtube] channel list unreadable ({type(exc).__name__}); YouTube tab left empty", flush=True)
        return []
    for warning in warnings:
        print(f"[youtube] {warning}", flush=True)
    return youtube_channels.enabled_targets(doc)


async def _feed_rows(feeds: list[tuple[str, str]], category: str, curator: LocalCurator | None,
                     per_feed: int = 6, limit: int = 8) -> list[dict]:
    """Live rows for a panel the ranked news list did not fill.

    The local/economy feeds are curated in config but their stories are usually
    not what the AI-research topic ranking rewards, so they can lose the top-N
    cut. Rather than render an empty panel, fetch them directly -- same
    configured feeds, same best-effort curation, labelled honestly.
    """
    rows: list[dict] = []
    for label, url in feeds:
        try:
            items = await fetch_rss_live(url, label, max_items=per_feed)
        except Exception:
            continue
        for item in items:
            text = str(item.text or "")
            summary = (text.split("\n\n", 1)[-1] if "\n\n" in text else text).strip()
            row = {
                "title": strip_html(item.title) or "untitled",
                "summary": strip_html(summary)[:400],
                "url": str(item.source_ref or ""),
                "source": _domain(str(item.source_ref or "")),
                "change": "live",
                "evidence": _EVIDENCE_GLOSS["verified_curated_feed"],
                "why": "",
                "category": category,
                "category_hint": category,
            }
            if curator is not None and curator.configured:
                row["why"] = curator.why_it_matters(row["title"], row["summary"]) or ""
            rows.append(row)
            if len(rows) >= limit:
                return rows
    return rows


async def _youtube_rows(channels: list[str], limit: int, curator: LocalCurator | None,
                        transcript_limit: int, deterministic_fallback: bool,
                        *, langs: tuple[str, ...] = ("en",),
                        keywords: list[str] | None = None) -> tuple[list[dict], bool]:
    items = await fetch_youtube_live(list(channels), max_items=limit, fetch_transcripts=False)
    rows = []
    curated_used = False
    # transcript_limit is per channel, as in live.py and interests.yaml; it was
    # global here, so a second channel never got a transcript.
    per_channel: dict[str, int] = {}
    for index, item in enumerate(items):
        raw = item.raw or {}
        takeaways: list[str] = []
        channel_key = str(raw.get("channel_id") or raw.get("channel_name") or "")
        wants_transcript = per_channel.get(channel_key, 0) < transcript_limit
        print(f"[youtube] {index + 1}/{len(items)} "
              f"{'transcript+curate' if wants_transcript else 'feed-only'}", flush=True)
        if wants_transcript:
            per_channel[channel_key] = per_channel.get(channel_key, 0) + 1
            vid = str(raw.get("video_id") or "")
            text = fetch_transcript(vid, langs=langs) if vid else None
            if text:
                if curator is not None and curator.configured:
                    takeaways = curator.takeaways(item.title, text, limit=6) or []
                    curated_used = curated_used or bool(takeaways)
                if not takeaways and deterministic_fallback:
                    takeaways = extract_highlights(text, keywords=keywords, limit=6)
        rows.append({
            "title": strip_html(item.title),
            "channel": str(raw.get("channel_name") or raw.get("channel_id") or ""),
            "published": str(raw.get("published_at") or "")[:10],
            "url": item.source_ref,
            "takeaways": takeaways,
            "sections": _group_highlights(takeaways),
            "links": [{"label": l, "url": u} for l, u in item.links][:8],
        })
    return rows, curated_used


def _card(item: dict, index: int) -> str:
    cat = CATEGORY_LABELS.get(item["category"], "Other")
    if item.get("why"):
        box = f'<div class="why"><strong>Why it matters:</strong> {_esc(item["why"])}</div>'
    else:
        box = f'<div class="why"><strong>Evidence:</strong> {_esc(item["evidence"])}</div>'
    return (
        '<details open class="card story" data-cat="' + _esc(item["category"]) + '"><summary>'
        + f'<span class="rank">{index:02d}</span>'
        + f'<span><span class="story-title">{_esc(item["title"])}</span> '
        + f'<span class="badge">{_esc(cat)}</span></span>'
        + '<span aria-hidden="true"></span></summary>'
        + f'<div class="story-body"><p>{_esc(item["summary"])}</p>{box}'
        + f'<div class="meta"><span class="state">{_esc(item["change"])}</span> · {_esc(item["evidence"])}</div>'
        + f'<a class="source" href="{_esc(item["url"])}" target="_blank" rel="noopener noreferrer">'
        + 'Source for verification ↗</a></div></details>'
    )


def _news_panel(rows: list[dict], *, panel_id: str, heading: str, subtitle: str,
                pills: bool, controls: bool) -> str:
    cards = "".join(_card(r, i) for i, r in enumerate(rows, 1)) or '<p class="meta">Nothing in this section for this run.</p>'
    tools = ""
    if controls:
        tools = ('<span class="spacer"></span>'
                 '<button type="button" id="twoCols">2 columns</button>'
                 '<button type="button" id="threeCols" class="active">3 columns</button>'
                 '<button type="button" id="fourCols">4 columns</button>'
                 '<button type="button" id="expandAll">Expand all</button>'
                 '<button type="button" id="collapseAll">Collapse all</button>')
    pill_row = ""
    if pills:
        counts: dict[str, int] = {}
        for r in rows:
            counts[r["category"]] = counts.get(r["category"], 0) + 1
        order = sorted(counts, key=lambda c: (-counts[c], CATEGORY_LABELS.get(c, c)))
        buttons = [f'<button type="button" class="active" data-filter="all">All {len(rows)}</button>']
        buttons += [f'<button type="button" data-filter="{_esc(c)}">{_esc(CATEGORY_LABELS.get(c, c))} · {counts[c]}</button>'
                    for c in order]
        pill_row = f'<div class="toolbar" id="filters-{_esc(panel_id)}">{"".join(buttons)}</div>'
    active = " active" if panel_id == "news" else ""
    return (
        f'<section class="panel{active}" id="panel-{_esc(panel_id)}">'
        f'<h2>{_esc(heading)}</h2>'
        f'<div class="toolbar"><span class="meta">{_esc(subtitle)}</span>{tools}</div>'
        f'{pill_row}'
        f'<div class="news" id="list-{_esc(panel_id)}">{cards}</div></section>'
    )


def _youtube_panel(rows: list[dict]) -> str:
    if not rows:
        body = '<p class="meta">No videos returned from the configured channels.</p>'
    else:
        cards = []
        for item in rows:
            if item["takeaways"]:
                parts = []
                for section in item["sections"]:
                    bullets = "".join(f"<li>{_esc(b)}</li>" for b in section["bullets"])
                    parts.append(
                        f'<div class="yt-section"><div class="story-label">{_esc(section["name"])}</div>'
                        f'<ul class="takeaways">{bullets}</ul></div>')
                takeaways = "".join(parts)
            else:
                takeaways = '<p class="meta">No transcript captured for this video.</p>'
            links = ""
            if item["links"]:
                anchors = "".join(
                    f'<a href="{_esc(l["url"])}" target="_blank" rel="noopener noreferrer">{_esc(l["label"])}</a>'
                    for l in item["links"])
                links = ('<div class="story-label" style="margin-top:12px">Links from the description</div>'
                         f'<div class="yt-links">{anchors}</div>')
            cards.append(
                '<details open class="card story" data-cat="youtube"><summary>'
                '<span class="rank">▶</span>'
                f'<span><span class="story-title">{_esc(item["title"])}</span> '
                f'<span class="badge">{_esc(item["channel"])}</span></span>'
                '<span aria-hidden="true"></span></summary>'
                '<div class="story-body"><div class="story-label">Takeaways</div>'
                f'{takeaways}{links}'
                f'<a class="watch" href="{_esc(item["url"])}" target="_blank" rel="noopener noreferrer">'
                'Watch on YouTube ↗</a>'
                f'<div class="meta" style="margin-top:6px">{_esc(item["published"])}</div>'
                '</div></details>')
        body = f'<div class="news" id="list-youtube">{"".join(cards)}</div>'
    return (
        '<section class="panel" id="panel-youtube"><h2>YouTube · channel scan</h2>'
        '<div class="toolbar"><span class="meta">Resolved from @handles · takeaways curated from captions, grouped by section · links from each description.</span>'
        '<span class="spacer"></span><button type="button" id="expandAllYt">Expand all</button>'
        '<button type="button" id="collapseAllYt">Collapse all</button></div>'
        '<p class="playnote"><strong>Playback:</strong> the dashboard removes &lt;iframe&gt; and restricts frame loading, '
        'so videos cannot play inside the artifact. Each card opens the video in a new tab instead.</p>'
        f'{body}</section>'
    )


def _leads_panel(brief: dict) -> str:
    """Tier-3 pointers: where to look, never what to cite."""
    leads = [lead for lead in brief.get("leads") or [] if isinstance(lead, dict)]
    if not leads:
        body = '<p class="meta">No forum threads or digests in this run.</p>'
    else:
        rows = []
        for lead in leads:
            url = str(lead.get("source_ref") or "")
            rows.append(
                f'<li><a href="{_esc(url)}" target="_blank" rel="noopener noreferrer">{_esc(strip_html(lead.get("title")))}</a>'
                f' <span class="meta">· {_esc(lead.get("seen_on"))}</span></li>')
        body = f'<ul class="takeaways">{"".join(rows)}</ul>'
    return ('<section class="panel" id="panel-leads"><h2>Leads · forums and digests</h2>'
            '<p class="playnote"><strong>Leads only.</strong> These are pointers, not news: they are never ranked '
            'and never cited. Open the artifact a thread points at (the paper, release or docs) before using anything from it.</p>'
            f'{body}</section>')


def _changes_panel(brief: dict) -> str:
    changes = brief.get("change_tracking") or {}
    if not changes:
        return ('<section class="panel" id="panel-changes"><h2>Changes since previous brief</h2>'
                '<p class="meta">No previous run to compare against yet.</p></section>')
    blocks = [
        '<div class="grid stats">'
        f'<div class="card stat"><strong>{int(changes.get("new") or 0)}</strong><span>new</span></div>'
        f'<div class="card stat"><strong>{int(changes.get("updated") or 0)}</strong><span>updated</span></div>'
        f'<div class="card stat"><strong>{int(changes.get("unchanged") or 0)}</strong><span>unchanged</span></div>'
        f'<div class="card stat"><strong>{len(changes.get("not_returned") or [])}</strong><span>not returned</span></div>'
        '</div>',
        f'<p class="meta">Compared against {_esc(changes.get("basis"))}.</p>',
    ]
    if changes.get("unchanged_titles"):
        items = "".join(f"<li>{_esc(t)}</li>" for t in changes["unchanged_titles"])
        blocks.append(f'<div class="info-card"><h3>Unchanged (dropped from the news list)</h3><ul class="takeaways">{items}</ul></div>')
    if changes.get("not_returned"):
        items = "".join(f"<li>{_esc(t)}</li>" for t in changes["not_returned"])
        blocks.append(f'<div class="info-card"><h3>No longer returned by any source</h3><ul class="takeaways">{items}</ul></div>')
    return f'<section class="panel" id="panel-changes"><h2>Changes since previous brief</h2>{"".join(blocks)}</section>'


def _weather_html(brief: dict) -> str:
    comparison = brief.get("weather_comparison") or []
    if not comparison:
        return ""
    cards = []
    for index, city in enumerate(comparison):
        if not isinstance(city, dict):
            continue
        windows = city.get("rain_windows") or []
        emoji = _weather_emoji(str(city.get("current_weather") or ""), rain=bool(windows))
        cls = "card weather-main" if index == 0 else "card"
        temp = f"{round(float(city.get('current_temp_c') or 0))}°C"
        if index == 0:
            head = f'<div class="eyebrow"><span class="weather-icon">{emoji}</span>{_esc(city.get("city"))}</div>'
        else:
            head = f'<div class="label"><span class="weather-icon">{emoji}</span>{_esc(city.get("city"))}</div>'
        cards.append(
            f'<div class="{cls}">{head}<div class="temp">{temp}</div>'
            f'<div class="city">{_esc(city.get("current_weather"))}</div>'
            f'<div class="meta">High {round(float(city.get("high_c") or 0))}°C · low '
            f'{round(float(city.get("low_c") or 0))}°C<br>{_esc(_rain_line(windows))}</div></div>')
    return f'<h2>Weather</h2><div class="grid weather">{"".join(cards)}</div>'


def _stats_html(brief: dict, news: list[dict], youtube: list[dict]) -> str:
    comparison = brief.get("weather_comparison") or []
    bcn = next((c for c in comparison if isinstance(c, dict) and str(c.get("city", "")).casefold() == "barcelona"),
               comparison[0] if comparison else {})
    temp = (f"{round(float(bcn.get('current_temp_c') or 0))}°C"
            if isinstance(bcn, dict) and bcn.get("current_temp_c") is not None else "—")
    attention = sum(1 for r in news if r["category"] in ("security", "health"))
    return ('<div class="grid stats">'
            f'<div class="card stat"><strong>{len(news)}</strong><span>current updates</span></div>'
            f'<div class="card stat"><strong>{_esc(temp)}</strong><span>Barcelona now</span></div>'
            f'<div class="card stat"><strong>{len(youtube)}</strong><span>videos</span></div>'
            f'<div class="card stat"><strong>{attention}</strong><span>needs attention</span></div>'
            '</div>')


def _render(news: list[dict], youtube: list[dict], brief: dict, *, generated: str, slot: str,
            curated: bool, extras: dict[str, list[dict]] | None = None) -> str:
    extras = extras or {}
    theme = THEME.read_text(encoding="utf-8") if THEME.exists() else ""
    news_panel = _news_panel(
        news, panel_id="news", heading="Actual news · latest only",
        subtitle="Only new or changed stories, matched by canonical source URL or normalized title. "
                 "The evidence label says how each item was checked.",
        pills=True, controls=True)
    local = [r for r in news if r["category"] == "local"] or list(extras.get("local", []))
    economy = [r for r in news if r["category"] == "economy"] or list(extras.get("economy", []))
    attention = [r for r in news if r["category"] in ("security", "health")]
    tabs = [("news", f"Actual news · {len(news)}"), ("youtube", f"YouTube · {len(youtube)}"),
            ("local", f"Local · {len(local)}"), ("economy", f"Economy · {len(economy)}"),
            ("changes", "Changes since previous"), ("actions", f"Needs attention · {len(attention)}"),
            ("leads", f"Leads · {len(brief.get('leads') or [])}")]
    tab_html = "".join(
        f'<button class="tab-btn{" active" if name == "news" else ""}" data-tab="{name}">{_esc(label)}</button>'
        for name, label in tabs)
    curation_note = ("takeaways curated by the local model" if curated
                     else "takeaways extracted deterministically (no local model reachable)")
    script = """
(function(){
  const root=document.getElementById('dailyBrief');if(!root)return;
  const stories=[...root.querySelectorAll('#list-news .story')];
  const setLayout=(cls,active)=>{const n=root.querySelector('#list-news');if(!n)return;
    n.classList.remove('layout-two','layout-four');if(cls)n.classList.add(cls);
    ['twoCols','threeCols','fourCols'].forEach(id=>{const b=root.querySelector('#'+id);if(b)b.classList.toggle('active',id===active);});};
  const bind=(id,fn)=>{const el=root.querySelector('#'+id);if(el)el.addEventListener('click',fn);};
  bind('twoCols',()=>setLayout('layout-two','twoCols'));
  bind('threeCols',()=>setLayout('','threeCols'));
  bind('fourCols',()=>setLayout('layout-four','fourCols'));
  bind('expandAll',()=>stories.forEach(s=>s.open=true));
  bind('collapseAll',()=>stories.forEach(s=>s.open=false));
  const yt=[...root.querySelectorAll('#list-youtube .story')];
  const mobileMedia=typeof window.matchMedia==='function'?window.matchMedia('(max-width: 480px)'):null;
  const applyMobileReader=()=>{if(mobileMedia&&mobileMedia.matches)root.querySelectorAll('.story').forEach(s=>s.open=false);};
  applyMobileReader();
  if(mobileMedia&&typeof mobileMedia.addEventListener==='function')mobileMedia.addEventListener('change',applyMobileReader);
  bind('expandAllYt',()=>yt.forEach(s=>s.open=true));
  bind('collapseAllYt',()=>yt.forEach(s=>s.open=false));
  const pills=[...root.querySelectorAll('#filters-news [data-filter]')];
  pills.forEach(b=>b.addEventListener('click',()=>{const f=b.dataset.filter;
    pills.forEach(x=>x.classList.toggle('active',x===b));
    stories.forEach(s=>s.style.display=(f==='all'||s.dataset.cat===f)?'':'none');}));
  root.querySelectorAll('[data-tab]').forEach(tab=>tab.addEventListener('click',()=>{
    const name=tab.dataset.tab;
    root.querySelectorAll('[data-tab]').forEach(t=>t.classList.toggle('active',t===tab));
    root.querySelectorAll('.panel').forEach(p=>p.classList.toggle('active',p.id==='panel-'+name));}));
})();"""
    return (
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<title>Daily Brief</title>\n<style>' + theme + MOBILE_READER_CSS + """
.takeaways{margin:6px 0 0;padding-left:18px}.takeaways li{margin:3px 0}
.yt-section{margin-top:10px}.yt-section:first-child{margin-top:0}
.yt-links{display:flex;flex-wrap:wrap;gap:6px;margin-top:9px}
.yt-links a{background:var(--accent-soft);border:1px solid var(--line);border-radius:999px;
color:var(--accent);font-size:11px;font-weight:700;padding:4px 9px;text-decoration:none}
.yt-links a:hover{border-color:var(--accent)}
.watch{display:inline-block;margin-top:10px;background:var(--accent);border-radius:999px;color:#fff;
font-size:12px;font-weight:700;padding:7px 13px;text-decoration:none}
.playnote{background:var(--surface2);border-left:3px solid var(--accent);margin:10px 0;padding:9px 11px;font-size:12px}
</style></head>
<body>
<div class="brief" id="dailyBrief">
  <div class="hero"><div class="hero-copy">
    <div class="eyebrow">Briefings \u00b7 """ + _esc(generated) + """</div>
    <h1>Daily Brief</h1>
    <div class="meta">""" + _esc(slot) + """ \u00b7 weather, news and YouTube \u00b7 latest-only, compared with the previous brief \u00b7 """ + _esc(curation_note) + """</div>
  </div><div class="status">\u25cf assembled</div></div>

  <h2>At a glance</h2>
  """ + _stats_html(brief, news, youtube) + "\n  " + _weather_html(brief) + """

  <div class="tabs" role="tablist">""" + tab_html + """</div>

  """ + news_panel + """
  """ + _youtube_panel(youtube) + """
  """ + _news_panel(local, panel_id="local", heading="Local operating picture",
                      subtitle="Local items that can change your day.", pills=False, controls=False) + """
  """ + _news_panel(economy, panel_id="economy", heading="Spain and EU economy & markets",
                      subtitle="Policy moves, prices, rates and business signals.", pills=False, controls=False) + """
  """ + _changes_panel(brief) + """
  """ + _news_panel(attention, panel_id="actions", heading="Needs attention today",
                      subtitle="Security and health items worth acting on.", pills=False, controls=False) + """
  """ + _leads_panel(brief) + """

  <div class="footer">Generated """ + _esc(generated) + """ from a live run \u00b7 news and weather via the brief engine \u00b7 YouTube via channel Atom feeds (no API key, no cookies).</div>
</div>
<script>""" + script + """</script>
</body></html>
"""
    )


PUBLISH_TAG = "news-brief"
DEFAULT_ARTIFACT_DIR = Path.home() / ".kiro" / "crew" / "artifacts" / "news-brief"


class PublishRefused(RuntimeError):
    """The target artifact is not this brief's own artifact."""


def _publish(html_text: str, *, artifact_dir: Path) -> Path:
    from datetime import timezone
    import shutil

    meta_path = artifact_dir / "meta.json"
    if not meta_path.exists():
        raise FileNotFoundError(meta_path)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    # A dashboard artifact is shared by every job on the host. On 2026-10-01 the
    # default target here was ~/.kiro/crew/artifacts/daily-brief, which on the
    # Windows host is Luis's WORK Daily brief (markdown, SIM/Shepherd rows), so
    # a run would have replaced it with this HTML. Publish only into an artifact
    # that carries this brief's own tag.
    if PUBLISH_TAG not in (meta.get("tags") or []):
        raise PublishRefused(
            f"refusing to publish into {artifact_dir}: its meta.json has no '{PUBLISH_TAG}' tag, "
            "so it is not this brief's artifact"
        )
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(meta_path, artifact_dir / f"meta.json.bak-{stamp}")
    version = int(meta.get("version", 0)) + 1
    now = datetime.now(timezone.utc).isoformat()
    (artifact_dir / "versions").mkdir(parents=True, exist_ok=True)
    target = artifact_dir / "versions" / f"v{version}.html"
    target.write_text(html_text, encoding="utf-8")
    (artifact_dir / "current.html").write_text(html_text, encoding="utf-8")
    meta["version"] = version
    meta["updated_at"] = now
    meta.setdefault("version_kinds", {})[str(version)] = meta.get("kind", "widget")
    tags = list(meta.get("tags", []))
    for tag in ("youtube", "channel-scan", "transcripts", "weather", "curated"):
        if tag not in tags:
            tags.append(tag)
    meta["tags"] = tags
    meta["description"] = (
        "Daily brief in the v12 layout: Weather, tabbed panels (Actual news with category pills, "
        "YouTube with curated takeaways, Local, Economy, Changes, Needs attention). News is "
        "latest-only and page-verified. YouTube scans channel Atom feeds (no API key, no cookies) "
        "and curates takeaways from captions. Playback is link-out only (the dashboard strips iframe)."
    )
    meta.setdefault("events", []).append(
        {"by": "agent", "session_id": "dashboard", "ts": now, "type": "iterated", "version": version}
    )
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return target


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--briefs-dir", default=str(APP_ROOT / "data" / "briefs") if APP_ROOT else None,
                    help="brief JSON directory; defaults to the app's data/briefs")
    ap.add_argument("--channels", default=None,
                    help="comma-separated; defaults to the enabled channels in data/briefing/youtube-channels.json")
    ap.add_argument("--yt-limit", type=int, default=12)
    ap.add_argument("--no-transcripts", action="store_true")
    ap.add_argument("--transcript-limit", type=int, default=10)
    ap.add_argument("--no-curate", action="store_true", help="skip the local model entirely")
    # 1500 s covers a full slate (12 news + 12 videos); observed ~21 min.
    ap.add_argument("--time-budget", type=float, default=1500.0,
                    help="hard wall-clock cap (seconds) on model curation; the rest falls back")
    ap.add_argument("--out", help="write the HTML here")
    ap.add_argument("--publish", metavar="ARTIFACT_DIR",
                    help="publish into a dashboard artifact dir (bumps its version)")
    args = ap.parse_args(argv)
    if not args.out and not args.publish:
        ap.error("one of --out or --publish is required")
    if not args.briefs_dir:
        ap.error("--briefs-dir is required when the app's lib/ is unavailable")

    curator = None
    model_state = "disabled"
    if not args.no_curate:
        try:
            from core.config import get_settings

            candidate = LocalCurator.from_settings(get_settings())
            candidate.set_budget(args.time_budget)   # bounds the probe too
            if candidate.available():          # one probe, not one call per item
                curator = candidate
                model_state = "ready"
            else:
                model_state = "unreachable"
                candidate.close()
        except Exception:
            model_state = "unavailable"

    brief_data = _latest_brief(Path(args.briefs_dir).expanduser())
    brief = brief_data.get("brief", {}) if brief_data else {}
    news = _news_rows(brief, curator)
    slot = str(brief_data.get("slot") or "brief") if brief_data else "no brief found"
    generated = datetime.now().astimezone().strftime("%A, %B %d, %Y \u00b7 %H:%M %Z")

    channels = (
        [c.strip() for c in args.channels.split(",") if c.strip()]
        if args.channels else _configured_channels()
    )
    if not channels:
        print("[youtube] no enabled channel in the channel file; YouTube tab left empty", flush=True)
    youtube, curated_used = asyncio.run(_youtube_rows(
        channels, args.yt_limit, curator, args.transcript_limit, not args.no_transcripts,
        langs=transcript_langs(_interests()), keywords=topic_keywords(_interests())))

    # Local / Economy panels: use the ranked items when they are there, else the
    # configured feeds directly, so neither panel can render empty.
    extras: dict[str, list[dict]] = {}
    cat_feeds = _category_feeds()
    for panel in ("local", "economy"):
        if not any(r["category"] == panel for r in news) and cat_feeds.get(panel):
            extras[panel] = asyncio.run(_feed_rows(cat_feeds[panel], panel, curator))

    html_text = _render(news, youtube, brief, generated=generated, slot=slot,
                        curated=curated_used, extras=extras)
    if curator is not None and curator.expired():
        print(f"[budget] curation hit the {args.time_budget:.0f}s cap; the rest used the fallback",
              flush=True)
    note = "curated" if curated_used else f"deterministic ({model_state})"
    if curator is not None and curator.expired():
        note += " [time-capped]"
    if args.out:
        out = Path(args.out).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html_text, encoding="utf-8")
        print(f"wrote {out}  ({len(html_text)} bytes; news={len(news)} youtube={len(youtube)} curation={note})")
    if args.publish:
        try:
            target = _publish(html_text, artifact_dir=Path(args.publish).expanduser())
        except PublishRefused as exc:
            print(f"publish REFUSED: {exc}", file=sys.stderr)
            if curator is not None:
                curator.close()
            return 3
        print(f"published {target}  (news={len(news)} youtube={len(youtube)} curation={note})")
    if curator is not None:
        curator.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
