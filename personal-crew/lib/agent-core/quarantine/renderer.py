"""Quarantine card renderer.

Flagged cards display with a ⚠ and are never summarised into actions
(PLAN §10.1 renderer rule).
"""

from __future__ import annotations

from quarantine.card import QuarantineCard


def render_card(card: QuarantineCard) -> str:
    """Render a QuarantineCard as a human-readable string.

    Flagged cards carry a ⚠ prefix.
    """
    flag_prefix = card.flag_label + "\n" if card.is_flagged else ""
    facts = "\n".join(f"  • {f}" for f in card.key_facts) if card.key_facts else "  (none)"
    links = "\n".join(f"  - {li}" for li in card.links) if card.links else "  (none)"

    return (
        f"{flag_prefix}"
        f"┌─ [{card.id}] {card.source_type}"
        + (f" · {card.source_ref}" if card.source_ref else "")
        + "\n"
        f"│  {card.title}\n"
        f"│  {card.summary}\n"
        f"│  Facts:\n{facts}\n"
        f"│  Links:\n{links}\n"
        f"└─ {card.created_at}"
    )


def render_card_summary(card: QuarantineCard) -> str:
    """Render a one-line summary suitable for briefs / action lists.

    Flagged cards return only the ⚠ warning.
    """
    if card.is_flagged:
        return f"⚠ [{card.id}] FLAGGED — {', '.join(card.risk_flags)} — not actioned"
    return f"[{card.id}] {card.title}: {card.summary[:120]}"
