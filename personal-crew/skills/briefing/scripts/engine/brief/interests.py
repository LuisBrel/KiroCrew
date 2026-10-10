"""Small readers for values in ``config/interests.yaml`` that several scripts share.

One place decides what the topic keywords and the transcript languages are, so the
live collector, the channel scan and the artifact renderer cannot drift apart.
Every reader takes the already-loaded YAML mapping and never raises.
"""

from __future__ import annotations

from typing import Any

DEFAULT_TRANSCRIPT_LANGS: tuple[str, ...] = ("en",)


def topic_keywords(raw: dict[str, Any] | None) -> list[str]:
    """Every keyword from every ``topics`` entry, de-duplicated, order kept."""
    out: list[str] = []
    seen: set[str] = set()
    topics = (raw or {}).get("topics") if isinstance(raw, dict) else None
    for topic in topics if isinstance(topics, list) else []:
        if not isinstance(topic, dict):
            continue
        for keyword in topic.get("keywords") or []:
            if not isinstance(keyword, str) or not keyword.strip():
                continue
            key = keyword.strip().casefold()
            if key not in seen:
                seen.add(key)
                out.append(keyword.strip())
    return out


def transcript_langs(raw: dict[str, Any] | None) -> tuple[str, ...]:
    """``feeds.youtube.transcript_langs`` as a tuple of short language codes."""
    feeds = (raw or {}).get("feeds") if isinstance(raw, dict) else None
    youtube = feeds.get("youtube") if isinstance(feeds, dict) else None
    langs = youtube.get("transcript_langs") if isinstance(youtube, dict) else None
    if not isinstance(langs, list):
        return DEFAULT_TRANSCRIPT_LANGS
    clean = tuple(
        lang.strip() for lang in langs
        if isinstance(lang, str) and lang.strip().replace("-", "").isalnum() and len(lang.strip()) <= 8
    )
    return clean or DEFAULT_TRANSCRIPT_LANGS
