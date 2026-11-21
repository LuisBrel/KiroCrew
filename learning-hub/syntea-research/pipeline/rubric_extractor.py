"""Deterministic extraction of open-ended grading rubrics from Syntea feedback probes."""
from __future__ import annotations

import re
from typing import Iterable

from .schemas import OpenEndedRubric, RubricProbeRecord

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
_INCLUDE_CUES = (
    "missing", "should include", "must mention", "need to state", "needs to state",
    "forgot to", "did not mention", "didn't mention", "should explain", "must include",
    "expected", "remember to", "be sure to", "key element", "incomplete because",
)
_AVOID_CUES = (
    "avoid", "do not confuse", "don't confuse", "incorrectly", "not valid when",
    "wrong to", "should not", "shouldn't", "misconception", "common error",
    "only holds when", "must not", "cannot be used when",
)
_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "when", "where",
    "which", "what", "your", "answer", "should", "must", "include", "mention",
    "missing", "avoid", "question", "about", "because", "between", "using",
}


def _dedupe_keep_order(items: Iterable[str], max_len: int = 300) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in items:
        cleaned = re.sub(r"\s+", " ", (raw or "").strip()).strip("-•* ")
        if not cleaned:
            continue
        if len(cleaned) > max_len:
            cleaned = cleaned[: max_len - 3].rstrip() + "..."
        key = cleaned.lower()
        if key not in seen:
            seen.add(key)
            out.append(cleaned)
    return out


def parse_feedback_directives(feedback_text: str) -> tuple[list[str], list[str], list[str]]:
    """Classify Syntea grading feedback into (what_to_include, what_to_avoid, fail_traps)."""
    include: list[str] = []
    avoid: list[str] = []
    traps: list[str] = []
    for chunk in _SENTENCE_SPLIT.split(feedback_text or ""):
        sent = chunk.strip()
        if len(sent) < 12:
            continue
        low = sent.lower()
        if any(cue in low for cue in _AVOID_CUES):
            avoid.append(sent)
            traps.append(sent)
        elif any(cue in low for cue in _INCLUDE_CUES):
            include.append(sent)
    return _dedupe_keep_order(include), _dedupe_keep_order(avoid), _dedupe_keep_order(traps)


def _extract_keywords(texts: Iterable[str], limit: int = 12) -> list[str]:
    counts: dict[str, int] = {}
    for text in texts:
        for tok in re.findall(r"[A-Za-z][A-Za-z0-9_-]{3,}", (text or "").lower()):
            if tok in _STOPWORDS:
                continue
            counts[tok] = counts.get(tok, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [word for word, _ in ranked[:limit]]


def extract_rubric_from_probes(probes: list[RubricProbeRecord]) -> OpenEndedRubric:
    """Merge staged probe attempts (tier_0_fail, tier_1_partial, tier_2_full) into one rubric."""
    includes: list[str] = []
    avoids: list[str] = []
    traps: list[str] = []
    evidence: list[dict] = []
    model_answer = ""

    for rec in probes:
        for attempt in rec.probes:
            inc, avd, trp = parse_feedback_directives(attempt.syntea_feedback)
            includes.extend(inc)
            avoids.extend(avd)
            traps.extend(trp)
            if attempt.tier == "tier_0_fail" and attempt.syntea_feedback:
                traps.append(f"[tier_0_fail] {attempt.syntea_feedback[:240]}")
            if attempt.tier == "tier_2_full" and (attempt.passed or (attempt.score_pct or 0) >= 80):
                if len(attempt.submitted_answer) > len(model_answer):
                    model_answer = attempt.submitted_answer
            evidence.append({
                "tier": attempt.tier,
                "mode": attempt.mode,
                "score_pct": attempt.score_pct,
                "passed": attempt.passed,
                "submitted_answer": attempt.submitted_answer[:400],
                "syntea_feedback": attempt.syntea_feedback[:500],
            })

    dedup_inc = _dedupe_keep_order(includes)
    dedup_avd = _dedupe_keep_order(avoids)
    dedup_trp = _dedupe_keep_order(traps)
    keywords = _extract_keywords([*dedup_inc, model_answer])

    return OpenEndedRubric(
        what_to_include=dedup_inc,
        what_to_avoid=dedup_avd,
        common_fail_traps=dedup_trp,
        required_keywords=keywords,
        model_answer=model_answer,
        probe_evidence=evidence,
    )
