"""Single source of truth for STUDIO credentials.

Credential values are read, in order, from:

1. the process environment (``KEY=value`` exported by the caller, for example a
   Keychain-backed launcher);
2. the macOS Keychain, one generic-password item per key.

No credentials file is ever read. The former plaintext fallback,
``~/Desktop/STUDIO_CREDENTIALS/credentials.env``, was removed on 2026-10-01: if
that file still exists it is ignored, never opened.

This module is the ONLY reader. Callers import ``cred_get(key)`` and receive the
value, or "" when it is missing (fail-closed). Callers that cannot proceed
without a value use ``cred_require(key)``, which raises ``MissingCredentialError``
naming the key and how to store it. Nothing is ever logged or echoed.

Storing a value in the Keychain (the prompt keeps it out of shell history and out
of any file on disk)::

    security add-generic-password -U -s STUDIO_CREDENTIALS -a MODEL_API_KEY -w

Checking that it is present without printing it::

    security find-generic-password -s STUDIO_CREDENTIALS -a MODEL_API_KEY -w >/dev/null && echo present

Override the Keychain service name with ``STUDIO_KEYCHAIN_SERVICE`` (tests use a
throwaway service so they never touch real entries).

LEAD RULE (locked): C.L.U tooling never reads, prints, or copies credential
values. This module is used by the RUNTIME apps, not by lead tooling.
"""
from __future__ import annotations

import os
import subprocess
import sys

# One Keychain service; each credential key is an account under it.
KEYCHAIN_SERVICE = os.environ.get("STUDIO_KEYCHAIN_SERVICE", "STUDIO_CREDENTIALS")
_KEYCHAIN_TIMEOUT = 5.0


class MissingCredentialError(RuntimeError):
    """A required credential is in neither the environment nor the Keychain."""


def _keychain_get(key: str) -> str:
    """Read one credential from the macOS Keychain. Fail-closed → "".

    The value is never logged and never placed in argv (only the lookup command
    is), so it does not appear in the process table.
    """
    if sys.platform != "darwin" or not key:
        return ""
    try:
        result = subprocess.run(
            ["security", "find-generic-password",
             "-s", KEYCHAIN_SERVICE, "-a", key, "-w"],
            capture_output=True, text=True, timeout=_KEYCHAIN_TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    if result.returncode != 0:
        return ""
    # `security -w` prints the value plus a newline.
    return result.stdout.strip()


def cred_get(key: str) -> str:
    """Return the credential value for `key`, or "" if missing/unset.

    Precedence: the process environment, then the macOS Keychain. Fail-closed:
    a missing key or an empty value → "".
    """
    if not key:
        return ""
    value = os.environ.get(key, "").strip()
    if value:
        return value
    return _keychain_get(key)


def cred_require(key: str) -> str:
    """Return the credential value for `key`, or raise MissingCredentialError."""
    value = cred_get(key)
    if value:
        return value
    raise MissingCredentialError(
        f"credential {key} is not set: export {key} for this process, or store it in "
        f"the macOS Keychain with `security add-generic-password -U -s {KEYCHAIN_SERVICE} "
        f"-a {key} -w` (credentials files are not read)"
    )
