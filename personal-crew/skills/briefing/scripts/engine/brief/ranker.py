"""News ranker: deduplication + cosine scoring vs interests.yaml.

Items flagged by quarantine are excluded from ranking entirely (SI-1).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from quarantine.card import QuarantineCard


@dataclass
class TopicConfig:
    name: str
    weight: float
    keywords: list[str]


@dataclass
class RankerConfig:
    topics: list[TopicConfig] = field(default_factory=list)
    top_n: int = 10
    cosine_threshold: float = 0.85
    muted_terms: list[str] = field(default_factory=list)
    freshness_hours: int = 72
    curated_domains: tuple[str, ...] = ()
    # When true, one page-verified source from a configured feed is enough to
    # publish; when false, a non-primary story needs two independent domains.
    allow_single_curated_source: bool = True


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity between two vectors."""
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _score_against_topics(text: str, topics: list[TopicConfig]) -> float:
    """Simple keyword-match score weighted by topic weight."""
    text_lower = text.lower()
    score = 0.0
    for topic in topics:
        for kw in topic.keywords:
            if kw.lower() in text_lower:
                score += topic.weight * 0.1  # per-keyword contribution
    return min(score, 1.0)


def _is_muted(text: str, muted_terms: list[str]) -> bool:
    """Check if text contains any muted term."""
    text_lower = text.lower()
    return any(term.lower() in text_lower for term in muted_terms)


def _canonical_key(item: "RankedItem") -> str:
    """Build a stable key from the source URL, falling back to the title."""
    if item.source_ref:
        parts = urlsplit(item.source_ref.strip())
        if parts.scheme and parts.netloc:
            query = [(key, value) for key, value in parse_qsl(parts.query) if not key.lower().startswith(("utm_", "fbclid", "gclid"))]
            canonical = urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), urlencode(query), ""))
            return f"url:{canonical}"
    title = re.sub(r"\W+", " ", item.title.casefold()).strip()
    return f"title:{title}"


@dataclass
class RankedItem:
    card_id: str
    source_type: str
    source_ref: str | None
    title: str
    summary: str
    score: float
    verification: str = "not_checked"
    category: str = ""
    # The source's publish date as UTC ISO (0.3.1); None when the source gave none.
    published_at: str | None = None


def rank_items(
    cards: list[QuarantineCard],
    embeddings: list[list[float]],
    config: RankerConfig,
) -> list[RankedItem]:
    """Deduplicate and rank quarantine cards against topic config.

    Args:
        cards: Quarantine cards from the pipeline (flagged ones already excluded).
        embeddings: Embedding vectors corresponding to each card.
        config: Ranking configuration from interests.yaml.

    Returns:
        Top-N ranked items, deduplicated.
    """
    assert len(cards) == len(embeddings), "cards and embeddings must align"

    # Build scored items (skip flagged and muted)
    scored: list[tuple[RankedItem, list[float]]] = []
    for card, emb in zip(cards, embeddings, strict=True):
        # Flagged cards are excluded by the caller; double-check here
        if card.is_flagged:
            continue
        # Muted terms check
        full_text = f"{card.title} {card.summary}"
        if _is_muted(full_text, config.muted_terms):
            continue
        topic_score = _score_against_topics(full_text, config.topics)
        scored.append(
            (
                RankedItem(
                    card_id=card.id,
                    source_type=card.source_type,
                    source_ref=card.source_ref,
                    title=card.title,
                    summary=card.summary,
                    score=topic_score,
                ),
                emb,
            )
        )

    # Deduplicate by cosine similarity (greedy: keep first, skip near-duplicates)
    deduped: list[RankedItem] = []
    deduped_emb: list[list[float]] = []
    canonical_seen: set[str] = set()
    for item, emb in scored:
        if _canonical_key(item) in canonical_seen:
            continue
        is_dup = False
        for existing_emb in deduped_emb:
            if _cosine_similarity(emb, existing_emb) >= config.cosine_threshold:
                is_dup = True
                break
        if not is_dup:
            deduped.append(item)
            deduped_emb.append(emb)
            canonical_seen.add(_canonical_key(item))

    # Sort by score descending, take top N
    deduped.sort(key=lambda x: x.score, reverse=True)
    return deduped[: config.top_n]
