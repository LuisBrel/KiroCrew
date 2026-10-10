"""Explicit-user grants and persistent budget reservations for live model calls.

A configured provider or available API key is never sufficient authority to send
Luis-B data outside the local runtime.  Every live invocation must carry a
current grant bound to one agent, provider, structured-output contract,
sensitivity ceiling, request/rate budget, cost budget, and expiry.
"""
from __future__ import annotations

import hashlib
import json
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

from .store import SENSITIVITY_ORDER, utc_now


class ModelGrantError(RuntimeError):
    pass


class ModelGrantBudgetError(ModelGrantError):
    pass


def _parse_time(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception as exc:
        raise ModelGrantError("invalid live-model grant timestamp") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ModelGrantAuthorization:
    grant_id: str
    grantee: str
    provider_id: str
    contract: str
    sensitivity: str
    allow_offline_fallback: bool
    max_cost_usd: float


class ModelGrantManager:
    """Canonical live-model authorization and conservative budget accounting."""

    def __init__(
        self,
        root: str | Path,
        store: Any,
        providers: Mapping[str, Any],
        contracts: set[str] | list[str] | tuple[str, ...],
    ) -> None:
        self.root = Path(root).resolve()
        self.store = store
        self.providers = dict(providers)
        self.contracts = set(map(str, contracts))
        self._lock = threading.RLock()

    def _agents(self) -> set[str]:
        payload = json.loads(
            (self.root / "config" / "agents.json").read_text(encoding="utf-8")
        )
        return {
            str(item["id"])
            for item in payload["agents"]
            if item.get("status") == "active"
        }

    def create_grant(
        self,
        grantee: str,
        provider_ids: list[str],
        allowed_contracts: list[str],
        *,
        sensitivity_ceiling: str = "private",
        ttl_seconds: int = 3600,
        max_requests_total: int = 20,
        max_requests_per_minute: int = 5,
        max_cost_usd: float = 1.0,
        allow_offline_fallback: bool = False,
        principal: str | None = None,
        actor: str = "user",
    ) -> str:
        if principal != "user":
            raise PermissionError("explicit user authorization required")
        grantee = str(grantee)
        if grantee not in self._agents():
            raise ModelGrantError("live-model grantee is not an active registered agent")
        providers = sorted(set(map(str, provider_ids)))
        if not providers:
            raise ModelGrantError("live-model grant requires at least one provider")
        for provider_id in providers:
            descriptor = self.providers.get(provider_id)
            if descriptor is None:
                raise ModelGrantError("live-model grant contains an unknown provider")
            if bool(getattr(descriptor, "offline", False)):
                raise ModelGrantError("offline providers do not require live-model grants")
        contracts = sorted(set(map(str, allowed_contracts)))
        if not contracts or not set(contracts) <= self.contracts:
            raise ModelGrantError("live-model grant contains an unknown contract")
        if sensitivity_ceiling not in SENSITIVITY_ORDER:
            raise ModelGrantError("unknown live-model sensitivity ceiling")
        try:
            ttl_seconds = int(ttl_seconds)
            max_requests_total = int(max_requests_total)
            max_requests_per_minute = int(max_requests_per_minute)
            max_cost_usd = float(max_cost_usd)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ModelGrantError("invalid live-model grant budget") from exc
        if not 60 <= ttl_seconds <= 31_536_000:
            raise ModelGrantError("live-model grant lifetime is outside safe bounds")
        if not 1 <= max_requests_total <= 100_000:
            raise ModelGrantError("live-model request budget is outside safe bounds")
        if not 1 <= max_requests_per_minute <= 1_000:
            raise ModelGrantError("live-model rate budget is outside safe bounds")
        if not 0 <= max_cost_usd <= 10_000:
            raise ModelGrantError("live-model cost budget is outside safe bounds")
        now = _now()
        payload = {
            "grantee": grantee,
            "provider_ids": providers,
            "allowed_contracts": contracts,
            "sensitivity_ceiling": sensitivity_ceiling,
            "status": "active",
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(seconds=ttl_seconds)).isoformat(),
            "max_requests_total": max_requests_total,
            "max_requests_per_minute": max_requests_per_minute,
            "max_cost_usd": max_cost_usd,
            "allow_offline_fallback": bool(allow_offline_fallback),
        }
        return self.store.put(
            "model_provider_grant",
            payload,
            sensitivity="private",
            privacy_mode="private",
            actor=actor,
        )

    def revoke_grant(
        self,
        grant_id: str,
        *,
        reason: str = "user revocation",
        principal: str | None = None,
        actor: str = "user",
    ) -> str:
        if principal != "user":
            raise PermissionError("explicit user authorization required")
        row = self.store.get(grant_id)
        if not row or row["object_type"] != "model_provider_grant":
            raise ModelGrantError("live-model grant not found")
        payload = dict(row["payload"])
        if payload.get("status") == "revoked":
            return grant_id
        payload.update(
            status="revoked",
            revoked_at=utc_now(),
            revocation_reason=str(reason)[:1000],
        )
        self.store.put(
            "model_provider_grant",
            payload,
            object_id=grant_id,
            sensitivity=row["sensitivity"],
            privacy_mode=row["privacy_mode"],
            actor=actor,
        )
        return grant_id

    def _row(self, grant_id: str) -> dict[str, Any]:
        row = self.store.get(grant_id)
        if not row or row["object_type"] != "model_provider_grant":
            raise ModelGrantError("live-model grant not found")
        return row

    def authorize(
        self,
        grant_id: str,
        *,
        actor: str,
        provider_id: str,
        contract: str,
        sensitivity: str,
    ) -> ModelGrantAuthorization:
        row = self._row(grant_id)
        payload = dict(row["payload"])
        if payload.get("grantee") != actor:
            raise ModelGrantError("live-model grant does not belong to this agent")
        if payload.get("status") != "active":
            raise ModelGrantError("live-model grant is not active")
        if _parse_time(payload["expires_at"]) <= _now():
            payload["status"] = "expired"
            self.store.put(
                "model_provider_grant",
                payload,
                object_id=grant_id,
                sensitivity=row["sensitivity"],
                privacy_mode=row["privacy_mode"],
                actor="model_gateway",
            )
            raise ModelGrantError("live-model grant has expired")
        if provider_id not in set(payload["provider_ids"]):
            raise ModelGrantError("provider is outside the live-model grant")
        if contract not in set(payload["allowed_contracts"]):
            raise ModelGrantError("contract is outside the live-model grant")
        if sensitivity not in SENSITIVITY_ORDER:
            raise ModelGrantError("unknown model-input sensitivity")
        if SENSITIVITY_ORDER[sensitivity] > SENSITIVITY_ORDER[payload["sensitivity_ceiling"]]:
            raise ModelGrantError("model-input sensitivity exceeds grant ceiling")
        return ModelGrantAuthorization(
            grant_id=grant_id,
            grantee=actor,
            provider_id=provider_id,
            contract=contract,
            sensitivity=sensitivity,
            allow_offline_fallback=bool(payload["allow_offline_fallback"]),
            max_cost_usd=float(payload["max_cost_usd"]),
        )

    def _reservations(self, grant_id: str) -> list[dict[str, Any]]:
        rows = self.store.query(
            ["model_provider_reservation"],
            max_sensitivity="ordinary",
            privacy_modes=("normal",),
            limit=100_000,
        )
        return [row for row in rows if row["payload"].get("grant_id") == grant_id]

    @staticmethod
    def _charged_cost(payload: Mapping[str, Any]) -> float:
        if payload.get("status") == "initiated":
            return float(payload.get("reserved_cost_usd", 0.0))
        return float(payload.get("actual_cost_usd", 0.0))

    def reserve(
        self,
        authorization: ModelGrantAuthorization,
        *,
        request_material: str,
        reserved_cost_usd: float,
    ) -> str:
        try:
            reserved_cost_usd = float(reserved_cost_usd)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ModelGrantBudgetError("invalid live-model reservation cost") from exc
        if reserved_cost_usd < 0:
            raise ModelGrantBudgetError("live-model reservation cost cannot be negative")
        with self._lock:
            # Re-authorize at reservation time so revocation/expiry is observed.
            auth = self.authorize(
                authorization.grant_id,
                actor=authorization.grantee,
                provider_id=authorization.provider_id,
                contract=authorization.contract,
                sensitivity=authorization.sensitivity,
            )
            self.store.begin()
            try:
                row = self._row(auth.grant_id)
                grant = row["payload"]
                reservations = self._reservations(auth.grant_id)
                if len(reservations) >= int(grant["max_requests_total"]):
                    raise ModelGrantBudgetError("live-model request budget exhausted")
                cutoff = _now() - timedelta(minutes=1)
                recent = sum(
                    _parse_time(item["payload"]["started_at"]) >= cutoff
                    for item in reservations
                )
                if recent >= int(grant["max_requests_per_minute"]):
                    raise ModelGrantBudgetError("live-model minute rate exceeded")
                spent_or_reserved = sum(
                    self._charged_cost(item["payload"]) for item in reservations
                )
                if spent_or_reserved + reserved_cost_usd > float(grant["max_cost_usd"]) + 1e-12:
                    raise ModelGrantBudgetError("live-model grant cost budget exhausted")
                payload = {
                    "grant_id": auth.grant_id,
                    "grantee": auth.grantee,
                    "provider_id": auth.provider_id,
                    "contract": auth.contract,
                    "sensitivity": auth.sensitivity,
                    "request_sha256": _sha256(request_material),
                    "status": "initiated",
                    "reserved_cost_usd": reserved_cost_usd,
                    "actual_cost_usd": 0.0,
                    "attempts": 0,
                    "started_at": utc_now(),
                    "completed_at": None,
                    "error_class": None,
                    "raw_input_persisted": False,
                    "raw_output_persisted": False,
                    "credentials_persisted": False,
                }
                reservation_id = self.store._put(
                    "model_provider_reservation",
                    payload,
                    object_id=None,
                    sensitivity="ordinary",
                    privacy_mode="normal",
                    actor="model_gateway",
                    validate=True,
                )
                self.store.commit()
                return reservation_id
            except Exception:
                self.store.rollback()
                raise

    def finish(
        self,
        reservation_id: str,
        *,
        status: str,
        actual_cost_usd: float,
        attempts: int,
        error: Exception | None = None,
    ) -> None:
        if status not in {"success", "error", "unavailable", "rejected", "fallback"}:
            raise ModelGrantError("invalid live-model reservation outcome")
        row = self.store.get(reservation_id)
        if not row or row["object_type"] != "model_provider_reservation":
            raise ModelGrantError("live-model reservation not found")
        payload = dict(row["payload"])
        if payload.get("status") != "initiated":
            # Idempotent same-state settlement is acceptable; conflicting replay is not.
            if (
                payload.get("status") == status
                and int(payload.get("attempts", 0)) == int(attempts)
                and abs(float(payload.get("actual_cost_usd", 0.0)) - float(actual_cost_usd)) < 1e-12
            ):
                return
            raise ModelGrantError("live-model reservation was already settled")
        actual = max(0.0, float(actual_cost_usd))
        payload.update(
            status=status,
            actual_cost_usd=actual,
            attempts=max(0, int(attempts)),
            completed_at=utc_now(),
            error_class=type(error).__name__ if error else None,
        )
        self.store.put(
            "model_provider_reservation",
            payload,
            object_id=reservation_id,
            sensitivity="ordinary",
            privacy_mode="normal",
            actor="model_gateway",
        )

    def allows_offline_fallback(self, grant_id: str, *, actor: str) -> bool:
        row = self._row(grant_id)
        payload = row["payload"]
        if payload.get("grantee") != actor or payload.get("status") != "active":
            return False
        if _parse_time(payload["expires_at"]) <= _now():
            return False
        return bool(payload.get("allow_offline_fallback"))

    def status(self) -> dict[str, Any]:
        rows = self.store.query(
            ["model_provider_grant", "model_provider_reservation"],
            max_sensitivity="private",
            privacy_modes=("normal", "private"),
            limit=100_000,
        )
        grants = [row for row in rows if row["object_type"] == "model_provider_grant"]
        reservations = [
            row for row in rows if row["object_type"] == "model_provider_reservation"
        ]
        return {
            "grants_total": len(grants),
            "grants_active": sum(row["payload"].get("status") == "active" for row in grants),
            "reservations_total": len(reservations),
            "raw_input_persistence": False,
            "raw_output_persistence": False,
            "credentials_persistence": False,
        }


__all__ = [
    "ModelGrantAuthorization",
    "ModelGrantBudgetError",
    "ModelGrantError",
    "ModelGrantManager",
]
