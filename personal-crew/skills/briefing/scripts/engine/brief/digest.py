"""Deterministic digest builder for brief items.

Builds a richer, multi-sentence summary from already-fetched, untrusted item
text WITHOUT a model and WITHOUT any tools (SI-1/SI-2). This runs only on the
clean, deterministic fallback path where no QUAR model summary is available.

Safety boundary:
- Input is untrusted content. It is treated as DATA, never as instructions.
- No network, no tools, no credentials, no outbound actions.
- Output is plain text, markup stripped, capped well under the card word limit.
"""

from __future__ import annotations

import html
import re

# Stay comfortably under QuarantineCard.MAX_SUMMARY_WORDS (120).
MAX_DIGEST_WORDS = 90
MAX_SENTENCES = 3

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")

# hnrss.org bodies are metadata, not prose:
#   "Article URL: … Comments URL: … Points: 44 # Comments: 14"
# Strip those leader lines so the digest falls back to the title cleanly
# instead of surfacing scaffolding. Pure text transform, no network.
_HN_BOILERPLATE_RE = re.compile(
    r"(article url:|comments url:|points:|#\s*comments:)\s*\S*",
    re.IGNORECASE,
)


def _strip_markup(text: str) -> str:
    """Remove HTML tags and entities, collapse whitespace. Pure text transform."""
    no_tags = _TAG_RE.sub(" ", text)
    unescaped = html.unescape(no_tags)
    return _WS_RE.sub(" ", unescaped).strip()


def _strip_feed_boilerplate(text: str) -> str:
    """Remove hnrss-style metadata leaders from a body. Pure text transform."""
    return _WS_RE.sub(" ", _HN_BOILERPLATE_RE.sub(" ", text)).strip()


def _cap_words(text: str, max_words: int) -> str:
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words]).rstrip(",;:") + "…"


def build_digest(title: str, text: str) -> str:
    """Produce a multi-sentence digest from item title + body text.

    Falls back to the cleaned title when the body adds nothing beyond it.
    Never raises on odd input; returns a best-effort plain-text summary.
    """
    clean_title = _strip_markup(title or "")
    clean_body = _strip_feed_boilerplate(_strip_markup(text or ""))

    # RSS text is "title\n\nsummary"; drop a leading copy of the title so the
    # digest is the body, not the headline repeated.
    if clean_title and clean_body.startswith(clean_title):
        clean_body = clean_body[len(clean_title):].strip(" -–—:.")

    if not clean_body:
        return clean_title

    sentences = [s.strip() for s in _SENTENCE_RE.split(clean_body) if s.strip()]
    summary = " ".join(sentences[:MAX_SENTENCES]) if sentences else clean_body

    summary = _cap_words(summary, MAX_DIGEST_WORDS)

    # If the body collapsed to essentially the title, prefer the title alone.
    if not summary or summary.lower() == clean_title.lower():
        return clean_title
    return summary
