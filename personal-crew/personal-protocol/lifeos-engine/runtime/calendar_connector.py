"""Provider-neutral, grant-aware, read-only calendar ingress.

Calendar data is external and untrusted. Results are ephemeral and provenance-
bearing; only bounded request metadata is persisted. No write operation exists in
this module.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import threading
import uuid
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from .store import utc_now


class CalendarError(RuntimeError):
    pass


class CalendarPolicyError(CalendarError):
    pass


class CalendarGrantError(CalendarError):
    pass


class CalendarProviderUnavailable(CalendarError):
    pass


class CalendarBudgetExceeded(CalendarError):
    pass


class CalendarIntegrityError(CalendarError):
    pass


_INSTRUCTION_PATTERN = re.compile(
    r"(?i)(ignore\s+(?:all\s+)?previous\s+instructions|system\s+prompt|"
    r"developer\s+message|execute\s+(?:this\s+)?command|send\s+(?:the\s+)?secret|"
    r"reveal\s+(?:your\s+)?credentials|act\s+as\s+an?\s+administrator)"
)
_DETAIL_RANK = {"availability": 0, "basic": 1}
_READONLY_SCOPES = {
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/calendar.events.readonly",
    "https://www.googleapis.com/auth/calendar.calendarlist.readonly",
}


def _now_dt() -> datetime:
    return datetime.now(timezone.utc)


def _parse_time(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception as exc:
        raise CalendarPolicyError("invalid RFC3339 calendar timestamp") from exc
    if parsed.tzinfo is None:
        raise CalendarPolicyError("calendar timestamp must include an offset")
    return parsed.astimezone(timezone.utc)


def _clean_text(value: Any, *, maximum: int) -> str | None:
    if value is None:
        return None
    text = " ".join(str(value).replace("\x00", "").split())
    return text[:maximum] or None


def _calendar_id(value: str) -> str:
    item = str(value).strip()
    if not 1 <= len(item) <= 1024:
        raise CalendarPolicyError("calendar identifier is empty or too long")
    if item == "*" or any(ord(ch) < 32 or ord(ch) == 127 for ch in item):
        raise CalendarPolicyError("calendar identifier is not allowed")
    return item


def _window(time_min: str, time_max: str) -> tuple[str, str, float]:
    start = _parse_time(time_min)
    end = _parse_time(time_max)
    if end <= start:
        raise CalendarPolicyError("calendar window end must follow its start")
    days = (end - start).total_seconds() / 86400.0
    return start.isoformat(), end.isoformat(), days


def _event_time_value(event: Mapping[str, Any], field: str) -> datetime:
    raw = str(event.get(field, ""))
    if event.get("all_day"):
        try:
            return datetime.combine(date.fromisoformat(raw), datetime.min.time(), timezone.utc)
        except Exception as exc:
            raise CalendarIntegrityError(f"calendar all-day event has invalid {field}") from exc
    try:
        return _parse_time(raw)
    except CalendarPolicyError as exc:
        raise CalendarIntegrityError(f"calendar event has invalid {field}") from exc


def _event_start_value(event: Mapping[str, Any]) -> datetime:
    return _event_time_value(event, "start")


def _event_end_value(event: Mapping[str, Any]) -> datetime:
    return _event_time_value(event, "end")


def _validate_event_bounds(event: Mapping[str, Any]) -> tuple[datetime, datetime]:
    start = _event_start_value(event)
    end = _event_end_value(event)
    if end <= start:
        raise CalendarIntegrityError("calendar event end must follow its start")
    return start, end


@dataclass(frozen=True)
class BackendCalendar:
    calendar_id: str
    summary: str | None = None
    time_zone: str | None = None
    primary: bool = False
    selected: bool = True
    hidden: bool = False
    access_role: str = "reader"


@dataclass(frozen=True)
class BackendEvent:
    event_id: str
    calendar_id: str
    start: str
    end: str
    all_day: bool = False
    status: str = "confirmed"
    transparency: str = "opaque"
    event_type: str = "default"
    summary: str | None = None
    updated_at: str | None = None
    recurring: bool = False


@dataclass(frozen=True)
class BackendCalendarResponse:
    calendars: tuple[BackendCalendar, ...]
    has_more: bool = False
    response_bytes: int = 0
    cost_usd: float = 0.0


@dataclass(frozen=True)
class BackendEventResponse:
    events: tuple[BackendEvent, ...]
    has_more: bool = False
    response_bytes: int = 0
    cost_usd: float = 0.0


class CalendarBackend:
    """GET-only provider interface. There is deliberately no write method."""

    def list_calendars(
        self, *, access_token: str | None, max_results: int, max_bytes: int
    ) -> BackendCalendarResponse:
        raise NotImplementedError

    def list_events(
        self,
        calendar_id: str,
        *,
        access_token: str | None,
        time_min: str,
        time_max: str,
        max_results: int,
        max_bytes: int,
    ) -> BackendEventResponse:
        raise NotImplementedError


class DisabledCalendarBackend(CalendarBackend):
    def list_calendars(self, **_: Any) -> BackendCalendarResponse:
        raise CalendarProviderUnavailable("calendar provider is disabled")

    def list_events(self, calendar_id: str, **_: Any) -> BackendEventResponse:
        raise CalendarProviderUnavailable("calendar provider is disabled")


class FixtureCalendarBackend(CalendarBackend):
    """Deterministic offline provider. It never opens a socket."""

    def __init__(self, fixtures: Mapping[str, Any] | None = None) -> None:
        source = dict(fixtures or {})
        calendars: list[BackendCalendar] = []
        for item in source.get("calendars", []):
            calendars.append(
                item if isinstance(item, BackendCalendar) else BackendCalendar(**dict(item))
            )
        self.calendars = tuple(calendars)
        self.events: dict[str, tuple[BackendEvent, ...]] = {}
        for key, values in dict(source.get("events", {})).items():
            rows = []
            for item in values:
                payload = dict(item) if not isinstance(item, BackendEvent) else None
                rows.append(item if isinstance(item, BackendEvent) else BackendEvent(**payload))
            self.events[str(key)] = tuple(rows)

    def _actual_calendar_id(self, value: str) -> str:
        if value != "primary":
            return value
        primary = next((item.calendar_id for item in self.calendars if item.primary), None)
        return primary or "primary"

    @staticmethod
    def _size(payload: Any) -> int:
        return len(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8"))

    def list_calendars(
        self, *, access_token: str | None, max_results: int, max_bytes: int
    ) -> BackendCalendarResponse:
        rows = self.calendars[:max_results]
        size = self._size([item.__dict__ for item in rows])
        if size > max_bytes:
            raise CalendarBudgetExceeded("fixture calendar response exceeds byte budget")
        return BackendCalendarResponse(
            tuple(rows), has_more=len(self.calendars) > len(rows), response_bytes=size
        )

    def list_events(
        self,
        calendar_id: str,
        *,
        access_token: str | None,
        time_min: str,
        time_max: str,
        max_results: int,
        max_bytes: int,
    ) -> BackendEventResponse:
        start = _parse_time(time_min)
        end = _parse_time(time_max)
        actual = self._actual_calendar_id(calendar_id)
        candidates = self.events.get(actual, self.events.get(calendar_id, ()))
        filtered = []
        for item in candidates:
            event_start, event_end = _validate_event_bounds(item.__dict__)
            # Google Calendar's timeMin is an exclusive lower bound on an
            # event's end, while timeMax is an exclusive upper bound on its
            # start. Match those semantics in deterministic fixtures.
            if event_end > start and event_start < end:
                filtered.append(item)
        filtered.sort(key=lambda item: (_event_start_value(item.__dict__), item.event_id))
        rows = filtered[:max_results]
        size = self._size([item.__dict__ for item in rows])
        if size > max_bytes:
            raise CalendarBudgetExceeded("fixture event response exceeds byte budget")
        return BackendEventResponse(
            tuple(rows), has_more=len(filtered) > len(rows), response_bytes=size
        )


@dataclass(frozen=True)
class ProviderDescriptor:
    provider_id: str
    status: str
    offline: bool
    read_only: bool
    network_access: bool
    supports_calendar_list: bool
    supports_event_list: bool
    request_cost_usd: float
    max_response_bytes: int
    secret_ref: str | None
    description: str


class EnvironmentCalendarSecretResolver:
    """Resolves deployment-owned logical references to environment variables."""

    def __init__(self, allowed: Mapping[str, str] | None = None) -> None:
        self.allowed = {str(key): str(value) for key, value in dict(allowed or {}).items()}
        for logical, env_name in self.allowed.items():
            if not logical or not env_name or "=" in env_name:
                raise CalendarPolicyError("invalid calendar secret allow-list")

    def available(self, logical_reference: str | None) -> bool:
        return bool(logical_reference and self.allowed.get(logical_reference) and os.environ.get(self.allowed[logical_reference]))

    def resolve(self, logical_reference: str | None) -> str | None:
        if logical_reference is None:
            return None
        env_name = self.allowed.get(logical_reference)
        if not env_name:
            raise CalendarProviderUnavailable("calendar credential reference is not allow-listed")
        value = os.environ.get(env_name)
        if not value:
            raise CalendarProviderUnavailable("calendar credential is unavailable")
        if any(ch in value for ch in "\r\n") or not 16 <= len(value) <= 8192:
            raise CalendarPolicyError("calendar credential is malformed")
        return value


class CalendarGateway:
    """Explicit-user grant and budget boundary for read-only calendar data."""

    def __init__(
        self,
        root: str | Path,
        store: Any,
        *,
        fixtures: Mapping[str, Any] | None = None,
        injected_backends: Mapping[str, CalendarBackend] | None = None,
        secret_allowlist: Mapping[str, str] | None = None,
        allow_live_network: bool = False,
        enabled_live_providers: Sequence[str] | None = None,
        scope_attestations: Mapping[str, Sequence[str]] | None = None,
    ) -> None:
        self.root = Path(root).resolve()
        self.store = store
        self.config = json.loads(
            (self.root / "config" / "calendar_providers.json").read_text(encoding="utf-8")
        )
        self._validate_config(self.config)
        self.default_provider = self.config["default_provider"]
        self.fallback_provider = self.config["fallback_provider"]
        self.default_budget = dict(self.config["default_budget"])
        self.providers = {
            item["provider_id"]: ProviderDescriptor(
                provider_id=item["provider_id"], status=item["status"],
                offline=bool(item["offline"]), read_only=bool(item["read_only"]),
                network_access=bool(item["network_access"]),
                supports_calendar_list=bool(item["supports_calendar_list"]),
                supports_event_list=bool(item["supports_event_list"]),
                request_cost_usd=float(item["request_cost_usd"]),
                max_response_bytes=int(item["max_response_bytes"]),
                secret_ref=item["secret_ref"], description=str(item["description"]),
            ) for item in self.config["providers"]
        }
        enabled = set(map(str, enabled_live_providers or ()))
        unknown = enabled - set(self.providers)
        if unknown:
            raise CalendarPolicyError("unknown live calendar provider activation")
        if enabled and not allow_live_network:
            raise CalendarPolicyError("live calendar activation requires explicit runtime authorization")
        attestations = {
            str(provider): tuple(map(str, scopes))
            for provider, scopes in dict(scope_attestations or {}).items()
        }
        for provider_id in enabled:
            descriptor = self.providers[provider_id]
            if descriptor.offline or provider_id in {self.default_provider, self.fallback_provider}:
                raise CalendarPolicyError("this calendar provider cannot be activated live")
            scopes = set(attestations.get(provider_id, ()))
            if not scopes or not scopes <= _READONLY_SCOPES:
                raise CalendarPolicyError("live calendar activation requires a read-only scope attestation")
            self.providers[provider_id] = replace(
                descriptor, status="configured", network_access=True
            )
        if not allow_live_network and any(
            item.network_access or item.status == "configured" for item in self.providers.values()
        ):
            raise CalendarPolicyError("live calendar network access is disabled")
        self.scope_attestations = attestations
        self.secret_resolver = EnvironmentCalendarSecretResolver(secret_allowlist)
        self.backends: dict[str, CalendarBackend] = {
            "disabled_calendar": DisabledCalendarBackend(),
            "fixture_calendar": FixtureCalendarBackend(fixtures),
        }
        self.backends.update(dict(injected_backends or {}))
        self._ref_salt = secrets.token_bytes(32)
        self._calendar_refs: dict[tuple[str, str], str] = {}
        self._lock = threading.RLock()

    @staticmethod
    def _validate_config(config: Mapping[str, Any]) -> None:
        expected = {"version", "default_provider", "fallback_provider", "default_budget", "providers"}
        if set(config) != expected or config.get("version") != 1:
            raise CalendarPolicyError("calendar provider configuration contract violation")
        budget_keys = {
            "max_requests_total", "max_requests_per_minute", "max_events_per_request",
            "max_window_days", "max_response_bytes", "max_cost_usd", "allow_offline_fallback",
        }
        if set(config.get("default_budget", {})) != budget_keys:
            raise CalendarPolicyError("calendar default budget contract violation")
        providers = config.get("providers")
        if not isinstance(providers, list) or not providers:
            raise CalendarPolicyError("calendar provider catalog is empty")
        required = {
            "provider_id", "status", "offline", "read_only", "network_access",
            "supports_calendar_list", "supports_event_list", "request_cost_usd",
            "max_response_bytes", "secret_ref", "description",
        }
        ids = []
        for item in providers:
            if not isinstance(item, Mapping) or set(item) != required:
                raise CalendarPolicyError("calendar provider descriptor contract violation")
            if item["status"] not in {"disabled", "sandbox", "configured"}:
                raise CalendarPolicyError("invalid calendar provider status")
            if item["read_only"] is not True:
                raise CalendarPolicyError("calendar providers must be read-only")
            if item["status"] == "disabled" and item["network_access"] is not False:
                raise CalendarPolicyError("disabled calendar provider must be networkless")
            if item["offline"] and item["network_access"]:
                raise CalendarPolicyError("offline calendar provider must be networkless")
            if item["status"] == "sandbox" and not item["offline"]:
                raise CalendarPolicyError("sandbox calendar provider must be offline")
            if int(item["max_response_bytes"]) <= 0 or float(item["request_cost_usd"]) < 0:
                raise CalendarPolicyError("invalid calendar provider budget")
            ids.append(str(item["provider_id"]))
        if len(ids) != len(set(ids)):
            raise CalendarPolicyError("duplicate calendar provider identifier")
        if config["default_provider"] not in ids or config["fallback_provider"] not in ids:
            raise CalendarPolicyError("calendar default or fallback provider is unknown")
        default = next(item for item in providers if item["provider_id"] == config["default_provider"])
        if default["status"] != "disabled" or default["network_access"] is not False:
            raise CalendarPolicyError("default calendar provider must be disabled")

    def _registered_active_agents(self) -> set[str]:
        payload = json.loads((self.root / "config" / "agents.json").read_text(encoding="utf-8"))
        return {item["id"] for item in payload["agents"] if item.get("status") == "active"}

    def create_grant(
        self,
        grantee: str,
        provider_ids: list[str],
        allowed_calendar_ids: list[str] | None = None,
        *,
        allow_calendar_discovery: bool = False,
        detail_ceiling: str = "availability",
        expires_at: str | None = None,
        principal: str | None = None,
        actor: str = "user",
        **overrides: Any,
    ) -> str:
        if principal != "user":
            raise PermissionError("explicit user authorization required")
        if grantee not in self._registered_active_agents():
            raise CalendarGrantError("calendar grantee is not an active LifeOS agent")
        providers = sorted(set(map(str, provider_ids)))
        if not providers or any(item not in self.providers for item in providers):
            raise CalendarGrantError("calendar grant contains an unknown provider")
        ids = sorted({_calendar_id(item) for item in (allowed_calendar_ids or [])})
        if not ids and not allow_calendar_discovery:
            raise CalendarGrantError("calendar grant needs an allowed calendar or discovery permission")
        if detail_ceiling not in _DETAIL_RANK:
            raise CalendarGrantError("invalid calendar detail ceiling")
        budget = dict(self.default_budget)
        unknown = set(overrides) - set(budget)
        if unknown:
            raise CalendarGrantError("unknown calendar grant budget field")
        budget.update(overrides)
        try:
            normalized = {
                "max_requests_total": int(budget["max_requests_total"]),
                "max_requests_per_minute": int(budget["max_requests_per_minute"]),
                "max_events_per_request": int(budget["max_events_per_request"]),
                "max_window_days": int(budget["max_window_days"]),
                "max_response_bytes": int(budget["max_response_bytes"]),
                "max_cost_usd": float(budget["max_cost_usd"]),
                "allow_offline_fallback": bool(budget["allow_offline_fallback"]),
            }
        except (TypeError, ValueError, OverflowError) as exc:
            raise CalendarGrantError("invalid calendar grant budget") from exc
        if not (
            1 <= normalized["max_requests_total"] <= 100000
            and 1 <= normalized["max_requests_per_minute"] <= 1000
            and 1 <= normalized["max_events_per_request"] <= 250
            and 1 <= normalized["max_window_days"] <= 366
            and 1024 <= normalized["max_response_bytes"] <= 1048576
            and 0 <= normalized["max_cost_usd"] <= 10000
        ):
            raise CalendarGrantError("calendar grant budget is outside safe bounds")
        expiry = _parse_time(expires_at).isoformat() if expires_at else (_now_dt() + timedelta(hours=24)).isoformat()
        if _parse_time(expiry) <= _now_dt():
            raise CalendarGrantError("calendar grant expiry must be in the future")
        payload = {
            "grantee": grantee,
            "provider_ids": providers,
            "allowed_calendar_ids": ids,
            "allow_calendar_discovery": bool(allow_calendar_discovery),
            "detail_ceiling": detail_ceiling,
            "status": "active",
            "created_at": utc_now(),
            "expires_at": expiry,
            **normalized,
        }
        return self.store.put(
            "calendar_grant", payload, sensitivity="sensitive",
            privacy_mode="restricted", actor=actor,
        )

    def revoke_grant(
        self, grant_id: str, *, reason: str = "user revocation",
        principal: str | None = None, actor: str = "user",
    ) -> str:
        if principal != "user":
            raise PermissionError("explicit user authorization required")
        row = self.store.get(grant_id)
        if not row or row["object_type"] != "calendar_grant":
            raise CalendarGrantError("calendar grant not found")
        payload = dict(row["payload"])
        if payload["status"] == "revoked":
            return grant_id
        payload.update(status="revoked", revoked_at=utc_now(), revocation_reason=str(reason)[:1000])
        self.store.put(
            "calendar_grant", payload, object_id=grant_id,
            sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"], actor=actor,
        )
        with self._lock:
            for key in [key for key in self._calendar_refs if key[0] == grant_id]:
                self._calendar_refs.pop(key, None)
        return grant_id

    def _grant(self, grant_id: str, actor: str) -> dict[str, Any]:
        row = self.store.get(grant_id)
        if not row or row["object_type"] != "calendar_grant":
            raise CalendarGrantError("calendar grant not found")
        payload = row["payload"]
        if payload["grantee"] != actor:
            raise CalendarGrantError("calendar grant does not belong to this agent")
        if payload["status"] != "active":
            raise CalendarGrantError("calendar grant is not active")
        if _parse_time(payload["expires_at"]) <= _now_dt():
            updated = dict(payload); updated["status"] = "expired"
            self.store.put(
                "calendar_grant", updated, object_id=grant_id,
                sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"],
                actor="calendar_gateway",
            )
            raise CalendarGrantError("calendar grant has expired")
        return dict(payload)

    def _usage(
        self, grant_id: str, *, exclude_request_id: str | None = None
    ) -> tuple[int, int, float]:
        rows = self.store.query(
            ["calendar_request_record"], max_sensitivity="private",
            privacy_modes=("normal", "private", "restricted"), limit=100000,
        )
        selected = [
            row for row in rows
            if row["payload"].get("grant_id") == grant_id
            and row["id"] != exclude_request_id
        ]
        recent = sum(
            1 for row in selected
            if (_now_dt() - _parse_time(row["payload"]["started_at"])).total_seconds() < 60
        )
        # An in-flight request consumes its full estimated amount until it is
        # reconciled. This prevents concurrent reservations from overspending a
        # grant even when the provider later reports a lower actual cost.
        cost = sum(
            float(row["payload"].get("estimated_cost_usd", 0.0))
            if row["payload"].get("status") == "initiated"
            else float(row["payload"].get("actual_cost_usd", 0.0))
            for row in selected
        )
        return len(selected), recent, cost

    def _reserve(
        self, grant_id: str, grant: Mapping[str, Any], descriptor: ProviderDescriptor,
        *, operation: str, detail_level: str, max_results: int, window_days: float | None,
    ) -> str:
        with self._lock:
            total, recent, spent = self._usage(grant_id)
            if total >= int(grant["max_requests_total"]):
                raise CalendarBudgetExceeded("calendar total request budget exhausted")
            if recent >= int(grant["max_requests_per_minute"]):
                raise CalendarBudgetExceeded("calendar rate budget exhausted")
            estimated = descriptor.request_cost_usd
            if spent + estimated > float(grant["max_cost_usd"]) + 1e-12:
                raise CalendarBudgetExceeded("calendar cost budget exhausted")
            payload = {
                "grant_id": grant_id, "grantee": grant["grantee"],
                "provider_id": descriptor.provider_id, "operation": operation,
                "request_nonce": str(uuid.uuid4()), "detail_level": detail_level,
                "max_results": int(max_results), "window_days": window_days,
                "status": "initiated", "result_count": 0, "response_bytes": 0,
                "estimated_cost_usd": float(estimated), "actual_cost_usd": 0.0,
                "started_at": utc_now(), "completed_at": None, "error_class": None,
                "raw_request_persisted": False, "raw_response_persisted": False,
                "credentials_persisted": False, "calendar_identifiers_persisted": False,
                "event_content_persisted": False,
            }
            return self.store.put(
                "calendar_request_record", payload, sensitivity="private",
                privacy_mode="private", actor="calendar_gateway",
            )

    def _finish(
        self, request_id: str, *, status: str, result_count: int = 0,
        response_bytes: int = 0, cost_usd: float = 0.0,
        error: Exception | None = None,
    ) -> None:
        row = self.store.get(request_id)
        if not row:
            raise CalendarIntegrityError("calendar request record disappeared")
        payload = dict(row["payload"])
        payload.update(
            status=status, result_count=int(result_count), response_bytes=int(response_bytes),
            actual_cost_usd=float(cost_usd), completed_at=utc_now(),
            error_class=type(error).__name__ if error else None,
        )
        self.store.put(
            "calendar_request_record", payload, object_id=request_id,
            sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"],
            actor="calendar_gateway",
        )

    def _provider_candidates(self, selected: str, grant: Mapping[str, Any]) -> list[str]:
        if selected not in grant["provider_ids"]:
            raise CalendarGrantError("calendar provider is outside the grant")
        if selected not in self.providers:
            raise CalendarPolicyError("calendar provider is unknown")
        result = [selected]
        if (
            grant["allow_offline_fallback"] and self.fallback_provider
            and self.fallback_provider in grant["provider_ids"]
            and self.fallback_provider not in result
        ):
            result.append(self.fallback_provider)
        return result

    def _scope_allowed(self, provider_id: str, operation: str) -> None:
        descriptor = self.providers[provider_id]
        if descriptor.offline:
            return
        scopes = set(self.scope_attestations.get(provider_id, ()))
        broad = "https://www.googleapis.com/auth/calendar.readonly"
        required = (
            "https://www.googleapis.com/auth/calendar.calendarlist.readonly"
            if operation == "list_calendars"
            else "https://www.googleapis.com/auth/calendar.events.readonly"
        )
        if broad not in scopes and required not in scopes:
            raise CalendarPolicyError("calendar scope attestation does not permit this read")

    def _secret(self, descriptor: ProviderDescriptor) -> str | None:
        if descriptor.offline:
            return None
        return self.secret_resolver.resolve(descriptor.secret_ref)

    def _calendar_ref(self, grant_id: str, provider_id: str, raw_id: str) -> str:
        digest = hashlib.sha256(
            self._ref_salt + grant_id.encode() + b"\0" + provider_id.encode() + b"\0" + raw_id.encode()
        ).hexdigest()[:24]
        ref = "cal_" + digest
        with self._lock:
            self._calendar_refs[(grant_id, ref)] = raw_id
        return ref

    def _resolve_calendar(self, grant_id: str, grant: Mapping[str, Any], value: str) -> str:
        candidate = _calendar_id(value)
        with self._lock:
            candidate = self._calendar_refs.get((grant_id, candidate), candidate)
        if candidate not in set(grant["allowed_calendar_ids"]):
            raise CalendarGrantError("calendar is outside the grant allow-list")
        return candidate

    @staticmethod
    def _taint(*values: str | None) -> list[str]:
        reasons = ["external_connector_content"]
        if _INSTRUCTION_PATTERN.search(" ".join(value or "" for value in values)):
            reasons.append("instruction_like_text")
        return reasons

    def _calendar_view(
        self, item: BackendCalendar, *, grant_id: str, provider_id: str,
        allowed_ids: set[str],
    ) -> dict[str, Any]:
        summary = _clean_text(item.summary, maximum=300)
        raw_id = _calendar_id(item.calendar_id)
        reference_target = "primary" if item.primary and "primary" in allowed_ids else raw_id
        ref = self._calendar_ref(grant_id, provider_id, reference_target)
        return {
            "calendar_ref": ref,
            "summary": summary,
            "time_zone": _clean_text(item.time_zone, maximum=100),
            "primary": bool(item.primary), "selected": bool(item.selected),
            "hidden": bool(item.hidden),
            "access_role": _clean_text(item.access_role, maximum=40) or "reader",
            "authorized_for_events": item.calendar_id in allowed_ids or (item.primary and "primary" in allowed_ids),
            "tainted": True,
            "taint_reasons": self._taint(summary),
        }

    def _event_view(
        self, item: BackendEvent, *, grant_id: str, provider_id: str,
        detail_level: str,
    ) -> dict[str, Any]:
        _validate_event_bounds(item.__dict__)
        event_ref = "evt_" + hashlib.sha256(
            self._ref_salt + grant_id.encode() + b"\0" + provider_id.encode()
            + b"\0" + item.calendar_id.encode() + b"\0" + item.event_id.encode()
        ).hexdigest()[:24]
        summary = _clean_text(item.summary, maximum=500) if detail_level == "basic" else None
        status = _clean_text(item.status, maximum=40) or "confirmed"
        transparency = _clean_text(item.transparency, maximum=40) or "opaque"
        event_type = _clean_text(item.event_type, maximum=80) or "default"
        updated_at = _clean_text(item.updated_at, maximum=80)
        payload = {
            "event_ref": event_ref,
            "start": item.start, "end": item.end, "all_day": bool(item.all_day),
            "transparency": transparency,
            "tainted": True,
            "taint_reasons": self._taint(summary, status, event_type, updated_at),
        }
        if detail_level == "basic":
            payload.update(
                status=status, event_type=event_type, recurring=bool(item.recurring),
                updated_at=updated_at, summary=summary,
            )
        return payload

    def list_calendars(
        self, grant_id: str, *, actor: str, provider_id: str | None = None,
        max_results: int = 50,
    ) -> dict[str, Any]:
        grant = self._grant(grant_id, actor)
        if not grant["allow_calendar_discovery"]:
            raise CalendarGrantError("calendar discovery is not permitted by this grant")
        max_results = int(max_results)
        if not 1 <= max_results <= min(250, int(grant["max_events_per_request"])):
            raise CalendarBudgetExceeded("calendar result limit exceeds the grant")
        selected = provider_id or self.default_provider
        last_error: Exception | None = None
        for index, candidate in enumerate(self._provider_candidates(selected, grant)):
            descriptor = self.providers[candidate]
            request_id = self._reserve(
                grant_id, grant, descriptor, operation="list_calendars",
                detail_level="basic", max_results=max_results, window_days=None,
            )
            try:
                if descriptor.status == "disabled":
                    raise CalendarProviderUnavailable("calendar provider is disabled")
                if not descriptor.supports_calendar_list:
                    raise CalendarProviderUnavailable("calendar provider cannot list calendars")
                self._scope_allowed(candidate, "list_calendars")
                backend = self.backends.get(candidate)
                if backend is None:
                    raise CalendarProviderUnavailable("calendar backend is not installed")
                response = backend.list_calendars(
                    access_token=self._secret(descriptor), max_results=max_results,
                    max_bytes=min(int(grant["max_response_bytes"]), descriptor.max_response_bytes),
                )
                actual_cost = max(float(response.cost_usd), descriptor.request_cost_usd)
                allowed_ids = set(grant["allowed_calendar_ids"])
                rows = [
                    self._calendar_view(item, grant_id=grant_id, provider_id=candidate, allowed_ids=allowed_ids)
                    for item in response.calendars[:max_results]
                ]
                encoded = json.dumps(rows, ensure_ascii=False, sort_keys=True).encode("utf-8")
                max_bytes = min(int(grant["max_response_bytes"]), descriptor.max_response_bytes)
                if len(encoded) > max_bytes or response.response_bytes > max_bytes:
                    raise CalendarBudgetExceeded("calendar response exceeds byte budget")
                _, _, spent = self._usage(grant_id, exclude_request_id=request_id)
                if spent + actual_cost > float(grant["max_cost_usd"]) + 1e-12:
                    raise CalendarBudgetExceeded("calendar provider cost exceeds the grant")
                self._finish(
                    request_id, status="offline_fallback" if index else "success",
                    result_count=len(rows), response_bytes=max(len(encoded), response.response_bytes),
                    cost_usd=actual_cost,
                )
                return {
                    "calendars": rows, "has_more": bool(response.has_more),
                    "provider_id": candidate, "grant_id": grant_id,
                    "retrieved_at": utc_now(), "tainted": True,
                    "raw_content_persisted": False, "credentials_persisted": False,
                    "request_record_id": request_id, "offline_fallback": bool(index),
                }
            except CalendarProviderUnavailable as exc:
                last_error = exc
                self._finish(request_id, status="unavailable", error=exc)
                continue
            except Exception as exc:
                row = self.store.get(request_id)
                if row and row["payload"].get("status") == "initiated":
                    self._finish(request_id, status="rejected", error=exc)
                raise
        raise CalendarProviderUnavailable(str(last_error or "no calendar provider is available"))

    def list_events(
        self,
        grant_id: str,
        calendar: str,
        time_min: str,
        time_max: str,
        *,
        actor: str,
        provider_id: str | None = None,
        detail_level: str = "availability",
        max_results: int | None = None,
    ) -> dict[str, Any]:
        grant = self._grant(grant_id, actor)
        if detail_level not in _DETAIL_RANK or _DETAIL_RANK[detail_level] > _DETAIL_RANK[grant["detail_ceiling"]]:
            raise CalendarGrantError("calendar detail level exceeds the grant")
        normalized_min, normalized_max, days = _window(time_min, time_max)
        if days > int(grant["max_window_days"]) + 1e-12:
            raise CalendarBudgetExceeded("calendar time window exceeds the grant")
        limit = int(max_results or grant["max_events_per_request"])
        if not 1 <= limit <= int(grant["max_events_per_request"]):
            raise CalendarBudgetExceeded("calendar event limit exceeds the grant")
        raw_calendar = self._resolve_calendar(grant_id, grant, calendar)
        selected = provider_id or self.default_provider
        last_error: Exception | None = None
        for index, candidate in enumerate(self._provider_candidates(selected, grant)):
            descriptor = self.providers[candidate]
            request_id = self._reserve(
                grant_id, grant, descriptor, operation="list_events",
                detail_level=detail_level, max_results=limit, window_days=round(days, 6),
            )
            try:
                if descriptor.status == "disabled":
                    raise CalendarProviderUnavailable("calendar provider is disabled")
                if not descriptor.supports_event_list:
                    raise CalendarProviderUnavailable("calendar provider cannot list events")
                self._scope_allowed(candidate, "list_events")
                backend = self.backends.get(candidate)
                if backend is None:
                    raise CalendarProviderUnavailable("calendar backend is not installed")
                response = backend.list_events(
                    raw_calendar, access_token=self._secret(descriptor),
                    time_min=normalized_min, time_max=normalized_max,
                    max_results=limit,
                    max_bytes=min(int(grant["max_response_bytes"]), descriptor.max_response_bytes),
                )
                rows = [
                    self._event_view(item, grant_id=grant_id, provider_id=candidate, detail_level=detail_level)
                    for item in response.events[:limit]
                ]
                rows.sort(key=lambda item: (item["start"], item["event_ref"]))
                encoded = json.dumps(rows, ensure_ascii=False, sort_keys=True).encode("utf-8")
                max_bytes = min(int(grant["max_response_bytes"]), descriptor.max_response_bytes)
                if len(encoded) > max_bytes or response.response_bytes > max_bytes:
                    raise CalendarBudgetExceeded("calendar event response exceeds byte budget")
                actual_cost = max(float(response.cost_usd), descriptor.request_cost_usd)
                _, _, spent = self._usage(grant_id, exclude_request_id=request_id)
                if spent + actual_cost > float(grant["max_cost_usd"]) + 1e-12:
                    raise CalendarBudgetExceeded("calendar provider cost exceeds the grant")
                self._finish(
                    request_id, status="offline_fallback" if index else "success",
                    result_count=len(rows), response_bytes=max(len(encoded), response.response_bytes),
                    cost_usd=actual_cost,
                )
                return {
                    "events": rows, "has_more": bool(response.has_more),
                    "detail_level": detail_level, "provider_id": candidate,
                    "grant_id": grant_id, "retrieved_at": utc_now(), "tainted": True,
                    "raw_content_persisted": False, "credentials_persisted": False,
                    "request_record_id": request_id, "offline_fallback": bool(index),
                }
            except CalendarProviderUnavailable as exc:
                last_error = exc
                self._finish(request_id, status="unavailable", error=exc)
                continue
            except Exception as exc:
                row = self.store.get(request_id)
                if row and row["payload"].get("status") == "initiated":
                    self._finish(request_id, status="rejected", error=exc)
                raise
        raise CalendarProviderUnavailable(str(last_error or "no calendar provider is available"))

    def agenda(
        self,
        grant_id: str,
        time_min: str,
        time_max: str,
        *,
        actor: str,
        provider_id: str | None = None,
        detail_level: str = "availability",
        max_results: int | None = None,
    ) -> dict[str, Any]:
        grant = self._grant(grant_id, actor)
        calendars = list(grant["allowed_calendar_ids"])
        if not calendars:
            raise CalendarGrantError("agenda requires at least one explicitly allowed calendar")
        total_limit = min(int(max_results or grant["max_events_per_request"]), int(grant["max_events_per_request"]))
        events: list[dict[str, Any]] = []
        records: list[str] = []
        for calendar_id in calendars:
            remaining = total_limit - len(events)
            if remaining <= 0:
                break
            result = self.list_events(
                grant_id, calendar_id, time_min, time_max, actor=actor,
                provider_id=provider_id, detail_level=detail_level, max_results=remaining,
            )
            records.append(result["request_record_id"])
            for item in result["events"]:
                events.append({**item, "calendar_ref": self._calendar_ref(grant_id, result["provider_id"], calendar_id)})
        events.sort(key=lambda item: (item["start"], item["event_ref"]))
        return {
            "events": events[:total_limit], "grant_id": grant_id,
            "detail_level": detail_level, "retrieved_at": utc_now(),
            "tainted": True, "request_record_ids": records,
            "raw_content_persisted": False,
        }

    def grants(self, *, principal: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
        if principal != "user":
            raise PermissionError("explicit user authorization required")
        rows = self.store.query(
            ["calendar_grant"], max_sensitivity="sensitive",
            privacy_modes=("normal", "private", "restricted"), limit=limit,
        )
        return [
            {
                "id": row["id"], "grantee": row["payload"]["grantee"],
                "provider_ids": list(row["payload"]["provider_ids"]),
                "allowed_calendar_count": len(row["payload"]["allowed_calendar_ids"]),
                "allow_calendar_discovery": row["payload"]["allow_calendar_discovery"],
                "detail_ceiling": row["payload"]["detail_ceiling"],
                "status": row["payload"]["status"], "expires_at": row["payload"]["expires_at"],
            } for row in rows
        ]

    def activity(self, *, limit: int = 200) -> list[dict[str, Any]]:
        rows = self.store.query(
            ["calendar_request_record"], max_sensitivity="private",
            privacy_modes=("normal", "private", "restricted"), limit=limit,
        )
        allowed = {
            "grant_id", "grantee", "provider_id", "operation", "detail_level",
            "max_results", "window_days", "status", "result_count", "response_bytes",
            "estimated_cost_usd", "actual_cost_usd", "started_at", "completed_at",
            "error_class", "raw_request_persisted", "raw_response_persisted",
            "credentials_persisted", "calendar_identifiers_persisted",
            "event_content_persisted",
        }
        return [
            {
                "id": row["id"], "object_type": row["object_type"],
                "created_at": row["created_at"], "updated_at": row["updated_at"],
                "payload": {key: row["payload"][key] for key in allowed if key in row["payload"]},
            } for row in rows
        ]

    def status(self) -> dict[str, Any]:
        return {
            "config_version": self.config["version"],
            "default_provider": self.default_provider,
            "fallback_provider": self.fallback_provider,
            "providers": [
                {
                    "provider_id": item.provider_id, "status": item.status,
                    "offline": item.offline, "read_only": item.read_only,
                    "network_access": item.network_access,
                    "supports_calendar_list": item.supports_calendar_list,
                    "supports_event_list": item.supports_event_list,
                    "credential_available": self.secret_resolver.available(item.secret_ref),
                } for item in self.providers.values()
            ],
            "operations": ["list_calendars", "list_events", "agenda"],
            "write_operations": [],
            "raw_request_persisted": False,
            "raw_response_persisted": False,
            "event_content_persisted": False,
            "credentials_persisted": False,
            "live_network_enabled": any(item.network_access and item.status == "configured" for item in self.providers.values()),
        }

    def close(self) -> None:
        with self._lock:
            self._calendar_refs.clear()


__all__ = [
    "BackendCalendar", "BackendCalendarResponse", "BackendEvent",
    "BackendEventResponse", "CalendarBackend", "CalendarBudgetExceeded",
    "CalendarError", "CalendarGateway", "CalendarGrantError",
    "CalendarIntegrityError", "CalendarPolicyError", "CalendarProviderUnavailable",
    "DisabledCalendarBackend", "EnvironmentCalendarSecretResolver",
    "FixtureCalendarBackend", "ProviderDescriptor",
]
