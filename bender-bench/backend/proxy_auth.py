"""Self-contained KiroCrew reverse-proxy authentication for Bender-Bench.

Verifies the gateway-signed ``X-KiroCrew-Proxy`` header against
``KIROCREW_PROXY_SECRET`` without depending on ``kiro_crew`` being importable
in the child environment.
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
    """Return True only for a valid, fresh KiroCrew gateway HMAC signature."""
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
    return hmac.compare_digest(
        expected.encode("utf-8", "surrogatepass"),
        signature.encode("utf-8", "surrogatepass"),
    )
