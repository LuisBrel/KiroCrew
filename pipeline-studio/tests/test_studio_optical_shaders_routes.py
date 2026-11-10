"""test_studio_optical_shaders_routes.py
Tests for the optical shaders API endpoints:
- GET  /api/studio/optical-shaders
- POST /api/studio/optical-shaders/apply
"""

from __future__ import annotations

import json
import sys

import pytest

from test_studio_storyboard_routes import (
    HELPER,
    _call,
    _environment,
    _fake_run,
    _forbid_helpers,
    backend,
)

LIST = "/api/studio/optical-shaders"
APPLY = "/api/studio/optical-shaders/apply"


def test_unsigned_optical_shaders_requests_are_401(backend, monkeypatch):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "GET", LIST, signed=False) == (401, {"error": "invalid proxy signature"})
    assert _call(backend, "POST", APPLY, {"video": "workspace/runs/a.mp4", "preset": "laika_stop_motion"}, signed=False) == (401, {"error": "invalid proxy signature"})
    assert calls == []


def test_optical_shaders_list_calls_helper(backend, monkeypatch):
    expected = {"schema": 1, "presets": {"laika_stop_motion": {"name": "Laika Stop-Motion"}}}
    runs = _fake_run(backend, monkeypatch, expected)
    assert _call(backend, "GET", LIST) == (200, expected)
    [(argv, _kwargs)] = runs
    assert argv[:3] == [sys.executable, HELPER, "optical-shaders-list"]
    assert json.loads(argv[4]) == {}


@pytest.mark.parametrize("query", ["?preset=laika_stop_motion", "?"])
def test_optical_shaders_list_takes_no_query(backend, monkeypatch, query):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "GET", LIST + query) == (
        400, {"error": "invalid_request", "detail": "optical-shaders takes no query"}
    )
    assert calls == []


def test_optical_shaders_apply_validates_payload(backend, monkeypatch):
    calls = _forbid_helpers(backend, monkeypatch)
    # Missing preset
    assert _call(backend, "POST", APPLY, {"video": "workspace/a.mp4"}) == (
        400, {"error": "invalid_request", "detail": "optical shader apply is missing preset"}
    )
    # Unsafe path
    assert _call(backend, "POST", APPLY, {"video": "../outside.mp4", "preset": "laika_stop_motion"}) == (
        400, {"error": "invalid_request", "detail": "video is invalid"}
    )
    assert calls == []
