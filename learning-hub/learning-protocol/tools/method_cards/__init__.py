"""Method cards: one exam-ready card per procedure, formula set and grammar rule, with build-time
Python checks for every worked example that has a number.

Public API (G1 imports ``check_coverage``; keep its signature)::

    check_coverage(contract: dict) -> {"found": int, "carded": int, "missing": [...], ...}
    overlay_for(contract_or_view) -> overlay dict | None      # LP/input/<course>/method_cards.json
    build(overlay, contract, write=False) -> report           # executes the checks (subprocess, timeout)

CLI: ``python -B -m tools.method_cards check|build|verify|show|run`` (see ``cli``).
"""

from __future__ import annotations

from .core import build, check_coverage, norm, tie_problems
from .discover import examples, items, labs
from .overlay import LABEL, SCHEMA, MethodCardError, code_sha, load, overlay_for

__all__ = ["check_coverage", "build", "overlay_for", "load", "items", "examples", "labs", "MethodCardError",
           "code_sha", "norm", "tie_problems", "LABEL", "SCHEMA"]
