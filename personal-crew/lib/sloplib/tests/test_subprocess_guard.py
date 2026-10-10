from __future__ import annotations

import pytest

from sloplib.subprocess_guard import (
    sanitize_arg_for_subprocess,
    sanitize_url_for_subprocess,
    validate_arg_for_subprocess,
    validate_url_for_subprocess,
)


def test_plain_https_url_is_allowed_for_shell_false_argument_vector() -> None:
    url = "https://example.com/watch?v=abc&list=123"
    result = validate_url_for_subprocess(url)
    assert result.allowed is True
    assert sanitize_url_for_subprocess(url) == url


@pytest.mark.parametrize(
    "url",
    [
        "--exec=payload",
        "file:///etc/passwd",
        "https://user:pass@example.com/",
        "https://example.com/?next=$(id)",
        "https://example.com/\n--exec",
        " https://example.com/",
    ],
)
def test_unsafe_or_non_http_url_arguments_fail_closed(url: str) -> None:
    assert validate_url_for_subprocess(url).allowed is False
    assert sanitize_url_for_subprocess(url) is None


def test_command_injection_argument_fails_closed() -> None:
    assert validate_arg_for_subprocess("value; rm -rf /").allowed is False
    assert sanitize_arg_for_subprocess("value; rm -rf /") is None


def test_plain_argument_is_preserved() -> None:
    assert sanitize_arg_for_subprocess("plain-value") == "plain-value"
