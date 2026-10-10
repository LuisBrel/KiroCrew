"""Quarantine heuristics — re-exported from sloplib (single canonical source).

The detection core lives in ``lib/sloplib/sloplib/heuristics.py`` (byte-identical
to the old copy). This module is a compatibility shim so the existing call sites
that do ``from quarantine.heuristics import ...`` keep working without edits.

Rule: add new detectors ONLY in sloplib. Do not add them here.
"""

from sloplib.heuristics import *  # noqa: F401,F403
from sloplib.heuristics import (  # noqa: F401
    ContentSource,
    SimpleSource,
    run_heuristics,
)
