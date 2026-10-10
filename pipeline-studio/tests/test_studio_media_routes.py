"""R29 W2-S item 7: the local-media routes reach their helper actions through the real argv builder.

Before R29 W2-S, ``media-list`` and ``media-bind`` were missing from ``_LEGACY_HELPER_ACTIONS``, so both routes
answered 500 "unsupported studio helper action" in real use (the older test fakes ``invoke_helper`` and never
saw it). ``bind_local_video`` only reads and hashes a file, so ``media-bind`` stays a direct call.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_studio_storyboard_routes as routes  # noqa: E402  R30 R: moved-test plumbing
from test_studio_storyboard_routes import HELPER, ROOT, _call, _fake_run  # noqa: E402

backend = routes.backend  # pytest fixtures shared with the W1-R route tests
_environment = routes._environment

VIDEOS = {"videos": [{"source_path": "workspace/assets/card.mp4"}]}
BOUND = {"parameters": {"source_path": "workspace/assets/card.mp4", "sha256": "a" * 64, "bytes": 9,
                        "media_type": "video"}, "file_binding_checked": True, "full_decode": "pending",
         "production_approved": False}


def test_media_list_and_media_bind_build_a_direct_helper_argv(backend):
    for action, payload in (("media-list", {}), ("media-bind", {"source_path": "workspace/assets/card.mp4"})):
        argv, root = backend._helper_argv(action, payload, via_runner=False)
        assert argv[:3] == [sys.executable, HELPER, action]
        assert json.loads(argv[4]) == payload
        assert root == ROOT


def test_get_local_videos_runs_media_list_direct(backend, monkeypatch):
    runs = _fake_run(backend, monkeypatch, VIDEOS)
    assert _call(backend, "GET", "/api/studio/local-videos") == (200, VIDEOS)
    (argv, _options), = runs
    assert argv[:3] == [sys.executable, HELPER, "media-list"]
    assert "tools/session_workspace.py" not in argv


def test_post_local_video_runs_media_bind_direct(backend, monkeypatch):
    runs = _fake_run(backend, monkeypatch, BOUND)
    payload = {"source_path": "workspace/assets/card.mp4"}
    assert _call(backend, "POST", "/api/studio/local-video", payload) == (200, BOUND)
    (argv, _options), = runs
    assert argv[:3] == [sys.executable, HELPER, "media-bind"]
    assert json.loads(argv[4]) == payload
    assert "tools/session_workspace.py" not in argv
