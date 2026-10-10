"""Fail-closed shape checks for credentials injected by Buzz at launch.

This module never prints or persists credential values. It only validates the
presence and shape of Buzz's injected identity, exact Protocol relay scope,
and absence of inherited MCP-hook overrides before the ACP process starts.
Cryptographic event verification happens later in the provider verifier.
"""

from __future__ import annotations

import json
import os
import re
import sys


RELAY = "wss://protocol.communities.buzz.xyz"
HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX128 = re.compile(r"^[0-9a-f]{128}$")


def main() -> int:
    if os.environ.get("BUZZ_RELAY_URL") != RELAY:
        return _fail("relay scope")
    private_key = os.environ.get("BUZZ_PRIVATE_KEY", "")
    if not _looks_like_private_key(private_key):
        return _fail("private key shape")
    if not _valid_auth_tag(os.environ.get("BUZZ_AUTH_TAG", "")):
        return _fail("owner attestation shape")
    if os.environ.get("BUZZ_ACP_MCP_COMMAND", ""):
        return _fail("MCP command override")
    if os.environ.get("MCP_HOOK_SERVERS", ""):
        return _fail("MCP hook override")
    return 0


def _looks_like_private_key(value: str) -> bool:
    if HEX64.fullmatch(value):
        return True
    return value.startswith("nsec1") and len(value) >= 10


def _valid_auth_tag(raw: str) -> bool:
    try:
        tag = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return False
    if not isinstance(tag, list) or len(tag) != 4:
        return False
    label, owner, conditions, signature = tag
    if label != "auth" or not isinstance(owner, str) or not HEX64.fullmatch(owner):
        return False
    if not isinstance(conditions, str) or any(ord(char) > 127 for char in conditions):
        return False
    if not isinstance(signature, str) or not HEX128.fullmatch(signature):
        return False
    return True


def _fail(_reason: str) -> int:
    # Deliberately do not include the reason or any environment value in
    # stdout/stderr; Buzz can classify the nonzero exit without leaking data.
    return 78


if __name__ == "__main__":
    sys.exit(main())
