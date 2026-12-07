"""SQLite fixtures and a shared HTTP transport for Somatic integration tests."""

from __future__ import annotations

import http.client
import io
import json
import socket
import sqlite3
import sys
import threading
from collections.abc import Iterator
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, cast

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

import db
import server

API_PREFIX = "/api/apps/somatic"
TEST_TODAY = "2026-12-05"


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    body: bytes

    def json(self) -> dict[str, Any]:
        return cast(dict[str, Any], json.loads(self.body))


class MemorySocket:
    """Feed HTTP bytes to the real handler when the runner forbids loopback binds."""

    def __init__(self, incoming: bytes) -> None:
        self.incoming = incoming
        self.outgoing = bytearray()

    def makefile(self, _mode: str, _buffering: int = -1) -> io.BytesIO:
        return io.BytesIO(self.incoming)

    def sendall(self, data: bytes) -> None:
        self.outgoing.extend(data)


class SomaticClient:
    def __init__(self, handler: type[BaseHTTPRequestHandler], port: int | None) -> None:
        self.handler = handler
        self.port = port

    def request(
        self,
        method: str,
        target: str,
        payload: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> Response:
        body = json.dumps(payload).encode() if payload is not None else b""
        request_headers = {"Host": "localhost", "Connection": "close", **(headers or {})}
        if payload is not None:
            request_headers.update({"Content-Type": "application/json", "Content-Length": str(len(body))})
        if self.port is not None:
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
            try:
                conn.request(method, target, body=body or None, headers=request_headers)
                with conn.getresponse() as response:
                    return Response(response.status, dict(response.getheaders()), response.read())
            finally:
                conn.close()

        lines = [f"{method} {target} HTTP/1.1", *(f"{key}: {value}" for key, value in request_headers.items())]
        incoming = MemorySocket(("\r\n".join(lines) + "\r\n\r\n").encode() + body)
        self.handler(cast(socket.socket, incoming), ("127.0.0.1", 0), cast(ThreadingHTTPServer, None))
        with http.client.HTTPResponse(cast(socket.socket, MemorySocket(bytes(incoming.outgoing)))) as response:
            response.begin()
            return Response(response.status, dict(response.getheaders()), response.read())


@pytest.fixture
def db_conn(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    conn = db.get_connection(tmp_path / "somatic.db")
    try:
        db.init_db(conn, today_str=db.APP_LAUNCH_DATE)
        yield conn
    finally:
        conn.close()


@pytest.fixture
def api(db_conn: sqlite3.Connection, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[SomaticClient]:
    monkeypatch.delenv("KIROCREW_PROXY_SECRET", raising=False)
    monkeypatch.setattr(db, "madrid_today_iso", lambda: TEST_TODAY)
    monkeypatch.setattr(server, "madrid_today_iso", lambda: TEST_TODAY)
    monkeypatch.setattr(server, "VOICE_UPLOADS_DIR", tmp_path / "voice")
    monkeypatch.setattr(server, "UPLOADS_DIR", tmp_path / "labels")
    handler = server.create_handler(db_conn)
    try:
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    except PermissionError:
        yield SomaticClient(handler, None)
    else:
        with httpd:
            thread = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
            thread.start()
            try:
                yield SomaticClient(handler, httpd.server_port)
            finally:
                httpd.shutdown()
                thread.join()
