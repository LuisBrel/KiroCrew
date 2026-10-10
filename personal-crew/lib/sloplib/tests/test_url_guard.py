from __future__ import annotations

from collections.abc import Sequence

import pytest

from sloplib.url_guard import (
    URLGuard,
    URLValidationError,
    URLValidationRequest,
)

PUBLIC_V4 = "93.184.216.34"
PUBLIC_V6 = "2606:4700:4700::1111"


class StaticResolver:
    def __init__(self, answers: dict[str, Sequence[str]]) -> None:
        self.answers = answers
        self.calls: list[tuple[str, int]] = []

    def __call__(self, hostname: str, port: int) -> Sequence[str]:
        self.calls.append((hostname, port))
        answer = self.answers[hostname]
        if isinstance(answer, Exception):
            raise answer
        return answer


@pytest.fixture(autouse=True)
def reset_rate_limits() -> None:
    URLGuard.reset_rate_limits()


def test_public_dns_answers_are_returned_for_connection_pinning() -> None:
    resolver = StaticResolver({"example.com": [PUBLIC_V4, PUBLIC_V6]})
    result = URLGuard(resolver=resolver).validate("HTTPS://Example.COM:443/path?q=1#fragment")

    assert result.allowed is True
    assert result.normalized == "https://example.com/path?q=1"
    assert result.resolved_addresses == (PUBLIC_V4, PUBLIC_V6)
    assert resolver.calls == [("example.com", 443)]


@pytest.mark.parametrize(
    "address",
    [
        "0.0.0.0",
        "10.0.0.1",
        "100.64.0.1",
        "127.0.0.1",
        "169.254.169.254",
        "172.16.0.1",
        "192.168.1.1",
        "192.0.2.1",
        "198.18.0.1",
        "198.51.100.1",
        "203.0.113.1",
        "224.0.0.1",
        "240.0.0.1",
        "::1",
        "fc00::1",
        "fe80::1",
        "::ffff:127.0.0.1",
    ],
)
def test_private_reserved_and_non_global_literals_are_blocked(address: str) -> None:
    host = f"[{address}]" if ":" in address else address
    result = URLGuard().validate(f"http://{host}/")

    assert result.allowed is False
    assert "private, reserved, or invalid" in (result.reason or "")


def test_mixed_public_and_private_dns_answers_fail_closed() -> None:
    resolver = StaticResolver({"mixed.example": [PUBLIC_V4, "127.0.0.1"]})
    result = URLGuard(resolver=resolver).validate("https://mixed.example/")

    assert result.allowed is False
    assert result.resolved_addresses == ()


@pytest.mark.parametrize("answers", [[], ["not-an-ip"], [None]])
def test_empty_or_invalid_dns_answers_fail_closed(answers: Sequence[str]) -> None:
    result = URLGuard(resolver=StaticResolver({"bad.example": answers})).validate(
        "https://bad.example/"
    )
    assert result.allowed is False


def test_dns_exception_fails_closed_without_exposing_exception() -> None:
    def broken_resolver(hostname: str, port: int) -> Sequence[str]:
        del hostname, port
        raise RuntimeError("secret resolver detail")

    result = URLGuard(resolver=broken_resolver).validate("https://example.com/")

    assert result.allowed is False
    assert result.reason == "DNS resolution failed"
    assert "secret" not in result.reason


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "https://user:password@example.com/",
        "https://example.com:99999/",
        "https://example.com\\@127.0.0.1/",
        "https://example.com/\nHost: localhost",
        "",
    ],
)
def test_malformed_or_ambiguous_urls_are_blocked(url: str) -> None:
    result = URLGuard(resolver=lambda _host, _port: [PUBLIC_V4]).validate(url)
    assert result.allowed is False


@pytest.mark.parametrize(
    "url",
    [
        "https://bit.ly/value",
        "https://BIT.LY./value",
        "https://subdomain.bit.ly/value",
    ],
)
def test_shorteners_and_their_subdomains_are_blocked(url: str) -> None:
    result = URLGuard(resolver=lambda _host, _port: [PUBLIC_V4]).validate(url)
    assert result.allowed is False


def test_relative_redirect_is_resolved_and_revalidated() -> None:
    resolver = StaticResolver({"example.com": [PUBLIC_V4]})
    result = URLGuard(resolver=resolver).validate_redirect(
        "https://example.com/old/page", "../new"
    )

    assert result.allowed is True
    assert result.stage == "redirect"
    assert result.redirect_from == "https://example.com/old/page"
    assert result.normalized == "https://example.com/new"


def test_redirect_to_private_dns_is_blocked() -> None:
    resolver = StaticResolver({"internal.example": ["127.0.0.1"]})
    result = URLGuard(resolver=resolver).validate_redirect(
        "https://public.example/", "https://internal.example/admin"
    )
    assert result.allowed is False


def test_https_downgrade_is_blocked_by_default() -> None:
    result = URLGuard(resolver=lambda _host, _port: [PUBLIC_V4]).validate_redirect(
        "https://example.com/", "http://example.com/next"
    )
    assert result.allowed is False
    assert "downgrade" in (result.reason or "").lower()


def test_redirect_chain_stops_after_first_rejection() -> None:
    resolver = StaticResolver(
        {"one.example": [PUBLIC_V4], "internal.example": ["10.0.0.1"]}
    )
    results = URLGuard(resolver=resolver).validate_redirect_chain(
        "https://origin.example/",
        ["https://one.example/", "https://internal.example/", "https://ignored.example/"],
    )
    assert [result.allowed for result in results] == [True, False]


def test_connected_peer_must_match_validated_dns_answer() -> None:
    guard = URLGuard(resolver=lambda _host, _port: [PUBLIC_V4])
    validated = guard.validate("https://example.com/")

    assert guard.validate_connected_peer(validated, PUBLIC_V4).allowed is True
    assert guard.validate_connected_peer(validated, "8.8.8.8").allowed is False
    assert guard.validate_connected_peer(validated, "127.0.0.1").allowed is False


def test_rate_limit_is_thread_safe_process_local_state() -> None:
    guard = URLGuard(rate_limit=1, resolver=lambda _host, _port: [PUBLIC_V4])
    assert guard.validate("https://example.com/one").allowed is True
    assert guard.validate("https://example.com/two").allowed is False


def test_strict_mode_raises_compatibility_exception() -> None:
    guard = URLGuard(raise_on_reject=True)
    with pytest.raises(URLValidationError):
        guard.validate("http://127.0.0.1/")


def test_explicit_empty_scheme_allowlist_denies_every_scheme() -> None:
    result = URLGuard(
        allowed_schemes=frozenset(), resolver=lambda _host, _port: [PUBLIC_V4]
    ).validate("https://example.com/")
    assert result.allowed is False


def test_invalid_connected_peer_input_fails_closed() -> None:
    result = URLGuard().validate_connected_peer(object(), PUBLIC_V4)  # type: ignore[arg-type]
    assert result.allowed is False


def test_typed_redirect_request_is_supported() -> None:
    guard = URLGuard(resolver=lambda _host, _port: [PUBLIC_V4])
    result = guard.validate_request(
        URLValidationRequest(
            url="/next", stage="redirect", source_url="https://example.com/start"
        )
    )
    assert result.allowed is True
