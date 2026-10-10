#!/usr/bin/env python3
"""Check or refresh the standalone copies of the source-verification layer.

The canonical source is ``lib/source_verification/__init__.py`` in this app.
Generated copies: the ``briefing`` and ``date-planner`` skills here, plus any
``--extra`` copy outside this app (software-engineering-control's
``documentation`` skill keeps one in ``skills/documentation/scripts/_shared/``:
pass its path to check or refresh it).
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SOURCE = APP / "lib" / "source_verification" / "__init__.py"
TARGETS = (
    APP / "skills" / "briefing" / "scripts" / "_shared" / "source_verification.py",
    APP / "skills" / "date-planner" / "scripts" / "_shared" / "source_verification.py",
)
HEADER = (
    "# Generated from personal-crew lib/source_verification/__init__.py.\n"
    "# Refresh with personal-crew lib/sync_source_verification.py.\n\n"
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expected() -> str:
    return HEADER + SOURCE.read_text(encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if copies are stale")
    parser.add_argument("--extra", type=Path, action="append", default=[],
                        help="another generated copy to check or refresh (repeatable)")
    args = parser.parse_args()
    text = expected()
    targets = list(TARGETS) + [p.expanduser().resolve() for p in args.extra]
    if args.check:
        stale = [path for path in targets if not path.is_file() or path.read_text(encoding="utf-8") != text]
        for path in stale:
            print(f"STALE: {path}")
        if stale:
            return 1
        print(f"OK: {len(targets)} source-verification copies match canonical source")
        return 0
    for path in targets:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        print(f"WROTE: {path} ({digest(path)[:12]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
