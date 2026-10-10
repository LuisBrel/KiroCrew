"""Fail-closed URL validation for HTTP clients.

``URLGuard`` validates URL syntax, DNS answers, redirect targets, and connected
peer addresses.  Callers should validate every redirect and either pin the
returned addresses or revalidate the connected peer to close DNS-rebinding
time-of-check/time-of-use gaps.
"""

from __future__ import annotations

import ipaddress
import socket
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import ClassVar, Literal
from urllib.parse import ParseResult, urljoin, urlparse

Resolver = Callable[[str, int], Sequence[str]]
ValidationStage = Literal["initial", "redirect", "connected_peer"]

_SHORTENER_DOMAINS: frozenset[str] = frozenset(
    {
        "bit.ly",
        "tinyurl.com",
        "goo.gl",
        "ow.ly",
        "is.gd",
        "buff.ly",
        "t.co",
        "tiny.cc",
        "lnkd.in",
        "db.tt",
        "qr.ae",
        "cur.lv",
        "bc.vc",
        "adf.ly",
        "j.mp",
        "tr.im",
        "short.link",
        "cutt.ly",
        "v.gd",
        "shorte.st",
        "x.co",
        "yourls.org",
        "prettylink.com",
        "kutt.it",
        "rebrand.ly",
        "snip.ly",
        "shorturl.at",
    }
)
_ALLOWED_SCHEMES: frozenset[str] = frozenset({"http", "https"})
_MAX_URL_LENGTH = 8_192


@dataclass(frozen=True, slots=True)
class URLValidationRequest:
    """Typed input for initial or redirect URL validation.

    ``source_url`` is required for redirect validation.  Relative redirect
    locations are resolved against it before any network-related checks.
    """

    url: str
    stage: ValidationStage = "initial"
    source_url: str | None = None


@dataclass
class URLValidationResult:
    """Result of URL or peer validation.

    ``resolved_addresses`` contains the exact public addresses observed during
    validation.  HTTP clients should connect only to those addresses or call
    :meth:`URLGuard.validate_connected_peer` after connecting.
    """

    allowed: bool
    url: str
    normalized: str | None = None
    reason: str | None = None
    resolved_addresses: tuple[str, ...] = field(default_factory=tuple)
    stage: ValidationStage = "initial"
    redirect_from: str | None = None


class URLValidationError(ValueError):
    """Raised when strict mode rejects a URL."""


def _system_resolver(hostname: str, port: int) -> tuple[str, ...]:
    """Resolve *hostname* for TCP without leaking resolver implementation details."""
    answers = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    addresses = {answer[4][0].split("%", 1)[0] for answer in answers}
    return tuple(sorted(addresses))


def _parse_ip(value: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    if not isinstance(value, str):
        return None
    try:
        return ipaddress.ip_address(value.split("%", 1)[0])
    except ValueError:
        return None


def _is_public_address(value: str) -> bool:
    """Return whether *value* is a globally routable unicast IP address."""
    address = _parse_ip(value)
    return bool(
        address is not None
        and address.is_global
        and not address.is_private
        and not address.is_loopback
        and not address.is_link_local
        and not address.is_multicast
        and not address.is_reserved
        and not address.is_unspecified
    )


class URLGuard:
    """Validate and rate-limit URLs before agent fetches.

    DNS failures and ambiguous answers fail closed.  A hostname is accepted
    only when every returned address is globally routable.  ``resolver`` is
    injectable to support deterministic tests and application-owned DNS.
    """

    _domain_hits: ClassVar[dict[str, list[float]]] = {}
    _rate_lock: ClassVar[threading.Lock] = threading.Lock()

    def __init__(
        self,
        rate_limit: int = 10,
        rate_window_seconds: float = 60.0,
        extra_blocked_domains: frozenset[str] | None = None,
        allowed_schemes: frozenset[str] | None = None,
        raise_on_reject: bool = False,
        resolver: Resolver | None = None,
        allow_https_downgrade: bool = False,
    ) -> None:
        if rate_limit < 0:
            raise ValueError("rate_limit must be non-negative")
        if rate_window_seconds <= 0:
            raise ValueError("rate_window_seconds must be positive")

        self.rate_limit = rate_limit
        self.rate_window_seconds = rate_window_seconds
        self.raise_on_reject = raise_on_reject
        self.allow_https_downgrade = allow_https_downgrade
        self._resolver = resolver or _system_resolver

        self._blocked_domains = _SHORTENER_DOMAINS
        if extra_blocked_domains:
            self._blocked_domains |= frozenset(
                self._canonical_domain(domain) for domain in extra_blocked_domains
            )
        self._allowed_schemes = (
            allowed_schemes if allowed_schemes is not None else _ALLOWED_SCHEMES
        )

    def validate(self, url: str) -> URLValidationResult:
        """Validate an initial URL, including all current DNS answers."""
        return self.validate_request(URLValidationRequest(url=url))

    def validate_request(self, request: URLValidationRequest) -> URLValidationResult:
        """Validate a typed request and fail closed on malformed input."""
        if not isinstance(request, URLValidationRequest):
            return self._reject("", "Expected URLValidationRequest", stage="initial")
        if request.stage == "connected_peer":
            return self._reject(
                request.url,
                "Use validate_connected_peer() for connected-peer validation",
                stage=request.stage,
            )
        if request.stage == "redirect":
            if not request.source_url or not request.url:
                return self._reject(
                    request.url,
                    "Redirect validation requires source_url and a non-empty location",
                    stage="redirect",
                    redirect_from=request.source_url,
                )
            target_url = urljoin(request.source_url, request.url)
            downgrade_reason = self._https_downgrade_reason(request.source_url, target_url)
            if downgrade_reason:
                return self._reject(
                    target_url,
                    downgrade_reason,
                    stage="redirect",
                    redirect_from=request.source_url,
                )
            return self._validate_url(
                target_url,
                stage="redirect",
                redirect_from=request.source_url,
            )
        if request.stage != "initial":
            return self._reject(request.url, "Unknown validation stage", stage="initial")
        return self._validate_url(request.url, stage="initial")

    def validate_redirect(self, source_url: str, location: str) -> URLValidationResult:
        """Resolve and independently validate one HTTP redirect target."""
        return self.validate_request(
            URLValidationRequest(url=location, stage="redirect", source_url=source_url)
        )

    def validate_redirect_chain(
        self,
        source_url: str,
        locations: Sequence[str],
    ) -> tuple[URLValidationResult, ...]:
        """Validate redirect locations in order, stopping at the first rejection."""
        results: list[URLValidationResult] = []
        current = source_url
        for location in locations:
            result = self.validate_redirect(current, location)
            results.append(result)
            if not result.allowed or result.normalized is None:
                break
            current = result.normalized
        return tuple(results)

    def validate_connected_peer(
        self,
        validated: URLValidationResult,
        peer_ip: str,
    ) -> URLValidationResult:
        """Verify the actual connected peer against a prior validation result.

        This is the final check for clients that cannot pin DNS results.  The
        peer must be globally routable and one of ``resolved_addresses``.
        """
        if not isinstance(validated, URLValidationResult):
            return self._reject(
                "",
                "Peer validation requires URLValidationResult",
                stage="connected_peer",
            )
        url = validated.normalized or validated.url
        if not validated.allowed or not validated.resolved_addresses:
            return self._reject(
                url,
                "Peer validation requires a successful DNS-backed URL result",
                stage="connected_peer",
            )
        parsed_peer = _parse_ip(peer_ip)
        if parsed_peer is None or not _is_public_address(str(parsed_peer)):
            return self._reject(
                url,
                "Connected peer is not a globally routable address",
                stage="connected_peer",
            )
        expected = {_parse_ip(address) for address in validated.resolved_addresses}
        if parsed_peer not in expected:
            return self._reject(
                url,
                "Connected peer did not match the validated DNS answers",
                stage="connected_peer",
            )
        return URLValidationResult(
            allowed=True,
            url=url,
            normalized=validated.normalized,
            resolved_addresses=(str(parsed_peer),),
            stage="connected_peer",
        )

    def is_allowed(self, url: str) -> bool:
        """Return whether an initial URL passes validation."""
        return self.validate(url).allowed

    @classmethod
    def reset_rate_limits(cls) -> None:
        """Clear process-local limiter state, primarily for controlled tests."""
        with cls._rate_lock:
            cls._domain_hits.clear()

    def _validate_url(
        self,
        url: str,
        *,
        stage: ValidationStage,
        redirect_from: str | None = None,
    ) -> URLValidationResult:
        if not isinstance(url, str):
            return self._reject(
                "", "URL must be a string", stage=stage, redirect_from=redirect_from
            )
        if not url or len(url) > _MAX_URL_LENGTH:
            return self._reject(
                url,
                "URL is empty or exceeds the maximum length",
                stage=stage,
                redirect_from=redirect_from,
            )
        if any(character in url for character in ("\x00", "\r", "\n", "\t")):
            return self._reject(
                url,
                "URL contains control characters",
                stage=stage,
                redirect_from=redirect_from,
            )

        try:
            parsed = urlparse(url)
            scheme = (parsed.scheme or "").lower()
            hostname = self._canonical_domain(parsed.hostname or "")
            port = parsed.port
        except (UnicodeError, ValueError):
            return self._reject(
                url, "Malformed URL", stage=stage, redirect_from=redirect_from
            )

        if scheme not in self._allowed_schemes:
            return self._reject(
                url,
                f"Scheme {scheme!r} not allowed (allowed: {sorted(self._allowed_schemes)})",
                stage=stage,
                redirect_from=redirect_from,
            )
        if not hostname:
            return self._reject(
                url, "No hostname in URL", stage=stage, redirect_from=redirect_from
            )
        if parsed.username is not None or parsed.password is not None:
            return self._reject(
                url,
                "User information in URLs is not allowed",
                stage=stage,
                redirect_from=redirect_from,
            )
        if "\\" in parsed.netloc or "%" in hostname:
            return self._reject(
                url,
                "Ambiguous hostname encoding is not allowed",
                stage=stage,
                redirect_from=redirect_from,
            )
        if self._domain_is_blocked(hostname):
            return self._reject(
                url,
                f"Domain {hostname!r} is blocked (shortener / deny-list)",
                stage=stage,
                redirect_from=redirect_from,
            )

        effective_port = port or (443 if scheme == "https" else 80)
        literal = _parse_ip(hostname)
        if literal is not None:
            addresses = (str(literal),)
        else:
            try:
                addresses = tuple(dict.fromkeys(self._resolver(hostname, effective_port)))
            except Exception:
                return self._reject(
                    url,
                    "DNS resolution failed",
                    stage=stage,
                    redirect_from=redirect_from,
                )

        if not addresses:
            return self._reject(
                url,
                "DNS resolution returned no addresses",
                stage=stage,
                redirect_from=redirect_from,
            )
        invalid_answers = [address for address in addresses if not _is_public_address(address)]
        if invalid_answers:
            return self._reject(
                url,
                "Hostname resolved to a private, reserved, or invalid address",
                stage=stage,
                redirect_from=redirect_from,
            )

        if self.rate_limit > 0 and not self._check_rate(hostname):
            return self._reject(
                url,
                f"Rate limit exceeded for {hostname!r} "
                f"({self.rate_limit} req / {self.rate_window_seconds}s)",
                stage=stage,
                redirect_from=redirect_from,
            )

        normalized = self._normalize(parsed, scheme, hostname, port)
        return URLValidationResult(
            allowed=True,
            url=url,
            normalized=normalized,
            resolved_addresses=tuple(str(_parse_ip(address)) for address in addresses),
            stage=stage,
            redirect_from=redirect_from,
        )

    def _reject(
        self,
        url: str,
        reason: str,
        *,
        stage: ValidationStage,
        redirect_from: str | None = None,
    ) -> URLValidationResult:
        if self.raise_on_reject:
            raise URLValidationError(f"{reason}: {url!r}")
        return URLValidationResult(
            allowed=False,
            url=url,
            reason=reason,
            stage=stage,
            redirect_from=redirect_from,
        )

    def _check_rate(self, hostname: str) -> bool:
        now = time.monotonic()
        window_start = now - self.rate_window_seconds
        with URLGuard._rate_lock:
            hits = [
                hit for hit in URLGuard._domain_hits.get(hostname, []) if hit > window_start
            ]
            if len(hits) >= self.rate_limit:
                URLGuard._domain_hits[hostname] = hits
                return False
            hits.append(now)
            URLGuard._domain_hits[hostname] = hits
        return True

    def _domain_is_blocked(self, hostname: str) -> bool:
        return hostname in self._blocked_domains or any(
            hostname.endswith("." + blocked) for blocked in self._blocked_domains
        )

    def _https_downgrade_reason(self, source_url: str, target_url: str) -> str | None:
        try:
            source_scheme = urlparse(source_url).scheme.lower()
            target_scheme = urlparse(target_url).scheme.lower()
        except (AttributeError, ValueError):
            return "Malformed redirect source or target"
        if (
            source_scheme == "https"
            and target_scheme == "http"
            and not self.allow_https_downgrade
        ):
            return "HTTPS-to-HTTP redirect downgrade is not allowed"
        return None

    @staticmethod
    def _canonical_domain(domain: str) -> str:
        return domain.rstrip(".").encode("idna").decode("ascii").lower()

    @staticmethod
    def _normalize(
        parsed: ParseResult,
        scheme: str,
        hostname: str,
        port: int | None,
    ) -> str:
        host = f"[{hostname}]" if ":" in hostname else hostname
        is_default_port = (scheme == "http" and port == 80) or (
            scheme == "https" and port == 443
        )
        netloc = host if port is None or is_default_port else f"{host}:{port}"
        path = parsed.path or "/"
        query = f"?{parsed.query}" if parsed.query else ""
        return f"{scheme}://{netloc}{path}{query}"
