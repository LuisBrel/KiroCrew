"""YouTube channel fetcher.

Two read paths, tried in this order (2026-10-14):

1. the YouTube **Data API** through the Keychain-backed ``gapi`` CLI — since
   2026-10-13 the public Atom feed answers 404 to every request, so the API is
   the primary route. The channel's uploads playlist is ``UU<channel id>`` (the
   ``UC`` prefix swapped) and the listing carries the title, the publish time
   and the full description. Only gapi's existing read-only Google grant is
   used; this fetcher holds no credential of its own.
2. the channel's public **Atom feed**, kept as the fallback so a host without
   gapi still fetches what it can:

    https://www.youtube.com/feeds/videos.xml?channel_id=UC...

Either path carries the title, the full description (where creators usually
put the source links), and the publish time. Optionally it can pull the video
transcript via ``yt-dlp`` and reduce it to bullet highlights.

Everything here is untrusted content: it goes through the quarantine pipeline
before ranking, exactly like every other source (SI-1). Nothing is written to
disk, and the Data API path uses only gapi's existing read-only grant.

Accepts a channel id (``UC...``), an ``@handle``, or a full channel URL; the
handle form is resolved to a channel id by reading the public channel page.
"""

from __future__ import annotations

import asyncio
import json
import re
import time
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable, Iterable

from engine.brief.fetchers.base import FetchedItem
from engine.brief.published import published_iso
from engine.brief.textutil import strip_html

FEED_URL = "https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
_CHANNEL_PAGE = "https://www.youtube.com/{handle}"
_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)
_NS = {
    "a": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}
# YouTube serves a consent interstitial to clients without this cookie, so the
# channel page arrives with no channelId in the HTML. SOCS=CAI is the opt-out
# marker the page itself sets; sending it returns the real channel page.
_CONSENT_HEADERS = {
    "User-Agent": _UA,
    "Cookie": "SOCS=CAI",
    "Accept-Language": "en-US,en;q=0.9",
}
# Priority order matters: the channel page also embeds *recommended* channels'
# ids. The canonical link and the itemprop identifier unambiguously name the
# page's own channel; the embedded channelId/externalId are a last resort.
_CANONICAL_RE = re.compile(
    r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[A-Za-z0-9_-]{20,})"'
)
_META_ID_RE = re.compile(r'<meta itemprop="identifier" content="(UC[A-Za-z0-9_-]{20,})"')
_CHANNEL_ID_RE = re.compile(r'"(?:externalId|channelId)":"(UC[A-Za-z0-9_-]{20,})"')
_URL_RE = re.compile(r"https?://[^\s<>\"')]+")
_CHANNEL_ID_STRICT = re.compile(r"^UC[A-Za-z0-9_-]{20,}$")

#: Bound for one gapi call (the Data API listing).
_GAPI_TIMEOUT = 60

#: Pause between two transcript fetches in one run. yt-dlp's caption
#: downloads are rate-limited (HTTP 429 after a few back to back, seen
#: 2026-10-13), so a run spaces them instead of hammering: the cost is
#: seconds, and a burst makes every later fetch in the run fail.
TRANSCRIPT_PAUSE_S = 15.0

#: Pause before the single retry a rate-limited (HTTP 429) caption fetch
#: gets; a second 429 marks the host limited for this process (below).
_RATE_LIMIT_RETRY_S = 60

#: True once YouTube has answered 429 twice to a caption download in this
#: process: the limiter is per-host and rolling, so every later attempt in
#: the same run would only burn the same refusal. Next run starts clear.
_RATE_LIMITED = False


def rate_limited() -> bool:
    """True when this process has already been 429ed; later fetches would too."""
    return _RATE_LIMITED


def _iso(value: str | None) -> str | None:
    """The entry's ``published`` as UTC ISO, or None when missing or unreadable."""
    return published_iso(value)


def is_channel_id(value: str) -> bool:
    return bool(_CHANNEL_ID_STRICT.match((value or "").strip()))


def _id_from_reference(target: str) -> str | None:
    """Return a UC id already present in the reference, if any."""
    target = (target or "").strip()
    if is_channel_id(target):
        return target
    if "/channel/" in target:
        tail = target.split("/channel/", 1)[1].split("/")[0].split("?")[0]
        return tail if is_channel_id(tail) else None
    return None


def channel_page_url(target: str) -> str | None:
    """Return the channel page URL to read an id from, or None if not needed."""
    target = (target or "").strip()
    if not target or is_channel_id(target) or _id_from_reference(target):
        return None
    if target.startswith("@"):
        return _CHANNEL_PAGE.format(handle=target)
    if "youtube.com" in target:
        return target if target.startswith("http") else "https://" + target.lstrip("/")
    return _CHANNEL_PAGE.format(handle="@" + target.lstrip("@"))


def _extract_channel_id(html_text: str) -> str | None:
    """Return the page's *own* channel id, in decreasing order of reliability."""
    text = html_text or ""
    for pattern in (_CANONICAL_RE, _META_ID_RE, _CHANNEL_ID_RE):
        match = pattern.search(text)
        if match:
            return match.group(1)
    return None


def links_from_description(description: str) -> list[tuple[str, str]]:
    """Extract (label, url) links a creator left in the video description."""
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    for raw in _URL_RE.findall(description or ""):
        url = raw.rstrip(".,);]")
        if url in seen:
            continue
        seen.add(url)
        label = url.split("//", 1)[-1].split("/", 1)[0]
        out.append((label, url))
    return out


def _gapi_exe() -> str | None:
    """The ``gapi`` CLI (Keychain-backed read-only Google API), or None."""
    import shutil

    found = shutil.which("gapi")
    if found:
        return found
    fallback = Path.home() / ".local" / "bin" / "gapi"
    return str(fallback) if fallback.exists() else None


def _gapi_json(method: str, params: dict[str, Any]) -> dict[str, Any]:
    """One read-only GET through gapi (``service.version.method``); {} on failure.

    Never raises: a missing CLI, a refused call or a non-JSON answer all leave
    the caller free to take the feed fallback.
    """
    exe = _gapi_exe()
    if not exe:
        return {}
    parts = method.split(".", 2)  # "service.version.method" (the method may carry dots)
    if len(parts) != 3:
        return {}
    service, version, name = parts
    try:
        done = subprocess.run(
            [exe, "raw", service, version, name, "--params", json.dumps(params)],
            capture_output=True, text=True, timeout=_GAPI_TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    if done.returncode != 0:
        return {}
    try:
        data = json.loads(done.stdout or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def uploads_from_data_api(channel_id: str, channel_label: str, max_items: int = 10) -> list[FetchedItem]:
    """Latest uploads for a channel through the Data API (``gapi``), newest first.

    The item shape matches ``_parse_feed`` so the pipeline, health tracking and
    the artifact renderer cannot tell the two routes apart. Returns [] when
    gapi is unavailable or refuses, so the caller can fall back to the Atom
    feed. Never raises.
    """
    if not is_channel_id(channel_id):
        return []
    try:
        data = _gapi_json("youtube.v3.playlistItems.list", {
            "part": "snippet,contentDetails",
            "playlistId": "UU" + channel_id[2:],
            "maxResults": max(1, min(int(max_items), 50)),
        })
    except Exception:  # noqa: BLE001 - a broken client must fall back, not crash the run
        return []
    items: list[FetchedItem] = []
    for entry in (data.get("items") or [])[:max_items]:
        if not isinstance(entry, dict):
            continue
        snippet = entry.get("snippet") if isinstance(entry.get("snippet"), dict) else {}
        details = entry.get("contentDetails") if isinstance(entry.get("contentDetails"), dict) else {}
        resource = snippet.get("resourceId") if isinstance(snippet.get("resourceId"), dict) else {}
        video_id = str(details.get("videoId") or resource.get("videoId") or "")
        if not video_id:
            continue
        title = strip_html(str(snippet.get("title") or ""))
        description = strip_html(str(snippet.get("description") or ""))
        href = f"https://www.youtube.com/watch?v={video_id}"
        channel_name = str(snippet.get("videoOwnerChannelTitle")
                           or snippet.get("channelTitle") or channel_label)
        published = _iso(str(details.get("videoPublishedAt") or snippet.get("publishedAt") or ""))
        entry_links = links_from_description(description)
        body = title
        if description:
            body += f"\n\n{description}"
        items.append(
            FetchedItem(
                source_type="youtube",
                source_ref=href,
                title=title,
                text=body,
                links=entry_links or [(channel_name, href)],
                raw={
                    "provider": "youtube",
                    "channel_id": channel_id,
                    "channel_name": channel_name,
                    "video_id": video_id,
                    "published_at": published,
                    "description": description,
                    "curated_anchor": "youtube",
                    "feed_url": href,
                    "feed_entry_id": video_id,
                    "feed_verified": True,
                    "via": "data_api",
                },
            )
        )
    return items


def resolve_channel_id(target: str, *, client: Any | None = None) -> str | None:
    """Synchronously resolve an ``@handle`` / channel URL / id to a channel id."""
    direct = _id_from_reference(target)
    if direct:
        return direct
    url = channel_page_url(target)
    if not url:
        return None
    import httpx

    own = client is None
    http = client or httpx.Client(follow_redirects=True, timeout=20, headers=dict(_CONSENT_HEADERS))
    try:
        resp = http.get(url)
        if resp.status_code >= 400:
            return None
        return _extract_channel_id(resp.text)
    except Exception:
        return None
    finally:
        if own:
            http.close()


async def resolve_channel_id_async(target: str, client: Any) -> str | None:
    """Resolve a channel reference using an existing ``httpx.AsyncClient``."""
    direct = _id_from_reference(target)
    if direct:
        return direct
    url = channel_page_url(target)
    if not url:
        return None
    try:
        resp = await client.get(url, headers=dict(_CONSENT_HEADERS))
        if resp.status_code >= 400:
            return None
        return _extract_channel_id(resp.text)
    except Exception:
        return None


def _parse_feed(xml_bytes: bytes, channel_label: str, max_items: int = 10) -> list[FetchedItem]:
    """Parse a channel Atom feed into FetchedItems (offline / live)."""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return []
    channel_name = root.findtext("a:title", "", _NS) or channel_label
    channel_id = root.findtext("yt:channelId", "", _NS)
    feed_url = FEED_URL.format(channel_id=channel_id) if channel_id else None

    items: list[FetchedItem] = []
    for entry in root.findall("a:entry", _NS)[:max_items]:
        title = strip_html(entry.findtext("a:title", "", _NS) or "")
        link_el = entry.find("a:link", _NS)
        href = (link_el.get("href") if link_el is not None else "") or ""
        video_id = entry.findtext("yt:videoId", "", _NS) or ""
        published = _iso(entry.findtext("a:published", "", _NS))
        description = strip_html(entry.findtext("media:group/media:description", "", _NS) or "")
        entry_links = links_from_description(description)
        body = title
        if description:
            body += f"\n\n{description}"
        items.append(
            FetchedItem(
                source_type="youtube",
                source_ref=href or f"https://www.youtube.com/watch?v={video_id}",
                title=title,
                text=body,
                links=entry_links or ([(channel_name, href)] if href else []),
                raw={
                    "provider": "youtube",
                    "channel_id": channel_id,
                    "channel_name": channel_name,
                    "video_id": video_id,
                    "published_at": published,
                    "description": description,
                    "curated_anchor": "youtube",
                    "feed_url": feed_url,
                    "feed_entry_id": video_id,
                    "feed_verified": bool(feed_url),
                },
            )
        )
    return items


def fetch_youtube_from_xml(xml_bytes: bytes, label: str = "youtube", max_items: int = 10) -> list[FetchedItem]:
    """Parse a channel feed from bytes (offline / fixture path)."""
    return _parse_feed(xml_bytes, label, max_items)


def transcripts_available() -> bool:
    """True when yt-dlp is on PATH; without it no transcript can be fetched."""
    import shutil

    return shutil.which("yt-dlp") is not None


def fetch_transcript(video_id: str, langs: Iterable[str] = ("en",), timeout: int = 60) -> str | None:
    """Fetch a video transcript as plain text via yt-dlp (no cookies).

    Returns ``None`` when yt-dlp is missing, the video has no captions, or
    YouTube rate-limits the download (HTTP 429). A 429 gets ONE paced retry
    (the host-side pipeline uses the same pattern); a second one marks the
    host limited for this process, so the run stops burning refusals.
    """
    global _RATE_LIMITED

    if not video_id or _RATE_LIMITED:
        return None
    import shutil

    exe = shutil.which("yt-dlp")
    if not exe:
        return None
    cmd = [
        exe, "--skip-download", "--write-auto-sub", "--write-sub",
        "--sub-langs", ",".join(langs), "--sub-format", "vtt",
        "--extractor-args", "youtube:player_client=android",
    ]

    def attempt() -> tuple[str | None, str]:
        """(vtt text, stderr-tail): text None when no caption landed."""
        with tempfile.TemporaryDirectory(prefix="brief-yt-") as tmp:
            try:
                done = subprocess.run(
                    cmd + ["-o", str(Path(tmp) / "%(id)s.%(ext)s"),
                           f"https://www.youtube.com/watch?v={video_id}"],
                    capture_output=True, text=True, timeout=timeout)
            except (subprocess.SubprocessError, OSError):
                return None, ""
            vtts = list(Path(tmp).glob("*.vtt"))
            if not vtts:
                return None, " ".join((done.stderr or "").strip().splitlines()[-2:])
            chosen = pick_caption_file(vtts, tuple(langs))
            return chosen.read_text(encoding="utf-8", errors="ignore"), ""

    text, stderr = attempt()
    if text is None and "429" in stderr:
        time.sleep(_RATE_LIMIT_RETRY_S)
        text, stderr = attempt()
        if text is None and "429" in stderr:
            _RATE_LIMITED = True
            return None
    if text is None:
        return None
    return _vtt_to_text(text)


def pick_caption_file(paths: list[Path], langs: tuple[str, ...]) -> Path:
    """Prefer captions in the configured language order (yt-dlp names them ``<id>.<lang>.vtt``)."""
    def rank(path: Path) -> tuple[int, str]:
        parts = path.name.split(".")
        lang = parts[-2] if len(parts) >= 3 else ""
        base = lang.split("-")[0]
        for position, wanted in enumerate(langs):
            if lang == wanted or base == wanted:
                return (position, path.name)
        return (len(langs), path.name)

    return min(paths, key=rank)


def _vtt_to_text(vtt: str) -> str:
    """Reduce a WebVTT caption file to deduplicated plain text."""
    lines: list[str] = []
    seen: set[str] = set()
    for raw in vtt.splitlines():
        line = raw.strip()
        if not line or line.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")):
            continue
        if "-->" in line or line.isdigit():
            continue
        text = re.sub(r"<[^>]+>", "", line).strip()
        if text and text not in seen:
            seen.add(text)
            lines.append(text)
    return " ".join(lines)


# Sentences that are channel housekeeping rather than content. Transcripts
# carry a lot of these ("join the Discord", "link in the description"), and they
# crowd out the actual signal in a short takeaway list.
_PROMO_MARKERS = (
    "join the", "join my", "subscribe", "newsletter", "discord", "patreon",
    "link in the description", "links in the description", "check out the",
    "sponsor", "follow me", "follow us", "our school community", "second channel",
    "free trial", "sign up", "sign-up", "promo code", "merch", "smash the like",
    "hit the bell", "comment below", "let me know in the comments",
)


def _is_promo(text: str) -> bool:
    low = text.casefold()
    return any(marker in low for marker in _PROMO_MARKERS)



# Concrete signals that mark a sentence as *carrying information* rather than
# narrating. Used only by the deterministic fallback; when a local model is
# reachable, ``curate.LocalCurator`` produces the takeaways instead.
_MODEL_NAME_RE = re.compile(
    r"\b(GPT|Gemini|Claude|Llama|Qwen|DeepSeek|Kimi|Grok|Mistral|Nemotron|Phi|"
    r"Flux|Sora|Veo|Gemma|Command|Falcon|Yi|MiniMax|Ernie|Qwen)\b[\s\-]?[\d.]*",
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


def _knowledge_score(text: str) -> int:
    """Score a sentence by how much concrete information it carries."""
    low = text.casefold()
    score = 0
    score += 2 * len(_NUMBER_RE.findall(text))
    score += 3 * len(_MODEL_NAME_RE.findall(text))
    score += 2 * sum(1 for verb in _SIGNAL_VERBS if verb in low)
    score -= 2 * sum(1 for hedge in _HEDGE_MARKERS if hedge in low)
    if text.rstrip().endswith("?"):
        score -= 3  # the narrator asking the audience is not a finding
    return score


def extract_highlights(transcript: str, keywords: Iterable[str] | None = None, limit: int = 6) -> list[str]:
    """Pick up to ``limit`` sentence-level highlights from a transcript.

    Deterministic and dependency-free: each sentence scores its concrete
    information (numbers, model names, release/benchmark verbs) plus 2 per
    interest-keyword hit, ties broken by length, then de-duplicated. Channel
    housekeeping (subscribe/newsletter/Discord asks) is dropped so the bullets
    stay signal. Never raises.
    """
    if not transcript:
        return []
    terms = [str(k).casefold() for k in (keywords or []) if str(k).strip()]
    sentences = re.split(r"(?<=[.!?])\s+", transcript)
    scored: list[tuple[int, int, str]] = []
    for index, sentence in enumerate(sentences):
        text = sentence.strip()
        if len(text) < 40 or len(text) > 320:
            continue
        if _is_promo(text):
            continue
        score = _knowledge_score(text) + 2 * sum(1 for term in terms if term in text.casefold())
        scored.append((score, len(text), text))
    scored.sort(key=lambda row: (row[0], row[1]), reverse=True)
    out: list[str] = []
    for _hits, _length, text in scored:
        if text not in out:
            out.append(text)
        if len(out) >= limit:
            break
    return out


async def fetch_youtube_live(
    channels: list[str],
    max_items: int = 10,
    *,
    fetch_transcripts: bool = False,
    transcript_limit: int = 3,
    transcript_langs: Iterable[str] = ("en",),
    keywords: Iterable[str] | None = None,
    on_channel: Callable[[str, str | None, str], None] | None = None,
    transcript_pause_s: float | None = None,
) -> list[FetchedItem]:
    """Fetch the latest items from each configured YouTube channel.

    ``channels`` may contain channel ids, ``@handles``, or channel URLs; handles
    are resolved to ids first. Each channel is read through the Data API
    (``gapi``) first and falls back to its public Atom feed when that is
    unavailable — see the module docstring for why both routes exist.
    Transcripts are opt-in and capped per channel; their takeaways are ranked by
    ``keywords`` (the interests.yaml topics), and consecutive fetches are spaced
    by ``transcript_pause_s`` (default ``TRANSCRIPT_PAUSE_S``) because yt-dlp's
    caption downloads are rate-limited.

    ``on_channel(target, channel_id, outcome)`` is called once per channel with
    ``outcome`` ``"ok"`` or ``"error:<reason>"``, so the caller can cache a
    resolved id and count failures. A failing channel never stops the others.
    """
    import httpx

    langs = tuple(transcript_langs)
    terms = list(keywords or [])
    pause = TRANSCRIPT_PAUSE_S if transcript_pause_s is None else float(transcript_pause_s)
    out: list[FetchedItem] = []
    async with httpx.AsyncClient(follow_redirects=True, timeout=30, headers=dict(_CONSENT_HEADERS)) as client:
        def report(target: str, channel_id: str | None, outcome: str) -> None:
            if on_channel is not None:
                try:
                    on_channel(target, channel_id, outcome)
                except Exception:  # a bookkeeping failure must not cost the fetch
                    pass

        for target in channels:
            channel_id = await resolve_channel_id_async(target, client)
            if not channel_id:
                report(target, None, "error:unresolved")
                continue
            # Data API first; the feed is the fallback (module docstring).
            items = await asyncio.to_thread(
                uploads_from_data_api, channel_id, channel_id, max_items)
            if not items:
                try:
                    resp = await client.get(FEED_URL.format(channel_id=channel_id))
                    if resp.status_code != 200:
                        report(target, channel_id, f"error:http_{resp.status_code}")
                        continue
                    items = _parse_feed(resp.content, channel_id, max_items)
                except Exception as exc:
                    report(target, channel_id, f"error:{type(exc).__name__}")
                    continue
            report(target, channel_id, "ok")
            if fetch_transcripts and transcript_limit > 0:
                for index, item in enumerate(items[:transcript_limit]):
                    if rate_limited():
                        break
                    if index and pause > 0:
                        await asyncio.sleep(pause)
                    vid = str((item.raw or {}).get("video_id") or "")
                    text = fetch_transcript(vid, langs=langs) if vid else None
                    if text:
                        attach_transcript(item, text, keywords=terms)
            out.extend(items)
    return out


def attach_transcript(item: FetchedItem, transcript: str, *, keywords: Iterable[str] | None = None,
                      limit: int = 6) -> FetchedItem:
    """Add transcript takeaways to an item: raw highlights plus a body section.

    Offline and deterministic; the live fetch and the channel scan both use it, so
    "what is interesting in this video" is decided in one place.
    """
    highlights = extract_highlights(transcript, keywords=keywords, limit=limit)
    item.raw = {**(item.raw or {}), "transcript_chars": len(transcript), "highlights": highlights}
    if highlights:
        item.text = item.text + "\n\nTranscript highlights:\n" + "\n".join(f"- {h}" for h in highlights)
    return item
