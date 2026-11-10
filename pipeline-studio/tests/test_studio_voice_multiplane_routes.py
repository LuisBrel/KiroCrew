"""test_studio_voice_multiplane_routes.py
Tests for the neural voice acting and multiplane layer API endpoints:
- GET  /api/studio/voice-profiles
- GET  /api/studio/multiplane-tiers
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

VOICE_LIST = "/api/studio/voice-profiles"
MULTIPLANE_LIST = "/api/studio/multiplane-tiers"
VISEMES_LIST = "/api/studio/visemes-catalog"
EPISODE_MANIFEST = "/api/studio/episode-manifest-template"


def test_unsigned_voice_and_multiplane_requests_are_401(backend, monkeypatch):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "GET", VOICE_LIST, signed=False) == (401, {"error": "invalid proxy signature"})
    assert _call(backend, "GET", MULTIPLANE_LIST, signed=False) == (401, {"error": "invalid proxy signature"})
    assert _call(backend, "GET", VISEMES_LIST, signed=False) == (401, {"error": "invalid proxy signature"})
    assert _call(backend, "GET", EPISODE_MANIFEST, signed=False) == (401, {"error": "invalid proxy signature"})
    assert calls == []


def test_voice_profiles_list_calls_helper(backend, monkeypatch):
    expected = {"schema": 1, "profiles": {"hero_adventurer": {"name": "Finn"}}}
    runs = _fake_run(backend, monkeypatch, expected)
    assert _call(backend, "GET", VOICE_LIST) == (200, expected)
    [(argv, _kwargs)] = runs
    assert argv[:3] == [sys.executable, HELPER, "voice-profiles-list"]
    assert json.loads(argv[4]) == {}


def test_multiplane_tiers_list_calls_helper(backend, monkeypatch):
    expected = {"schema": 1, "tiers": [{"tier_id": "tier_0_bg"}]}
    runs = _fake_run(backend, monkeypatch, expected)
    assert _call(backend, "GET", MULTIPLANE_LIST) == (200, expected)
    [(argv, _kwargs)] = runs
    assert argv[:3] == [sys.executable, HELPER, "multiplane-tiers-list"]
    assert json.loads(argv[4]) == {}


def test_visemes_catalog_calls_helper(backend, monkeypatch):
    expected = {"schema": 1, "visemes": ["REST_CLOSED", "OPEN_MID"], "count": 2}
    runs = _fake_run(backend, monkeypatch, expected)
    assert _call(backend, "GET", VISEMES_LIST) == (200, expected)
    [(argv, _kwargs)] = runs
    assert argv[:3] == [sys.executable, HELPER, "visemes-catalog"]
    assert json.loads(argv[4]) == {}


def test_episode_manifest_template_calls_helper(backend, monkeypatch):
    expected = {"schema": 1, "episode": {"episode_id": "EP01", "total_duration_sec": 600.0}}
    runs = _fake_run(backend, monkeypatch, expected)
    assert _call(backend, "GET", EPISODE_MANIFEST) == (200, expected)
    [(argv, _kwargs)] = runs
    assert argv[:3] == [sys.executable, HELPER, "episode-manifest-template"]
    assert json.loads(argv[4]) == {}


@pytest.mark.parametrize("query", ["?char=hero", "?"])
def test_voice_and_multiplane_reject_unexpected_query(backend, monkeypatch, query):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "GET", VOICE_LIST + query) == (
        400, {"error": "invalid_request", "detail": "voice-profiles takes no query"}
    )
    assert _call(backend, "GET", MULTIPLANE_LIST + query) == (
        400, {"error": "invalid_request", "detail": "multiplane-tiers takes no query"}
    )
    assert _call(backend, "GET", VISEMES_LIST + query) == (
        400, {"error": "invalid_request", "detail": "visemes-catalog takes no query"}
    )
    assert _call(backend, "GET", EPISODE_MANIFEST + query) == (
        400, {"error": "invalid_request", "detail": "episode-manifest-template takes no query"}
    )
    assert calls == []
