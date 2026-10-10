"""Governed provider-neutral structured model runtime for LifeOS.

The source distribution defaults to a disabled provider and deterministic
fixtures.  A reviewed live provider may be activated only by deployment-owned
configuration plus an explicit per-agent live-model grant.  Every response is
strictly schema validated and remains proposal data without canonical authority.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, Mapping

from .model_contracts import ContractError, ModelContractRegistry
from .store import SENSITIVITY_ORDER, utc_now


MAX_MODEL_IO_BYTES = 2 * 1024 * 1024
ENVIRONMENT_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class ModelGatewayError(RuntimeError):
    pass


class ProviderUnavailable(ModelGatewayError):
    """Provider is temporarily unavailable; explicit offline fallback may apply."""


class ProviderPolicyError(ModelGatewayError):
    """Deployment/auth/endpoint policy failure; never hidden by fallback."""


class ModelProtocolError(ModelGatewayError):
    """Provider request/response violated the reviewed protocol."""


class ModelRefusalError(ModelGatewayError):
    """Provider explicitly refused or safety-filtered the request."""


class ModelBudgetError(ModelGatewayError):
    pass


class RetryableModelError(ModelGatewayError):
    def __init__(self, message: str, *, retry_after_seconds: float | None = None):
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


class CircuitOpenError(ModelGatewayError):
    pass


@dataclass(frozen=True)
class ProviderDescriptor:
    provider_id: str
    model_id: str
    status: str = "disabled"
    offline: bool = False
    structured_output: bool = True
    json_schema: bool = True
    max_input_tokens: int = 8192
    max_output_tokens: int = 2048
    input_usd_per_million: float = 0.0
    output_usd_per_million: float = 0.0
    timeout_seconds: float = 30.0
    max_retries: int = 0
    secret_ref: str | None = None
    requires_live_grant: bool = False
    endpoint_id: str | None = None

    def __post_init__(self) -> None:
        if not self.provider_id or not self.model_id:
            raise ValueError("provider and model identifiers are required")
        if self.status not in {"disabled", "sandbox", "configured"}:
            raise ValueError("invalid provider status")
        if self.max_input_tokens < 1 or self.max_output_tokens < 1:
            raise ValueError("provider token ceilings must be positive")
        if self.input_usd_per_million < 0 or self.output_usd_per_million < 0:
            raise ValueError("provider costs cannot be negative")
        if not 0 < self.timeout_seconds <= 600:
            raise ValueError("provider timeout is outside the allowed range")
        if not 0 <= self.max_retries <= 5:
            raise ValueError("provider retry count is outside the allowed range")
        if not self.structured_output:
            raise ValueError("LifeOS providers must support structured output")
        if self.requires_live_grant and self.offline:
            raise ValueError("offline providers cannot require a live-model grant")


@dataclass(frozen=True)
class ModelRunBudget:
    max_input_tokens: int = 4096
    max_output_tokens: int = 1024
    max_total_tokens: int = 5120
    max_cost_usd: float = 0.05
    max_attempts: int = 2
    allow_offline_fallback: bool = False

    def __post_init__(self) -> None:
        if min(self.max_input_tokens, self.max_output_tokens, self.max_total_tokens) < 1:
            raise ValueError("model token budgets must be positive")
        if self.max_total_tokens < self.max_input_tokens:
            raise ValueError("total-token budget cannot be below input budget")
        if self.max_cost_usd < 0:
            raise ValueError("model cost budget cannot be negative")
        if not 1 <= self.max_attempts <= 6:
            raise ValueError("model attempt budget is outside the allowed range")


@dataclass(frozen=True)
class ModelRequest:
    contract: str
    prompt: str
    context: Mapping[str, Any]
    max_output_tokens: int
    timeout_seconds: float
    output_schema: Mapping[str, Any] = field(default_factory=dict)
    client_request_id: str | None = None


@dataclass(frozen=True)
class BackendResponse:
    payload: Mapping[str, Any] | str
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None
    client_request_id: str | None = None
    provider_request_id: str | None = None
    provider_response_id: str | None = None
    provider_message_id: str | None = None
    provider_status: str | None = None


@dataclass(frozen=True)
class ModelRunResult:
    payload: dict[str, Any]
    provider_id: str
    model_id: str
    contract: str
    fallback_used: bool
    attempts: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost_usd: float
    audit_id: str
    agent_id: str | None = None
    grant_id: str | None = None
    reservation_id: str | None = None
    client_request_id: str | None = None
    provider_request_id: str | None = None
    provider_response_id: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class EnvironmentSecretResolver:
    """Resolve only deployment-owned, allow-listed logical secret references."""

    def __init__(self, allowed: Mapping[str, str] | None = None) -> None:
        self.allowed = dict(allowed or {})
        for logical, environment_name in self.allowed.items():
            if (
                not logical
                or not environment_name
                or not ENVIRONMENT_NAME.fullmatch(environment_name)
            ):
                raise ValueError("invalid model secret allow-list")

    def available(self, logical_reference: str | None) -> bool:
        if not logical_reference:
            return True
        variable = self.allowed.get(logical_reference)
        return bool(variable and os.environ.get(variable))

    def resolve(self, logical_reference: str | None) -> str | None:
        if not logical_reference:
            return None
        variable = self.allowed.get(logical_reference)
        if not variable:
            raise ProviderUnavailable("provider credential reference is not allow-listed")
        value = os.environ.get(variable)
        if not value:
            raise ProviderUnavailable("provider credential is unavailable")
        return value


class ModelBackend:
    def generate(self, request: ModelRequest, *, secret: str | None) -> BackendResponse:
        raise NotImplementedError


class DisabledModelBackend(ModelBackend):
    def generate(self, request: ModelRequest, *, secret: str | None) -> BackendResponse:
        raise ProviderUnavailable("model provider is disabled")


class FixtureModelBackend(ModelBackend):
    """Deterministic offline backend following the production contract path."""

    def __init__(self, fixtures: Mapping[str, Any] | None = None) -> None:
        self.fixtures = dict(fixtures or {})
        self.calls: list[dict[str, Any]] = []
        self._lock = threading.Lock()

    def generate(self, request: ModelRequest, *, secret: str | None) -> BackendResponse:
        if secret is not None:
            raise ModelGatewayError("offline fixture must not receive a credential")
        with self._lock:
            self.calls.append(
                {
                    "contract": request.contract,
                    "prompt_length": len(request.prompt),
                    "context_keys": sorted(request.context),
                }
            )
            fixture = self.fixtures.get(request.contract)
            if callable(fixture):
                fixture = fixture(request)
            elif isinstance(fixture, list):
                if not fixture:
                    raise ProviderUnavailable("fixture response queue is empty")
                fixture = fixture.pop(0)
        if isinstance(fixture, Exception):
            raise fixture
        if fixture is None:
            raise ProviderUnavailable(
                f"no deterministic fixture for contract: {request.contract}"
            )
        payload = fixture if isinstance(fixture, str) else json.loads(json.dumps(fixture))
        output_text = payload if isinstance(payload, str) else json.dumps(payload)
        return BackendResponse(
            payload=payload,
            input_tokens=_estimate_tokens(
                request.prompt + json.dumps(request.context, sort_keys=True)
            ),
            output_tokens=_estimate_tokens(output_text),
            cost_usd=0.0,
            client_request_id=request.client_request_id,
            provider_status="completed",
        )


class CallableModelBackend(ModelBackend):
    """Reviewed deployment adapter around a callable supplied outside agent data."""

    def __init__(
        self,
        callable_backend: Callable[[ModelRequest, str | None], BackendResponse],
    ) -> None:
        if not callable(callable_backend):
            raise TypeError("model backend must be callable")
        self.callable_backend = callable_backend

    def generate(self, request: ModelRequest, *, secret: str | None) -> BackendResponse:
        response = self.callable_backend(request, secret)
        if not isinstance(response, BackendResponse):
            raise ModelGatewayError("provider backend returned an invalid response type")
        return response


@dataclass
class _CircuitState:
    failures: int = 0
    opened_at: float | None = None


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, cooldown_seconds: float = 30.0):
        if failure_threshold < 1 or cooldown_seconds <= 0:
            raise ValueError("invalid circuit-breaker policy")
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self._states: dict[str, _CircuitState] = {}
        self._lock = threading.Lock()

    def before_call(self, provider_id: str) -> str:
        with self._lock:
            state = self._states.setdefault(provider_id, _CircuitState())
            if state.opened_at is None:
                return "closed"
            if time.monotonic() - state.opened_at < self.cooldown_seconds:
                raise CircuitOpenError("model provider circuit is open")
            return "half_open"

    def success(self, provider_id: str) -> None:
        with self._lock:
            self._states[provider_id] = _CircuitState()

    def failure(self, provider_id: str) -> str:
        with self._lock:
            state = self._states.setdefault(provider_id, _CircuitState())
            state.failures += 1
            if state.failures >= self.failure_threshold:
                state.opened_at = time.monotonic()
                return "open"
            return "closed"

    def status(self, provider_id: str) -> str:
        with self._lock:
            state = self._states.get(provider_id, _CircuitState())
            if state.opened_at is None:
                return "closed"
            if time.monotonic() - state.opened_at >= self.cooldown_seconds:
                return "half_open"
            return "open"


def _estimate_tokens(text: str) -> int:
    # Conservative dependency-free guardrail. Provider usage may only raise it.
    return max(1, (len(text.encode("utf-8")) + 2) // 3)


def _shape(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _shape(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return ["list", len(value), _shape(value[0]) if value else None]
    return type(value).__name__


def _shape_hash(payload: Mapping[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(_shape(payload), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


@dataclass(frozen=True)
class _InvocationResult:
    payload: dict[str, Any]
    descriptor: ProviderDescriptor
    input_tokens: int
    output_tokens: int
    cost_usd: float
    attempts: int
    reservation_id: str | None
    client_request_id: str | None
    provider_request_id: str | None
    provider_response_id: str | None


class ModelGateway:
    def __init__(
        self,
        *,
        root: str | Path,
        store=None,
        descriptors: Mapping[str, ProviderDescriptor] | None = None,
        backends: Mapping[str, ModelBackend] | None = None,
        default_provider: str = "disabled",
        fallback_provider: str | None = None,
        default_budget: ModelRunBudget | None = None,
        secret_resolver: EnvironmentSecretResolver | None = None,
        circuit_breaker: CircuitBreaker | None = None,
        grant_manager=None,
        allow_live_network: bool = False,
        sleep: Callable[[float], None] | None = None,
    ) -> None:
        self.root = Path(root).resolve()
        self.store = store
        self.contracts = ModelContractRegistry(self.root)
        self.descriptors = dict(descriptors or {})
        self.backends = dict(backends or {})
        self.default_provider = default_provider
        self.fallback_provider = fallback_provider
        self.default_budget = default_budget or ModelRunBudget()
        self.secret_resolver = secret_resolver or EnvironmentSecretResolver()
        self.circuit = circuit_breaker or CircuitBreaker()
        self.grant_manager = grant_manager
        self.allow_live_network = bool(allow_live_network)
        self._sleep = sleep or time.sleep
        if default_provider not in self.descriptors:
            raise ValueError("default model provider is not registered")
        unknown_backends = set(self.backends) - set(self.descriptors)
        if unknown_backends:
            raise ValueError(f"model backends lack descriptors: {sorted(unknown_backends)}")
        if fallback_provider and fallback_provider not in self.descriptors:
            raise ValueError("fallback model provider is not registered")
        if not self.allow_live_network and any(
            descriptor.status == "configured" and not descriptor.offline
            for descriptor in self.descriptors.values()
            if descriptor.requires_live_grant
        ):
            raise ProviderPolicyError("live model network access is disabled")

    @classmethod
    def from_config(
        cls,
        root: str | Path,
        *,
        store=None,
        fixture_responses: Mapping[str, Any] | None = None,
        injected_backends: Mapping[str, ModelBackend] | None = None,
        secret_allowlist: Mapping[str, str] | None = None,
        allow_live_network: bool = False,
        live_provider_activations: Mapping[str, Mapping[str, Any]] | None = None,
        live_transports: Mapping[str, Any] | None = None,
        sleep: Callable[[float], None] | None = None,
    ) -> "ModelGateway":
        root_path = Path(root).resolve()
        config_path = root_path / "config" / "model_providers.json"
        if not config_path.is_file():
            descriptors = {
                "disabled": ProviderDescriptor("disabled", "none", "disabled")
            }
            return cls(
                root=root_path,
                store=store,
                descriptors=descriptors,
                backends={"disabled": DisabledModelBackend()},
                sleep=sleep,
            )
        config = json.loads(config_path.read_text(encoding="utf-8"))
        allowed_top = {
            "version",
            "default_provider",
            "fallback_provider",
            "default_budget",
            "providers",
        }
        if set(config) != allowed_top or config.get("version") != 1:
            raise ValueError("model-provider configuration contract mismatch")
        descriptors: dict[str, ProviderDescriptor] = {}
        for raw in config["providers"]:
            descriptor = ProviderDescriptor(**raw)
            if descriptor.provider_id in descriptors:
                raise ValueError("duplicate model-provider identifier")
            descriptors[descriptor.provider_id] = descriptor
        contracts = ModelContractRegistry(root_path)
        activations = {
            str(key): dict(value)
            for key, value in dict(live_provider_activations or {}).items()
        }
        unknown = set(activations) - set(descriptors)
        if unknown:
            raise ProviderPolicyError("unknown live-model provider activation")
        if activations and not allow_live_network:
            raise ProviderPolicyError(
                "live-model activation requires explicit runtime network authorization"
            )
        backends: dict[str, ModelBackend] = {"disabled": DisabledModelBackend()}
        if "fixture" in descriptors:
            backends["fixture"] = FixtureModelBackend(fixture_responses)
        transports = dict(live_transports or {})
        injected = dict(injected_backends or {})
        unknown_transports = set(transports) - set(activations)
        if unknown_transports:
            raise ProviderPolicyError(
                "live-model transport supplied without a matching reviewed activation"
            )
        activation_keys = {
            "model_id",
            "endpoint",
            "secret_ref",
            "allowed_contracts",
            "input_usd_per_million",
            "output_usd_per_million",
            "pricing_verified_at",
            "max_input_tokens",
            "max_output_tokens",
            "timeout_seconds",
            "max_retries",
            "max_response_bytes",
            "safety_identifier",
        }
        for provider_id, raw in activations.items():
            if set(raw) != activation_keys:
                raise ProviderPolicyError("live-model activation contract mismatch")
            source = descriptors[provider_id]
            if source.offline:
                raise ProviderPolicyError("offline provider cannot be activated as live")
            if provider_id != "openai_responses":
                raise ProviderPolicyError("provider has no reviewed live adapter")
            try:
                prices = (
                    float(raw["input_usd_per_million"]),
                    float(raw["output_usd_per_million"]),
                )
                max_input = int(raw["max_input_tokens"])
                max_output = int(raw["max_output_tokens"])
                timeout_seconds = float(raw["timeout_seconds"])
                max_retries = int(raw["max_retries"])
                max_response_bytes = int(raw["max_response_bytes"])
            except (TypeError, ValueError, OverflowError) as exc:
                raise ProviderPolicyError("invalid live-model activation budget") from exc
            if prices[0] <= 0 or prices[1] <= 0:
                raise ProviderPolicyError("live-model pricing must be explicitly supplied")
            allowed_contracts = tuple(sorted(set(map(str, raw["allowed_contracts"]))))
            if not allowed_contracts or not set(allowed_contracts) <= set(contracts.names()):
                raise ProviderPolicyError("live-model contract allow-list is invalid")
            for contract in allowed_contracts:
                contracts.provider_schema(contract)
            descriptor = replace(
                source,
                model_id=str(raw["model_id"]),
                status="configured",
                max_input_tokens=max_input,
                max_output_tokens=max_output,
                input_usd_per_million=prices[0],
                output_usd_per_million=prices[1],
                timeout_seconds=timeout_seconds,
                max_retries=max_retries,
                secret_ref=str(raw["secret_ref"]),
                requires_live_grant=True,
                endpoint_id="openai_responses_v1",
            )
            descriptors[provider_id] = descriptor
            if provider_id in injected:
                raise ProviderPolicyError(
                    "reviewed live providers cannot be replaced by an injected backend"
                )
            from .live_model import OpenAIResponsesBackend, OpenAIResponsesPolicy

            policy = OpenAIResponsesPolicy(
                provider_id=provider_id,
                model_id=descriptor.model_id,
                endpoint=str(raw["endpoint"]),
                allowed_contracts=allowed_contracts,
                pricing_verified_at=str(raw["pricing_verified_at"]),
                max_response_bytes=max_response_bytes,
                safety_identifier=(
                    str(raw["safety_identifier"])
                    if raw["safety_identifier"] is not None
                    else None
                ),
            )
            backends[provider_id] = OpenAIResponsesBackend(
                policy,
                transport=transports.get(provider_id),
            )
        for provider_id, backend in injected.items():
            if provider_id not in descriptors:
                raise ProviderPolicyError("injected model backend is not registered")
            descriptor = descriptors[provider_id]
            if not descriptor.offline:
                raise ProviderPolicyError(
                    "live injected model backend requires reviewed activation"
                )
            if not isinstance(backend, ModelBackend):
                raise ProviderPolicyError("injected model backend violates provider contract")
            backends[provider_id] = backend
        grant_manager = None
        if store is not None:
            from .model_grants import ModelGrantManager

            grant_manager = ModelGrantManager(
                root_path, store, descriptors, contracts.names()
            )
        return cls(
            root=root_path,
            store=store,
            descriptors=descriptors,
            backends=backends,
            default_provider=config["default_provider"],
            fallback_provider=config.get("fallback_provider"),
            default_budget=ModelRunBudget(**config["default_budget"]),
            secret_resolver=EnvironmentSecretResolver(secret_allowlist),
            grant_manager=grant_manager,
            allow_live_network=allow_live_network,
            sleep=sleep,
        )

    def _descriptor(self, provider_id: str) -> ProviderDescriptor:
        descriptor = self.descriptors.get(provider_id)
        if descriptor is None:
            raise ProviderUnavailable("unknown model provider")
        if descriptor.status == "disabled":
            raise ProviderUnavailable("model provider is disabled")
        if not descriptor.json_schema:
            raise ProviderUnavailable("provider lacks required JSON-Schema capability")
        if provider_id not in self.backends:
            raise ProviderUnavailable("provider backend is not installed")
        if descriptor.requires_live_grant and not self.allow_live_network:
            raise ProviderPolicyError("live-model network access is disabled")
        return descriptor

    @staticmethod
    def _cost(
        descriptor: ProviderDescriptor, input_tokens: int, output_tokens: int
    ) -> float:
        return (
            input_tokens * descriptor.input_usd_per_million
            + output_tokens * descriptor.output_usd_per_million
        ) / 1_000_000

    def _audit(
        self,
        *,
        requested_provider: str,
        actual_provider: str | None,
        descriptor: ProviderDescriptor | None,
        contract: str,
        status: str,
        fallback_used: bool,
        input_tokens: int,
        output_tokens: int,
        cost_usd: float,
        attempts: int,
        latency_ms: int,
        output_payload: Mapping[str, Any] | None,
        error_class: str | None,
        agent_id: str | None,
        grant_id: str | None,
        reservation_id: str | None,
        sensitivity: str,
        client_request_id: str | None,
        provider_request_id: str | None,
        provider_response_id: str | None,
    ) -> str:
        if self.store is None:
            return "audit-disabled"
        payload = {
            "requested_provider": requested_provider,
            "actual_provider": actual_provider,
            "model_id": descriptor.model_id if descriptor else None,
            "contract": contract,
            "status": status,
            "fallback_used": fallback_used,
            "input_tokens": int(input_tokens),
            "output_tokens": int(output_tokens),
            "total_tokens": int(input_tokens + output_tokens),
            "cost_usd": round(float(cost_usd), 10),
            "attempts": int(attempts),
            "latency_ms": int(latency_ms),
            "output_shape_sha256": (
                _shape_hash(output_payload) if output_payload is not None else None
            ),
            "error_class": error_class,
            "circuit_state": (
                self.circuit.status(actual_provider) if actual_provider else "not_called"
            ),
            "agent_id": agent_id,
            "grant_id": grant_id,
            "reservation_id": reservation_id,
            "sensitivity": sensitivity,
            "endpoint_id": descriptor.endpoint_id if descriptor else None,
            "client_request_id": client_request_id,
            "provider_request_id": provider_request_id,
            "provider_response_id": provider_response_id,
            "remote_store_requested": False,
            "tools_requested": False,
            "stream_requested": False,
            "background_requested": False,
            "raw_prompt_persisted": False,
            "raw_context_persisted": False,
            "raw_output_persisted": False,
            "raw_response_persisted": False,
            "credentials_persisted": False,
            "created_at": utc_now(),
        }
        return self.store.put(
            "model_run_record",
            payload,
            sensitivity="ordinary",
            privacy_mode="normal",
            actor="model_gateway",
        )

    def _finish_reservation(
        self,
        reservation_id: str | None,
        *,
        status: str,
        actual_cost_usd: float,
        attempts: int,
        error: Exception | None = None,
    ) -> None:
        if reservation_id is None:
            return
        if self.grant_manager is None:
            raise ModelGatewayError("live-model reservation manager is unavailable")
        self.grant_manager.finish(
            reservation_id,
            status=status,
            actual_cost_usd=actual_cost_usd,
            attempts=attempts,
            error=error,
        )

    def _invoke(
        self,
        provider_id: str,
        request: ModelRequest,
        budget: ModelRunBudget,
        *,
        agent_id: str | None,
        grant_id: str | None,
        sensitivity: str,
    ) -> _InvocationResult:
        descriptor = self._descriptor(provider_id)
        input_estimate = _estimate_tokens(
            request.prompt + json.dumps(request.context, sort_keys=True, default=str)
        )
        if input_estimate > min(budget.max_input_tokens, descriptor.max_input_tokens):
            raise ModelBudgetError("model input-token budget exceeded")
        allowed_output = min(budget.max_output_tokens, descriptor.max_output_tokens)
        if input_estimate + allowed_output > budget.max_total_tokens:
            allowed_output = budget.max_total_tokens - input_estimate
        if allowed_output < 1:
            raise ModelBudgetError("model total-token budget leaves no output allowance")
        preflight_cost = self._cost(descriptor, input_estimate, allowed_output)
        if preflight_cost > budget.max_cost_usd:
            raise ModelBudgetError("model maximum-cost preflight failed")
        attempts_allowed = min(budget.max_attempts, descriptor.max_retries + 1)
        client_request_id = str(uuid.uuid4())
        provider_schema = self.contracts.provider_schema(request.contract)
        reservation_id: str | None = None
        if descriptor.requires_live_grant:
            if self.grant_manager is None or not agent_id or not grant_id:
                raise ProviderPolicyError(
                    "live-model invocation requires an explicit agent-bound grant"
                )
            authorization = self.grant_manager.authorize(
                grant_id,
                actor=agent_id,
                provider_id=provider_id,
                contract=request.contract,
                sensitivity=sensitivity,
            )
            # Persist only a nonce-derived request fingerprint.  Hashing prompt or
            # context content would still leak equality and invite guessing attacks
            # against low-entropy personal data.
            request_material = json.dumps(
                {
                    "contract": request.contract,
                    "provider_id": provider_id,
                    "client_request_id": client_request_id,
                },
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            )
            reservation_id = self.grant_manager.reserve(
                authorization,
                request_material=request_material,
                reserved_cost_usd=preflight_cost * attempts_allowed,
            )
        backend = self.backends[provider_id]
        attempts = 0
        last_error: Exception | None = None
        last_response: BackendResponse | None = None
        try:
            while attempts < attempts_allowed:
                attempts += 1
                self.circuit.before_call(provider_id)
                secret: str | None = None
                try:
                    try:
                        secret = self.secret_resolver.resolve(descriptor.secret_ref)
                    except ProviderUnavailable as exc:
                        if descriptor.requires_live_grant:
                            raise ProviderPolicyError(
                                "deployment-owned live-model credential is unavailable"
                            ) from exc
                        raise
                    response = backend.generate(
                        ModelRequest(
                            contract=request.contract,
                            prompt=request.prompt,
                            context=request.context,
                            max_output_tokens=allowed_output,
                            timeout_seconds=descriptor.timeout_seconds,
                            output_schema=provider_schema,
                            client_request_id=client_request_id,
                        ),
                        secret=secret,
                    )
                    if not isinstance(response, BackendResponse):
                        raise ModelGatewayError("provider returned an invalid response")
                    last_response = response
                    if isinstance(response.payload, str):
                        if len(response.payload.encode("utf-8")) > MAX_MODEL_IO_BYTES:
                            raise ModelBudgetError("model output byte limit exceeded")
                        try:
                            payload = json.loads(response.payload)
                        except json.JSONDecodeError as exc:
                            raise ContractError("model output is not valid JSON") from exc
                    elif isinstance(response.payload, Mapping):
                        payload = dict(response.payload)
                    else:
                        raise ContractError("model output must be a JSON object")
                    try:
                        serialized_payload = json.dumps(
                            payload,
                            ensure_ascii=False,
                            sort_keys=True,
                            separators=(",", ":"),
                        )
                    except (TypeError, ValueError, RecursionError) as exc:
                        raise ContractError("model output is not JSON serializable") from exc
                    if len(serialized_payload.encode("utf-8")) > MAX_MODEL_IO_BYTES:
                        raise ModelBudgetError("model output byte limit exceeded")
                    self.contracts.validate(request.contract, payload)
                    reported_input = (
                        input_estimate
                        if response.input_tokens is None
                        else int(response.input_tokens)
                    )
                    output_estimate = _estimate_tokens(serialized_payload)
                    reported_output = (
                        output_estimate
                        if response.output_tokens is None
                        else int(response.output_tokens)
                    )
                    if reported_input < 0 or reported_output < 0:
                        raise ModelBudgetError("provider reported invalid token usage")
                    input_tokens = max(input_estimate, reported_input)
                    output_tokens = max(output_estimate, reported_output)
                    if input_tokens > min(
                        budget.max_input_tokens, descriptor.max_input_tokens
                    ):
                        raise ModelBudgetError("reported model input exceeds budget")
                    if output_tokens > min(
                        budget.max_output_tokens, descriptor.max_output_tokens
                    ):
                        raise ModelBudgetError("reported model output exceeds budget")
                    if input_tokens + output_tokens > budget.max_total_tokens:
                        raise ModelBudgetError("reported total model usage exceeds budget")
                    calculated_cost = self._cost(
                        descriptor, input_tokens, output_tokens
                    )
                    reported_cost = (
                        calculated_cost
                        if response.cost_usd is None
                        else float(response.cost_usd)
                    )
                    final_attempt_cost = max(calculated_cost, reported_cost)
                    # Conservatively account for prior attempts whose exact usage may
                    # not be returned by the provider.
                    cost = final_attempt_cost + preflight_cost * max(0, attempts - 1)
                    if cost < 0 or cost > budget.max_cost_usd:
                        raise ModelBudgetError("reported model cost exceeds budget")
                    self.circuit.success(provider_id)
                    self._finish_reservation(
                        reservation_id,
                        status="success",
                        actual_cost_usd=cost,
                        attempts=attempts,
                    )
                    return _InvocationResult(
                        payload=payload,
                        descriptor=descriptor,
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                        cost_usd=cost,
                        attempts=attempts,
                        reservation_id=reservation_id,
                        client_request_id=response.client_request_id or client_request_id,
                        provider_request_id=response.provider_request_id,
                        provider_response_id=response.provider_response_id,
                    )
                except RetryableModelError as exc:
                    last_error = exc
                    self.circuit.failure(provider_id)
                    if attempts >= attempts_allowed:
                        raise
                    delay = (
                        float(exc.retry_after_seconds)
                        if exc.retry_after_seconds is not None
                        else min(2.0, 0.25 * (2 ** (attempts - 1)))
                    )
                    self._sleep(max(0.0, min(30.0, delay)))
                except (ProviderUnavailable, ModelProtocolError) as exc:
                    last_error = exc
                    self.circuit.failure(provider_id)
                    raise
                except Exception:
                    raise
                finally:
                    # Python cannot guarantee zeroization of immutable strings.
                    # Keep credentials deployment-scoped and release references promptly.
                    secret = None
            raise last_error or ModelGatewayError("model invocation failed")
        except Exception as exc:
            status = (
                "unavailable"
                if isinstance(exc, (ProviderUnavailable, RetryableModelError, CircuitOpenError))
                else "rejected"
                if isinstance(
                    exc,
                    (
                        ProviderPolicyError,
                        ModelProtocolError,
                        ModelRefusalError,
                        ModelBudgetError,
                        ContractError,
                    ),
                )
                else "error"
            )
            conservative_cost = min(
                budget.max_cost_usd,
                preflight_cost * max(1, attempts),
            ) if reservation_id else 0.0
            self._finish_reservation(
                reservation_id,
                status=status,
                actual_cost_usd=conservative_cost,
                attempts=attempts,
                error=exc,
            )
            # Safe correlation metadata is attached transiently so the outer
            # audit can link a failed live attempt without persisting content.
            try:
                setattr(exc, "lifeos_reservation_id", reservation_id)
                setattr(exc, "lifeos_charged_cost_usd", conservative_cost)
                setattr(exc, "lifeos_attempts", attempts)
                setattr(exc, "lifeos_client_request_id", client_request_id)
            except Exception:
                pass
            raise

    def run(
        self,
        *,
        contract: str,
        prompt: str,
        context: Mapping[str, Any] | None = None,
        provider_id: str | None = None,
        budget: ModelRunBudget | None = None,
        agent_id: str | None = None,
        grant_id: str | None = None,
        sensitivity: str = "ordinary",
    ) -> ModelRunResult:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("model prompt must be non-empty text")
        if len(prompt.encode("utf-8")) > MAX_MODEL_IO_BYTES:
            raise ModelBudgetError("model prompt byte limit exceeded")
        if contract not in self.contracts.schemas:
            raise ContractError("unknown model contract")
        if sensitivity not in SENSITIVITY_ORDER:
            raise ValueError("unknown model-input sensitivity")
        requested = provider_id or self.default_provider
        selected_budget = budget or self.default_budget
        try:
            normalized_context_text = json.dumps(
                dict(context or {}),
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            )
            normalized_context = json.loads(normalized_context_text)
        except (TypeError, ValueError, RecursionError) as exc:
            raise ValueError("model context must be JSON serializable") from exc
        if len(normalized_context_text.encode("utf-8")) > MAX_MODEL_IO_BYTES:
            raise ModelBudgetError("model context byte limit exceeded")
        request = ModelRequest(
            contract=contract,
            prompt=prompt,
            context=normalized_context,
            max_output_tokens=selected_budget.max_output_tokens,
            timeout_seconds=30.0,
            output_schema=self.contracts.provider_schema(contract),
            client_request_id=None,
        )
        started = time.monotonic()
        attempts = 0
        primary_error: Exception | None = None
        reservation_id: str | None = None
        client_request_id: str | None = None
        provider_request_id: str | None = None
        provider_response_id: str | None = None
        primary_reservation_id: str | None = None
        primary_charged_cost = 0.0
        primary_attempts = 0
        primary_client_request_id: str | None = None
        actual_provider: str | None = None
        descriptor: ProviderDescriptor | None = None
        try:
            try:
                result = self._invoke(
                    requested,
                    request,
                    selected_budget,
                    agent_id=agent_id,
                    grant_id=grant_id,
                    sensitivity=sensitivity,
                )
                fallback_used = False
                actual_provider = requested
            except (ProviderUnavailable, RetryableModelError, CircuitOpenError) as exc:
                primary_error = exc
                primary_reservation_id = getattr(exc, "lifeos_reservation_id", None)
                primary_charged_cost = float(
                    getattr(exc, "lifeos_charged_cost_usd", 0.0) or 0.0
                )
                primary_attempts = int(getattr(exc, "lifeos_attempts", 0) or 0)
                primary_client_request_id = getattr(
                    exc, "lifeos_client_request_id", None
                )
                fallback = self.fallback_provider
                grant_allows_fallback = True
                requested_descriptor = self.descriptors.get(requested)
                if requested_descriptor and requested_descriptor.requires_live_grant:
                    grant_allows_fallback = bool(
                        grant_id
                        and agent_id
                        and self.grant_manager is not None
                        and self.grant_manager.allows_offline_fallback(
                            grant_id, actor=agent_id
                        )
                    )
                if (
                    not selected_budget.allow_offline_fallback
                    or not grant_allows_fallback
                    or not fallback
                    or fallback == requested
                ):
                    raise
                fallback_descriptor = self.descriptors.get(fallback)
                if fallback_descriptor is None or not fallback_descriptor.offline:
                    raise ProviderPolicyError("model fallback must be an offline provider")
                result = self._invoke(
                    fallback,
                    request,
                    selected_budget,
                    agent_id=agent_id,
                    grant_id=None,
                    sensitivity=sensitivity,
                )
                result = replace(
                    result,
                    cost_usd=result.cost_usd + primary_charged_cost,
                    attempts=result.attempts + primary_attempts,
                    reservation_id=primary_reservation_id,
                    client_request_id=(
                        primary_client_request_id or result.client_request_id
                    ),
                )
                fallback_used = True
                actual_provider = fallback
            descriptor = result.descriptor
            attempts = result.attempts
            reservation_id = result.reservation_id
            client_request_id = result.client_request_id
            provider_request_id = result.provider_request_id
            provider_response_id = result.provider_response_id
            latency_ms = int((time.monotonic() - started) * 1000)
            audit_id = self._audit(
                requested_provider=requested,
                actual_provider=actual_provider,
                descriptor=descriptor,
                contract=contract,
                status="fallback" if fallback_used else "success",
                fallback_used=fallback_used,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                cost_usd=result.cost_usd,
                attempts=attempts,
                latency_ms=latency_ms,
                output_payload=result.payload,
                error_class=(type(primary_error).__name__ if primary_error else None),
                agent_id=agent_id,
                grant_id=grant_id,
                reservation_id=reservation_id,
                sensitivity=sensitivity,
                client_request_id=client_request_id,
                provider_request_id=provider_request_id,
                provider_response_id=provider_response_id,
            )
            return ModelRunResult(
                payload=result.payload,
                provider_id=descriptor.provider_id,
                model_id=descriptor.model_id,
                contract=contract,
                fallback_used=fallback_used,
                attempts=attempts,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                total_tokens=result.input_tokens + result.output_tokens,
                cost_usd=result.cost_usd,
                audit_id=audit_id,
                agent_id=agent_id,
                grant_id=grant_id,
                reservation_id=reservation_id,
                client_request_id=client_request_id,
                provider_request_id=provider_request_id,
                provider_response_id=provider_response_id,
            )
        except Exception as exc:
            reservation_id = (
                reservation_id
                or getattr(exc, "lifeos_reservation_id", None)
            )
            attempts = max(
                attempts,
                int(getattr(exc, "lifeos_attempts", 0) or 0),
            )
            client_request_id = (
                client_request_id
                or getattr(exc, "lifeos_client_request_id", None)
            )
            failed_cost = float(
                getattr(exc, "lifeos_charged_cost_usd", 0.0) or 0.0
            )
            latency_ms = int((time.monotonic() - started) * 1000)
            try:
                descriptor = self.descriptors.get(requested)
                self._audit(
                    requested_provider=requested,
                    actual_provider=requested if descriptor else None,
                    descriptor=descriptor,
                    contract=contract,
                    status="error",
                    fallback_used=False,
                    input_tokens=_estimate_tokens(
                        prompt + normalized_context_text
                    ),
                    output_tokens=0,
                    cost_usd=failed_cost,
                    attempts=attempts,
                    latency_ms=latency_ms,
                    output_payload=None,
                    error_class=type(exc).__name__,
                    agent_id=agent_id,
                    grant_id=grant_id,
                    reservation_id=reservation_id,
                    sensitivity=sensitivity,
                    client_request_id=client_request_id,
                    provider_request_id=provider_request_id,
                    provider_response_id=provider_response_id,
                )
            except Exception as audit_exc:
                raise ModelGatewayError(
                    "model run failed and audit persistence also failed"
                ) from audit_exc
            raise

    def status(self) -> dict[str, Any]:
        providers = []
        for provider_id, descriptor in sorted(self.descriptors.items()):
            providers.append(
                {
                    "provider_id": provider_id,
                    "model_id": descriptor.model_id,
                    "status": descriptor.status,
                    "offline": descriptor.offline,
                    "backend_installed": provider_id in self.backends,
                    "credential_available": self.secret_resolver.available(
                        descriptor.secret_ref
                    ),
                    "circuit": self.circuit.status(provider_id),
                    "requires_live_grant": descriptor.requires_live_grant,
                    "endpoint_id": descriptor.endpoint_id,
                    "network_access": bool(
                        self.allow_live_network
                        and descriptor.status == "configured"
                        and not descriptor.offline
                    ),
                }
            )
        return {
            "default_provider": self.default_provider,
            "fallback_provider": self.fallback_provider,
            "live_network_authorized": self.allow_live_network,
            "providers": providers,
            "grant_state": (
                self.grant_manager.status() if self.grant_manager is not None else None
            ),
            "remote_store_requested": False,
            "tools_requested": False,
            "stream_requested": False,
            "background_requested": False,
            "raw_prompt_persistence": False,
            "raw_context_persistence": False,
            "raw_output_persistence": False,
            "credentials_persistence": False,
        }


__all__ = [
    "BackendResponse",
    "CallableModelBackend",
    "CircuitBreaker",
    "CircuitOpenError",
    "DisabledModelBackend",
    "EnvironmentSecretResolver",
    "FixtureModelBackend",
    "ModelBackend",
    "ModelBudgetError",
    "ModelGateway",
    "ModelGatewayError",
    "ModelProtocolError",
    "ModelRefusalError",
    "ModelRequest",
    "ModelRunBudget",
    "ModelRunResult",
    "ProviderDescriptor",
    "ProviderPolicyError",
    "ProviderUnavailable",
    "RetryableModelError",
]
