"""Source-level and unit checks for Venture's Core-owned projection adapter."""

from __future__ import annotations

import hashlib
import hmac
import importlib.util
import json
import os
from pathlib import Path
import threading
import time
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from http.server import ThreadingHTTPServer

import pytest


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"


def load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, BACKEND / filename)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def projection():
    return {
        "schema_version": "kirocrew.app-agent-projection.v1",
        "status": "materialized",
        "origin": "materialized-app-agent-configs",
        "observed_at": "2026-09-22T10:00:00Z",
        "app": "venture-control",
        "team": {"slot": "app:venture-control", "label": "Venture agent projection", "agents": []},
    }


def test_manifest_uses_only_the_exact_core_projection_grant_and_opt_in_client():
    manifest = json.loads((ROOT / "app.json").read_text())
    assert set(manifest["permissions"]["api"]) == {
        "/api/app-projections/agents",
        "/apps/venture-control/api/projection",
        "/api/apps/venture-control/records",
        "/api/apps/venture-control/workspace",
        # R20 W3: the probe line's own path, and the one Core read behind Web activity.
        "/api/apps/venture-control/permission-probe",
        "/api/sel/events",
        # R20 W3b: the owner-only web switch, in Venture's own namespace.
        "/api/apps/venture-control/web-switch",
        # Venture 0.17.0: the owner-only views, in Venture's own namespace.
        "/api/apps/venture-control/views",
        # R20 W5: the one Core read behind the Apple team line.
        "/api/agents/installed",
    }
    assert manifest["permissions"]["events"] == []
    assert manifest["backend"] == {
        "entryPoint": "backend/server.py",
        "port": "auto",
        "healthCheck": "/health",
        "routes": "/api/apps/venture-control",
        "type": "python",
        "gatewayClient": "app-token-v1",
        # R20 W3b: the start hook re-applies the owner's web switch setting after an update.
        "hooks": {"routes": "suite_routes:register_routes", "on_startup": "suite_routes:on_startup"},
    }
    ui = (ROOT / "ui" / "src" / "ControlOverview.tsx").read_text()
    assert "'/apps/venture-control/api/projection'" in ui
    assert "/api/crew" not in ui and "/api/approvals" not in ui


def test_backend_uses_the_core_owned_client_without_port_or_secret_arguments():
    source = (BACKEND / "server.py").read_text()
    assert "from kiro_crew.apps.gateway_client import" in source
    assert "fetch_own_agent_projection()" in source
    assert "KIROCREW_BOUND_PORT" not in source
    assert "KIROCREW_PROXY_SECRET" not in source
    assert "urlopen" not in source and "http://" not in source
    assert "/api/crew" not in source and "/api/approvals" not in source


def test_source_verifier_requires_the_core_owned_gateway_client_contract():
    source = (ROOT.parent / "tools" / "verify_single_venture.py").read_text()
    assert "gateway_client.py" in source
    assert "fetch_own_agent_projection" in source
    assert "AppGatewayClientUnavailable" in source


def test_projection_response_preserves_the_core_payload_and_redacts_client_failure():
    server = load_module("venture_projection_server", "server.py")
    expected = projection()
    with patch.object(server, "fetch_own_agent_projection", return_value=expected):
        assert server.projection_response() == (200, expected)
    with patch.object(server, "fetch_own_agent_projection", side_effect=server.AppGatewayClientUnavailable("private detail")):
        assert server.projection_response() == (503, {"status": "unavailable", "code": "app_gateway_client_unavailable"})


def test_http_projection_route_requires_a_valid_gateway_signature():
    server = load_module("venture_projection_http_server", "server.py")
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    worker = threading.Thread(target=httpd.serve_forever, daemon=True)
    worker.start()
    try:
        url = f"http://127.0.0.1:{httpd.server_port}/api/projection"
        with patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": "test"}, clear=False):
            with pytest.raises(HTTPError) as refused:
                urlopen(Request(url, method="GET"), timeout=2)
            assert refused.value.code == 403
            assert json.loads(refused.value.read()) == {"status": "unavailable", "code": "proxy_auth_required"}

            timestamp, body = str(int(time.time())), b""
            message = f"{timestamp}:GET:/api/projection:{hashlib.sha256(body).hexdigest()}"
            signature = hmac.new(b"test", message.encode(), hashlib.sha256).hexdigest()
            with patch.object(server, "fetch_own_agent_projection", return_value=projection()):
                response = urlopen(Request(url, method="GET", headers={"X-KiroCrew-Proxy": f"{timestamp}:{signature}"}), timeout=2)
                assert response.status == 200
                assert json.loads(response.read()) == projection()
    finally:
        httpd.shutdown()
        worker.join(timeout=2)
        httpd.server_close()


@pytest.mark.parametrize("header", ["", "bad", "100:wrong", "-1:wrong"])
def test_proxy_verifier_refuses_missing_or_malformed_headers(header):
    proxy_auth = load_module("venture_projection_proxy_auth", "proxy_auth.py")
    assert not proxy_auth.verify_proxy_request(header, method="GET", target="/api/projection", body=b"", secret="test", now=100)


def test_proxy_verifier_binds_method_path_body_and_time():
    proxy_auth = load_module("venture_projection_proxy_auth_valid", "proxy_auth.py")
    secret, timestamp, body = "test", "100", b""
    message = f"{timestamp}:GET:/api/projection:{hashlib.sha256(body).hexdigest()}"
    signature = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    header = f"{timestamp}:{signature}"
    assert proxy_auth.verify_proxy_request(header, method="GET", target="/api/projection", body=body, secret=secret, now=100)
    assert not proxy_auth.verify_proxy_request(header, method="POST", target="/api/projection", body=body, secret=secret, now=100)
    assert not proxy_auth.verify_proxy_request(header, method="GET", target="/api/other", body=body, secret=secret, now=100)
    assert not proxy_auth.verify_proxy_request(header, method="GET", target="/api/projection", body=b"changed", secret=secret, now=100)
    assert not proxy_auth.verify_proxy_request(header, method="GET", target="/api/projection", body=body, secret=secret, now=161)
