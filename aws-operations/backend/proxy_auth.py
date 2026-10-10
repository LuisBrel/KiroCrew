"""KiroCrew App Kit reverse-proxy authentication for the stdlib backend.

The gateway injects ``KIROCREW_PROXY_SECRET`` and signs the exact forwarded
request target plus the raw body. Keep this small verifier aligned with the
documented ``kirocrew-client`` contract so direct loopback callers cannot
bypass the app permission boundary.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time


def verify_proxy_request(
    header_value: str,
    *,
    method: str,
    target: str,
    body: bytes,
    secret: str | None = None,
    now: float | None = None,
) -> bool:
    key = os.environ.get("KIROCREW_PROXY_SECRET", "") if secret is None else secret
    if not key or not header_value or ":" not in header_value:
        return False
    timestamp, _, signature = header_value.partition(":")
    # ASCII only: "²".isdigit() is True but int() rejects it, and a non-ASCII
    # signature makes compare_digest raise. Either must fail closed, not crash.
    if not (timestamp.isascii() and timestamp.isdigit() and len(timestamp) <= 12):
        return False
    if not (signature and signature.isascii()):
        return False
    clock = time.time() if now is None else now
    if abs(clock - int(timestamp)) > 60:
        return False
    body_hash = hashlib.sha256(body or b"").hexdigest()
    message = f"{timestamp}:{method}:{target}:{body_hash}"
    expected = hmac.new(key.encode(), message.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
