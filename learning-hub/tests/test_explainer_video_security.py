"""Filesystem identity checks for the explainer video route."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import create_resources as cr  # noqa: E402
from content import config  # noqa: E402
from host_caps import symlink_to  # noqa: E402

COURSE = "math-analysis"
CREATION = "cc-" + "a" * 24


@pytest.fixture
def data(tmp_path, monkeypatch):
    root = tmp_path / "data"
    monkeypatch.setattr(config, "app_data", lambda: root)
    return root


def make_video(data, body=b"ftyp-learning-hub"):
    folder = data / "content" / COURSE / "creations" / "video" / CREATION
    folder.mkdir(parents=True)
    path = folder / "explainer.mp4"
    path.write_bytes(body)
    return folder, path


def test_a_plain_explainer_video_opens_and_reports_its_open_file_size(data):
    _, path = make_video(data, b"stable-explainer")
    opened = cr.open_video(COURSE, CREATION)
    try:
        assert opened["handle"].read() == b"stable-explainer"
        assert opened["size"] == len(b"stable-explainer")
        assert path.name == "explainer.mp4"
    finally:
        opened["handle"].close()


def test_a_symlinked_video_parent_is_refused(data, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / CREATION).mkdir()
    (outside / CREATION / "explainer.mp4").write_bytes(b"outside")
    creations = data / "content" / COURSE / "creations"
    creations.mkdir(parents=True)
    symlink_to(creations / "video", outside, target_is_directory=True)
    with pytest.raises(KeyError, match="no rendered video"):
        cr.open_video(COURSE, CREATION)
    assert cr.video_view(COURSE, {"creation_id": CREATION}) is None


def test_a_symlinked_video_file_is_refused(data, tmp_path):
    folder, _ = make_video(data)
    real = tmp_path / "outside.mp4"
    real.write_bytes(b"outside")
    (folder / "explainer.mp4").unlink()
    symlink_to(folder / "explainer.mp4", real)
    with pytest.raises(KeyError, match="no rendered video"):
        cr.open_video(COURSE, CREATION)


def test_an_empty_video_is_refused(data):
    make_video(data, b"")
    with pytest.raises(KeyError, match="no rendered video"):
        cr.open_video(COURSE, CREATION)
