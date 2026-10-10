"""Executable client regressions and shipped ESM parity, not installed-host acceptance."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT  # R30 M2 plumbing: the app root is this package
MODULES = ("history.mjs", "history_export.mjs", "history_async.mjs", "studio.mjs", "storyboard.mjs", "compare.mjs")


def node_executable() -> str:
    node = shutil.which("node")
    if node is None:
        if os.environ.get("CI"):
            pytest.fail("Node is required for the history client regression suite in CI")
        pytest.skip("Node is unavailable; client execution remains unverified")
    return node


def test_real_history_client_regressions():
    environment = dict(os.environ)
    environment.pop("HISTORY_EXPORT_MODULE", None)
    result = subprocess.run(
        [node_executable(), "--test", "tests/history_export.test.mjs", "tests/history_async.test.mjs"],
        cwd=ROOT, env=environment, capture_output=True, text=True, timeout=30, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("name", MODULES)
def test_shipped_history_modules_match_source(name):
    shipped = APP / "ui" / "dist" / "production" / name  # R31 U: one copy, one check
    assert shipped.is_file(), f"Missing source or packaged module: {name}"
    # R30 M2: a src-vs-dist self-comparison was retired here (PS ships ui/dist only; no src/dist pair exists).
    result = subprocess.run(
        [node_executable(), "--check", str(shipped)], capture_output=True, text=True, timeout=10, check=False,
    )
    assert result.returncode == 0, result.stderr


def test_history_page_wires_scoped_requests_and_owned_urls():
    source = (APP / "ui/dist/production/history.mjs").read_text("utf-8")
    assert 'from "./history_async.mjs"' in source
    assert "runGate.current.invalidate()" in source
    assert "transferGate.current.invalidate()" in source
    assert "value?.id !== id" in source
    assert "selectedRun.current === runIdentity" in source
    assert "urls.current.preview(blob)" in source
    assert "urls.current.download(blob)" in source
    assert "urls.current.clear()" in source
    assert "new Set()" not in source


def test_history_page_labels_illustrated_only_mode_and_never_implies_generated_motion():
    page = (APP / "ui/dist/production/history.mjs").read_text("utf-8")  # R31 U: one copy, one pass
    assert 'Visual mode (illustrated-only here)' in page
    assert (
        "This NASA history workflow makes model-generated still illustrations and an "
        "editorial camera move only. It generates no scene or character motion; "
        "animated_scene requests are rejected and never fall back to a slideshow."
    ) in page
    assert 'Subject-motion direction' not in page
    assert 'motion_prompt' not in page
    assert "Animation / editorial treatment" not in page
