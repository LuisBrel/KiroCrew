"""R31 T6: POST /studio/storyboard/shot-asset, the per-shot asset chip write (S7 F15/F28).

Signed, one-shot, gated, through the session runner, exactly like storyboard/edit. Every helper
and process is faked: nothing starts.
"""
from __future__ import annotations

import json
import sys

import pytest

from test_studio_storyboard_routes import (  # noqa: F401  the fixtures and helpers of the R29 route tests
    HELPER,
    RUNNER_PREFIX,
    _call,
    _environment,
    _fake_run,
    _forbid_helpers,
    _record_helper,
    backend,
)
from studio_support import APP  # noqa: E402
from test_studio_app import UNAVAILABLE, fetch, forbid_work, serve, studio, without_posix  # noqa: F401

ROUTE = "/api/studio/storyboard/shot-asset"
TOGGLE = {"project": "ada-60s", "base_revision": 3, "shot": "s01a", "asset": "ada", "use": "reference"}


@pytest.mark.parametrize("signature", ["missing", "wrong-secret"])
def test_unsigned_toggle_is_401_and_reaches_no_helper(backend, monkeypatch, signature):
    calls = _forbid_helpers(backend, monkeypatch)
    status, body = _call(backend, "POST", ROUTE, TOGGLE, signed=signature != "missing", secret="another-secret")
    assert (status, body) == (401, {"error": "invalid proxy signature"})
    assert calls == []


@pytest.mark.parametrize("use", ["reference", "prompt", "none"])
def test_a_valid_toggle_reaches_its_helper_unchanged_through_the_runner(backend, monkeypatch, use):
    calls = _record_helper(backend, monkeypatch)
    payload = {**TOGGLE, "use": use}
    assert _call(backend, "POST", ROUTE, payload) == (200, {"ok": "storyboard-shot-asset"})
    assert calls == [("storyboard-shot-asset", payload, True)]


@pytest.mark.parametrize("payload", [
    {key: value for key, value in TOGGLE.items() if key != "use"},
    {**TOGGLE, "extra": 1},
    {**TOGGLE, "project": "Ada"},
    {**TOGGLE, "base_revision": -1},
    {**TOGGLE, "base_revision": True},
    {**TOGGLE, "shot": "../s01a"},
    {**TOGGLE, "shot": "s01"},
    {**TOGGLE, "asset": "Ada"},
    {**TOGGLE, "asset": "a" * 49},
    {**TOGGLE, "asset": "-ada"},
    {**TOGGLE, "use": "on"},
    {**TOGGLE, "use": True},
])
def test_a_bad_toggle_is_400_before_any_helper(backend, monkeypatch, payload):
    calls = _forbid_helpers(backend, monkeypatch)
    status, body = _call(backend, "POST", ROUTE, payload)
    assert status == 400 and body["error"] == "invalid_request"
    assert calls == []


def test_a_non_object_body_is_400_before_any_helper(backend, monkeypatch):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "POST", ROUTE, [TOGGLE]) == (400, {"error": "request body must be a JSON object"})
    assert calls == []


def test_the_toggle_runs_the_helper_action_via_the_session_runner(backend, monkeypatch):
    runs = _fake_run(backend, monkeypatch, {"storyboard": {"revision": 4}})
    assert _call(backend, "POST", ROUTE, TOGGLE) == (200, {"storyboard": {"revision": 4}})
    argv, _ = runs.pop()
    assert argv[:6] == RUNNER_PREFIX
    assert argv[6:9] == [sys.executable, HELPER, "storyboard-shot-asset"]
    assert json.loads(argv[10]) == TOGGLE


def test_a_helper_refusal_keeps_its_structured_body(backend, monkeypatch):
    _fake_run(backend, monkeypatch, {"error": "invalid_op", "status": 400,
                                     "detail": "ops[0] set_shot_asset: unknown asset 'eve'"}, returncode=2)
    assert _call(backend, "POST", ROUTE, {**TOGGLE, "asset": "eve"}) == (
        400, {"error": "invalid_op", "detail": "ops[0] set_shot_asset: unknown asset 'eve'"})


def test_the_action_is_allowlisted_and_registered_as_a_write(backend):
    argv, _root = backend._helper_argv("storyboard-shot-asset", {}, via_runner=False)
    assert argv[2] == "storyboard-shot-asset"
    assert backend.STUDIO_POST_ROUTES["/studio/storyboard/shot-asset"][0] == "storyboard-shot-asset"
    assert backend.STUDIO_POST_ROUTES["/studio/storyboard/shot-asset"][2] == "write"


def test_the_toggle_is_gated_and_answers_501_after_auth_without_posix(studio):
    without_posix(studio.monkeypatch)

    async def scenario(client, _history):
        return (await fetch(client, "POST", ROUTE, TOGGLE, signed=False), await fetch(client, "POST", ROUTE, TOGGLE))

    unsigned, signed = serve(studio, scenario, setup=forbid_work)
    assert unsigned == (401, {"error": "invalid proxy signature"})
    assert signed == (501, UNAVAILABLE)
    assert ("POST", "/studio/storyboard/shot-asset") in studio.server.studio_bridge.GATED


def test_the_security_posture_names_the_toggle():
    doc = (APP / "docs" / "SECURITY-POSTURE.md").read_text(encoding="utf-8")
    line = next(row for row in doc.splitlines()
                if row.startswith("| `POST /apps/pipeline-studio/api/studio/storyboard/shot-asset` |"))
    assert "signed, one-shot, gated" in line
