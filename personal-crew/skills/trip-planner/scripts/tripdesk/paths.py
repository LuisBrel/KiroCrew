"""App paths for the trip-planner skill, and the shared libraries its engine imports.

The skill imports Agent Core (`quarantine.*`) and `sloplib` instead of forking them,
exactly as `briefing` does. Both ship inside this app, in `lib/agent-core` and
`lib/sloplib`, so no checkout outside the app is needed. The app root is found from
this file's own location, so the same code runs from a source checkout and from the
installed app.

Runtime state goes to the app's git-ignored `data/`:

* `data/trips/<slug>/`          one trip workspace (request, profile, skeleton, plan)
* `data/trips/<slug>/cards/`    one quarantine card per page read for that trip
* `data/trips/<slug>/media/`    licensed images, with attribution

A missing `lib/` fails with a message naming the path, never a silent guess.
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parents[1]
APP_ROOT = SKILL_ROOT.parents[1]
LIB_ROOT = APP_ROOT / "lib"
DATA_DIR = APP_ROOT / "data"
TRIPS_DIR = DATA_DIR / "trips"

REQUIRED_LIBS = ("agent-core", "sloplib")


def app_root() -> Path:
    """Return the Personal Crew app root, or raise RuntimeError if lib/ is incomplete."""
    missing = [name for name in REQUIRED_LIBS if not (LIB_ROOT / name).is_dir()]
    if missing:
        raise RuntimeError(
            f"Personal Crew lib/ is incomplete: {', '.join(missing)} not found under {LIB_ROOT}"
        )
    return APP_ROOT


def use_agent_core() -> Path:
    """Put lib/agent-core and lib/sloplib on sys.path; return the app root."""
    root = app_root()
    # Same precedence as the briefing bootstrap: sloplib ends up ahead of agent-core.
    for sub in REQUIRED_LIBS:
        path = str(LIB_ROOT / sub)
        if path not in sys.path:
            sys.path.insert(0, path)
    return root


def trip_dir(slug: str) -> Path:
    """The workspace for one trip. Refuses a slug that could escape data/trips/."""
    if not slug or "/" in slug or "\\" in slug or slug.startswith("."):
        raise ValueError(f"bad trip slug: {slug!r}")
    return TRIPS_DIR / slug


def cards_dir(slug: str) -> Path:
    return trip_dir(slug) / "cards"


def media_dir(slug: str) -> Path:
    return trip_dir(slug) / "media"
