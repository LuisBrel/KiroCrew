"""KiroCrew host entrypoint; implementation lives in the installed Personal Crew app."""
from pathlib import Path
import os
import sys

APP_ROOT = Path.home() / ".kiro" / "crew" / "apps" / "personal-crew"

def main(ctx):
    # Transcript drafts use the same app-owned briefing runtime as research.
    # The host's default Python may not match the installed dependencies.
    python = Path('/opt/homebrew/bin/python3.13')
    if python.is_file():
        os.environ.setdefault('KIROCREW_RUNTIME_PYTHON', str(python))
    sys.path.insert(0, str(APP_ROOT))
    from crons.personal_crew_radar import youtube_uploads_main
    return youtube_uploads_main(ctx)
