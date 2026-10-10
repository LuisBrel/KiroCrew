"""Quarantine module: injection detection and content safety (PLAN §10.1, §11).

All untrusted content flows through here before reaching the orchestrator (SI-1).
"""

from __future__ import annotations

from quarantine.card import QuarantineCard
from quarantine.heuristics import SimpleSource, run_heuristics
from quarantine.quar import run_quarantine
from quarantine.renderer import render_card, render_card_summary
from quarantine.store import load_flagged_cards, save_card

__all__ = [
    "QuarantineCard",
    "SimpleSource",
    "load_flagged_cards",
    "render_card",
    "render_card_summary",
    "run_heuristics",
    "run_quarantine",
    "save_card",
]
