#!/usr/bin/env python3
"""Credentialless deterministic OpenAI-compatible endpoint for native ACP smoke.

This is a local test boundary only. It never contacts an external provider,
never reads credentials, and never persists request bodies or prompt text.
"""

from __future__ import annotations

import argparse
import asyncio
import json


async def _read_request(reader: asyncio.StreamReader) -> tuple[str, dict[str, str], bytes]:
    raw = await reader.readuntil(b"\r\n\r\n")
    head, remainder = raw.split(b"\r\n\r\n", 1)
    lines = head.decode("latin1").split("\r\n")
    method, path, _version = lines[0].split(" ", 2)
    headers: dict[str, str] = {}
    for line in lines[1:]:
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.strip().lower()] = value.strip()
    length = int(headers.get("content-length", "0"))
    if length > 1_000_000:
        raise ValueError("request too large")
    if len(remainder) < length:
        remainder += await reader.readexactly(length - len(remainder))
    return f"{method} {path}", headers, remainder[:length]


async def _respond(writer: asyncio.StreamWriter, status: str, body: bytes) -> None:
    writer.write(
        f"HTTP/1.1 {status}\r\nContent-Type: application/json\r\n"
        f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n".encode()
        + body
    )
    await writer.drain()
    writer.close()
    await writer.wait_closed()


async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        request_line, _headers, body = await _read_request(reader)
        method, path = request_line.split(" ", 1)
        if method == "POST" and path == "/v1/chat/completions":
            # Parse only to ensure the real agent sent valid JSON. Do not log or
            # retain the request body, which can contain private conversation text.
            request = json.loads(body or b"{}")
            if not isinstance(request, dict):
                raise ValueError("request body must be an object")
            response = {
                "id": "chatcmpl-protocol-native-smoke",
                "object": "chat.completion",
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": "native-buzz-agent-ok"},
                    "finish_reason": "stop",
                }],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            }
            await _respond(writer, "200 OK", json.dumps(response, separators=(",", ":")).encode())
        elif method == "GET" and path == "/v1/models":
            await _respond(writer, "200 OK", b'{"object":"list","data":[]}')
        else:
            await _respond(writer, "404 Not Found", b'{"error":"not found"}')
    except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, ValueError, json.JSONDecodeError, ConnectionError):
        writer.close()
        await writer.wait_closed()


async def run(port: int) -> None:
    server = await asyncio.start_server(handle, "127.0.0.1", port)
    print(json.dumps({"ready": True, "port": port, "external_network": False}), flush=True)
    async with server:
        await server.serve_forever()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=19001)
    args = parser.parse_args()
    asyncio.run(run(args.port))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
