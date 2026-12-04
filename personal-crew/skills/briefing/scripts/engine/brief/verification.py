"""Deterministic verification for curated live-brief candidates.

Verification is deliberately conservative: a candidate must have a curated
source anchor, a safe HTTPS URL, a reachable page, and a title match. This is
source verification, not a claim that a source can never be wrong.
"""

from __future__ import annotations

import html
import ipaddress
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx

from engine.brief.fetchers.base import FetchedItem

_TOKEN_RE = re.compile(r"[a-z0-9]{3,}", re.IGNORECASE)
_NUMBER_RE = re.compile(r"(?<![a-z])\d+(?:[.,]\d+)?%?(?![a-z])", re.IGNORECASE)
_TAG_RE = re.compile(r"<[^>]+>")
_SCRIPT_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_STOPWORDS = {
    "about", "after", "amid", "and", "are", "from", "has", "into", "its",
    "that", "the", "their", "this", "with", "will", "what", "when", "where",
}
_PRIMARY_DOMAINS = {
    "ecb.europa.eu", "europa.eu", "cisa.gov", "kubernetes.io", "arxiv.org",
    "github.com", "research.google", "openai.com", "microsoft.com", "barcelona.cat",
    "ajuntament.barcelona.cat", "aerobiologia.cat",
}


@dataclass(frozen=True)
class VerificationResult:
    ok: bool
    reason: str
    status_code: int | None = None
    final_url: str | None = None
    title_match: float = 0.0
    evidence_match: float = 0.0


def _host(value: str) -> str:
    try:
        return (urlsplit(value).hostname or "").casefold().rstrip(".")
    except ValueError:
        return ""


def source_domain(value: str) -> str:
    return _host(value)


def is_primary_source(value: str) -> bool:
    host = _host(value)
    return any(host == domain or host.endswith("." + domain) for domain in _PRIMARY_DOMAINS)


def title_similarity(left: str, right: str) -> float:
    """Return Jaccard similarity over meaningful title tokens."""
    left_tokens = _tokens(left)
    right_tokens = _tokens(right)
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens | right_tokens)


def _is_public_https(value: str) -> bool:
    try:
        parsed = urlsplit(value)
        if parsed.scheme.casefold() != "https" or not parsed.hostname:
            return False
        if parsed.username is not None or parsed.password is not None:
            return False
        host = parsed.hostname
        if host.casefold() in {"localhost", "localhost.localdomain"}:
            return False
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            return True
        return not (address.is_private or address.is_loopback or address.is_link_local or address.is_reserved)
    except ValueError:
        return False


def _tokens(value: str) -> set[str]:
    return {token.casefold() for token in _TOKEN_RE.findall(value or "") if token.casefold() not in _STOPWORDS}


def title_match_score(title: str, body: str) -> float:
    """Return the fraction of meaningful title tokens found in page text."""
    title_tokens = _tokens(title)
    if not title_tokens:
        return 0.0
    body_tokens = _tokens(body)
    return len(title_tokens & body_tokens) / len(title_tokens)


def claim_evidence_score(title: str, claim_text: str, body: str) -> tuple[float, bool]:
    """Return summary-token overlap and whether all numeric claims are present."""
    title_tokens = _tokens(title)
    claim_tokens = _tokens(claim_text) - title_tokens
    body_tokens = _tokens(body)
    overlap = len(claim_tokens & body_tokens) / len(claim_tokens) if claim_tokens else 1.0
    source_numbers = {value.replace(",", ".") for value in _NUMBER_RE.findall(body or "")}
    claim_numbers = {value.replace(",", ".") for value in _NUMBER_RE.findall(claim_text or "")}
    return overlap, claim_numbers.issubset(source_numbers)


def _page_text(response: httpx.Response, limit: int = 240_000) -> str:
    body = response.content[:limit].decode(response.encoding or "utf-8", errors="ignore")
    body = _SCRIPT_RE.sub(" ", body)
    return html.unescape(_TAG_RE.sub(" ", body))


def has_curated_anchor(item: FetchedItem, trusted_domains: set[str]) -> bool:
    raw = item.raw or {}
    feed_url = raw.get("feed_url")
    if isinstance(feed_url, str) and _is_public_https(feed_url):
        return True
    anchor = raw.get("curated_anchor")
    if anchor in {"arxiv", "github", "youtube", "reddit"}:
        return True
    item_host = _host(item.source_ref)
    return bool(item_host and any(item_host == domain or item_host.endswith("." + domain) for domain in trusted_domains))


def _provider_feed_verified(item: FetchedItem) -> bool:
    """True when the item was read from its provider's own public HTTPS feed."""
    raw = item.raw or {}
    if not raw.get("feed_verified"):
        return False
    feed_url = raw.get("feed_url")
    return isinstance(feed_url, str) and _is_public_https(feed_url)


def verify_item(
    item: FetchedItem,
    *,
    trusted_domains: set[str] | None = None,
    client: httpx.Client | None = None,
) -> VerificationResult:
    """Verify one fetched item without following untrusted redirects blindly."""
    trusted = trusted_domains or set()
    if not has_curated_anchor(item, trusted):
        return VerificationResult(False, "no_curated_source_anchor")
    raw = item.raw or {}
    if (raw.get("ego_visible_page_verified") is True
            and raw.get("via") == "ego_lite_laya_visible_page"
            and _is_public_https(item.source_ref)
            and _host(item.source_ref) in {"youtube.com", "www.youtube.com"}):
        # Ego/Laya already checked the exact current browser page and source row.
        # Do not make a second direct HTTP request to YouTube.
        return VerificationResult(True, "verified_ego_visible_page")
    if _provider_feed_verified(item):
        # The item was parsed directly from the provider's own HTTPS feed, so
        # membership in that feed IS the evidence. This is deliberately weaker
        # than page verification and is labelled as such downstream.
        return VerificationResult(True, "verified_provider_feed")
    if not _is_public_https(item.source_ref):
        return VerificationResult(False, "unsafe_or_missing_https_url")

    own_client = client is None
    http = client or httpx.Client(follow_redirects=True, timeout=8.0, headers={"User-Agent": "briefings-verifier/1.0"})
    try:
        response = http.get(item.source_ref)
        final_url = str(response.url)
        if not _is_public_https(final_url):
            return VerificationResult(False, "unsafe_redirect", response.status_code, final_url)
        if response.status_code < 200 or response.status_code >= 400:
            return VerificationResult(False, f"http_status:{response.status_code}", response.status_code, final_url)
        content_type = response.headers.get("content-type", "").casefold()
        if content_type and not any(kind in content_type for kind in ("text/html", "application/xhtml", "application/xml", "text/xml", "application/json")):
            return VerificationResult(False, "unsupported_content_type", response.status_code, final_url)
        body = _page_text(response)
        title_match = title_match_score(item.title, body)
        if title_match < 0.5:
            return VerificationResult(False, "source_title_mismatch", response.status_code, final_url, title_match)
        evidence_match, numbers_present = claim_evidence_score(item.title, item.text, body)
        if not numbers_present:
            return VerificationResult(False, "claim_number_not_in_source", response.status_code, final_url, title_match, evidence_match)
        if len(_tokens(item.text) - _tokens(item.title)) >= 3 and evidence_match < 0.2:
            return VerificationResult(False, "claim_evidence_mismatch", response.status_code, final_url, title_match, evidence_match)
        return VerificationResult(True, "verified_source_page", response.status_code, final_url, title_match, evidence_match)
    except (httpx.HTTPError, UnicodeError, ValueError) as exc:
        return VerificationResult(False, f"fetch_failed:{type(exc).__name__}")
    finally:
        if own_client:
            http.close()


def trusted_domains_from_feed_urls(feed_urls: list[str]) -> set[str]:
    domains: set[str] = set()
    for url in feed_urls:
        host = _host(url)
        if host:
            domains.add(host)
    domains.update({"arxiv.org", "github.com"})
    return domains
