#!/usr/bin/env python3
"""Signed-proxy backend for the standalone AWS Operations app."""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

try:
    from . import audit
    from .proxy_auth import verify_proxy_request
except ImportError:
    backend_dir = Path(__file__).resolve().parent
    if str(backend_dir) not in sys.path:
        sys.path.insert(0, str(backend_dir))
    import audit
    from proxy_auth import verify_proxy_request


MAX_BODY_BYTES = 8 * 1024


def setup_report(reason: str) -> dict:
    scope = audit.display_scope()
    return {
        "state": "setup_required",
        "profile": scope["profile"],
        "region": scope["region"],
        "attentionCount": 1,
        "generatedAt": None,
        "findings": [{
            "id": "audit_profile_required",
            "severity": "high",
            "service": "AWS CLI",
            "title": "Scanner setup required",
            "detail": reason,
            "resource": scope["profile"] or "",
        }],
        "inventory": {},
        "plan": None,
        "budgets": [],
        "accessKeys": [],
        "recentEvents": [],
        "coverage": [],
        "limitations": [
            "No AWS scan ran because the configured account, Region and read-only profile were missing, not approved or not usable.",
            "Administrator profiles are never used as a fallback.",
        ],
    }


def no_scan_report() -> dict:
    """Show an honest empty state without probing AWS on page load."""
    scope = audit.display_scope()
    return {
        "state": "not_scanned",
        "profile": scope["profile"],
        "region": scope["region"],
        "attentionCount": None,
        "generatedAt": None,
        "findings": [],
        "inventory": {},
        "plan": None,
        "budgets": [],
        "accessKeys": [],
        "recentEvents": [],
        "coverage": [],
        "limitations": ["No AWS scan has completed. Select Scan now to request one."],
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "aws-operations/0.4.0"
    # Socket read/write timeout, so a stalled client cannot hold a thread.
    # A long scan is unaffected: it runs between the read and the write.
    timeout = 30

    def log_message(self, _format: str, *_args: object) -> None:
        return

    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> bytes | None:
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if size < 0 or size > MAX_BODY_BYTES:
            return None
        return self.rfile.read(size) if size else b""

    def _authorized(self, body: bytes) -> bool:
        return verify_proxy_request(
            self.headers.get("X-KiroCrew-Proxy", ""),
            method=self.command,
            target=self.path,
            body=body,
        )

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path == "/health":
            self._json(200, {"ok": True, "app": "aws-operations"})
            return
        if not self._authorized(b""):
            self._json(403, {"ok": False, "code": "proxy_auth_required"})
            return
        if path not in {"/api/report", "/report"}:
            self._json(404, {"ok": False, "code": "not_found"})
            return
        try:
            self._json(200, audit.get_cached_report() or no_scan_report())
        except Exception:
            self._json(500, {"ok": False, "code": "report_unavailable"})

    def do_POST(self) -> None:
        body = self._body()
        if body is None:
            self._json(413, {"ok": False, "code": "body_too_large"})
            return
        if not self._authorized(body):
            self._json(403, {"ok": False, "code": "proxy_auth_required"})
            return
        path = urlsplit(self.path).path
        if path not in {"/api/scan", "/scan"}:
            self._json(404, {"ok": False, "code": "not_found"})
            return
        if body:
            try:
                payload = json.loads(body)
            except json.JSONDecodeError:
                self._json(400, {"ok": False, "code": "invalid_json"})
                return
            if payload not in ({}, None):
                self._json(400, {"ok": False, "code": "unexpected_input"})
                return
        try:
            self._json(200, audit.run_scan())
        except audit.AuditProfileRequired as exc:
            self._json(200, setup_report(str(exc)))
        except Exception:
            self._json(500, {"ok": False, "code": "scan_failed"})


def main() -> None:
    port = int(os.environ.get("PORT", "0"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    try:
        server.serve_forever(poll_interval=0.5)
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
