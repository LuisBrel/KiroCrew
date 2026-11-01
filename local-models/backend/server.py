#!/usr/bin/env python3
"""Signed Local Models control backend."""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from kiro_crew.apps.proxy_auth import raw_request_target, verify_proxy_request

try:
    from . import manager
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import manager

MAX_BODY_BYTES = 16 * 1024
MONITOR_SECONDS = 15
_SECRET_SHAPE = re.compile(
    r"(?i)(api[_-]?key|authorization|bearer|credential|password|secret|token)"
    r"([\"'\s:=]+)([^\s,;\"']+)"
)


def _redact_lines(lines: list[str]) -> list[str]:
    return [_SECRET_SHAPE.sub(r"\1\2[redacted]", line) for line in lines]


def _monitor() -> None:
    while True:
        try:
            manager.ensure_supervisor()
        except Exception:
            pass
        time.sleep(MONITOR_SECONDS)


class Handler(BaseHTTPRequestHandler):
    server_version = "LocalModels/0.1"

    def log_message(self, fmt: str, *args: object) -> None:
        # Request targets are bounded and carry no credentials.
        super().log_message(fmt, *args)

    def _raw_target(self) -> str:
        """Expose BaseHTTPRequestHandler's raw target through the shared helper."""
        self.raw_path = self.path
        return raw_request_target(self)

    def _json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _signed(self, body: bytes) -> bool:
        return verify_proxy_request(
            self.headers.get("X-KiroCrew-Proxy", ""),
            method=self.command,
            target=self._raw_target(),
            body=body,
        )

    def _body(self) -> bytes:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise manager.SupervisorError("invalid Content-Length")
        if length < 0 or length > MAX_BODY_BYTES:
            raise manager.SupervisorError("request body is too large")
        return self.rfile.read(length)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        route = parsed.path[4:] if parsed.path.startswith("/api/") else parsed.path
        if route == "/health":
            self._json(200, {"ok": True, "app": "local-models"})
            return
        if not self._signed(b""):
            self._json(401, {"error": "signed gateway request required"})
            return
        try:
            if route == "/status":
                self._json(200, manager.status())
            elif route == "/doctor":
                self._json(200, manager.doctor())
            elif route == "/logs":
                limit = (parse_qs(parsed.query).get("limit") or ["80"])[0]
                payload = manager.logs(limit)
                payload["lines"] = _redact_lines(payload["lines"])
                self._json(200, payload)
            else:
                self._json(404, {"error": "not found"})
        except manager.SupervisorError as exc:
            self._json(503, {"error": str(exc)})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        route = parsed.path[4:] if parsed.path.startswith("/api/") else parsed.path
        try:
            raw = self._body()
        except manager.SupervisorError as exc:
            self._json(413, {"error": str(exc)})
            return
        if not self._signed(raw):
            self._json(401, {"error": "signed gateway request required"})
            return
        try:
            payload = json.loads(raw or b"{}")
            if not isinstance(payload, dict):
                raise manager.SupervisorError("JSON object required")
            if route == "/ensure":
                result = manager.ensure_model(payload.get("model"), payload.get("wait", 20))
            elif route == "/unload":
                result = manager.unload_model(payload.get("model"))
            elif route == "/config/idle-ttl":
                result = manager.set_idle_ttl(payload.get("owner"), payload.get("seconds"))
            elif route == "/stop":
                result = manager.stop_model(payload.get("model", "all"))
            else:
                self._json(404, {"error": "not found"})
                return
            self._json(200, result)
        except (ValueError, UnicodeError):
            self._json(400, {"error": "invalid JSON"})
        except manager.SupervisorError as exc:
            self._json(503, {"error": str(exc)})


def main() -> None:
    manager.sync_runtime()
    threading.Thread(target=_monitor, name="local-models-monitor", daemon=True).start()
    port = int(os.environ.get("PORT", "0"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"local-models backend listening on 127.0.0.1:{server.server_port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
