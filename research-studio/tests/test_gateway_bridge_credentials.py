"""The standalone host bridge must be able to send the credential the host accepts.

Found live: with ``RS_GATEWAY_URL`` + ``RS_GATEWAY_TOKEN`` set, a model job failed
``gateway_refused HTTP 403`` — the host's dashboard API authenticates a session COOKIE and
refuses that token as ``Authorization: Bearer`` on every route probed (agents, chat
folders, models, workflow runs). The bridge only sent a bearer, so the documented model
integration could never authenticate.
"""
import types

import pytest

from backend import api
from backend.common import StudioError


class _Request(dict):
    """Minimal request: provider_for reads ``app`` and the studio operator marker."""

    app = {}


def _operator():
    return _Request(studio_operator=True)


def _clear(monkeypatch):
    for name in ("RS_GATEWAY_URL", "RS_GATEWAY_TOKEN", "RS_GATEWAY_COOKIE"):
        monkeypatch.delenv(name, raising=False)


def test_cookie_credential_is_sent(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("RS_GATEWAY_URL", "http://127.0.0.1:5476")
    monkeypatch.setenv("RS_GATEWAY_COOKIE", "mc_token_5476=abc")
    provider = api.provider_for(_operator())
    assert provider.headers["Cookie"] == "mc_token_5476=abc"
    assert "Authorization" not in provider.headers
    assert provider.headers["X-Session-Key"] == "dashboard:ui"


def test_bearer_credential_still_works_for_hosts_that_accept_one(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("RS_GATEWAY_URL", "http://127.0.0.1:5476")
    monkeypatch.setenv("RS_GATEWAY_TOKEN", "token-value")
    provider = api.provider_for(_operator())
    assert provider.headers["Authorization"] == "Bearer token-value"
    assert "Cookie" not in provider.headers


def test_both_credentials_can_be_supplied(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("RS_GATEWAY_URL", "http://127.0.0.1:5476")
    monkeypatch.setenv("RS_GATEWAY_TOKEN", "token-value")
    monkeypatch.setenv("RS_GATEWAY_COOKIE", "mc_token_5476=abc")
    provider = api.provider_for(_operator())
    assert provider.headers["Authorization"] == "Bearer token-value"
    assert provider.headers["Cookie"] == "mc_token_5476=abc"


def test_no_credential_means_no_provider_not_a_plaintext_attempt(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("RS_GATEWAY_URL", "http://127.0.0.1:5476")
    assert api.provider_for(_operator()) is None


def test_non_loopback_origin_is_refused(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("RS_GATEWAY_URL", "https://evil.example")
    monkeypatch.setenv("RS_GATEWAY_COOKIE", "mc_token_5476=abc")
    with pytest.raises(StudioError, match='loopback'):
        api.provider_for(_operator())
