"""Mount the moved studio API (backend/studio/) inside Pipeline Studio's aiohttp backend.

The studio code came from Video Pipeline Studio 0.3.8 unchanged: a stdlib
``BaseHTTPRequestHandler`` with its own signed-proxy check, one-shot POST
signatures, quotes, approvals and launch checks. This bridge does not re-implement
any of it. It hands each ``/api/studio`` request to that handler on a worker thread,
exactly as VPC's ``ThreadingHTTPServer`` did, and returns the handler's response.

Added here, nothing else:

- ``probe()``: which POSIX features this host really has (never the OS name).
- The run-controls gate: when a feature is missing, every route in ``GATED``
  answers 501 ``run_controls_unavailable`` AFTER the handler's own signature check
  passed, so an unsigned caller still gets 401 and a missing secret still 503.
- ``STUDIO_REPO``: the moved code's pipeline root falls back to Pipeline Studio's
  own repository setting (data/config.json "repo", else $PIPELINE_STUDIO_REPO).
- Streaming (R31 L11): the handler's response is handed to aiohttp as it is written, in
  pieces of at most ``STREAM_CHUNK`` through a queue of ``STREAM_QUEUE_CHUNKS``, so a
  256 MiB chapter master is never held whole. A body shorter than its Content-Length
  (the handler cut a changed file short) aborts the connection instead of completing.
"""
from __future__ import annotations

import asyncio
import importlib.util
import io
import os
import signal
import sys
import types
from http.client import HTTPMessage
from pathlib import Path

from aiohttp import web

STUDIO_DIR = Path(__file__).resolve().parent / "studio"
FEATURES = ("os.killpg", "os.setsid", "signal.SIGKILL", "os.O_NOFOLLOW", "fcntl")
REASON = "Mac/Linux only"
# R33: the 501 body says what is needed and what still works, so a caller reading it
# (not only the page, which reads /capabilities first) is never left with a bare code.
DETAIL = ("Run controls (start, save, edit, retake, review and publish) need macOS or Linux process "
          "groups and file locks, which this host does not have. Every view still reads; "
          "GET /apps/pipeline-studio/api/capabilities lists what is missing.")
UNAVAILABLE = {"error": "run_controls_unavailable", "message": REASON, "detail": DETAIL}
# Every studio route that starts, writes, approves or needs a POSIX feature
# (route-map: the session runner and history helper import fcntl, and a timed-out
# helper is reaped with os.killpg).
GATED = frozenset({
    ("POST", "/studio/ai-propose"), ("POST", "/studio/save"), ("POST", "/studio/start"),
    ("POST", "/studio/recover"), ("POST", "/studio/retake"),
    ("POST", "/studio/storyboard/create"), ("POST", "/studio/storyboard/edit"),
    ("POST", "/studio/storyboard/generate"), ("POST", "/studio/storyboard/retake"),
    ("POST", "/studio/storyboard/shot-asset"),  # R31 T6: a shot's asset chip on/off (a storyboard write)
    ("POST", "/studio/compare/plan"), ("POST", "/studio/compare/start"), ("POST", "/studio/compare/use"),
    ("POST", "/studio/history/plan"), ("POST", "/studio/history/check"),
    ("POST", "/studio/history/save"), ("POST", "/studio/history/start"),
    ("GET", "/studio/history/catalog"), ("GET", "/studio/history/run"),
    # R31 Q: gates + the A/V review queue. The engine appends to a review ledger under
    # fcntl's lock, so reads and decisions alike need the POSIX features.
    ("GET", "/studio/gates"), ("POST", "/studio/gates/decide"),
    ("GET", "/studio/review-queue"), ("POST", "/studio/review-queue/decide"),
    ("GET", "/studio/review-queue/media"),
    # R31 P10: the asset write route and the publish routes. The draft writes files through the
    # session runner; confirm approves one post; upload is the first YouTube egress (off by default).
    ("POST", "/studio/assets/create"), ("POST", "/studio/assets/reuse"),
    ("POST", "/studio/publish/draft"), ("POST", "/studio/publish/confirm"), ("POST", "/studio/publish/upload"),
    # R31 P10 fix round 1: the packaging build writes the run's packaging.json through the session runner.
    ("POST", "/studio/packaging/build"),
    # R31 L11: normalizing an analytics export writes through the session runner.
    ("POST", "/studio/analytics/normalize"),
})
HISTORY_KEY = web.AppKey("studio_history", types.ModuleType)
_PASSED_HEADERS = ("Content-Type", "Cache-Control", "X-Content-Type-Options")
STREAM_CHUNK = 1024 * 1024
STREAM_QUEUE_CHUNKS = 4
# What the last streamed response did (chunks, largest_chunk, peak_queued_chunks, complete): diagnostics.
LAST_STREAM: dict = {}


def probe() -> dict:
    """The capability answer: probe each POSIX feature the run path uses."""
    present = {
        "os.killpg": hasattr(os, "killpg"),
        "os.setsid": hasattr(os, "setsid"),
        "signal.SIGKILL": hasattr(signal, "SIGKILL"),
        "os.O_NOFOLLOW": hasattr(os, "O_NOFOLLOW"),
        "fcntl": importlib.util.find_spec("fcntl") is not None,
    }
    missing = [name for name in FEATURES if not present[name]]
    return {"run_controls": not missing, "platform": sys.platform,
            "reason": REASON if missing else None, "missing": missing}


def load_history(repo: Path | None) -> types.ModuleType:
    """A fresh copy of the moved studio modules for one app (history_server loads server)."""
    spec = importlib.util.spec_from_file_location("pipeline_studio_history", STUDIO_DIR / "history_server.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.base.STUDIO_REPO = repo
    return module


def _gated_handler(history: types.ModuleType) -> type:
    class Handler(history.Handler):
        def _authorized(self, body: bytes) -> bool:
            valid = super()._authorized(body)  # 503 without a secret; POST signatures consumed here
            if valid and (self.command, self._route()) in GATED and not probe()["run_controls"]:
                raise history.base.ApiError(501, REASON, body=dict(UNAVAILABLE))
            return valid

    return Handler


class _Server:
    """What BaseHTTPRequestHandler reads from its server; the handler never calls it."""

    server_name = "127.0.0.1"
    server_port = 0


class _StreamWriter(io.RawIOBase):
    """The handler's ``wfile``: the response head once, then body pieces, put on a bounded queue.

    Runs on the worker thread; each put waits for room, so at most ``STREAM_QUEUE_CHUNKS``
    pieces are in memory between the handler and aiohttp."""

    def __init__(self, loop: asyncio.AbstractEventLoop, queue: asyncio.Queue):
        super().__init__()
        self._loop, self._queue = loop, queue
        self._head = bytearray()
        self._head_sent = False
        self.gone = False

    def writable(self) -> bool:
        return True

    def _put(self, item: tuple) -> None:
        if self.gone:
            raise BrokenPipeError("the client went away")
        asyncio.run_coroutine_threadsafe(self._queue.put(item), self._loop).result()

    def write(self, data) -> int:
        data = bytes(data)
        written = len(data)
        if not self._head_sent:
            self._head += data
            end = self._head.find(b"\r\n\r\n")
            if end < 0:
                return written
            self._head_sent = True
            head, data = bytes(self._head[:end + 4]), bytes(self._head[end + 4:])
            self._put(("head", head))
        for start in range(0, len(data), STREAM_CHUNK):
            self._put(("body", data[start:start + STREAM_CHUNK]))
        return written

    def finish(self, error: BaseException | None) -> None:
        if not self.gone:
            self._put(("end", error))


def _run(handler_cls: type, method: str, target: str, headers: list[tuple[str, str]], body: bytes,
         wfile: io.RawIOBase) -> None:
    """Run one request through the moved handler, which writes its raw HTTP response to ``wfile``."""
    handler = object.__new__(handler_cls)
    handler.server = _Server()
    handler.client_address = ("127.0.0.1", 0)
    handler.request_version = "HTTP/1.1"
    handler.requestline = f"{method} {target} HTTP/1.1"
    handler.command = method
    handler.path = target
    handler.close_connection = True
    message = HTTPMessage()
    for name, value in headers:
        message[name] = value
    handler.headers = message
    handler.rfile = io.BytesIO(body)
    handler.wfile = wfile
    getattr(handler, "do_" + method)()


def _head(raw: bytes) -> tuple[int, dict, int | None]:
    """``(status, passed headers, Content-Length or None)`` of the handler's response head."""
    lines = raw.decode("iso-8859-1").split("\r\n")
    status = int(lines[0].split(" ", 2)[1])
    headers, length = {}, None
    passed = {h.lower() for h in _PASSED_HEADERS}
    for line in lines[1:]:
        name, _, value = line.partition(":")
        if name.strip().lower() in passed:
            headers[name.strip()] = value.strip()
        elif name.strip().lower() == "content-length" and value.strip().isdigit():
            length = int(value.strip())
    return status, headers, length


def mount(app: web.Application, repo: Path) -> None:
    """Register /api/studio and /api/studio/<tail> (GET, POST, PUT) on ``app``."""
    history = load_history(repo)
    app[HISTORY_KEY] = history
    handler_cls = _gated_handler(history)

    async def studio(request: web.Request) -> web.StreamResponse:
        body = b"" if request.method == "GET" else await request.read()
        headers = list(request.headers.items())
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue = asyncio.Queue(maxsize=STREAM_QUEUE_CHUNKS)
        writer = _StreamWriter(loop, queue)

        def work() -> None:
            error = None
            try:
                _run(handler_cls, request.method, request.raw_path, headers, body, writer)
            except BaseException as caught:  # noqa: BLE001 - handed to the event loop below
                error = caught
            try:
                writer.finish(error)
            except BrokenPipeError:
                pass

        job = loop.run_in_executor(None, work)
        stats = {"chunks": 0, "largest_chunk": 0, "peak_queued_chunks": 0, "complete": False}
        try:
            kind, value = await queue.get()
            if kind != "head":
                await job
                raise value if isinstance(value, BaseException) else web.HTTPInternalServerError()
            status, passed, length = _head(value)
            response = web.StreamResponse(status=status, headers=passed)
            if length is not None:
                response.content_length = length
            await response.prepare(request)
            sent = 0
            while True:
                # R31 F: queued pieces only (at most STREAM_QUEUE_CHUNKS); the old +1 read 5 when full.
                stats["peak_queued_chunks"] = max(stats["peak_queued_chunks"], queue.qsize())
                kind, value = await queue.get()
                if kind != "body":
                    break
                stats["chunks"] += 1
                stats["largest_chunk"] = max(stats["largest_chunk"], len(value))
                sent += len(value)
                await response.write(value)
            await job
            if value is not None:
                raise value
            if length is not None and sent != length:
                # The handler cut a changed file short: never let the client see a complete body.
                LAST_STREAM.clear()
                LAST_STREAM.update(stats)
                if request.transport is not None:
                    request.transport.abort()
                return response
            await response.write_eof()
            stats["complete"] = True
            return response
        except BaseException:
            writer.gone = True
            while not job.done():
                while not queue.empty():
                    queue.get_nowait()
                await asyncio.sleep(0.005)
            raise
        finally:
            LAST_STREAM.clear()
            LAST_STREAM.update(stats)

    for method in ("GET", "POST", "PUT"):
        app.router.add_route(method, "/api/studio", studio)
        app.router.add_route(method, "/api/studio/{tail:.+}", studio)
