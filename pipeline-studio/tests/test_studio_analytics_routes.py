"""R31 L11 (plan G29): the analytics view's two routes.

``GET /studio/analytics`` lists the YouTube Studio CSV exports Luis placed in the configured
checkout's ``workspace/analytics/exports/`` (the engine's read-only ``analytics-list``, called
directly). ``POST /studio/analytics/normalize`` writes one export's normalized file to
``workspace/analytics/normalized/`` through the session runner (``analytics-normalize``): signed,
one-shot and gated like every write. No route reaches YouTube or the network. Every helper and
process is faked.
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

LIST = "/api/studio/analytics"
NORMALIZE = "/api/studio/analytics/normalize"
LISTED = {"exports": [{"file": "Table data.csv", "bytes": 512, "normalized": None,
                       "normalized_file": "workspace/analytics/normalized/table-data.json"}],
          "normalized_dir": "workspace/analytics/normalized", "production_approved": False}


@pytest.mark.parametrize("method,route,payload", [("GET", LIST, None), ("POST", NORMALIZE, {"export": "a.csv"})])
def test_unsigned_analytics_requests_are_401_and_reach_no_helper(backend, monkeypatch, method, route, payload):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, method, route, payload, signed=False) == (401, {"error": "invalid proxy signature"})
    assert calls == []


def test_the_list_calls_its_helper_directly(backend, monkeypatch):
    runs = _fake_run(backend, monkeypatch, LISTED)
    assert _call(backend, "GET", LIST) == (200, LISTED)
    [(argv, _kwargs)] = runs
    assert argv[:3] == [sys.executable, HELPER, "analytics-list"]
    assert json.loads(argv[4]) == {} and "tools/session_workspace.py" not in argv


@pytest.mark.parametrize("query", ["?export=a.csv", "?"])
def test_the_list_takes_no_query(backend, monkeypatch, query):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "GET", LIST + query) == (
        400, {"error": "invalid_request", "detail": "analytics takes no query"})
    assert calls == []


def test_normalize_runs_through_the_session_runner(backend, monkeypatch):
    runs = _fake_run(backend, monkeypatch, {"status": "written", "file": "workspace/analytics/normalized/a.json",
                                            "rows": 3})
    assert _call(backend, "POST", NORMALIZE, {"export": "Table data.csv"})[0] == 200
    argv, _ = runs.pop()
    assert argv[:6] == RUNNER_PREFIX
    assert argv[6:9] == [sys.executable, HELPER, "analytics-normalize"]
    assert json.loads(argv[10]) == {"export": "Table data.csv"}


@pytest.mark.parametrize("payload", [{}, {"export": "a.csv", "x": 1}, {"export": "../a.csv"},
                                     {"export": "a.txt"}, {"export": 5}, {"export": ".a.csv"}])
def test_a_bad_normalize_body_is_400_before_any_helper(backend, monkeypatch, payload):
    calls = _forbid_helpers(backend, monkeypatch)
    status, body = _call(backend, "POST", NORMALIZE, payload)
    assert status == 400 and body["error"] == "invalid_request"
    assert calls == []


def test_the_actions_are_allowlisted_and_normalize_is_a_write(backend):
    assert {"analytics-list", "analytics-normalize"} <= backend.STRUCTURED_HELPER_ACTIONS
    assert backend.STUDIO_POST_ROUTES["/studio/analytics/normalize"][0::2] == ("analytics-normalize", "write")


def test_normalize_is_gated_and_answers_501_after_auth_without_posix(studio):
    without_posix(studio.monkeypatch)

    async def scenario(client, _history):
        body = {"export": "Table data.csv"}
        return (await fetch(client, "POST", NORMALIZE, body, signed=False),
                await fetch(client, "POST", NORMALIZE, body))

    unsigned, signed = serve(studio, scenario, setup=forbid_work)
    assert unsigned == (401, {"error": "invalid proxy signature"})
    assert signed == (501, UNAVAILABLE)
    bridge = studio.server.studio_bridge
    assert ("POST", "/studio/analytics/normalize") in bridge.GATED
    assert ("GET", "/studio/analytics") not in bridge.GATED


def test_the_security_posture_names_both_analytics_routes():
    doc = (APP / "docs" / "SECURITY-POSTURE.md").read_text(encoding="utf-8")
    line = next(row for row in doc.splitlines()
                if row.startswith("| `POST /apps/pipeline-studio/api/studio/analytics/normalize` |"))
    assert "signed, one-shot, gated" in line and "no network" in line
    assert ("| `GET /apps/pipeline-studio/api/studio/analytics` | signed; read only, no query: lists the "
            "exports Luis placed in `workspace/analytics/exports` (`analytics-list`); no network |") in doc


def test_the_analytics_readout_skill_names_the_normalized_file():
    text = (APP / "skills" / "analytics-readout" / "SKILL.md").read_text(encoding="utf-8")
    assert "workspace/analytics/normalized/<export>.json" in text
    assert "fs_read" in text and "missing_metrics" in text and "raw" in text
