"""GET /api/studio/voice-consent (R31 A9, plan Phase 9): the voice-consent status read.

It lists the voice assets of configs/assets and their consent status through the
engine's read-only ``voice-consent-status`` helper action, called directly (never
through the session runner). It is signed like every studio route, takes no query,
is a read like ``/studio/assets`` and so is not gated, and nothing records or changes
consent: recording consent is Luis's act, and the asset file is the record.
Every helper and process is faked; nothing reads a real checkout.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_support import APP, ROOT
from test_studio_app import (  # noqa: F401  (a fixture)
    fetch,
    serve,
    studio,
    without_posix,
)
from test_studio_asset_routes import (  # noqa: F401  (fixtures)
    HELPER,
    _call,
    _environment,
    _fake_run,
    _forbid,
    backend,
)

ANSWER = {
    "gate": "G8 Likeness or voice clone",
    "accepted_bases": ["self", "written_permission", "fictional", "public_domain"],
    "voices": [{"id": "narrator", "name": "Studio narrator", "agents_may_reuse": False,
                "consent": {"status": "recorded", "basis": "self", "recorded_on": "2026-10-06",
                            "evidence": False},
                "licence": {"status": "recorded", "id": "own-work"},
                "audio_files": 1, "voice_clone_ready": True}],
    "invalid": [],
    "counts": {"voices": 1, "invalid": 0, "voice_clone_ready": 1},
    "records_consent": False,
    "how_to_record": "Consent is recorded by Luis in configs/assets/<id>.json; this view only reads it.",
}
ROUTE = "/api/studio/voice-consent"


@pytest.mark.parametrize("signature", ["missing", "wrong-secret"])
def test_an_unsigned_consent_read_is_401_and_reaches_no_helper(backend, monkeypatch, signature):
    calls = _forbid(backend, monkeypatch)
    answer = _call(backend, "GET", ROUTE, signed=signature != "missing", secret="another-secret")
    assert answer == (401, {"error": "invalid proxy signature"})
    assert calls == []


@pytest.mark.parametrize("target", [ROUTE, "/apps/pipeline-studio/api/studio/voice-consent"])
def test_the_consent_read_calls_its_helper_directly(backend, monkeypatch, target):
    runs = _fake_run(backend, monkeypatch, ANSWER)
    assert _call(backend, "GET", target) == (200, ANSWER)
    [(argv, kwargs)] = runs
    assert argv[:3] == [sys.executable, HELPER, "voice-consent-status"]
    assert argv[3] == "--payload" and json.loads(argv[4]) == {}
    assert "tools/session_workspace.py" not in argv
    assert kwargs["cwd"] == ROOT
    assert kwargs["timeout"] == backend.HELPER_TIMEOUT_S


@pytest.mark.parametrize("query", ["?asset=narrator", "?", "?basis=self&record=1"])
def test_the_consent_read_takes_no_query(backend, monkeypatch, query):
    calls = _forbid(backend, monkeypatch)
    assert _call(backend, "GET", ROUTE + query) == (
        400, {"error": "invalid_request", "detail": "voice-consent takes no query"})
    assert calls == []


def test_a_refusing_helper_answers_in_the_structured_shape(backend, monkeypatch):
    _fake_run(backend, monkeypatch, {"error": "invalid_request",
                                     "detail": "voice-consent-status takes an empty payload",
                                     "status": 400}, returncode=2)
    assert _call(backend, "GET", ROUTE) == (
        400, {"error": "invalid_request", "detail": "voice-consent-status takes an empty payload"})


@pytest.mark.parametrize("method, refusal", [
    ("POST", (404, {"error": "unknown studio endpoint"})),
    ("PUT", (405, {"error": "method not allowed"})),
])
def test_no_route_records_or_changes_consent(backend, monkeypatch, method, refusal):
    calls = _forbid(backend, monkeypatch)
    assert _call(backend, method, ROUTE, {"asset": "narrator", "basis": "self"}) == refusal
    assert calls == []


def test_voice_consent_status_is_an_allowlisted_structured_helper_action(backend):
    assert "voice-consent-status" in backend.STRUCTURED_HELPER_ACTIONS
    assert [a for a in backend.STRUCTURED_HELPER_ACTIONS if "consent" in a] == ["voice-consent-status"]
    argv, root = backend._helper_argv("voice-consent-status", {}, via_runner=False)
    assert argv[:3] == [sys.executable, HELPER, "voice-consent-status"] and root == ROOT


def test_the_consent_read_works_without_posix_features_and_is_not_gated(studio, monkeypatch):  # noqa: F811
    without_posix(monkeypatch)
    calls = []

    def setup(history):
        history.base.invoke_helper = lambda action, payload, **kw: calls.append((action, payload, kw)) or ANSWER

    async def scenario(client, _history):
        return (await fetch(client, "GET", ROUTE), await fetch(client, "GET", ROUTE, signed=False))

    signed, unsigned = serve(studio, scenario, setup=setup)
    assert signed == (200, ANSWER)
    assert unsigned == (401, {"error": "invalid proxy signature"})
    assert calls == [("voice-consent-status", {}, {})]
    assert ("GET", "/studio/voice-consent") not in studio.server.studio_bridge.GATED


def test_the_security_posture_lists_the_consent_read():
    doc = (APP / "docs" / "SECURITY-POSTURE.md").read_text(encoding="utf-8")
    assert ("| `GET /apps/pipeline-studio/api/studio/voice-consent` | signed; read only, no query: "
            "lists the voice assets' consent status through the engine's `voice-consent-status` "
            "helper; no route records or changes consent |") in doc
