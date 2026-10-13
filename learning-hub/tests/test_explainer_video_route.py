"""The route that hands an explainer's own frames back as a file (create_resources + content_routes).

Offline except for the encode itself: the study guide is the bundled math-analysis package, read
only, and the app data root is a temp dir. The render is real -- `sips` and `ffmpeg` are the whole
point of it -- so the whole file is skipped on a host that has neither.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import content_routes  # noqa: E402
import create_resources as cr  # noqa: E402
import study_timer  # noqa: E402
from content import config, fakes, registry  # noqa: E402
from content.base import ContentError  # noqa: E402

COURSE = "math-analysis"
SLOT = "learning-math-analysis-tutor-1"
SECTION_ID = "s-1-2"
TITLE = "Series: Definition and Convergence"
REAL = sys.platform == "darwin" and bool(shutil.which("sips")) and bool(shutil.which("ffmpeg"))
pytestmark = pytest.mark.skipif(not REAL, reason="the render is a real sips + ffmpeg encode")


@pytest.fixture
def data(tmp_path, monkeypatch):
    root = tmp_path / "data"
    monkeypatch.setattr(config, "app_data", lambda: root)
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    previous = registry.use(fakes.fake_backends("not-installed"), launcher=lambda job_id: None)
    yield root
    registry.restore(previous)


def create(kind="explainer", topic=TITLE, section_id=SECTION_ID):
    body = {"slot": SLOT, "kind": kind, "topic": topic}
    if section_id is not None:
        body["section_id"] = section_id
    return content_routes.dispatch_content(None, "POST", ["courses", COURSE, "content", "create"],
                                           body, "")


def video_route(method, creation_id, payload=None):
    return content_routes.dispatch_content(
        None, method, ["courses", COURSE, "content", "creations", creation_id, "video"], payload, "")


def test_a_finished_explainer_encodes_its_own_frames_into_a_real_file(data):
    """The file is the card's own frames, and the manifest says exactly what it is."""
    created = create()
    assert created["state"] == "done" and created["kind"] == "explainer"
    assert created["video"] is None, "nothing is claimed before anything is rendered"

    answer = video_route("POST", created["creation_id"], {"slot": SLOT})
    manifest = answer["manifest"]
    assert manifest["generated_video"] is False
    assert manifest["registered_in_video_catalogue"] is False
    assert manifest["steps"] == len(created["frames"])
    assert manifest["duration"] == round(manifest["steps"] * manifest["seconds_each"], 6)
    assert "in the card" in manifest["equations"], manifest["equations"]

    # The card's own view now offers the file, with the numbers the manifest recorded.
    again = cr.video_view(COURSE, cr._record(COURSE, SLOT, created["creation_id"]))
    assert answer["video"] is not None and again is not None
    assert again["file"] == "explainer.mp4" and again["bytes"] > 1000
    assert again["steps"] == manifest["steps"] and again["duration"] == manifest["duration"]

    # The encode really wrote a playable mp4 of the size the manifest claims.
    folder = cr.video_dir(COURSE, created["creation_id"])
    assert (folder / "explainer.mp4").is_file()
    assert json.loads((folder / "explainer.json").read_text())["width"] == again["width"]
    frames = sorted(p.name for p in folder.glob("frame-*.png"))
    assert frames == [f"frame-{n:04d}.png" for n in range(1, manifest["steps"] + 1)]


def test_the_file_is_served_as_an_mp4_and_is_a_404_until_it_exists(data):
    created = create()
    with pytest.raises(KeyError):
        video_route("GET", created["creation_id"])

    video_route("POST", created["creation_id"], {"slot": SLOT})
    served = video_route("GET", created["creation_id"])
    try:
        assert served.content_type == "video/mp4" and served.size > 1000
        head = served.handle.read(12)
        assert b"ftyp" in head, head          # an ISO base media file, not something else renamed
    finally:
        served.close()


def test_only_an_explainer_can_be_rendered(data):
    """A picture is not a step-by-step explainer: the route must refuse rather than guess."""
    picture = create(kind="image", topic="edge detection", section_id=None)
    with pytest.raises(ValueError):
        video_route("POST", picture["creation_id"], {"slot": SLOT})


def test_a_missing_slot_is_refused(data):
    created = create()
    with pytest.raises(ValueError):
        video_route("POST", created["creation_id"], {})
    with pytest.raises(ValueError):
        video_route("POST", created["creation_id"], {"slot": "not-this-courses-slot"})
