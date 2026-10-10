"""Subprocess / command injection guard."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlparse

_CMD_INJECTION = re.compile(
    r"(?i)(rm\s+(-[rRf]{1,3}\s+)*[/~]|mkfifo|/dev/tcp|"
    r"nc\s+(-[a-z]+\s+)*[0-9]+|wget\s+.*\||curl\s+.*\||"
    r"\$\(|`|;\s*(rm|curl|wget|nc|bash|sh|python)|"
    r"\|\s*(sh|bash|python|perl|ruby)|>\s*/dev/|2>&1)"
)

_URL_INJECTION = re.compile(r"(?:`|\$\(|\$\{|[;&|](?:\s|$))")
_CONTROL_CHARACTERS = frozenset({"\x00", "\r", "\n"})


@dataclass(frozen=True, slots=True)
class SubprocessValidationResult:
    """Typed result for conservative subprocess argument screening."""

    allowed: bool
    value: str | None
    reason: str | None = None


def validate_url_for_subprocess(url: str) -> SubprocessValidationResult:
    """Validate a URL argument without claiming to make shell execution safe.

    The returned value is suitable only for an argument-vector API such as
    ``subprocess.run([binary, value], shell=False)``.  It must never be
    interpolated into a shell command.
    """
    if not isinstance(url, str) or not url:
        return SubprocessValidationResult(False, None, "URL must be a non-empty string")
    if any(character in url for character in _CONTROL_CHARACTERS):
        return SubprocessValidationResult(False, None, "URL contains control characters")
    if url != url.strip() or _URL_INJECTION.search(url):
        return SubprocessValidationResult(False, None, "URL contains shell metacharacters")
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        _ = parsed.port
    except ValueError:
        return SubprocessValidationResult(False, None, "Malformed URL")
    if parsed.scheme.lower() not in {"http", "https"} or not hostname:
        return SubprocessValidationResult(False, None, "Only absolute HTTP(S) URLs are allowed")
    if parsed.username is not None or parsed.password is not None:
        return SubprocessValidationResult(False, None, "URL user information is not allowed")
    return SubprocessValidationResult(True, url)


def validate_arg_for_subprocess(arg: str) -> SubprocessValidationResult:
    """Screen one argument for command and control-character injection."""
    if not isinstance(arg, str):
        return SubprocessValidationResult(False, None, "Argument must be a string")
    if any(character in arg for character in _CONTROL_CHARACTERS):
        return SubprocessValidationResult(False, None, "Argument contains control characters")
    if _CMD_INJECTION.search(arg):
        return SubprocessValidationResult(False, None, "Argument contains command injection")
    return SubprocessValidationResult(True, arg)


def sanitize_url_for_subprocess(url: str) -> str | None:
    """Return the URL when conservatively safe for ``shell=False``, else ``None``."""
    return validate_url_for_subprocess(url).value


def sanitize_arg_for_subprocess(arg: str) -> str | None:
    """Return None if argument contains command injection."""
    return validate_arg_for_subprocess(arg).value


def detect_subprocess_injection(text: str) -> list[str]:
    """Flag command injection patterns."""
    flags = []
    if _CMD_INJECTION.search(text):
        flags.append("command_injection")
    return flags
