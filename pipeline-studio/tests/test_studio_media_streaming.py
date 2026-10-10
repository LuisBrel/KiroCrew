"""R31 L11 (R30 M1 bullet): chapter masters stream; nothing buffers a whole media file.

The moved handler used to read a verified file into a list of chunks and the bridge buffered
the whole response in memory, so a 256 MiB master cost about twice that. Now the handler hashes
the file in one pass, then re-reads and sends it in 1 MiB chunks, holding back the last chunk
until the second hash matches, so a complete response is always the verified bytes. The bridge
hands chunks to aiohttp through a bounded queue. The signature and path checks are unchanged:
unsigned requests still answer 401 and invalid queries 400. A 6 MiB fake file in ``tmp_path``
(deleted at the end) stands in for a master.
"""
from __future__ import annotations

import asyncio
import hashlib
import importlib.util
import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_support import SERVER  # noqa: E402
from test_studio_app import fetch, serve, sign, studio  # noqa: E402,F401  (studio is a fixture)

MIB = 1024 * 1024
SIZE = 6 * MIB + 123


@pytest.fixture(scope="module")
def backend():
    spec = importlib.util.spec_from_file_location("l11_streaming_backend", SERVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def media(tmp_path):
    path = tmp_path / "chapter-master.mp4"
    payload = bytes(range(256)) * (SIZE // 256) + bytes(SIZE % 256)
    path.write_bytes(payload)
    yield path, payload, hashlib.sha256(payload).hexdigest()
    path.unlink()  # the large fake file never outlives the test


class Recorder(io.RawIOBase):
    def __init__(self, log):
        self.log, self.data = log, bytearray()

    def writable(self):
        return True

    def write(self, chunk):
        self.log.append(("write", len(chunk)))
        self.data += chunk
        return len(chunk)


def _handler(backend, monkeypatch, media, *, change_on_second_pass=False):
    path, payload, sha = media
    log = []
    real_read = backend.os.read
    passes = {"bytes": 0}

    def read(descriptor, count):
        chunk = real_read(descriptor, count)
        passes["bytes"] += len(chunk)
        if change_on_second_pass and passes["bytes"] > SIZE + 2 * MIB and chunk:
            chunk = b"\x00" * len(chunk)  # the file changes after it was verified
        log.append(("read", len(chunk)))
        return chunk

    monkeypatch.setattr(backend.os, "read", read)
    handler = object.__new__(backend.Handler)
    handler.wfile = Recorder(log)
    handler.send_response = lambda status: log.append(("status", status))
    handler.send_header = lambda key, value: log.append(("header", key, value))
    handler.end_headers = lambda: log.append(("end_headers",))
    return handler, log


def test_the_handler_hashes_first_then_streams_bounded_chunks(backend, monkeypatch, media):
    path, payload, sha = media
    handler, log = _handler(backend, monkeypatch, media)
    handler._stream_verified(path, "video/mp4", SIZE, sha)
    assert bytes(handler.wfile.data) == payload
    writes = [entry[1] for entry in log if entry[0] == "write"]
    assert max(writes) <= MIB and sum(writes) == SIZE and len(writes) == 7
    assert ("header", "Content-Length", str(SIZE)) in log
    first_write = next(i for i, entry in enumerate(log) if entry[0] == "write")
    assert sum(entry[1] for entry in log[:first_write] if entry[0] == "read") <= SIZE + 2 * MIB
    outstanding, read_after = 0, 0
    for entry in log[log.index(("end_headers",)):]:
        if entry[0] == "read":
            read_after += entry[1]
        elif entry[0] == "write":
            read_after -= entry[1]
        outstanding = max(outstanding, read_after)
    assert outstanding <= 2 * MIB  # never more than the chunk in hand plus the held-back one


def test_a_file_that_changes_after_its_check_never_completes_the_response(backend, monkeypatch, media):
    path, payload, sha = media
    handler, log = _handler(backend, monkeypatch, media, change_on_second_pass=True)
    handler._stream_verified(path, "video/mp4", SIZE, sha)
    assert len(handler.wfile.data) == SIZE - (SIZE % MIB)  # the held-back last chunk is never sent
    assert (handler.close_connection, handler._stream_aborted) == (True, "media output changed while streaming")


def test_a_file_already_changed_is_refused_before_any_byte_is_sent(backend, monkeypatch, media):
    path, payload, sha = media
    handler, log = _handler(backend, monkeypatch, media)
    with pytest.raises(backend.ApiError) as error:
        handler._stream_verified(path, "video/mp4", SIZE, "0" * 64)
    assert (error.value.status, handler.wfile.data, [e for e in log if e[0] == "status"]) == (409, bytearray(), [])


def _patch_media(history, media):
    path, payload, sha = media
    history.base.resolve_media_request = lambda target, **_k: (path, "video/mp4", SIZE)


def test_the_bridge_streams_a_large_master_through_a_bounded_queue(studio, media):
    path, payload, sha = media
    target = f"/api/studio/media?run_id=studio-a&path=chapter-master.mp4&sha256={sha}"

    async def scenario(client, history):
        response = await client.get(target, headers={"X-KiroCrew-Proxy": sign("GET", target)})
        chunks = []
        async for chunk in response.content.iter_chunked(256 * 1024):
            chunks.append(chunk)
        return response.status, response.headers.get("Content-Length"), response.headers.get("Content-Type"), \
            b"".join(chunks)

    status, length, kind, body = serve(studio, scenario, lambda history: _patch_media(history, media))
    assert (status, length, kind) == (200, str(SIZE), "video/mp4")
    assert body == payload
    bridge = studio.server.studio_bridge
    assert (bridge.STREAM_CHUNK, bridge.STREAM_QUEUE_CHUNKS) == (MIB, 4)
    assert bridge.LAST_STREAM["peak_queued_chunks"] <= bridge.STREAM_QUEUE_CHUNKS
    assert bridge.LAST_STREAM["chunks"] == 7 and bridge.LAST_STREAM["largest_chunk"] <= MIB


def test_a_stream_the_handler_cut_short_is_aborted_not_completed(studio, media):
    path, payload, sha = media
    target = f"/api/studio/media?run_id=studio-a&path=chapter-master.mp4&sha256={sha}"

    def cut_short(self, path, content_type, size, expected):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(size))
        self.end_headers()
        self.wfile.write(payload[:MIB])
        self.close_connection = True
        self._stream_aborted = "media output changed while streaming"

    def setup(history):
        _patch_media(history, media)
        history.base.Handler._stream_verified = cut_short

    async def scenario(client, history):
        response = await client.get(target, headers={"X-KiroCrew-Proxy": sign("GET", target)})
        try:
            await asyncio.wait_for(response.read(), 10)
        except Exception as error:  # aiohttp reports the short body (or it never ends)
            return response.status, type(error).__name__
        return response.status, "complete"

    status, outcome = serve(studio, scenario, setup)
    assert status == 200 and outcome != "complete"
    assert studio.server.studio_bridge.LAST_STREAM["complete"] is False


def test_one_large_handler_write_still_leaves_the_bridge_in_bounded_pieces(studio, media):
    path, payload, sha = media
    target = f"/api/studio/media?run_id=studio-a&path=chapter-master.mp4&sha256={sha}"
    body = payload[:3 * MIB + 7]

    def one_write(self, path, content_type, size, expected):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)  # a handler that writes everything at once

    def setup(history):
        _patch_media(history, media)
        history.base.Handler._stream_verified = one_write

    async def scenario(client, history):
        response = await client.get(target, headers={"X-KiroCrew-Proxy": sign("GET", target)})
        return response.status, await asyncio.wait_for(response.read(), 10)

    status, received = serve(studio, scenario, setup)
    assert (status, received) == (200, body)
    stream = studio.server.studio_bridge.LAST_STREAM
    assert (stream["chunks"], stream["largest_chunk"], stream["complete"]) == (4, MIB, True)


def test_unsigned_and_invalid_media_requests_still_answer_401_and_400(studio, media):
    path, payload, sha = media
    target = f"/api/studio/media?run_id=studio-a&path=chapter-master.mp4&sha256={sha}"
    bad = "/api/studio/media?run_id=studio-a&path=x.mp4&sha256=bad"

    async def scenario(client, history):
        unsigned = await fetch(client, "GET", target, signed=False)
        invalid = await fetch(client, "GET", bad)
        wrong = await fetch(client, "GET", target, header=sign("GET", target, secret="wrong-secret"))
        return unsigned[0], invalid[0], wrong[0]

    assert serve(studio, scenario, lambda history: _patch_media(history, media)) == (401, 400, 401)


def test_small_json_answers_still_arrive_whole(studio):
    async def scenario(client, history):
        return await fetch(client, "GET", "/api/studio/media?run_id=x", signed=True)

    status, body = serve(studio, scenario)
    assert status == 400 and isinstance(body, dict) and "error" in body


def test_a_slow_client_fills_the_queue_to_its_bound_and_no_further(studio, media, monkeypatch):
    # R31 F: when aiohttp's write lags behind the worker, the queue fills to exactly its bound.
    # The peak counts queued pieces only; it used to add one and read 5 whenever the queue was full.
    from aiohttp import web

    path, payload, sha = media
    target = f"/api/studio/media?run_id=studio-a&path=chapter-master.mp4&sha256={sha}"
    real_write = web.StreamResponse.write

    async def slow_write(self, data):
        await asyncio.sleep(0.2)  # a client that reads slowly: the worker gets ahead
        return await real_write(self, data)

    monkeypatch.setattr(web.StreamResponse, "write", slow_write)

    async def scenario(client, history):
        response = await client.get(target, headers={"X-KiroCrew-Proxy": sign("GET", target)})
        return response.status, await asyncio.wait_for(response.read(), 30)

    status, body = serve(studio, scenario, lambda history: _patch_media(history, media))
    assert (status, body) == (200, payload)
    stream = studio.server.studio_bridge.LAST_STREAM
    assert (stream["peak_queued_chunks"], stream["chunks"], stream["complete"]) == (4, 7, True)
