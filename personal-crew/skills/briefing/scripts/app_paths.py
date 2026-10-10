"""App paths for the briefing skill, and the shared libraries its engine imports.

Renamed from `agents_root.py` on 2026-10-01 (round 13, shared edit S3): nothing
here reads the agents repository any more.

The briefing engine imports Agent Core (`core.*`, `quarantine.*`) and `sloplib`
instead of forking them. Both ship inside this app, in `lib/agent-core` and
`lib/sloplib`, so no agents checkout is needed:
`AGENTS_REPO_ROOT` is no longer read. The app root is found from this file's own location, so the same
code runs from a checkout and from the installed app.

Runtime state goes to the app's git-ignored `data/`:

* `data/briefs/`                         brief JSON and the composed markdown
* `data/briefing/youtube-channels.json`  the YouTube channel list (the user's file)
* `data/briefing/source-health.json`     consecutive failures per source
* `data/briefing/source-overrides.json`  Luis's source switches and added sources (the panel's file)

A missing `lib/` fails with a message naming the path, never a silent guess.
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
APP_ROOT = SKILL_ROOT.parents[1]
LIB_ROOT = APP_ROOT / "lib"
INTERESTS_PATH = SKILL_ROOT / "config" / "interests.yaml"
REGISTRY_PATH = SKILL_ROOT / "config" / "source-registry.yaml"
DATA_DIR = APP_ROOT / "data"
BRIEFS_DIR = DATA_DIR / "briefs"
BRIEFING_DATA_DIR = DATA_DIR / "briefing"
YOUTUBE_CHANNELS_PATH = BRIEFING_DATA_DIR / "youtube-channels.json"
SOURCE_HEALTH_PATH = BRIEFING_DATA_DIR / "source-health.json"
SOURCE_OVERRIDES_PATH = BRIEFING_DATA_DIR / "source-overrides.json"


def app_root() -> Path:
    """Return the Personal Crew app root, or raise RuntimeError if its lib/ is incomplete."""
    missing = [name for name in ("agent-core", "sloplib") if not (LIB_ROOT / name).is_dir()]
    if missing:
        raise RuntimeError(
            f"Personal Crew lib/ is incomplete: {', '.join(missing)} not found under {LIB_ROOT}"
        )
    return APP_ROOT


def use_agent_core() -> Path:
    """Put lib/agent-core and lib/sloplib on sys.path; return the app root."""
    root = app_root()
    # Same precedence as the original bootstrap: sloplib ends up ahead of agent-core.
    for sub in ("agent-core", "sloplib"):
        path = str(LIB_ROOT / sub)
        if path not in sys.path:
            sys.path.insert(0, path)
    return root
