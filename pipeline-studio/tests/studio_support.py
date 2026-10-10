"""Plumbing for the studio backend tests moved from the video-pipeline repository (R30 M1).

The repository's tests named every path from the repository root. Here:

- ``SERVER`` / ``HISTORY_SERVER`` are the moved backend files in ``backend/studio/``.
- ``ROOT`` is the pipeline root those tests hand the backend: a stub engine checkout
  (``tests/fixtures/engine``) holding only the two files the backend checks exist.
  No test runs them: every helper and process is faked, as in the repository.
- ``ENGINE`` is a real video-pipeline checkout from ``$PIPELINE_STUDIO_REPO``, else (2.2.0)
  the engine bundled with the app (``engine/``), for the tests that import the engine's
  own code; they skip without one.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SERVER = APP / "backend" / "studio" / "server.py"
HISTORY_SERVER = APP / "backend" / "studio" / "history_server.py"
ROOT = APP / "tests" / "fixtures" / "engine"

# The repository's own skip reason for os.killpg / process-group tests (tests/test_process_control.py).
POSIX_PROCESS_GROUPS = os.name != "nt"


def _engine() -> Path | None:
    # 2.2.0: $PIPELINE_STUDIO_REPO first, else the engine bundled with the app (app/engine).
    raw = os.environ.get("PIPELINE_STUDIO_REPO", "").strip()
    path = Path(raw).expanduser() if raw else APP / "engine"
    return path if (path / "pipeline" / "studio_control.py").is_file() else None


ENGINE = _engine()


def _can_symlink() -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        try:
            (Path(tmp) / "link").symlink_to(Path(tmp) / "target")
        except (OSError, NotImplementedError):
            return False
    return True


CAN_SYMLINK = _can_symlink()
