"""KiroCrew host entrypoint for the installed Personal Crew networking lane."""
from pathlib import Path
import os
import sys

APP_ROOT = Path.home() / ".kiro" / "crew" / "apps" / "personal-crew"


def main(ctx):
    # Keep the app-owned briefing dependencies on the interpreter they were
    # built for. The launcher still verifies them before local summarization.
    python = Path('/opt/homebrew/bin/python3.13')
    if python.is_file():
        os.environ.setdefault('KIROCREW_RUNTIME_PYTHON', str(python))
    sys.path.insert(0, str(APP_ROOT))
    from crons.personal_crew_radar import networking_main
    return networking_main(ctx)
