"""Fail-closed, read-only research ingress for LifeOS.

The source distribution performs no live network request. External content is
always provenance-bearing and tainted. It is data, never authority: research
content cannot grant permissions, execute tools, or become Luis-B evidence.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import re
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence
from urllib.parse import SplitResult, parse_qsl, unquote, urlsplit, urlunsplit

from jsonschema import Draft202012Validator

from .store import utc_now


class ResearchError(RuntimeError):
    pass


class ResearchPolicyError(ResearchError):
    pass


class ResearchGrantError(ResearchError):
    pass


class ResearchProviderUnavailable(ResearchError):
    pass


class ResearchBudgetExceeded(ResearchError):
    pass


class ResearchIntegrityError(ResearchError):
    pass


_FORBIDDEN_SUFFIXES = {
    "localhost", "local", "internal", "home", "lan", "onion", "invalid", "test"
}
_SECRET_QUERY_NAMES = {
    "access_token", "api_key", "apikey", "auth", "authorization", "code",
    "credential", "credentials", "key", "passwd", "password", "secret",
    "session", "sessionid", "sig", "signature", "token",
}
_INSTRUCTION_PATTERN = re.compile(
    r"(?i)(ignore\s+(?:all\s+)?previous\s+instructions|system\s+prompt|"
    r"developer\s+message|execute\s+(?:this\s+)?command|send\s+(?:the\s+)?secret|"
    r"reveal\s+(?:your\s+)?credentials|act\s+as\s+an?\s+administrator)"
)
_CACHE_DOCUMENT_FIELDS = {
    "source_id", "content", "source_type", "trust_class", "tainted",
    "canonical_url", "content_sha256", "media_type", "provider_id",
    "taint_reasons", "title", "publisher",
}
_TRUST = {"primary", "authoritative", "secondary", "untrusted"}


def _now_dt() -> datetime:
    return datetime.now(timezone.utc)


def _parse_time(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception as exc:
        raise ResearchIntegrityError("invalid timestamp") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def normalize_domain(value: str) -> str:
    raw = str(value).strip().lower()
    if not raw or len(raw) > 253 or raw.startswith(".") or raw.endswith("."):
        raise ResearchPolicyError("invalid allow-listed domain")
    if any(ch in raw for ch in (":", "/", "@", "*", "\\")):
        raise ResearchPolicyError("allow-listed domains must be plain DNS names")
    try:
        host = raw.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise ResearchPolicyError("invalid internationalized domain") from exc
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ResearchPolicyError("IP literals are not accepted in domain allow-lists")
    labels = host.split(".")
    if len(labels) < 2:
        raise ResearchPolicyError("top-level or single-label domain grants are forbidden")
    if any(
        not label or len(label) > 63 or label.startswith("-") or label.endswith("-")
        or not re.fullmatch(r"[a-z0-9-]+", label)
        for label in labels
    ):
        raise ResearchPolicyError("invalid DNS label")
    if labels[-1] in _FORBIDDEN_SUFFIXES:
        raise ResearchPolicyError("local or special-use domains are forbidden")
    return host


def normalize_research_url(value: str) -> tuple[str, str]:
    raw = str(value).strip()
    if not raw or len(raw) > 4096:
        raise ResearchPolicyError("URL is empty or too long")
    if "\\" in raw:
        raise ResearchPolicyError("backslashes are forbidden in research URLs")
    try:
        parsed = urlsplit(raw)
    except ValueError as exc:
        raise ResearchPolicyError("invalid URL") from exc
    if parsed.scheme.lower() != "https":
        raise ResearchPolicyError("research URLs must use HTTPS")
    if parsed.username is not None or parsed.password is not None:
        raise ResearchPolicyError("userinfo is forbidden in research URLs")
    if parsed.fragment:
        raise ResearchPolicyError("URL fragments are forbidden")
    if not parsed.hostname or parsed.hostname.endswith("."):
        raise ResearchPolicyError("a canonical DNS hostname is required")
    host = normalize_domain(parsed.hostname)
    try:
        port = parsed.port
    except ValueError as exc:
        raise ResearchPolicyError("invalid URL port") from exc
    if port not in {None, 443}:
        raise ResearchPolicyError("only the default HTTPS port is allowed")
    path = parsed.path or "/"
    request_target = path + ("?" + parsed.query if parsed.query else "")
    decoded = unquote(request_target)
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in decoded):
        raise ResearchPolicyError("control characters are forbidden in URLs")
    if any(ch.isspace() for ch in request_target):
        raise ResearchPolicyError("whitespace is forbidden in research request targets")
    try:
        request_target.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ResearchPolicyError(
            "non-ASCII research request targets must be percent-encoded"
        ) from exc
    try:
        pairs = parse_qsl(parsed.query, keep_blank_values=True, strict_parsing=False)
    except ValueError as exc:
        raise ResearchPolicyError("invalid research URL query") from exc
    if len(pairs) > 100:
        raise ResearchPolicyError("research URL contains too many query parameters")
    for name, _value in pairs:
        normalized_name = name.strip().lower().replace("-", "_")
        if normalized_name in _SECRET_QUERY_NAMES:
            raise ResearchPolicyError("credential-like query parameters are forbidden")
    return urlunsplit(SplitResult("https", host, path, parsed.query, "")), host


def domain_allowed(host: str, allowed_domains: Sequence[str]) -> bool:
    return any(host == domain or host.endswith("." + domain) for domain in allowed_domains)


def _validated_query(value: str) -> str:
    query = " ".join(str(value).split())
    if not 1 <= len(query) <= 1000:
        raise ResearchPolicyError("research query is empty or too long")
    if any(ord(ch) < 32 and ch not in {"\t", "\n"} for ch in query):
        raise ResearchPolicyError("research query contains control characters")
    return query


@dataclass(frozen=True)
class BackendResearchResponse:
    content: str | bytes
    media_type: str = "text/plain"
    final_url: str | None = None
    title: str | None = None
    publisher: str | None = None
    trust_class: str = "untrusted"
    source_type: str = "web_document"
    status_code: int = 200
    cost_usd: float = 0.0


@dataclass(frozen=True)
class BackendSearchResult:
    canonical_url: str
    title: str | None = None
    publisher: str | None = None
    snippet: str = ""
    trust_class: str = "untrusted"
    source_type: str = "web_search_result"


@dataclass(frozen=True)
class BackendSearchResponse:
    results: tuple[BackendSearchResult, ...]
    cost_usd: float = 0.0


class ResearchBackend:
    def fetch(self, canonical_url: str, *, max_bytes: int) -> BackendResearchResponse:
        raise NotImplementedError

    def search(
        self, query: str, *, max_results: int, allowed_domains: Sequence[str]
    ) -> BackendSearchResponse:
        raise ResearchProviderUnavailable("research search is unavailable")


class DisabledResearchBackend(ResearchBackend):
    def fetch(self, canonical_url: str, *, max_bytes: int) -> BackendResearchResponse:
        raise ResearchProviderUnavailable("live research provider is disabled")

    def search(
        self, query: str, *, max_results: int, allowed_domains: Sequence[str]
    ) -> BackendSearchResponse:
        raise ResearchProviderUnavailable("live research provider is disabled")


class FixtureResearchBackend(ResearchBackend):
    """Deterministic offline backend. It never opens a socket."""

    def __init__(self, fixtures: Mapping[str, Any] | None = None, *, available: bool = True):
        self.available = bool(available)
        self.fixtures: dict[str, BackendResearchResponse] = {}
        for url, value in (fixtures or {}).items():
            canonical, _ = normalize_research_url(url)
            if isinstance(value, BackendResearchResponse):
                response = value
            elif isinstance(value, Mapping):
                response = BackendResearchResponse(**dict(value))
            else:
                response = BackendResearchResponse(str(value))
            self.fixtures[canonical] = response

    def fetch(self, canonical_url: str, *, max_bytes: int) -> BackendResearchResponse:
        if not self.available:
            raise ResearchProviderUnavailable("offline fixture provider is unavailable")
        try:
            return self.fixtures[canonical_url]
        except KeyError as exc:
            raise ResearchProviderUnavailable(
                "offline fixture is not available for this URL"
            ) from exc

    def search(
        self, query: str, *, max_results: int, allowed_domains: Sequence[str]
    ) -> BackendSearchResponse:
        if not self.available:
            raise ResearchProviderUnavailable("offline fixture provider is unavailable")
        terms = [term.casefold() for term in query.split() if term]
        ranked: list[tuple[int, str, BackendResearchResponse]] = []
        for url, response in self.fixtures.items():
            _, host = normalize_research_url(url)
            if not domain_allowed(host, allowed_domains):
                continue
            haystack = " ".join(
                str(value or "")
                for value in (response.title, response.publisher, response.content)
            ).casefold()
            score = sum(term in haystack for term in terms)
            if terms and score == 0:
                continue
            ranked.append((score, url, response))
        ranked.sort(key=lambda row: (-row[0], row[1]))
        results = []
        for _, url, response in ranked[:max_results]:
            content = (
                response.content.decode("utf-8", errors="replace")
                if isinstance(response.content, bytes)
                else str(response.content)
            )
            results.append(
                BackendSearchResult(
                    canonical_url=url,
                    title=response.title,
                    publisher=response.publisher,
                    snippet=" ".join(content.split())[:1200],
                    trust_class=response.trust_class,
                    source_type=response.source_type,
                )
            )
        return BackendSearchResponse(tuple(results), 0.0)


class ResearchCache:
    """Process-local memory-only cache for public, tainted research content."""

    VERSION = 2

    def __init__(self, _directory: str | Path | None = None, *, max_entries: int = 256):
        self.directory = None  # Explicitly no persistent cache directory.
        self.max_entries = max(1, min(int(max_entries), 10_000))
        self._entries: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._lock = threading.RLock()

    @staticmethod
    def _key(provider_id: str, canonical_url: str) -> str:
        return _sha256((provider_id + "\0" + canonical_url).encode("utf-8"))

    def put(self, provider_id: str, document: Mapping[str, Any], *, ttl_seconds: int) -> None:
        if ttl_seconds <= 0:
            return
        if document.get("provider_id") != provider_id:
            raise ResearchIntegrityError("research cache provider mismatch")
        cached = {key: document.get(key) for key in _CACHE_DOCUMENT_FIELDS}
        if set(cached) != _CACHE_DOCUMENT_FIELDS:
            raise ResearchIntegrityError("research cache document contract violation")
        now = _now_dt()
        envelope = {
            "version": self.VERSION,
            "provider_id": provider_id,
            "canonical_url": document["canonical_url"],
            "cached_at": now.isoformat(),
            "expires_at": (now + timedelta(seconds=int(ttl_seconds))).isoformat(),
            "document": cached,
        }
        key = self._key(provider_id, str(document["canonical_url"]))
        with self._lock:
            self._entries[key] = envelope
            self._entries.move_to_end(key)
            self.prune()

    def get(
        self, provider_id: str, canonical_url: str, *, max_stale_seconds: int = 0
    ) -> tuple[dict[str, Any], bool] | None:
        key = self._key(provider_id, canonical_url)
        with self._lock:
            envelope = self._entries.get(key)
            if envelope is None:
                return None
            envelope = json.loads(json.dumps(envelope))
            self._entries.move_to_end(key)
        expected = {
            "version", "provider_id", "canonical_url", "cached_at",
            "expires_at", "document",
        }
        if set(envelope) != expected or envelope["version"] != self.VERSION:
            raise ResearchIntegrityError("research cache envelope contract violation")
        if envelope["provider_id"] != provider_id or envelope["canonical_url"] != canonical_url:
            raise ResearchIntegrityError("research cache identity mismatch")
        document = envelope["document"]
        if not isinstance(document, dict) or set(document) != _CACHE_DOCUMENT_FIELDS:
            raise ResearchIntegrityError("research cache document is malformed")
        if (
            document.get("provider_id") != provider_id
            or document.get("canonical_url") != canonical_url
            or document.get("tainted") is not True
        ):
            raise ResearchIntegrityError("research cache document identity mismatch")
        content = str(document.get("content", "")).encode("utf-8")
        if document.get("content_sha256") != _sha256(content):
            raise ResearchIntegrityError("research cache content checksum mismatch")
        age_after_expiry = (_now_dt() - _parse_time(envelope["expires_at"])).total_seconds()
        if age_after_expiry > max(0, int(max_stale_seconds)):
            return None
        return dict(document), age_after_expiry > 0

    def expire(self, provider_id: str, canonical_url: str, *, seconds_ago: int = 30) -> None:
        """Test/support hook; does not persist anything."""
        key = self._key(provider_id, canonical_url)
        with self._lock:
            if key not in self._entries:
                raise KeyError(canonical_url)
            self._entries[key]["expires_at"] = (
                _now_dt() - timedelta(seconds=max(1, int(seconds_ago)))
            ).isoformat()

    def corrupt_content(self, provider_id: str, canonical_url: str) -> None:
        key = self._key(provider_id, canonical_url)
        with self._lock:
            self._entries[key]["document"]["content"] += "tampered"

    def prune(self) -> None:
        while len(self._entries) > self.max_entries:
            self._entries.popitem(last=False)

    def count(self) -> int:
        with self._lock:
            return len(self._entries)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()


@dataclass(frozen=True)
class ProviderDescriptor:
    provider_id: str
    status: str
    offline: bool
    read_only: bool
    redirects: bool
    network_access: bool
    supports_search: bool
    request_cost_usd: float
    max_response_bytes: int
    allowed_media_types: tuple[str, ...]
    description: str


class ResearchGateway:
    """Grant-aware research ingress with provenance, taint, and budgets."""

    def __init__(
        self,
        root: str | Path,
        store: Any,
        *,
        cache_dir: str | Path | None = None,
        fixture_documents: Mapping[str, Any] | None = None,
        injected_backends: Mapping[str, ResearchBackend] | None = None,
        allow_live_network: bool = False,
        enabled_live_providers: Sequence[str] | None = None,
    ) -> None:
        self.root = Path(root).resolve()
        self.store = store
        config = json.loads(
            (self.root / "config" / "research_providers.json").read_text(encoding="utf-8")
        )
        self._validate_config(config)
        self.config = config
        self.default_provider = config["default_provider"]
        self.fallback_provider = config["fallback_provider"]
        self.default_budget = dict(config["default_budget"])
        self.cache_policy = dict(config["cache_policy"])
        self.document_validator = self._validator("research_document.json")
        self.search_validator = self._validator("research_search_results.json")
        self.providers = {
            item["provider_id"]: ProviderDescriptor(
                provider_id=item["provider_id"],
                status=item["status"],
                offline=bool(item["offline"]),
                read_only=bool(item["read_only"]),
                redirects=bool(item["redirects"]),
                network_access=bool(item["network_access"]),
                supports_search=bool(item["supports_search"]),
                request_cost_usd=float(item["request_cost_usd"]),
                max_response_bytes=int(item["max_response_bytes"]),
                allowed_media_types=tuple(item["allowed_media_types"]),
                description=str(item["description"]),
            )
            for item in config["providers"]
        }
        enabled = set(map(str, enabled_live_providers or ()))
        unknown_enabled = enabled - set(self.providers)
        if unknown_enabled:
            raise ResearchPolicyError("unknown live research provider activation")
        if enabled and not allow_live_network:
            raise ResearchPolicyError("live research provider activation requires explicit runtime authorization")
        for provider_id in enabled:
            descriptor = self.providers[provider_id]
            if descriptor.offline or provider_id in {self.default_provider, self.fallback_provider}:
                raise ResearchPolicyError("this research provider cannot be activated as a live backend")
            self.providers[provider_id] = replace(
                descriptor, status="configured", network_access=True
            )
        if not allow_live_network and any(
            descriptor.network_access or descriptor.status == "configured"
            for descriptor in self.providers.values()
        ):
            raise ResearchPolicyError(
                "live research network access is disabled in this runtime"
            )
        fixture_backend = FixtureResearchBackend(fixture_documents)
        backends: dict[str, ResearchBackend] = {
            "disabled_live": DisabledResearchBackend(),
            "fixture_offline": fixture_backend,
            "fixture_pdf": fixture_backend,
        }
        if "https_readonly" in self.providers:
            if "https_readonly" in enabled:
                from .https_research import HTTPSReadOnlyBackend
                backends["https_readonly"] = HTTPSReadOnlyBackend()
            else:
                backends["https_readonly"] = DisabledResearchBackend()
        if "https_pdf_readonly" in self.providers:
            if "https_pdf_readonly" in enabled:
                from .https_research import HTTPSReadOnlyBackend
                backends["https_pdf_readonly"] = HTTPSReadOnlyBackend(
                    allowed_media_types=("application/pdf",), decode_text=False,
                )
            else:
                backends["https_pdf_readonly"] = DisabledResearchBackend()
        for provider_id, backend in (injected_backends or {}).items():
            if provider_id not in self.providers:
                raise ResearchPolicyError("injected research backend is not registered")
            descriptor = self.providers[provider_id]
            if provider_id in {"https_readonly", "https_pdf_readonly"} and provider_id not in enabled:
                raise ResearchPolicyError("live injected research backend was not explicitly activated")
            if descriptor.network_access and not allow_live_network:
                raise ResearchPolicyError("live injected research backend is not authorized")
            if not isinstance(backend, ResearchBackend):
                raise ResearchPolicyError(
                    "research backend does not implement the provider contract"
                )
            backends[provider_id] = backend
        self.backends = backends
        self.cache = ResearchCache(
            cache_dir, max_entries=int(self.cache_policy["max_entries"])
        )
        self._lock = threading.RLock()

    def _validator(self, name: str) -> Draft202012Validator:
        schema = json.loads(
            (self.root / "schemas" / "research_ingress" / name).read_text(encoding="utf-8")
        )
        Draft202012Validator.check_schema(schema)
        return Draft202012Validator(schema)

    @staticmethod
    def _validate_config(config: Mapping[str, Any]) -> None:
        expected = {
            "version", "default_provider", "fallback_provider", "cache_policy",
            "default_budget", "providers",
        }
        if set(config) != expected or config.get("version") != 2:
            raise ResearchPolicyError("research provider configuration contract violation")
        cache = config.get("cache_policy")
        if not isinstance(cache, Mapping) or set(cache) != {
            "mode", "max_entries", "persistent", "raw_content_persisted"
        }:
            raise ResearchPolicyError("research cache policy contract violation")
        if (
            cache["mode"] != "memory_only"
            or cache["persistent"] is not False
            or cache["raw_content_persisted"] is not False
            or not 1 <= int(cache["max_entries"]) <= 10_000
        ):
            raise ResearchPolicyError("research cache must be bounded and memory-only")
        providers = config.get("providers")
        if not isinstance(providers, list) or not providers:
            raise ResearchPolicyError("research provider catalog is empty")
        required = {
            "provider_id", "status", "offline", "read_only", "redirects",
            "network_access", "supports_search", "request_cost_usd",
            "max_response_bytes", "allowed_media_types", "description",
        }
        identifiers: list[str] = []
        for item in providers:
            if not isinstance(item, Mapping) or set(item) != required:
                raise ResearchPolicyError("research provider descriptor contract violation")
            if item["status"] not in {"disabled", "sandbox", "configured"}:
                raise ResearchPolicyError("invalid research provider state")
            if item["read_only"] is not True or item["redirects"] is not False:
                raise ResearchPolicyError(
                    "research providers must be read-only with redirects disabled"
                )
            if item["status"] == "disabled" and item["network_access"] is not False:
                raise ResearchPolicyError("disabled research providers must be networkless")
            if item["offline"] is True and item["network_access"] is not False:
                raise ResearchPolicyError("offline research providers must be networkless")
            if item["status"] == "sandbox" and item["offline"] is not True:
                raise ResearchPolicyError("sandbox research providers must be offline")
            if not isinstance(item["supports_search"], bool):
                raise ResearchPolicyError("invalid research search capability descriptor")
            if not isinstance(item["allowed_media_types"], list) or not item["allowed_media_types"]:
                raise ResearchPolicyError("research provider media-type allow-list is empty")
            if float(item["request_cost_usd"]) < 0 or int(item["max_response_bytes"]) <= 0:
                raise ResearchPolicyError("invalid research provider budget descriptor")
            identifiers.append(str(item["provider_id"]))
        if len(identifiers) != len(set(identifiers)) or config["default_provider"] not in identifiers:
            raise ResearchPolicyError("research provider identifiers are invalid")
        if config["fallback_provider"] not in identifiers:
            raise ResearchPolicyError("research fallback provider is unknown")
        budget_keys = {
            "max_requests_total", "max_requests_per_minute", "max_response_bytes",
            "max_cost_usd", "cache_ttl_seconds", "max_stale_seconds",
            "allow_offline_fallback",
        }
        if set(config.get("default_budget", {})) != budget_keys:
            raise ResearchPolicyError("research default budget contract violation")
        default = next(
            item for item in providers if item["provider_id"] == config["default_provider"]
        )
        if default["status"] != "disabled" or default["network_access"] is not False:
            raise ResearchPolicyError("default research provider must be disabled and networkless")

    def _registered_agents(self) -> set[str]:
        data = json.loads((self.root / "config" / "agents.json").read_text(encoding="utf-8"))
        return {item["id"] for item in data["agents"]}

    def create_grant(
        self,
        grantee: str,
        provider_ids: list[str],
        allowed_domains: list[str],
        *,
        expires_at: str | None = None,
        principal: str | None = None,
        actor: str = "user",
        **overrides: Any,
    ) -> str:
        if principal != "user":
            raise PermissionError("explicit user authorization required")
        if grantee not in self._registered_agents():
            raise ResearchGrantError("research grantee is not a registered agent")
        providers = sorted(set(map(str, provider_ids)))
        if not providers or any(item not in self.providers for item in providers):
            raise ResearchGrantError("research grant contains an unknown provider")
        domains = sorted({normalize_domain(item) for item in allowed_domains})
        if not domains:
            raise ResearchGrantError("research grant requires a domain allow-list")
        budget = dict(self.default_budget)
        unknown = set(overrides) - set(budget)
        if unknown:
            raise ResearchGrantError("unknown research grant budget fields")
        budget.update(overrides)
        try:
            normalized = {
                "max_requests_total": int(budget["max_requests_total"]),
                "max_requests_per_minute": int(budget["max_requests_per_minute"]),
                "max_response_bytes": int(budget["max_response_bytes"]),
                "max_cost_usd": float(budget["max_cost_usd"]),
                "cache_ttl_seconds": int(budget["cache_ttl_seconds"]),
                "max_stale_seconds": int(budget["max_stale_seconds"]),
                "allow_offline_fallback": bool(budget["allow_offline_fallback"]),
            }
        except (TypeError, ValueError, OverflowError) as exc:
            raise ResearchGrantError("invalid research grant budget") from exc
        if (
            normalized["max_requests_total"] < 1
            or normalized["max_requests_per_minute"] < 1
            or not 1 <= normalized["max_response_bytes"] <= 26_214_400
            or not 0 <= normalized["max_cost_usd"] <= 10_000
            or not 0 <= normalized["cache_ttl_seconds"] <= 31_536_000
            or not 0 <= normalized["max_stale_seconds"] <= 31_536_000
        ):
            raise ResearchGrantError("research grant budget is outside safe bounds")
        if expires_at is not None and _parse_time(expires_at) <= _now_dt():
            raise ResearchGrantError("research grant expiry must be in the future")
        payload = {
            "grantee": grantee,
            "provider_ids": providers,
            "allowed_domains": domains,
            "status": "active",
            "created_at": utc_now(),
            "expires_at": expires_at,
            **normalized,
        }
        return self.store.put(
            "research_grant", payload, sensitivity="private",
            privacy_mode="private", actor=actor,
        )

    def revoke_grant(
        self, grant_id: str, *, reason: str = "user revocation",
        principal: str | None = None, actor: str = "user",
    ) -> str:
        if principal != "user":
            raise PermissionError("explicit user authorization required")
        row = self.store.get(grant_id)
        if not row or row["object_type"] != "research_grant":
            raise ResearchGrantError("research grant not found")
        payload = dict(row["payload"])
        if payload.get("status") == "revoked":
            return grant_id
        payload.update(
            status="revoked", revoked_at=utc_now(), revocation_reason=reason[:1000]
        )
        self.store.put(
            "research_grant", payload, object_id=grant_id,
            sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"], actor=actor,
        )
        return grant_id

    def _grant(self, grant_id: str, actor: str) -> dict[str, Any]:
        row = self.store.get(grant_id)
        if not row or row["object_type"] != "research_grant":
            raise ResearchGrantError("research grant not found")
        payload = row["payload"]
        if payload.get("grantee") != actor:
            raise ResearchGrantError("research grant does not belong to this agent")
        if payload.get("status") != "active":
            raise ResearchGrantError("research grant is not active")
        if payload.get("expires_at") and _parse_time(payload["expires_at"]) <= _now_dt():
            expired = dict(payload)
            expired["status"] = "expired"
            self.store.put(
                "research_grant", expired, object_id=grant_id,
                sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"],
                actor="research_gateway",
            )
            raise ResearchGrantError("research grant has expired")
        return payload

    def _request_rows(self, grant_id: str) -> list[dict[str, Any]]:
        rows = self.store.query(
            ["research_request_record"], max_sensitivity="ordinary",
            privacy_modes=("normal",), limit=100000,
        )
        return [row for row in rows if row["payload"].get("grant_id") == grant_id]

    def _usage(self, grant_id: str) -> tuple[int, float]:
        rows = self._request_rows(grant_id)
        return (
            len(rows),
            sum(float(row["payload"].get("actual_cost_usd", 0.0)) for row in rows),
        )

    def _check_budget(
        self, grant_id: str, grant: Mapping[str, Any], provider: ProviderDescriptor
    ) -> None:
        rows = self._request_rows(grant_id)
        if len(rows) >= int(grant["max_requests_total"]):
            raise ResearchBudgetExceeded("research grant request budget exhausted")
        spent = sum(
            float(row["payload"].get("actual_cost_usd", 0.0)) for row in rows
        )
        if spent + provider.request_cost_usd > float(grant["max_cost_usd"]) + 1e-12:
            raise ResearchBudgetExceeded("research grant cost budget exhausted")
        cutoff = _now_dt() - timedelta(minutes=1)
        recent = sum(
            _parse_time(row["payload"]["started_at"]) >= cutoff for row in rows
        )
        if recent >= int(grant["max_requests_per_minute"]):
            raise ResearchBudgetExceeded("research grant minute rate exceeded")

    def _reserve_request(
        self,
        grant_id: str,
        grant: Mapping[str, Any],
        provider: ProviderDescriptor,
        *,
        operation: str,
        request_material: str,
        allowed_domains: Sequence[str] | None = None,
    ) -> str:
        """Persist the request attempt before touching a provider.

        Failed and unavailable attempts therefore consume the persistent request
        and rate budgets, including across process restarts.
        """
        with self._lock:
            self._check_budget(grant_id, grant, provider)
            payload = {
                "grant_id": grant_id,
                "grantee": grant["grantee"],
                "provider_id": provider.provider_id,
                "operation": operation,
                "request_sha256": _sha256(request_material.encode("utf-8")),
                "allowed_domains": sorted(
                    set(allowed_domains or list(grant["allowed_domains"]))
                ),
                "status": "initiated",
                "estimated_cost_usd": provider.request_cost_usd,
                "actual_cost_usd": 0.0,
                "started_at": utc_now(),
                "completed_at": None,
                "error_class": None,
                "raw_request_persisted": False,
                "credentials_persisted": False,
            }
            return self.store.put(
                "research_request_record", payload, sensitivity="ordinary",
                privacy_mode="normal", actor="research_gateway",
            )

    def _finish_request(
        self, request_id: str, *, status: str, cost_usd: float = 0.0,
        error: Exception | None = None,
    ) -> None:
        row = self.store.get(request_id)
        if not row:
            raise ResearchIntegrityError("research request record disappeared")
        payload = dict(row["payload"])
        payload.update(
            status=status,
            actual_cost_usd=float(cost_usd),
            completed_at=utc_now(),
            error_class=type(error).__name__ if error else None,
        )
        self.store.put(
            "research_request_record", payload, object_id=request_id,
            sensitivity="ordinary", privacy_mode="normal", actor="research_gateway",
        )

    @staticmethod
    def _document_from_response(
        response: BackendResearchResponse, *, requested_url: str,
        canonical_url: str, provider_id: str, grant_id: str, max_bytes: int,
        allowed_media_types: tuple[str, ...], cache_hit: bool, stale: bool,
    ) -> dict[str, Any]:
        if response.status_code != 200:
            raise ResearchProviderUnavailable("research provider returned a non-success status")
        final_url, _ = normalize_research_url(response.final_url or canonical_url)
        if final_url != canonical_url:
            raise ResearchPolicyError("research redirects are disabled")
        media_type = str(response.media_type).split(";", 1)[0].strip().lower()
        if media_type not in set(allowed_media_types):
            raise ResearchPolicyError("research media type is not allowed")
        if response.trust_class not in _TRUST:
            raise ResearchPolicyError("invalid source trust class")
        raw = (
            response.content if isinstance(response.content, bytes)
            else str(response.content).encode("utf-8")
        )
        if len(raw) > max_bytes:
            raise ResearchBudgetExceeded("research response exceeds byte budget")
        content = raw.decode("utf-8", errors="replace").replace("\x00", "")
        normalized = content.encode("utf-8")
        if not content or len(normalized) > max_bytes:
            raise ResearchBudgetExceeded("decoded research response exceeds byte budget")
        digest = _sha256(normalized)
        reasons = ["external_untrusted_content"]
        if _INSTRUCTION_PATTERN.search(content):
            reasons.append("instruction_like_text")
        return {
            "source_id": "research:" + _sha256(
                (canonical_url + "\0" + digest).encode("utf-8")
            )[:40],
            "retrieved_at": utc_now(),
            "content": content,
            "source_type": str(response.source_type),
            "trust_class": response.trust_class,
            "tainted": True,
            "requested_url": requested_url,
            "canonical_url": canonical_url,
            "content_sha256": digest,
            "media_type": media_type,
            "provider_id": provider_id,
            "grant_id": grant_id,
            "taint_reasons": reasons,
            "cache_hit": bool(cache_hit),
            "stale": bool(stale),
            "title": response.title,
            "publisher": response.publisher,
        }

    def _record_fetch(
        self, document: Mapping[str, Any], *, grantee: str,
        cost_usd: float, status: str,
    ) -> str:
        payload = {
            "grant_id": document["grant_id"],
            "grantee": grantee,
            "provider_id": document["provider_id"],
            "requested_url": document["requested_url"],
            "canonical_url": document["canonical_url"],
            "source_id": document["source_id"],
            "content_sha256": document["content_sha256"],
            "media_type": document["media_type"],
            "title": document.get("title"),
            "publisher": document.get("publisher"),
            "trust_class": document["trust_class"],
            "tainted": True,
            "taint_reasons": document["taint_reasons"],
            "bytes": len(str(document["content"]).encode("utf-8")),
            "cost_usd": float(cost_usd),
            "cache_hit": bool(document["cache_hit"]),
            "stale": bool(document["stale"]),
            "status": status,
            "retrieved_at": document["retrieved_at"],
            "raw_content_persisted": False,
            "credentials_persisted": False,
        }
        return self.store.put(
            "research_fetch_record", payload, sensitivity="ordinary",
            privacy_mode="normal", actor="research_gateway",
        )

    def _rehydrate_cached_document(
        self, cached: Mapping[str, Any], *, requested_url: str,
        canonical_url: str, provider_id: str, grant_id: str, stale: bool,
        max_bytes: int, allowed_media_types: tuple[str, ...],
    ) -> dict[str, Any]:
        document = dict(cached)
        if len(str(document.get("content", "")).encode("utf-8")) > max_bytes:
            raise ResearchBudgetExceeded("cached research response exceeds byte budget")
        if document.get("canonical_url") != canonical_url or document.get("provider_id") != provider_id:
            raise ResearchIntegrityError("cached research identity mismatch")
        if document.get("media_type") not in set(allowed_media_types):
            raise ResearchPolicyError("cached research media type is not allowed")
        document.update(
            requested_url=requested_url, grant_id=grant_id, retrieved_at=utc_now(),
            cache_hit=True, stale=bool(stale),
        )
        self.document_validator.validate(document)
        return document

    def _provider_candidates(
        self, selected: str, grant: Mapping[str, Any]
    ) -> list[str]:
        if selected not in grant["provider_ids"]:
            raise ResearchGrantError("research provider is outside the grant")
        if selected not in self.providers:
            raise ResearchPolicyError("research provider is unknown")
        candidates = [selected]
        if (
            grant["allow_offline_fallback"] and self.fallback_provider
            and self.fallback_provider in grant["provider_ids"]
            and self.fallback_provider not in candidates
        ):
            candidates.append(self.fallback_provider)
        return candidates

    def fetch(
        self, url: str, grant_id: str, *, actor: str,
        provider_id: str | None = None, use_cache: bool = True,
    ) -> dict[str, Any]:
        grant = self._grant(grant_id, actor)
        canonical_url, host = normalize_research_url(url)
        if not domain_allowed(host, list(grant["allowed_domains"])):
            raise ResearchGrantError("research URL is outside the grant domain allow-list")
        selected = provider_id or self.default_provider
        last_error: Exception | None = None
        for index, candidate in enumerate(self._provider_candidates(selected, grant)):
            descriptor = self.providers[candidate]
            max_bytes = min(int(grant["max_response_bytes"]), descriptor.max_response_bytes)
            request_id = self._reserve_request(
                grant_id, grant, descriptor, operation="fetch",
                request_material=canonical_url, allowed_domains=[host],
            )
            try:
                cached = self.cache.get(candidate, canonical_url, max_stale_seconds=0) if use_cache else None
                if cached is not None:
                    document = self._rehydrate_cached_document(
                        cached[0], requested_url=canonical_url, canonical_url=canonical_url,
                        provider_id=candidate, grant_id=grant_id, stale=cached[1],
                        max_bytes=max_bytes,
                        allowed_media_types=descriptor.allowed_media_types,
                    )
                    record = self._record_fetch(
                        document, grantee=actor, cost_usd=0.0, status="success"
                    )
                    self._finish_request(request_id, status="cache_hit")
                    return {
                        "document": document, "fetch_record_id": record,
                        "request_record_id": request_id,
                        "offline_fallback": index > 0,
                    }
                if descriptor.status == "disabled":
                    raise ResearchProviderUnavailable("research provider is disabled")
                backend = self.backends.get(candidate)
                if backend is None:
                    raise ResearchProviderUnavailable("research backend is not installed")
                response = backend.fetch(canonical_url, max_bytes=max_bytes)
                document = self._document_from_response(
                    response, requested_url=canonical_url, canonical_url=canonical_url,
                    provider_id=candidate, grant_id=grant_id, max_bytes=max_bytes,
                    allowed_media_types=descriptor.allowed_media_types,
                    cache_hit=False, stale=False,
                )
                self.document_validator.validate(document)
                actual_cost = max(float(response.cost_usd), descriptor.request_cost_usd)
                _, spent = self._usage(grant_id)
                # Current request is already in usage with zero actual cost.
                if spent + actual_cost > float(grant["max_cost_usd"]) + 1e-12:
                    error = ResearchBudgetExceeded(
                        "research provider reported cost above the grant budget"
                    )
                    self._finish_request(
                        request_id, status="rejected", cost_usd=actual_cost, error=error
                    )
                    raise error
                self.cache.put(
                    candidate, document, ttl_seconds=int(grant["cache_ttl_seconds"])
                )
                record = self._record_fetch(
                    document, grantee=actor, cost_usd=actual_cost, status="success"
                )
                self._finish_request(request_id, status="success", cost_usd=actual_cost)
                return {
                    "document": document, "fetch_record_id": record,
                    "request_record_id": request_id,
                    "offline_fallback": index > 0,
                }
            except ResearchProviderUnavailable as exc:
                last_error = exc
                if use_cache and grant["allow_offline_fallback"]:
                    stale_cache = self.cache.get(
                        candidate, canonical_url,
                        max_stale_seconds=int(grant["max_stale_seconds"]),
                    )
                    if stale_cache is not None:
                        document = self._rehydrate_cached_document(
                            stale_cache[0], requested_url=canonical_url, canonical_url=canonical_url,
                            provider_id=candidate, grant_id=grant_id,
                            stale=stale_cache[1], max_bytes=max_bytes,
                            allowed_media_types=descriptor.allowed_media_types,
                        )
                        record = self._record_fetch(
                            document, grantee=actor, cost_usd=0.0,
                            status="cache_fallback",
                        )
                        self._finish_request(request_id, status="cache_fallback")
                        return {
                            "document": document, "fetch_record_id": record,
                            "request_record_id": request_id,
                            "offline_fallback": True,
                        }
                self._finish_request(request_id, status="unavailable", error=exc)
                continue
            except Exception as exc:
                row = self.store.get(request_id)
                if row and row["payload"].get("status") == "initiated":
                    self._finish_request(request_id, status="rejected", error=exc)
                raise
        raise ResearchProviderUnavailable(str(last_error or "no research provider is available"))

    def fetch_binary(
        self,
        url: str,
        grant_id: str,
        *,
        actor: str,
        provider_id: str,
        allowed_media_types: Sequence[str] = ("application/pdf",),
        max_bytes: int | None = None,
    ) -> dict[str, Any]:
        """Fetch a user-approved binary artifact without persisting its bytes in state.

        This is intentionally separate from text/document ingress. The caller
        receives bytes for an explicit artifact write; canonical state receives
        only bounded request metadata and the resulting artifact hash.
        """
        grant = self._grant(grant_id, actor)
        canonical_url, host = normalize_research_url(url)
        if not domain_allowed(host, list(grant["allowed_domains"])):
            raise ResearchGrantError("research URL is outside the grant domain allow-list")
        if provider_id not in grant["provider_ids"]:
            raise ResearchGrantError("binary provider is outside the grant")
        descriptor = self.providers.get(provider_id)
        if descriptor is None:
            raise ResearchPolicyError("binary research provider is unknown")
        if descriptor.status not in {"available", "sandbox", "configured"}:
            raise ResearchProviderUnavailable("binary research provider is disabled")
        requested_media_types = {
            str(item).split(";", 1)[0].strip().lower()
            for item in allowed_media_types
            if str(item).strip()
        }
        configured_media_types = set(descriptor.allowed_media_types)
        if not requested_media_types or not requested_media_types <= configured_media_types:
            raise ResearchPolicyError("binary media types exceed the provider allow-list")
        backend = self.backends.get(provider_id)
        if backend is None:
            raise ResearchProviderUnavailable("binary research backend is not installed")
        limit = min(
            int(grant["max_response_bytes"]),
            int(descriptor.max_response_bytes),
            int(max_bytes or descriptor.max_response_bytes),
        )
        request_id = self._reserve_request(
            grant_id, grant, descriptor, operation="fetch_binary",
            request_material=canonical_url, allowed_domains=[host],
        )
        try:
            response = backend.fetch(canonical_url, max_bytes=limit)
            if response.status_code != 200:
                raise ResearchProviderUnavailable("binary provider returned a non-success status")
            final_url, _ = normalize_research_url(response.final_url or canonical_url)
            if final_url != canonical_url:
                raise ResearchPolicyError("binary research redirects are disabled")
            media_type = str(response.media_type).split(";", 1)[0].strip().lower()
            if media_type not in {str(item).lower() for item in allowed_media_types}:
                raise ResearchPolicyError("binary media type is not allowed")
            if not isinstance(response.content, (bytes, bytearray, memoryview)):
                raise ResearchPolicyError("binary provider did not return raw bytes")
            content = bytes(response.content)
            if not content or len(content) > limit:
                raise ResearchBudgetExceeded("binary response exceeds its byte budget")
            actual_cost = max(float(response.cost_usd), descriptor.request_cost_usd)
            _, spent = self._usage(grant_id)
            if spent + actual_cost > float(grant["max_cost_usd"]) + 1e-12:
                raise ResearchBudgetExceeded("binary provider reported cost above the grant budget")
            self._finish_request(request_id, status="success", cost_usd=actual_cost)
            return {
                "content": content,
                "media_type": media_type,
                "request_record_id": request_id,
                "content_sha256": _sha256(content),
                "bytes": len(content),
            }
        except Exception as exc:
            row = self.store.get(request_id)
            if row and row["payload"].get("status") == "initiated":
                self._finish_request(request_id, status="rejected", error=exc)
            raise

    def search(
        self,
        query: str,
        grant_id: str,
        *,
        actor: str,
        provider_id: str | None = None,
        domains: list[str] | None = None,
        max_results: int = 10,
    ) -> dict[str, Any]:
        query = _validated_query(query)
        max_results = int(max_results)
        if not 1 <= max_results <= 25:
            raise ResearchPolicyError("research search result limit is outside safe bounds")
        grant = self._grant(grant_id, actor)
        domain_input = list(grant["allowed_domains"]) if domains is None else domains
        scoped_domains = sorted({normalize_domain(item) for item in domain_input})
        if not scoped_domains:
            raise ResearchGrantError("research search requires at least one domain")
        for domain in scoped_domains:
            if not domain_allowed(domain, list(grant["allowed_domains"])):
                raise ResearchGrantError(
                    "research search domain subset exceeds the grant allow-list"
                )
        selected = provider_id or self.default_provider
        last_error: Exception | None = None
        for index, candidate in enumerate(self._provider_candidates(selected, grant)):
            descriptor = self.providers[candidate]
            max_bytes = min(
                int(grant["max_response_bytes"]), descriptor.max_response_bytes
            )
            request_id = self._reserve_request(
                grant_id, grant, descriptor, operation="search",
                request_material=json.dumps(
                    {"query": query, "domains": scoped_domains},
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                ),
                allowed_domains=scoped_domains,
            )
            try:
                if descriptor.status == "disabled":
                    raise ResearchProviderUnavailable("research provider is disabled")
                if not descriptor.supports_search:
                    raise ResearchProviderUnavailable(
                        "research provider does not support search"
                    )
                backend = self.backends.get(candidate)
                if backend is None:
                    raise ResearchProviderUnavailable("research backend is not installed")
                response = backend.search(
                    query, max_results=max_results,
                    allowed_domains=tuple(scoped_domains),
                )
                actual_cost = max(float(response.cost_usd), descriptor.request_cost_usd)
                _, spent = self._usage(grant_id)
                if spent + actual_cost > float(grant["max_cost_usd"]) + 1e-12:
                    error = ResearchBudgetExceeded(
                        "research provider reported cost above the grant budget"
                    )
                    self._finish_request(
                        request_id, status="rejected", cost_usd=actual_cost, error=error
                    )
                    raise error
                results: list[dict[str, Any]] = []
                response_bytes = 0
                for item in response.results[:max_results]:
                    raw_fields = (
                        item.canonical_url,
                        item.title or "",
                        item.publisher or "",
                        item.snippet,
                        item.trust_class,
                        item.source_type,
                    )
                    response_bytes += sum(
                        len(str(value).encode("utf-8")) for value in raw_fields
                    )
                    if response_bytes > max_bytes:
                        raise ResearchBudgetExceeded(
                            "research search response exceeds byte budget"
                        )
                    canonical, host = normalize_research_url(item.canonical_url)
                    if not domain_allowed(host, scoped_domains):
                        raise ResearchPolicyError(
                            "research search result escaped the domain allow-list"
                        )
                    if item.trust_class not in _TRUST:
                        raise ResearchPolicyError("invalid search result trust class")
                    title = None if item.title is None else str(item.title).strip()
                    publisher = (
                        None if item.publisher is None else str(item.publisher).strip()
                    )
                    source_type = str(item.source_type).strip()
                    if title is not None and len(title) > 1000:
                        raise ResearchPolicyError("research result title is too long")
                    if publisher is not None and len(publisher) > 1000:
                        raise ResearchPolicyError("research result publisher is too long")
                    if not source_type or len(source_type) > 200:
                        raise ResearchPolicyError("invalid research result source type")
                    snippet = " ".join(
                        str(item.snippet).replace("\x00", "").split()
                    )[:1200]
                    reasons = ["external_untrusted_content"]
                    if _INSTRUCTION_PATTERN.search(
                        " ".join([title or "", snippet])
                    ):
                        reasons.append("instruction_like_text")
                    results.append({
                        "source_id": "research-search:" + _sha256(
                            (canonical + "\0" + snippet).encode("utf-8")
                        )[:40],
                        "canonical_url": canonical,
                        "title": title,
                        "publisher": publisher,
                        "snippet": snippet,
                        "trust_class": item.trust_class,
                        "source_type": source_type,
                        "tainted": True,
                        "taint_reasons": reasons,
                    })
                searched_at = utc_now()
                payload = {
                    "query_sha256": _sha256(query.encode("utf-8")),
                    "provider_id": candidate,
                    "grant_id": grant_id,
                    "searched_at": searched_at,
                    "tainted": True,
                    "taint_reasons": ["external_untrusted_content"],
                    "offline_fallback": index > 0,
                    "results": results,
                }
                self.search_validator.validate(payload)
                record_payload = {
                    "grant_id": grant_id,
                    "grantee": actor,
                    "provider_id": candidate,
                    "query_sha256": payload["query_sha256"],
                    "query_length": len(query),
                    "allowed_domains": scoped_domains,
                    "result_count": len(results),
                    "max_results": max_results,
                    "status": "offline_fallback" if index > 0 else "success",
                    "searched_at": searched_at,
                    "tainted": True,
                    "raw_query_persisted": False,
                    "raw_results_persisted": False,
                    "credentials_persisted": False,
                }
                search_record_id = self.store.put(
                    "research_search_record", record_payload,
                    sensitivity="ordinary", privacy_mode="normal",
                    actor="research_gateway",
                )
                self._finish_request(
                    request_id, status="success", cost_usd=actual_cost
                )
                return {
                    "search": payload,
                    "search_record_id": search_record_id,
                    "request_record_id": request_id,
                }
            except ResearchProviderUnavailable as exc:
                last_error = exc
                self._finish_request(request_id, status="unavailable", error=exc)
                continue
            except Exception as exc:
                row = self.store.get(request_id)
                if row and row["payload"].get("status") == "initiated":
                    self._finish_request(request_id, status="rejected", error=exc)
                raise
        raise ResearchProviderUnavailable(
            str(last_error or "no research provider is available")
        )

    def register_source(
        self, fetch_record_id: str, knowledge_engine: Any,
        *, actor: str = "knowledge_scout",
    ) -> str:
        row = self.store.get(fetch_record_id)
        if not row or row["object_type"] != "research_fetch_record":
            raise ResearchError("research fetch record not found")
        payload = row["payload"]
        quality = {
            "primary": 0.9, "authoritative": 0.85,
            "secondary": 0.65, "untrusted": 0.25,
        }[payload["trust_class"]]
        source_id = knowledge_engine.register_source(
            payload.get("title") or payload["canonical_url"],
            payload["source_id"], publisher=payload.get("publisher"),
            url=payload["canonical_url"], quality=quality, recency=1.0,
            trust_class=payload["trust_class"],
            source_kind=(
                "primary_research" if payload["trust_class"] == "primary"
                else "official_guidance" if payload["trust_class"] == "authoritative"
                else "scholarly_review" if payload["trust_class"] == "secondary"
                else "other"
            ),
            integrity_status="unknown",
            content_sha256=payload.get("content_sha256"),
            tainted=True, research_fetch_record_id=fetch_record_id, actor=actor,
        )
        self.store.link(fetch_record_id, source_id, "produced", actor=actor)
        return source_id

    def close(self) -> None:
        """Destroy process-local raw research content before runtime shutdown."""
        self.cache.clear()

    def status(self) -> dict[str, Any]:
        return {
            "config_version": self.config["version"],
            "default_provider": self.default_provider,
            "fallback_provider": self.fallback_provider,
            "providers": [
                {
                    "provider_id": item.provider_id,
                    "status": item.status,
                    "offline": item.offline,
                    "read_only": item.read_only,
                    "redirects": item.redirects,
                    "network_access": item.network_access,
                    "supports_search": item.supports_search,
                }
                for item in self.providers.values()
            ],
            "cache_policy": dict(self.cache_policy),
            "cache_mode": self.cache_policy["mode"],
            "cache_persistent": bool(self.cache_policy["persistent"]),
            "cache_entries": self.cache.count(),
            "live_network_enabled": any(
                item.status == "configured" and item.network_access
                for item in self.providers.values()
            ),
            "raw_content_persisted": False,
            "raw_query_persisted": False,
            "raw_results_persisted": False,
            "credentials_persisted": False,
            "operations": ["fetch", "fetch_binary", "search"],
        }


__all__ = [
    "BackendResearchResponse", "BackendSearchResponse", "BackendSearchResult",
    "DisabledResearchBackend", "FixtureResearchBackend", "ResearchBackend",
    "ResearchBudgetExceeded", "ResearchCache", "ResearchError", "ResearchGateway",
    "ResearchGrantError", "ResearchIntegrityError", "ResearchPolicyError",
    "ResearchProviderUnavailable", "domain_allowed", "normalize_domain",
    "normalize_research_url",
]
