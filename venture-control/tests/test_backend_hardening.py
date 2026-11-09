"""Malformed input and unexpected failures in the projection backend stay quiet and closed."""

from __future__ import annotations

import hashlib
import hmac
import importlib.util
from pathlib import Path
from unittest.mock import patch

import pytest

BACKEND = Path(__file__).resolve().parents[1] / "backend"


def load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, BACKEND / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def signed(timestamp: str, secret: str = "test") -> str:
    message = f"{timestamp}:GET:/api/projection:{hashlib.sha256(b'').hexdigest()}"
    return hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()


@pytest.mark.parametrize("header", [
    "\u00b2:" + "a" * 64,          # isdigit() is True, int() raises
    "9" * 5000 + ":" + "a" * 64,   # past int_max_str_digits
    "100:" + "\u00e9" * 64,        # latin-1 header text: compare_digest raises TypeError
    "100:" + "A" * 64,             # upper-case hex is not what the gateway signs
    "100:" + "a" * 63,             # wrong length
    " 100:" + "a" * 64,
], ids=["superscript-digit", "huge-timestamp", "non-ascii-signature", "upper-hex", "short", "leading-space"])
def test_malformed_proxy_header_returns_false_without_raising(header):
    proxy_auth = load("venture_proxy_auth_hardening", "proxy_auth.py")
    assert proxy_auth.verify_proxy_request(header, method="GET", target="/api/projection",
                                           body=b"", secret="test", now=100) is False


def test_well_formed_signature_still_verifies():
    proxy_auth = load("venture_proxy_auth_hardening_ok", "proxy_auth.py")
    header = "100:" + signed("100")
    assert proxy_auth.verify_proxy_request(header, method="GET", target="/api/projection",
                                           body=b"", secret="test", now=100) is True


def test_unexpected_projection_failure_is_a_redacted_503():
    server = load("venture_server_hardening", "server.py")
    with patch.object(server, "fetch_own_agent_projection", side_effect=RuntimeError("secret path /x/y")):
        status, body = server.projection_response()
    assert status == 503 and body == {"status": "unavailable", "code": "projection_failed"}


def test_server_never_prints_request_tracebacks(capsys):
    server = load("venture_server_quiet", "server.py")
    assert issubclass(server.QuietServer, server.ThreadingHTTPServer)
    httpd = server.QuietServer(("127.0.0.1", 0), server.Handler)
    try:
        try:
            raise RuntimeError("diagnostic text that must not be printed")
        except RuntimeError:
            httpd.handle_error(None, ("127.0.0.1", 1))
    finally:
        httpd.server_close()
    captured = capsys.readouterr()
    assert "diagnostic text" not in captured.err + captured.out
