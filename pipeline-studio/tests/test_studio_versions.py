"""Moved from the repository's tests/test_studio_performance_picker_ui.py (R30 M1): the version check."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_support import APP, HISTORY_SERVER, SERVER  # noqa: E402  R30: moved-test plumbing


def test_distribution_and_package_version_are_coordinated():
    manifest = json.loads(
        (APP / "app.json").read_text(encoding="utf-8")
    )
    assert manifest["version"] == "2.2.0"
    assert 'APP_VERSION = "2.2.0"' in (
        SERVER
    ).read_text(encoding="utf-8")
    # The entry point serves /health, so its version must move with the manifest.
    assert 'VERSION = "2.2.0"' in (
        HISTORY_SERVER
    ).read_text(encoding="utf-8")

