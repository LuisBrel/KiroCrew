"""Run the voice-brief gatherer, or stop with a clear message when it is not installed.

Usage (from the voice-brief skill folder):
  python3 scripts/run_voice_brief.py [--chat NAME] [--peek] [--json]

The gatherer is `scripts/voice_brief.py` beside this file. Personal Crew does not
ship it: it is Luis's host script, copied in by hand. Without it this prints one
line saying the brief is unavailable and exits 78, so no brief is ever made up.
Arguments pass through unchanged; the gatherer runs under a 60 s cap.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

GATHERER = Path(__file__).resolve().with_name("voice_brief.py")
TIMEOUT_SECONDS = 60
EX_UNAVAILABLE = 78
UNAVAILABLE = ("The voice brief is unavailable: skills/voice-brief/scripts/voice_brief.py is not "
               "installed in Personal Crew. Say so plainly and stop; never compose a brief without it.")


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not GATHERER.is_file():
        print(UNAVAILABLE)
        return EX_UNAVAILABLE
    try:
        return subprocess.run([sys.executable, str(GATHERER), *args], stdin=subprocess.DEVNULL,
                              timeout=TIMEOUT_SECONDS).returncode
    except subprocess.TimeoutExpired:
        print(f"The voice brief timed out after {TIMEOUT_SECONDS} s. Say it is unavailable right now.")
        return 124


if __name__ == "__main__":
    sys.exit(main())
