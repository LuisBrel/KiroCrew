"""Fail-closed HMAC-SHA256 verification for KiroCrew Gateway proxy requests."""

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
    """Return True only when the Gateway HMAC signature and timestamp are valid."""
    key = os.environ.get("KIROCREW_PROXY_SECRET", "") if secret is None else secret
    if not key or not header_value or ":" not in header_value:
        return False
    timestamp, _, raw_sig = header_value.partition(":")
    signature = raw_sig[7:] if raw_sig.startswith("sha256=") else raw_sig  # noqa: FURB188 - Python 3.8 compatibility
    if not _TIMESTAMP.fullmatch(timestamp) or not _SIGNATURE.fullmatch(signature):
        return False
    clock = time.time() if now is None else now
    if abs(clock - int(timestamp)) > 60:
        return False
    body_hash = hashlib.sha256(body or b"").hexdigest()
    expected = hmac.new(
        key.encode(),
        f"{timestamp}:{method}:{target}:{body_hash}".encode(),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
