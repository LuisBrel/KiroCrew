"""Trip Desk engine (the `trip-planner` skill's offline core).

Nothing here calls the network and nothing here calls a model unless a client is
handed in. The package is import-safe from a checkout and from the installed app:
`paths.app_root()` resolves the app from this file's own location.
"""

from __future__ import annotations

__all__ = [
    "cards",
    "compare",
    "evidence",
    "fetch",
    "limits",
    "media",
    "passmath",
    "paths",
    "pricecards",
    "profile",
    "rules",
    "skeleton",
    "stay",
    "workspace",
]
