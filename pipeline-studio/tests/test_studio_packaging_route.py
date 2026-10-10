"""R31 P10 fix round 1: POST /studio/packaging/build, the route that makes packaging reachable.

Signed, one-shot and gated (501 after auth on a host without the POSIX features, so on this
PC); it runs the engine's ``packaging-build`` through the session runner, bounded at 300 s
(one local LM Studio answer). The engine refuses with its exact message while no local
writer is bound, and that refusal reaches the caller whole. Every helper is faked.
"""
from __future__ import annotations

import pytest

from test_studio_storyboard_routes import (  # noqa: F401  the fixtures and helpers of the R29 route tests
    _call,
    _environment,
    _forbid_helpers,
    _record_helper,
    backend,
)
from studio_support import APP  # noqa: E402
from test_studio_app import UNAVAILABLE, fetch, forbid_work, serve, studio, without_posix  # noqa: F401

ROUTE = "/studio/packaging/build"
BUILD = {"run_id": "run-0002", "platform": "youtube", "brief": {"topic": "Apollo 11", "summary": "A history short."},
         "timeline": None}
NO_WRITER = ("no local packaging writer is bound: configs/publishing/packaging-writer.json has writer null. On the "
             "Mac, once LM Studio has the model loaded (M04), set writer to {\"provider\": \"lm_studio\", "
             "\"model_id\": \"<the loaded model>\"}")


def test_an_unsigned_build_is_401_and_reaches_no_helper(backend, monkeypatch):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "POST", "/api" + ROUTE, BUILD, signed=False) == (401, {"error": "invalid proxy signature"})
    assert calls == []


def test_the_build_reaches_its_helper_through_the_runner(backend, monkeypatch):
    calls = _record_helper(backend, monkeypatch)
    assert _call(backend, "POST", "/api" + ROUTE, BUILD) == (200, {"ok": "packaging-build"})
    assert calls == [("packaging-build", BUILD, True)]


@pytest.mark.parametrize("payload", [{k: v for k, v in BUILD.items() if k != "timeline"}, {**BUILD, "writer": "x"}])
def test_a_build_needs_exactly_its_fields(backend, monkeypatch, payload):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "POST", "/api" + ROUTE, payload) == (400, {
        "error": "invalid_request", "detail": "packaging build takes exactly run_id, platform, brief and timeline"})
    assert calls == []


def test_the_engines_no_writer_refusal_reaches_the_caller_with_its_exact_message(backend, monkeypatch):
    def helper(action, payload, *, via_runner=False):
        raise backend._structured_helper_error({"error": "no_local_writer", "status": 409, "detail": NO_WRITER})

    monkeypatch.setattr(backend, "invoke_helper", helper)
    assert _call(backend, "POST", "/api" + ROUTE, BUILD) == (409, {"error": "no_local_writer", "detail": NO_WRITER})


def test_the_build_helper_gets_one_local_answers_time_bound(backend):
    assert backend._helper_timeout("packaging-build", {}) == 300
    assert "packaging-build" in backend.STRUCTURED_HELPER_ACTIONS


def test_the_build_is_gated_and_answers_501_after_auth_without_posix(studio):
    without_posix(studio.monkeypatch)

    async def scenario(client, _history):
        return (await fetch(client, "POST", "/api" + ROUTE, BUILD, signed=False),
                await fetch(client, "POST", "/api" + ROUTE, BUILD))

    assert serve(studio, scenario, setup=forbid_work) == ((401, {"error": "invalid proxy signature"}),
                                                          (501, UNAVAILABLE))
    assert ("POST", ROUTE) in studio.server.studio_bridge.GATED


def test_the_security_posture_and_the_readme_name_the_route():
    posture = (APP / "docs" / "SECURITY-POSTURE.md").read_text(encoding="utf-8").splitlines()
    assert ("| `POST /apps/pipeline-studio/api/studio/packaging/build` | signed, one-shot, gated | Builds one run's "
            "packaging for one platform through the session runner (the engine's `packaging-build`) with the local "
            "LM Studio writer bound in `configs/publishing/packaging-writer.json`; refused while no local writer is "
            "bound, and a cloud writer is refused (DL4). |") in posture
    readme = (APP / "README.md").read_text(encoding="utf-8")
    assert ("- `POST /studio/packaging/build` (signed, one-shot, gated) `{run_id, platform, brief: {topic, summary},\n"
            "  timeline: null | {path, sha256}}` → `packaging-build`: writes the run's\n"
            "  `workspace/publish/<run>/<platform>/packaging.json` (3 titles, 3 thumbnails with their overlay text,\n"
            "  chapters, the SEO pack) with the local LM Studio writer; `409 {error:\"no_local_writer\"}` while\n"
            "  none is bound (always on this PC), and a cloud writer is refused. The helper is bounded at 300 s.\n"
            ) in readme
