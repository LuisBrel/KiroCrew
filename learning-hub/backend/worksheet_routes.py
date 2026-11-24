"""Serve the offline worksheet kernel and its first-party launcher."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
from pathlib import Path

from aiohttp import web

ROOT = Path(__file__).resolve().parents[1] / "runtime" / "worksheet"
HEADER = {"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-cache"}


async def asset(request, _ctx=None):
    """Expose the pinned runtime assets; learner files live outside this directory."""
    name = request.match_info["name"]
    allowed = await asyncio.to_thread(lambda: json.loads((ROOT / "manifest.json").read_text())["assets"])
    if name not in allowed and name not in {"manifest.json", "kernel.js"}:
        raise web.HTTPNotFound()
    return web.FileResponse(ROOT / name, headers=HEADER)


async def frame(_request, _ctx=None):
    script = await asyncio.to_thread((ROOT / "frame.js").read_bytes)
    digest = base64.b64encode(hashlib.sha256(script).digest()).decode()
    policy = (
        "sandbox allow-scripts; default-src 'none'; "
        f"script-src 'sha256-{digest}' blob: 'unsafe-eval'; "
        "worker-src blob:; connect-src 'none'; object-src 'none'; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'self'"
    )
    return web.Response(
        body=b'<!doctype html><meta charset="utf-8"><script>' + script + b'</script>',
        content_type="text/html", headers={**HEADER, "Content-Security-Policy": policy},
    )
