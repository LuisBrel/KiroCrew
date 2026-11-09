#!/usr/bin/env python3
"""Venture's narrow, Gateway-proxied app-agent projection backend.

The Core-owned client obtains the app-scoped token using only injected process
identity. This process never accepts a token, a gateway URL, or an app secret
from the dashboard request.
"""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

try:
    from .proxy_auth import verify_proxy_request
except ImportError:  # App Kit script entry point.
    backend_dir = str(Path(__file__).resolve().parent)
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)
    from proxy_auth import verify_proxy_request

try:
    from kiro_crew.apps.gateway_client import (
        AppGatewayClientUnavailable,
        fetch_own_agent_projection,
    )
except ImportError:  # Keeps an older host fail-closed rather than guessing a route.
    class AppGatewayClientUnavailable(RuntimeError):
        pass

    def fetch_own_agent_projection() -> dict[str, Any]:
        raise AppGatewayClientUnavailable("Core app gateway client is unavailable")


def projection_response() -> tuple[int, dict[str, Any]]:
    """Return only Core's already-minimized own-app projection or a safe status."""
    try:
        return 200, fetch_own_agent_projection()
    except AppGatewayClientUnavailable:
        return 503, {"status": "unavailable", "code": "app_gateway_client_unavailable"}
    except Exception:  # noqa: BLE001 - fail closed; Core's error text is not echoed.
        return 503, {"status": "unavailable", "code": "projection_failed"}


class Handler(BaseHTTPRequestHandler):
    server_version = "VentureProjection/1"

    def log_message(self, _format: str, *_args: Any) -> None:
        # Do not write request paths or gateway-client diagnostics to stdout.
        return

    def _json(self, status: int, body: dict[str, Any]) -> None:
        encoded = json.dumps(body, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            self._json(200, {"ok": True, "app": "venture-control", "surface": "agent-projection"})
            return
        if self.path != "/api/projection":
            self._json(404, {"error": "not found"})
            return
        if not verify_proxy_request(
            self.headers.get("X-KiroCrew-Proxy", ""),
            method=self.command,
            target=self.path,
            body=b"",
        ):
            self._json(403, {"status": "unavailable", "code": "proxy_auth_required"})
            return
        status, body = projection_response()
        self._json(status, body)

    def do_POST(self) -> None:  # noqa: N802
        self._json(405, {"error": "method not allowed"})


class QuietServer(ThreadingHTTPServer):
    """Never print request tracebacks: they can carry Core client diagnostics."""

    daemon_threads = True

    def handle_error(self, request: Any, client_address: Any) -> None:
        return


def main() -> None:
    raw_port = os.environ.get("PORT", "")
    if not raw_port.isdigit() or not (0 < int(raw_port) < 65536):
        raise SystemExit("PORT must be a valid TCP port")
    QuietServer(("127.0.0.1", int(raw_port)), Handler).serve_forever()


if __name__ == "__main__":
    main()
