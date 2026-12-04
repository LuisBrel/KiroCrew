"""KiroCrew host entrypoint for the installed Personal Crew discovery lane."""
from pathlib import Path
import sys

APP_ROOT = Path.home() / ".kiro" / "crew" / "apps" / "personal-crew"


def main(ctx):
    sys.path.insert(0, str(APP_ROOT))
    from crons.personal_crew_radar import channel_discovery_main
    return channel_discovery_main(ctx)
