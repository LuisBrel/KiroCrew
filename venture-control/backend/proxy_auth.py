"""Verification for requests the KiroCrew gateway forwards to Venture."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import time

_TIMESTAMP = re.compile(r"[0-9]{1,12}")
_SIGNATURE = re.compile(r"[0-9a-f]{64}")


def verify_proxy_request(
    header_value: str,
    *,
    method: str,
    target: str,
    body: bytes,
    secret: str | None = None,
    now: float | None = None,
) -> bool:
    """Fail closed unless the Gateway signed this exact request."""
    key = os.environ.get("KIROCREW_PROXY_SECRET", "") if secret is None else secret
    if not key or not header_value or ":" not in header_value:
        return False
    timestamp, _, signature = header_value.partition(":")
    # ASCII-only, bounded fields: str.isdigit() accepts '\u00b2' and int() then
    # raises, and a non-ASCII signature makes compare_digest raise TypeError.
    if not _TIMESTAMP.fullmatch(timestamp) or not _SIGNATURE.fullmatch(signature):
        return False
    clock = time.time() if now is None else now
    if abs(clock - int(timestamp)) > 60:
        return False
    body_hash = hashlib.sha256(body or b"").hexdigest()
    expected = hmac.new(
        key.encode(), f"{timestamp}:{method}:{target}:{body_hash}".encode(), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
