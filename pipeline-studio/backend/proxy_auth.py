"""KiroCrew App Kit reverse-proxy authentication for the Pipeline Studio backend.

The gateway signs every forwarded request with the per-app secret it injects
as ``KIROCREW_PROXY_SECRET``::

    X-KiroCrew-Proxy: <ts>:<hmac_sha256(secret, "<ts>:<method>:<target>:<sha256(body)>")>

``<target>`` is the raw request-target the backend receives, query string
included (aiohttp: ``request.raw_path``). This is a self-contained copy of the
gateway's documented contract, so the app does not depend on the gateway's
Python package being importable from the backend's interpreter.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time

HEADER = "X-KiroCrew-Proxy"
MAX_SKEW_SECONDS = 60


def proxy_secret() -> str:
    return os.environ.get("KIROCREW_PROXY_SECRET", "")


def verify_proxy_request(
    header_value: str,
    *,
    method: str,
    target: str,
    body: bytes,
    secret: str | None = None,
    now: float | None = None,
) -> bool:
    """True only for a valid, fresh gateway signature; every other input is False."""
    key = proxy_secret() if secret is None else secret
    if not key or not header_value or ":" not in header_value:
        return False
    timestamp, _, signature = header_value.partition(":")
    if not (timestamp.isascii() and timestamp.isdigit()) or not signature:
        return False
    clock = time.time() if now is None else now
    if abs(clock - int(timestamp)) > MAX_SKEW_SECONDS:
        return False
    body_hash = hashlib.sha256(body or b"").hexdigest()
    message = f"{timestamp}:{method}:{target}:{body_hash}"
    expected = hmac.new(key.encode(), message.encode(), hashlib.sha256).hexdigest()
    # Bytes, not str: compare_digest raises TypeError on a non-ASCII str, and the
    # header is attacker-chosen by any local process that can reach the socket.
    return hmac.compare_digest(
        expected.encode("utf-8", "surrogatepass"), signature.encode("utf-8", "surrogatepass")
    )
