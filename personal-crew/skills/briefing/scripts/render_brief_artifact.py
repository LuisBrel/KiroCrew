#!/usr/bin/env python3
"""Render the news-brief artifact: one page that reads in about 15 seconds.

Layout (0.3.0, Research Studio "Pearl / Fieldwork" palette, light and dark):

  * a one-line verdict and a counts line at the top, then a jump bar;
  * sections in a fixed order -- Needs attention, News, Local, Economy, Weather,
    YouTube, Changes since previous, Leads -- each story listed once, in the
    first section that claims it, keeping its overall rank;
  * one row per item: title, source, age, a link, and "why it matters" (or the
    evidence label); the summary and the rest sit collapsed under the row;
  * Leads are forum threads and digests (tier 3), shown as pointers only, never
    ranked or cited as news (references/sources.md §3.9);
  * one self-contained file: inline CSS from assets/brief-theme.css, system
    fonts, no CDN, no remote assets; the script only adds the theme toggle,
    expand/collapse and the category filter, so the page reads without it.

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
import re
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
    fetch_youtube_live,
)
from compose_brief import grounded, sufficient_source_summary  # noqa: E402

THEME = SCRIPTS_DIR.parent / "assets" / "brief-theme.css"

MOBILE_READER_CSS = """
@media(max-width:480px){
  .brief .wrap{padding:14px 12px 24px;font-size:16px;line-height:1.6}.brief .verdict{font-size:21px}
  .brief .head-top{flex-direction:column;align-items:flex-start}
  .brief .jump,.brief .cats{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}
  .brief .jump::-webkit-scrollbar,.brief .cats::-webkit-scrollbar{display:none}
  .brief .jump a,.brief .cats button,.brief .tools button{flex:0 0 auto;min-height:44px}
  .brief .row>summary{grid-template-columns:28px minmax(0,1fr);min-height:56px;padding:12px}
  .brief .row .open{grid-column:2;justify-self:start;min-height:44px}
  .brief .row-title{font-size:16px;line-height:1.35}.brief .row-body{padding:12px}
  .brief .why,.brief .row-body p{font-size:16px;line-height:1.6}.brief .meta,.brief .src,.brief .age{font-size:13px}
  .brief .yt-links{flex-wrap:nowrap;overflow-x:auto}.brief .yt-links a{flex:0 0 auto}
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
    items += [dict(i, _pending_source_review=True) for i in brief.get("pending_source_review", []) if isinstance(i, dict)]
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
            "why_source": str(item.get("why_source") or ""),
            "why_requested_model": str(item.get("why_requested_model") or ""),
            "why_kind": str(item.get("why_kind") or ""),
            "category_hint": str(item.get("category") or ""),
            "pending_source_review": item.get("_pending_source_review") is True,
            # What an updated story said before, and (0.3.1) the source's publish
            # date, UTC ISO, for the row's age chip; "" when the source gave none.
            "previous_summary": strip_html(item.get("previous_summary")),
            "published": str(item.get("published_at") or item.get("published") or ""),
        }
        row["category"] = _category(row)
        if item.get("why_source") in {"model", "summary"} and item.get("why"):
            row["why"] = strip_html(item["why"])  # run_brief already asked the model
        elif not item.get("why_source") and curator is not None and curator.configured and sufficient_source_summary(row["summary"]):
            draft = curator.why_it_matters(row["title"], row["summary"]) or ""
            if draft and grounded(draft, row["title"], row["summary"]):
                row["why"], row["why_source"] = draft, "model"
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
    except Exception as exc:  # noqa: BLE001 - the YouTube section is optional
        print(f"[youtube] channel list unreadable ({type(exc).__name__}); YouTube section left empty", flush=True)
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
                "published": str((item.raw or {}).get("published_at") or ""),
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
    for index, item in enumerate(items):
        raw = item.raw or {}
        takeaways: list[str] = []
        print(f"[youtube] {index + 1}/{len(items)} visible page · transcript manual", flush=True)
        rows.append({
            "title": strip_html(item.title),
            "channel": str(raw.get("channel_name") or raw.get("channel_id") or ""),
            "published": str(raw.get("published_at") or "")[:10],
            "url": item.source_ref,
            "takeaways": takeaways,
            "sections": _group_highlights(takeaways),
            "links": [{"label": l, "url": u} for l, u in item.links][:8],
            "transcript_status": "manual_only",
        })
    return rows, curated_used


def _href(url: object) -> str:
    """The URL when it is http(s), else "" -- a feed's ``javascript:`` link is never clickable."""
    text = str(url or "").strip()
    try:
        scheme = urlsplit(text).scheme.casefold()
    except ValueError:
        return ""
    return text if scheme in ("http", "https") else ""


def _link(url: object, label: str, cls: str) -> str:
    href = _href(url)
    if not href:
        return f'<span class="{cls} nolink">no link</span>'
    return (f'<a class="{cls}" href="{_esc(href)}" target="_blank" rel="noopener noreferrer">'
            f'{_esc(label)}</a>')


def _parse_stamp(value: object) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        stamp = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            stamp = datetime.fromisoformat(text[:10])
        except ValueError:
            return None
    if stamp.tzinfo is None:
        stamp = stamp.astimezone()
    return stamp


def _ago(value: object, now: datetime) -> str:
    """'40 min ago', '5 h ago', '3 d ago', 'today', or "" when the value is not a date.

    A date with no time (a video's YYYY-MM-DD) is counted in calendar days, so the
    answer does not depend on the machine's time zone. A future date is clock
    skew, never a negative age: 'just now' ('today' for a date with no time).
    """
    text = str(value or "").strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            days = (now.date() - datetime.fromisoformat(text).date()).days
        except ValueError:
            return ""
        return "today" if days <= 0 else f"{days} d ago"
    stamp = _parse_stamp(text)
    if stamp is None:
        return ""
    seconds = (now - stamp).total_seconds()
    if seconds < 0:
        return "just now"
    if seconds < 3600:
        return f"{max(1, int(seconds // 60))} min ago"
    if seconds < 86400:
        return f"{int(seconds // 3600)} h ago"
    return f"{int(seconds // 86400)} d ago"


_CHANGE_AGE = {"new": "new this run", "updated": "updated this run", "live": "live feed"}


def _row_age(item: dict, now: datetime) -> tuple[str, str]:
    """(chip text, tooltip) -- the publish age when the item carries a date, else its change state.

    Since 0.3.1 the news payload carries each story's ``published_at`` where the
    source gave one (engine/brief/pipeline.py). Without it, the age is what the
    brief knows: new or updated since the last run.
    """
    for key in ("published_at", "published", "date"):
        ago = _ago(item.get(key), now)
        if ago:
            return ago, str(item.get(key))
    change = str(item.get("change") or "new")
    return _CHANGE_AGE.get(change, change), "compared with the previous brief"


_CAT_TONE = {"security": "danger", "health": "warning", "local": "info", "economy": "info"}


def _news_row(item: dict, now: datetime) -> str:
    cat = CATEGORY_LABELS.get(item["category"], "Other")
    tone = _CAT_TONE.get(item["category"], "accent")
    age, age_title = _row_age(item, now)
    if item.get("pending_source_review"):
        why = '<span class="why ev"><b>Needs source review:</b> This item still needs a grounded explanation and will be retried.</span>'
    elif item.get("why"):
        draft = '<em>Model draft; verify source.</em> ' if item.get("why_source") == "model" else ""
        if item.get("why_source") == "model" and item.get("why_kind") == "source_excerpt":
            label = ("Source excerpt selected with Inkling; verify source"
                     if item.get("why_requested_model") == "inkling-2-mini-oq4e-mtp"
                     else "Locally selected source excerpt; verify source")
            why = f'<span class="why"><b>{label}:</b> {_esc(item["why"])}</span>'
        else:
            why = f'<span class="why"><b>Why it matters:</b> {draft}{_esc(item["why"])}</span>'
    else:
        why = f'<span class="why ev"><b>Evidence:</b> {_esc(item["evidence"])}</span>'
    before = ""
    if item.get("previous_summary"):
        before = f'<p class="before"><b>Before this update:</b> {_esc(strip_html(item["previous_summary"]))}</p>'
    rank = item.get("rank") or 0
    summary = _esc(item["summary"]) or '<span class="muted">No summary from the source.</span>'
    return (
        f'<details class="row news-row" data-cat="{_esc(item["category"])}" id="story-{rank:02d}">'
        '<summary>'
        f'<span class="rank">{rank:02d}</span>'
        '<span class="row-main">'
        f'<span class="row-title">{_esc(item["title"])}</span>'
        '<span class="row-meta">'
        f'<span class="pill tone-{tone}">{_esc(cat)}</span>'
        f'<span class="src">{_esc(item.get("source") or "source unknown")}</span>'
        f'<span class="age" title="{_esc(age_title)}">{_esc(age)}</span>'
        '</span>'
        f'{why}'
        '</span>'
        + _link(item.get("url"), "Open ↗", "open") +
        '</summary>'
        '<div class="row-body">'
        f'<p>{summary}</p>'
        f'{before}'
        f'<div class="meta"><span class="state">{_esc(item["change"])}</span> · {_esc(item["evidence"])}</div>'
        '</div></details>'
    )


def _empty(text: str) -> str:
    return f'<p class="empty">{_esc(text)}</p>'


def _section(sec_id: str, heading: str, count: int | None, intro: str, body: str) -> str:
    badge = f' <span class="count" data-count="sec-{_esc(sec_id)}:{count}">{count}</span>' if count is not None else ""
    intro_html = f'<p class="intro">{intro}</p>' if intro else ""
    return (f'<section class="sec" id="sec-{_esc(sec_id)}" aria-labelledby="h-{_esc(sec_id)}">'
            f'<h2 id="h-{_esc(sec_id)}">{_esc(heading)}{badge}</h2>{intro_html}{body}</section>')


def _news_section(rows: list[dict], *, sec_id: str, heading: str, subtitle: str, empty: str,
                  now: datetime) -> str:
    body = "".join(_news_row(r, now) for r in rows) if rows else _empty(empty)
    return _section(sec_id, heading, len(rows), _esc(subtitle), f'<div class="rows">{body}</div>' if rows else body)


def _youtube_row(item: dict, now: datetime) -> str:
    if item.get("takeaways"):
        first = item["takeaways"][0]
        why = f'<span class="why"><b>Takeaway:</b> {_esc(first)}</span>'
        parts = []
        for section in item.get("sections") or []:
            bullets = "".join(f"<li>{_esc(b)}</li>" for b in section["bullets"])
            parts.append(f'<div class="yt-section"><div class="label">{_esc(section["name"])}</div>'
                         f'<ul class="takeaways">{bullets}</ul></div>')
        takeaways = "".join(parts)
    else:
        why = '<span class="why ev">No transcript captured for this video.</span>'
        takeaways = ""
    links = ""
    if item.get("links"):
        anchors = "".join(_link(l["url"], l["label"], "chip") for l in item["links"])
        links = f'<div class="label">Links from the description</div><div class="yt-links">{anchors}</div>'
    age = _ago(item.get("published"), now) or "date unknown"
    return (
        '<details class="row yt-row" data-cat="youtube"><summary>'
        '<span class="rank">▶</span>'
        '<span class="row-main">'
        f'<span class="row-title">{_esc(item["title"])}</span>'
        '<span class="row-meta"><span class="pill tone-accent">YouTube</span>'
        f'<span class="src">{_esc(item.get("channel") or "channel unknown")}</span>'
        f'<span class="age" title="{_esc(item.get("published"))}">{_esc(age)}</span></span>'
        f'{why}</span>'
        + _link(item.get("url"), "Watch ↗", "open") +
        '</summary><div class="row-body">'
        f'{takeaways}{links}'
        f'<div class="meta">Published {_esc(item.get("published") or "date unknown")}</div>'
        '</div></details>'
    )


def _youtube_panel(rows: list[dict], now: datetime | None = None) -> str:
    now = now or datetime.now().astimezone()
    body = (f'<div class="rows">{"".join(_youtube_row(r, now) for r in rows)}</div>' if rows
            else _empty("No videos returned from the configured channels."))
    intro = ('Resolved from @handles · takeaways curated from captions, grouped by section · '
             'links from each description. <span class="playnote"><b>Playback:</b> the dashboard removes '
             '&lt;iframe&gt; and restricts frame loading, so videos cannot play inside the artifact. '
             'Each row opens the video in a new tab instead.</span>')
    return _section("youtube", "YouTube · channel scan", len(rows), intro, body)


def _leads_panel(brief: dict) -> str:
    """Tier-3 pointers: where to look, never what to cite."""
    leads = [lead for lead in brief.get("leads") or [] if isinstance(lead, dict)]
    if not leads:
        body = _empty("No forum threads or digests in this run.")
    else:
        rows = []
        for lead in leads:
            title = strip_html(lead.get("title")) or "untitled thread"
            rows.append(f'<li class="lead">{_link(lead.get("source_ref"), title, "lead-link")}'
                        f' <span class="meta">· {_esc(lead.get("seen_on"))}</span></li>')
        body = f'<ul class="leads">{"".join(rows)}</ul>'
    intro = ('<b>Leads only.</b> These are pointers, not news: they are never ranked and never cited. '
             'Open the artifact a thread points at (the paper, release or docs) before using anything from it.')
    return _section("leads", "Leads · forums and digests", len(leads), intro, body)


def _changes_panel(brief: dict) -> str:
    changes = brief.get("change_tracking") or {}
    if not changes:
        return _section("changes", "Changes since previous brief", None, "",
                        _empty("No previous run to compare against yet."))
    nums = (("new", int(changes.get("new") or 0)), ("updated", int(changes.get("updated") or 0)),
            ("unchanged", int(changes.get("unchanged") or 0)),
            ("not returned", len(changes.get("not_returned") or [])))
    chips = "".join(f'<span class="stat" data-count="changes-{_esc(k.replace(" ", "-"))}:{v}"><b>{v}</b> {_esc(k)}</span>'
                    for k, v in nums)
    blocks = [f'<p class="stats">{chips}</p>', f'<p class="meta">Compared against {_esc(changes.get("basis"))}.</p>']
    for key, title in (("unchanged_titles", "Unchanged (dropped from the news list)"),
                       ("not_returned", "No longer returned by any source")):
        titles = changes.get(key) or []
        if titles:
            items = "".join(f"<li>{_esc(t)}</li>" for t in titles)
            blocks.append(f'<details class="fold"><summary>{_esc(title)} · {len(titles)}</summary>'
                          f'<ul class="takeaways">{items}</ul></details>')
    return _section("changes", "Changes since previous brief", None, "", "".join(blocks))


def _weather_html(brief: dict) -> str:
    comparison = [c for c in brief.get("weather_comparison") or [] if isinstance(c, dict)]
    if not comparison:
        return _section("weather", "Weather", 0, "", _empty("No weather in this run."))
    cards = []
    for index, city in enumerate(comparison):
        windows = city.get("rain_windows") or []
        emoji = _weather_emoji(str(city.get("current_weather") or ""), rain=bool(windows))
        main = " wx-main" if index == 0 else ""
        cards.append(
            f'<div class="wx{main}"><div class="wx-city"><span class="wx-icon" aria-hidden="true">{emoji}</span>'
            f'{_esc(city.get("city"))}</div>'
            f'<div class="wx-temp">{round(float(city.get("current_temp_c") or 0))}°C</div>'
            f'<div class="wx-now">{_esc(city.get("current_weather"))}</div>'
            f'<div class="meta">High {round(float(city.get("high_c") or 0))}°C · low '
            f'{round(float(city.get("low_c") or 0))}°C<br>{_esc(_rain_line(windows))}</div></div>')
    return _section("weather", "Weather", len(cards), "", f'<div class="wx-grid">{"".join(cards)}</div>')


def _barcelona(brief: dict) -> tuple[str, str]:
    comparison = [c for c in brief.get("weather_comparison") or [] if isinstance(c, dict)]
    bcn = next((c for c in comparison if str(c.get("city", "")).casefold() == "barcelona"),
               comparison[0] if comparison else {})
    if not bcn or bcn.get("current_temp_c") is None:
        return "—", ""
    return f"{round(float(bcn.get('current_temp_c') or 0))}°C", _rain_line(bcn.get("rain_windows") or [])


def _clip(text: str, limit: int = 90) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _slot_label(slot: str) -> str:
    text = str(slot or "brief").strip()
    return f"{text.capitalize()} brief" if text.casefold() in ("morning", "afternoon", "night") else text


def _verdict(news: list[dict], attention: list[dict], youtube: list[dict]) -> str:
    """The one line a 15-second reader needs: what to do first, or that nothing is urgent."""
    if attention:
        n = len(attention)
        return f"{n} {'item needs' if n == 1 else 'items need'} attention · start with “{_clip(attention[0]['title'])}”"
    if news:
        n = len(news)
        return f"Nothing urgent · {n} new {'story' if n == 1 else 'stories'}, led by “{_clip(news[0]['title'])}”"
    if youtube:
        return f"No new stories since the last brief · {len(youtube)} new videos"
    return "Quiet brief · nothing new since the last brief"


def _stats_html(brief: dict, news: list[dict], youtube: list[dict]) -> str:
    """The counts line under the verdict."""
    temp, rain = _barcelona(brief)
    changes = brief.get("change_tracking") or {}
    attention = sum(1 for r in news if r["category"] in ("security", "health"))
    parts = [
        f'<span data-count="news:{len(news)}"><b>{len(news)}</b> current updates</span>',
        f'<span data-count="attention:{attention}"><b>{attention}</b> needs attention</span>',
    ]
    if changes:
        parts.append(f'<span data-count="new:{int(changes.get("new") or 0)}"><b>{int(changes.get("new") or 0)}</b> new</span>')
        parts.append(f'<span data-count="updated:{int(changes.get("updated") or 0)}"><b>{int(changes.get("updated") or 0)}</b> updated</span>')
    parts.append(f'<span data-count="videos:{len(youtube)}"><b>{len(youtube)}</b> videos</span>')
    parts.append(f'<span data-count="leads:{len(brief.get("leads") or [])}"><b>{len(brief.get("leads") or [])}</b> leads</span>')
    weather = f'Barcelona now <b>{_esc(temp)}</b>'
    if rain:
        weather += f' · {_esc(rain)}'
    parts.append(f'<span data-count="barcelona">{weather}</span>')
    return '<p class="counts">' + '<span class="dot" aria-hidden="true">·</span>'.join(parts) + '</p>'


def _filters_html(news: list[dict]) -> str:
    counts: dict[str, int] = {}
    for r in news:
        counts[r["category"]] = counts.get(r["category"], 0) + 1
    if not counts:
        return ""
    order = sorted(counts, key=lambda c: (-counts[c], CATEGORY_LABELS.get(c, c)))
    buttons = [f'<button type="button" class="active" data-filter="all" aria-pressed="true">All {len(news)}</button>']
    buttons += [f'<button type="button" data-filter="{_esc(c)}" aria-pressed="false">'
                f'{_esc(CATEGORY_LABELS.get(c, c))} · {counts[c]}</button>' for c in order]
    return f'<div class="cats" id="filters-news" role="group" aria-label="Filter stories by category">{"".join(buttons)}</div>'


_SCRIPT = """
(function(){
  var root=document.getElementById('dailyBrief');if(!root)return;
  root.classList.add('js');
  var KEY='personal-crew-brief-theme',modes=['auto','light','dark'],btn=root.querySelector('#themeToggle');
  var apply=function(m){root.setAttribute('data-theme',m);if(btn){btn.textContent='Theme: '+m.charAt(0).toUpperCase()+m.slice(1);
    btn.setAttribute('aria-label','Colour theme: '+m+'. Activate to change.');}};
  var saved='auto';try{saved=window.localStorage.getItem(KEY)||'auto';}catch(e){}
  apply(modes.indexOf(saved)<0?'auto':saved);
  if(btn)btn.addEventListener('click',function(){var m=modes[(modes.indexOf(root.getAttribute('data-theme'))+1)%modes.length];
    apply(m);try{window.localStorage.setItem(KEY,m);}catch(e){}});
  var rows=[].slice.call(root.querySelectorAll('details.row'));
  var bind=function(id,fn){var el=root.querySelector('#'+id);if(el)el.addEventListener('click',fn);};
  bind('expandAll',function(){rows.forEach(function(r){r.open=true;});});
  bind('collapseAll',function(){rows.forEach(function(r){r.open=false;});});
  var news=[].slice.call(root.querySelectorAll('details.news-row'));
  var pills=[].slice.call(root.querySelectorAll('#filters-news [data-filter]'));
  pills.forEach(function(b){b.addEventListener('click',function(){var f=b.getAttribute('data-filter');
    pills.forEach(function(x){x.classList.toggle('active',x===b);x.setAttribute('aria-pressed',x===b?'true':'false');});
    news.forEach(function(s){s.hidden=!(f==='all'||s.getAttribute('data-cat')===f);});});});
})();"""


def _render(news: list[dict], youtube: list[dict], brief: dict, *, generated: str, slot: str,
            curated: bool, extras: dict[str, list[dict]] | None = None,
            now: datetime | None = None, built_at: str = "", notice: str = "") -> str:
    """One self-contained page: verdict, counts, then the sections in a fixed order.

    Every story appears once, in the first section that claims it (Needs attention,
    then Local, then Economy, else News), keeping its overall rank. Detail sits in a
    collapsed <details> under its row; the title, source, age, link and the "why it
    matters" line (or the evidence label) are always visible.
    """
    extras = extras or {}
    now = now or datetime.now().astimezone()
    theme = THEME.read_text(encoding="utf-8") if THEME.exists() else ""
    ranked = [dict(r, rank=i) for i, r in enumerate(news, 1)]
    attention = [r for r in ranked if r["category"] in ("security", "health")]
    local = [r for r in ranked if r["category"] == "local"]
    economy = [r for r in ranked if r["category"] == "economy"]
    # Feed fallbacks (main() fills them only when no ranked story has the category)
    # are numbered after the ranked stories, so every row keeps a unique rank.
    next_rank = len(ranked) + 1
    if not local:
        local = [dict(r, rank=i) for i, r in enumerate(extras.get("local", []), next_rank)]
        next_rank += len(local)
    if not economy:
        economy = [dict(r, rank=i) for i, r in enumerate(extras.get("economy", []), next_rank)]
    claimed = {id(r) for r in attention} | {id(r) for r in local} | {id(r) for r in economy}
    rest = [r for r in ranked if id(r) not in claimed]
    curation_note = ("takeaways curated by the local model" if curated
                     else "takeaways extracted deterministically (no local model reachable)")
    built = ""
    if built_at:
        stamp = _parse_stamp(built_at)
        built = f" · brief built {stamp.strftime('%Y-%m-%d %H:%M')} ({_ago(built_at, now)})" if stamp else ""
    leads_n = len([lead for lead in brief.get("leads") or [] if isinstance(lead, dict)])
    weather_n = len([c for c in brief.get("weather_comparison") or [] if isinstance(c, dict)])
    jump = [("attention", "Needs attention", len(attention)), ("news", "News", len(rest)),
            ("local", "Local", len(local)), ("economy", "Economy", len(economy)),
            ("weather", "Weather", weather_n), ("youtube", "YouTube", len(youtube)),
            ("changes", "Changes", None), ("leads", "Leads", leads_n)]
    jump_html = "".join(
        f'<a href="#sec-{k}">{_esc(label)}' + (f' <span class="n">{n}</span>' if n is not None else "") + '</a>'
        for k, label, n in jump)
    notice_html = (f'<div class="notice" role="note"><b>Fixture data.</b> {_esc(notice)}</div>' if notice else "")
    origin = "fixture data" if notice else "a live run"
    sections = [
        _news_section(attention, sec_id="attention", heading="Needs attention today",
                      subtitle="Security and health items worth acting on.",
                      empty="Nothing needs attention in this run.", now=now),
        _news_section(rest, sec_id="news", heading="Actual news · latest only",
                      subtitle="Only new or changed stories, matched by canonical source URL or normalized title. "
                               "The evidence label says how each item was checked.",
                      empty=("Every story in this run is listed in its own section." if ranked
                             else "Nothing in this section for this run."), now=now),
        _news_section(local, sec_id="local", heading="Local operating picture",
                      subtitle="Local items that can change your day.",
                      empty="Nothing in this section for this run.", now=now),
        _news_section(economy, sec_id="economy", heading="Spain and EU economy & markets",
                      subtitle="Policy moves, prices, rates and business signals.",
                      empty="Nothing in this section for this run.", now=now),
        _weather_html(brief),
        _youtube_panel(youtube, now),
        _changes_panel(brief),
        _leads_panel(brief),
    ]
    return (
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="color-scheme" content="light dark">\n'
        '<title>Daily Brief</title>\n<style>' + theme + MOBILE_READER_CSS + '</style></head>\n<body>\n'
        '<div class="brief" id="dailyBrief" data-theme="auto"><div class="wrap">\n'
        + notice_html +
        '<header class="head">'
        '<div class="head-top"><div class="kicker">Personal Crew · ' + _esc(_slot_label(slot)) + ' · ' + _esc(generated) + '</div>'
        '<div class="tools"><button type="button" id="themeToggle" aria-label="Colour theme: auto. Activate to change.">Theme: Auto</button>'
        '<button type="button" id="expandAll">Expand all</button>'
        '<button type="button" id="collapseAll">Collapse all</button></div></div>'
        '<h1 class="verdict">' + _esc(_verdict(ranked, attention, youtube)) + '</h1>'
        + _stats_html(brief, news, youtube) +
        '<p class="meta">' + _esc(slot) + ' · weather, news and YouTube · latest-only, compared with the previous brief · '
        + _esc(curation_note) + _esc(built) + '</p>'
        '<nav class="jump" aria-label="Sections">' + jump_html + '</nav>'
        + _filters_html(news) +
        '</header>\n<main>' + "\n".join(sections) + '</main>\n'
        '<footer class="footer">Generated ' + _esc(generated) + ' from ' + origin + ' · news and weather via the brief '
        'engine · YouTube visible-page reads through Ego Lite via Laya.'
        '</footer>\n'
        '</div></div>\n<script>' + _SCRIPT + '</script>\n</body></html>\n'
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
        "Daily brief, 15-second layout: a one-line verdict and counts, then fixed sections (Needs "
        "attention, News, Local, Economy, Weather, YouTube, Changes, Leads), one row per item with "
        "source, age, link and why it matters, detail collapsed; light and dark. News is latest-only "
        "and page-verified. YouTube is read from visible Ego Lite pages through Laya; results are "
        "partial and transcripts are manual-only. Playback is link-out only (the dashboard strips iframe)."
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
    ap.add_argument("--brief-file", help="render this exact brief JSON instead of the latest report")
    ap.add_argument("--channels", default=None,
                    help="comma-separated; defaults to the enabled channels in data/briefing/youtube-channels.json")
    ap.add_argument("--yt-limit", type=int, default=12)
    ap.add_argument("--exclude-youtube", action="store_true",
                    help="do not scan YouTube while rendering")
    # Deprecated flags remain accepted for old launcher compatibility. The
    # current Ego Lite/Laya lane never downloads transcripts or captions.
    ap.add_argument("--no-transcripts", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--transcript-limit", type=int, default=0, help=argparse.SUPPRESS)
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

    if args.brief_file:
        try:
            brief_data = json.loads(Path(args.brief_file).expanduser().read_text(encoding="utf-8"))
            if not isinstance(brief_data, dict) or not isinstance(brief_data.get("brief"), dict):
                raise ValueError("brief JSON has no brief object")
        except (OSError, ValueError) as exc:
            print(f"brief render FAILED: {exc}", file=sys.stderr)
            return 1
    else:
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
        print("[youtube] no enabled channel in the channel file; YouTube section left empty", flush=True)
    if args.exclude_youtube:
        youtube, curated_used = [], False
    else:
        youtube, curated_used = asyncio.run(_youtube_rows(
            channels, args.yt_limit, curator, 0, False))

    # Local / Economy panels: use the ranked items when they are there, else the
    # configured feeds directly, so neither panel can render empty.
    extras: dict[str, list[dict]] = {}
    cat_feeds = _category_feeds()
    for panel in ("local", "economy"):
        if not any(r["category"] == panel for r in news) and cat_feeds.get(panel):
            extras[panel] = asyncio.run(_feed_rows(cat_feeds[panel], panel, curator))

    html_text = _render(news, youtube, brief, generated=generated, slot=slot,
                        curated=curated_used, extras=extras,
                        built_at=str(brief_data.get("generated_at") or "") if brief_data else "")
    run_id = brief_data.get("run_id") if brief_data else None
    if slot == "Personal Crew Radar" and isinstance(run_id, str) and re.fullmatch(r"[0-9a-f]{32}", run_id):
        html_text = f"<!-- personal-crew-research-run:{run_id} -->\n" + html_text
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
