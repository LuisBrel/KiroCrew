"""KiroCrew host entrypoint for the installed Personal Crew research lane."""
from pathlib import Path
import os
import sys

APP_ROOT = Path.home() / ".kiro" / "crew" / "apps" / "personal-crew"


def main(ctx):
    # The host can run with a different PATH/Python than the app-owned briefing
    # runtime. Its launcher still verifies this interpreter and dependencies.
    python = Path('/opt/homebrew/bin/python3.13')
    if python.is_file():
        os.environ.setdefault('KIROCREW_RUNTIME_PYTHON', str(python))
    sys.path.insert(0, str(APP_ROOT))
    from crons.personal_crew_radar import research_main
    return research_main(ctx)
