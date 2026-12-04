"""Bounded YouTube reads through Ego Lite and Laya only.

This fetcher intentionally has no Google API, Atom/feed, direct HTTP, browser
driver or video-downloader fallback. It converts only rows returned by the
verified, currently visible Ego Lite page. Transcripts can be attached from
authorized or user-supplied text with ``attach_transcript``; automatic
caption retrieval is disabled.
"""
from __future__ import annotations

import asyncio
import re
import sys
from pathlib import Path
from typing import Any, Callable, Iterable
from urllib.parse import urlsplit, parse_qs

from engine.brief.fetchers.base import FetchedItem
from engine.brief.textutil import strip_html

_CHANNEL_ID = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
_VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
_URL_RE = re.compile(r"https?://[^\s<>\"')]+")
_PROMO_MARKERS = (
    "join the", "join my", "subscribe", "newsletter", "discord", "patreon",
    "link in the description", "links in the description", "check out the",
    "sponsor", "follow me", "follow us", "our school community", "second channel",
    "free trial", "sign up", "sign-up", "promo code", "merch", "smash the like",
    "hit the bell", "comment below", "let me know in the comments",
)
_MODEL_NAME_RE = re.compile(
    r"\b(GPT|Gemini|Claude|Llama|Qwen|DeepSeek|Kimi|Grok|Mistral|Nemotron|Phi|"
    r"Flux|Sora|Veo|Gemma|Command|Falcon|Yi|MiniMax|Ernie)\b[\s\-]?[\d.]*",
    re.IGNORECASE,
)
_NUMBER_RE = re.compile(r"\b\d[\d.,]*\s?(?:%|b|bn|m|k|billion|million|thousand)?\b", re.IGNORECASE)
_SIGNAL_VERBS = (
    "released", "release", "launch", "shipped", "announced", "open source",
    "open-source", "benchmark", "scored", "outperform", "outperformed", "beat",
    "raised", "acquired", "available", "deprecat", "pricing", "weights",
    "context window", "parameters", "tokens", "latency", "faster", "cheaper",
)
_HEDGE_MARKERS = ("i think", "you know", "kind of", "sort of", "to be honest", "anyway", "so yeah")


def _app_root() -> Path:
    source = Path(__file__).resolve().parents[6]
    if (source / "backend" / "youtube_ego.py").is_file():
        return source
    configured = Path.home() / ".kiro" / "crew" / "apps" / "personal-crew"
    return configured


def _youtube_ego():
    root = _app_root()
    if not (root / "backend" / "youtube_ego.py").is_file():
        raise RuntimeError("Personal Crew Ego Lite bridge is unavailable")
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from backend import youtube_ego  # type: ignore[import-not-found]
    return root, youtube_ego


def is_channel_id(value: str) -> bool:
    return bool(_CHANNEL_ID.fullmatch((value or "").strip()))


def resolve_channel_id(target: str, *, client: Any | None = None) -> str | None:
    """Return only an ID supplied by the caller; never fetch a page here."""
    value = (target or "").strip()
    if is_channel_id(value):
        return value
    match = re.search(r"/channel/(UC[A-Za-z0-9_-]{22})(?:/|$)", value)
    return match.group(1) if match else None


async def resolve_channel_id_async(target: str, client: Any = None) -> str | None:
    """Compatibility wrapper with no network side effect."""
    return resolve_channel_id(target)


def links_from_description(description: str) -> list[tuple[str, str]]:
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    for raw in _URL_RE.findall(description or ""):
        url = raw.rstrip(".,);]")
        if url not in seen:
            seen.add(url)
            out.append((url.split("//", 1)[-1].split("/", 1)[0], url))
    return out


def _is_promo(text: str) -> bool:
    low = text.casefold()
    return any(marker in low for marker in _PROMO_MARKERS)


def _knowledge_score(text: str) -> int:
    low = text.casefold()
    score = 2 * len(_NUMBER_RE.findall(text)) + 3 * len(_MODEL_NAME_RE.findall(text))
    score += 2 * sum(1 for verb in _SIGNAL_VERBS if verb in low)
    score -= 2 * sum(1 for hedge in _HEDGE_MARKERS if hedge in low)
    if text.rstrip().endswith("?"):
        score -= 3
    return score


def extract_highlights(transcript: str, keywords: Iterable[str] | None = None, limit: int = 6) -> list[str]:
    """Pick bounded takeaways from authorized or user-supplied transcript text."""
    terms = [str(k).casefold() for k in (keywords or []) if str(k).strip()]
    scored: list[tuple[int, int, str]] = []
    for sentence in re.split(r"(?<=[.!?])\s+", transcript or ""):
        text = sentence.strip()
        if not 40 <= len(text) <= 320 or _is_promo(text):
            continue
        score = _knowledge_score(text) + 2 * sum(1 for term in terms if term in text.casefold())
        scored.append((score, len(text), text))
    scored.sort(key=lambda row: (row[0], row[1]), reverse=True)
    return list(dict.fromkeys(row[2] for row in scored))[:max(0, min(limit, 20))]


def transcripts_available() -> bool:
    """Automatic transcript retrieval is deliberately unavailable."""
    return False


def fetch_transcript(video_id: str, langs: Iterable[str] = ("en",), timeout: int = 60) -> None:
    """Never downloads captions; callers must provide authorized transcript text."""
    return None


def pick_caption_file(paths: list[Path], langs: tuple[str, ...]) -> Path:
    """Select among local, already-authorized caption files without fetching them."""
    def rank(path: Path) -> tuple[int, str]:
        parts = path.name.split(".")
        lang = parts[-2] if len(parts) >= 3 else ""
        base = lang.split("-")[0]
        for position, wanted in enumerate(langs):
            if lang == wanted or base == wanted:
                return position, path.name
        return len(langs), path.name
    return min(paths, key=rank)


def attach_transcript(item: FetchedItem, transcript: str, *, keywords: Iterable[str] | None = None,
                      limit: int = 6) -> FetchedItem:
    """Attach locally supplied text without retrieving any YouTube caption."""
    if not isinstance(transcript, str) or len(transcript) > 500_000:
        return item
    highlights = extract_highlights(transcript, keywords=keywords, limit=limit)
    item.raw = {**(item.raw or {}), "transcript_chars": len(transcript),
                "transcript_provenance": "user_or_authorized_input", "highlights": highlights}
    if highlights:
        item.text += "\n\nTranscript highlights:\n" + "\n".join(f"- {line}" for line in highlights)
    return item


def _visible_video(row: dict, channel_target: str, checked_at: str) -> FetchedItem | None:
    url = row.get("url")
    if not isinstance(url, str):
        return None
    parsed = urlsplit(url)
    video_id = (parse_qs(parsed.query).get("v") or [""])[0]
    if (parsed.scheme != "https" or parsed.hostname not in {"www.youtube.com", "youtube.com"}
            or parsed.path != "/watch" or not _VIDEO_ID.fullmatch(video_id)):
        return None
    title = strip_html(str(row.get("title") or ""))[:300]
    description = strip_html(str(row.get("description") or ""))[:1200]
    if not title:
        return None
    channel = str(row.get("channel") or channel_target)[:160]
    text = title + ("\n\n" + description if description else "")
    return FetchedItem(
        source_type="youtube", source_ref=f"https://www.youtube.com/watch?v={video_id}",
        title=title, text=text, links=links_from_description(description) or [(channel, url)],
        raw={"provider": "youtube", "channel_id": channel_target if is_channel_id(channel_target) else None,
             "channel_name": channel, "video_id": video_id, "published_at": None,
             "description": description, "curated_anchor": "youtube",
             "ego_visible_page_verified": True, "via": "ego_lite_laya_visible_page",
             "checked_at": checked_at, "complete": False},
    )


async def fetch_youtube_live(
    channels: list[str], max_items: int = 10, *, fetch_transcripts: bool = False,
    transcript_limit: int = 3, transcript_langs: Iterable[str] = ("en",),
    keywords: Iterable[str] | None = None,
    on_channel: Callable[[str, str | None, str], None] | None = None,
    transcript_pause_s: float | None = None,
) -> list[FetchedItem]:
    """Read bounded visible channel pages via Ego Lite/Laya only."""
    root, ego = _youtube_ego()
    limit = max(1, min(int(max_items), 25))
    items: list[FetchedItem] = []
    for target in channels[:20]:
        cid = resolve_channel_id(target)
        try:
            result = await asyncio.to_thread(
                ego.run, "channel_videos", {"target": target, "limit": limit},
                apply=False, root=root,
            )
            if not result.get("verified") or result.get("access_status") != "visible_page_partial":
                raise RuntimeError("unverified_page")
            checked_at = str(result.get("checked_at") or "")
            rows = result.get("results", [])
            if not isinstance(rows, list):
                rows = []
            visible = [_visible_video(row, target, checked_at) for row in rows if isinstance(row, dict)]
            items.extend(item for item in visible[:limit] if item is not None)
            outcome = "ok"
        except Exception as exc:
            outcome = "error:" + str(getattr(exc, "code", type(exc).__name__))[:80]
        if on_channel is not None:
            try:
                on_channel(target, cid, outcome)
            except Exception:
                pass
    return items
