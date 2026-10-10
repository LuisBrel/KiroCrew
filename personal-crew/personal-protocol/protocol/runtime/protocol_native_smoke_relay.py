#!/usr/bin/env python3
"""Disposable local Nostr relay used by the native Buzz ACP smoke test.

The fixture implements only the plain WebSocket frames and HTTP POST bridge
needed by Buzz ACP. It binds to localhost, serves generated synthetic data,
and never reads or persists Buzz credentials.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import os
import time
from typing import Any

from .protocol_buzz_verifier import NostrEvent, compute_event_id
from .protocol_live_relay import sign_bip340, secret_to_pubkey


CHANNEL = "b4896e60-08bf-4687-85b8-107d88bf1941"
AUTHOR_SECRET = bytes.fromhex("33" * 32)
AGENT_SECRET = bytes.fromhex("22" * 32)
AUTHOR = secret_to_pubkey(AUTHOR_SECRET)
AGENT = secret_to_pubkey(AGENT_SECRET)
WS_MAGIC = b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def _target_agent() -> str:
    candidate = os.environ.get("PROTOCOL_SMOKE_AGENT_PUBKEY", "")
    if len(candidate) == 64 and all(char in "0123456789abcdefABCDEF" for char in candidate):
        return candidate.lower()
    return AGENT


def _synthetic_event() -> dict[str, Any]:
    created_at = int(time.time())
    unsigned = NostrEvent(
        event_id="0" * 64,
        pubkey=AUTHOR,
        created_at=created_at,
        kind=9,
        tags=(("h", CHANNEL), ("p", _target_agent())),
        content="native-protocol-smoke",
        sig="0" * 128,
    )
    event_id = compute_event_id(unsigned)
    signature = sign_bip340(AUTHOR_SECRET, bytes.fromhex(event_id))
    return {
        "id": event_id,
        "pubkey": AUTHOR,
        "created_at": created_at,
        "kind": 9,
        "tags": [["h", CHANNEL], ["p", _target_agent()]],
        "content": "native-protocol-smoke",
        "sig": signature,
    }


def _query_events() -> list[dict[str, Any]]:
    return [
        {
            "id": "a" * 64,
            "pubkey": AUTHOR,
            "created_at": int(time.time()),
            "kind": 39002,
            "tags": [["d", CHANNEL], ["p", AGENT]],
            "content": "",
            "sig": "0" * 128,
        },
        {
            "id": "b" * 64,
            "pubkey": AUTHOR,
            "created_at": int(time.time()),
            "kind": 39000,
            "tags": [["d", CHANNEL], ["name", "verify"], ["t", "private"]],
            "content": "",
            "sig": "0" * 128,
        },
    ]


async def _read_exact(reader: asyncio.StreamReader, size: int) -> bytes:
    return await reader.readexactly(size)


async def _read_headers(reader: asyncio.StreamReader) -> tuple[str, dict[str, str], bytes]:
    raw = await reader.readuntil(b"\r\n\r\n")
    head, remainder = raw.split(b"\r\n\r\n", 1)
    lines = head.decode("latin1").split("\r\n")
    method, path, _version = lines[0].split(" ", 2)
    headers: dict[str, str] = {}
    for line in lines[1:]:
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.strip().lower()] = value.strip()
    return f"{method} {path}", headers, remainder


async def _write_http(writer: asyncio.StreamWriter, body: bytes) -> None:
    response = (
        b"HTTP/1.1 200 OK\r\n"
        b"Content-Type: application/json\r\n"
        + f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n".encode()
        + body
    )
    writer.write(response)
    await writer.drain()
    writer.close()
    await writer.wait_closed()


async def _read_ws_frame(reader: asyncio.StreamReader) -> tuple[int, bytes]:
    first, second = await _read_exact(reader, 2)
    opcode = first & 0x0F
    masked = bool(second & 0x80)
    length = second & 0x7F
    if length == 126:
        length = int.from_bytes(await _read_exact(reader, 2), "big")
    elif length == 127:
        length = int.from_bytes(await _read_exact(reader, 8), "big")
    if length > 1_000_000:
        raise ValueError("test frame too large")
    mask = await _read_exact(reader, 4) if masked else b""
    payload = bytearray(await _read_exact(reader, length))
    if masked:
        for index in range(length):
            payload[index] ^= mask[index % 4]
    return opcode, bytes(payload)


async def _write_ws_text(writer: asyncio.StreamWriter, value: Any) -> None:
    payload = json.dumps(value, separators=(",", ":")).encode()
    if len(payload) >= 126:
        frame = b"\x81\x7e" + len(payload).to_bytes(2, "big") + payload
    else:
        frame = b"\x81" + bytes([len(payload)]) + payload
    writer.write(frame)
    await writer.drain()


async def _handle_websocket(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, headers: dict[str, str]) -> None:
    key = headers.get("sec-websocket-key")
    if not key:
        writer.close()
        await writer.wait_closed()
        return
    accept = base64.b64encode(hashlib.sha1(key.encode() + WS_MAGIC).digest()).decode()
    writer.write(
        (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
        ).encode()
    )
    await writer.drain()
    event = _synthetic_event()
    await _write_ws_text(writer, ["AUTH", "protocol-native-smoke-challenge"])
    try:
        while True:
            opcode, payload = await _read_ws_frame(reader)
            if opcode == 0x8:
                return
            if opcode == 0x9:
                writer.write(b"\x8A" + bytes([len(payload)]) + payload)
                await writer.drain()
                continue
            if opcode != 0x1:
                continue
            try:
                frame = json.loads(payload)
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue
            if not isinstance(frame, list) or not frame:
                continue
            kind = frame[0]
            print(json.dumps({"frame": kind, "subscription": frame[1] if len(frame) > 1 else None}), flush=True)
            if kind == "AUTH":
                auth_event = frame[1] if len(frame) > 1 and isinstance(frame[1], dict) else {}
                await _write_ws_text(writer, ["OK", auth_event.get("id", "0" * 64), True, ""])
            elif kind == "REQ" and len(frame) > 1:
                subscription = frame[1]
                await _write_ws_text(writer, ["EOSE", subscription])
                # The real client opens a global membership subscription first.
                # Do not inject the channel message into that subscription:
                # Buzz deliberately deduplicates event IDs across streams.
                if isinstance(subscription, str) and subscription.startswith("ch-"):
                    print(json.dumps({"sent": "synthetic_event", "subscription": subscription}), flush=True)
                    await _write_ws_text(writer, ["EVENT", subscription, event])
            elif kind == "EVENT" and len(frame) > 1:
                submitted = frame[1] if isinstance(frame[1], dict) else {}
                await _write_ws_text(writer, ["OK", submitted.get("id", "0" * 64), True, ""])
            elif kind == "CLOSE":
                return
    finally:
        writer.close()
        await writer.wait_closed()


async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        request_line, headers, remainder = await _read_headers(reader)
        method, path = request_line.split(" ", 1)
        is_upgrade = headers.get("upgrade", "").lower() == "websocket"
        if is_upgrade:
            await _handle_websocket(reader, writer, headers)
            return
        length = int(headers.get("content-length", "0"))
        if length > 1_000_000:
            await _write_http(writer, b'{"error":"request too large"}')
            return
        if len(remainder) < length:
            await _read_exact(reader, length - len(remainder))
        if method == "POST" and path == "/query":
            await _write_http(writer, json.dumps(_query_events(), separators=(",", ":")).encode())
        elif method == "POST" and path == "/count":
            await _write_http(writer, b'{"count":0}')
        elif method == "POST" and path == "/events":
            await _write_http(writer, b'{"ok":true}')
        else:
            await _write_http(writer, b'{"error":"not found"}')
    except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, ValueError, ConnectionError):
        writer.close()
        await writer.wait_closed()


async def run(port: int) -> None:
    server = await asyncio.start_server(handle_client, "127.0.0.1", port)
    print(json.dumps({"ready": True, "port": port, "channel": CHANNEL, "agent_pubkey": AGENT}), flush=True)
    async with server:
        await server.serve_forever()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=19000)
    args = parser.parse_args()
    asyncio.run(run(args.port))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
