#!/usr/bin/env python3
"""Policy and receipt configuration backend for Agentic Voice Crew Bridge.

This service deliberately does not hold provider credentials, call an external
model, or pretend to be a second KiroCrew authority. The Gateway owns session
and tool authority; this backend owns only app-scoped routing/budget policy.
"""

from __future__ import annotations

import copy
import hashlib
import hmac
import ipaddress
import json
import math
import os
import re
import sys
import tempfile
import threading
import time
import uuid
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, parse_qsl, quote, urlencode, urlparse, urlunparse
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener, urlopen

try:
    from . import credential_store
    from .proxy_auth import verify_proxy_request
except ImportError:  # stdlib script entry point
    if str(Path(__file__).resolve().parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    import credential_store
    from proxy_auth import verify_proxy_request


APP_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("AGENTIC_VOICE_CREW_DATA_DIR") or APP_ROOT / "data")
CONFIG_PATH = DATA_DIR / "config.json"
USAGE_PATH = DATA_DIR / "usage.json"
PROVIDERS = ("local", "grok", "openrouter")
OUTPUT_TARGETS = ("computer", "phone", "both", "silent")
ROLES = ("voice_command", "task_summary", "planning", "background_monitor")
MODEL_ID_RE = re.compile(r"^[^\s\x00-\x1f]{1,300}$")

# This is a voice-agent catalog, not a general model catalog. The entries are
# selectable policy profiles only; live Agentic Voice/Gateway readback and a
# bounded canary still decide whether a route is actually usable.
VOICE_AGENT_PROFILES = (
    {
        "id": "local-modular-cascade",
        "provider": "local",
        "label": "Local · Modular Cascade",
        "model": "modular-cascade",
        "mode": "streaming STT → local planner → local TTS",
        "realtime": "near-realtime",
        "toolCalling": "KiroCrew approval route",
        "billing": {"unit": "local", "rateUsd": None},
        "status": "current",
        "notes": "Local modular speech route; exact STT, planner, and TTS readiness is checked before admission.",
    },
    {
        "id": "xai-grok-voice-think-fast-2",
        "provider": "grok",
        "label": "Direct xAI · Grok Voice Think Fast 2.0",
        "model": "grok-voice-think-fast-2.0",
        "mode": "realtime speech-to-speech",
        "realtime": True,
        "toolCalling": "proposal-only; host approval required",
        "billing": {"unit": "audio_minute", "rateUsd": 0.08},
        "status": "current",
        "notes": "xAI realtime voice proposals never execute directly. The host presents each eligible proposal for explicit approval.",
    },
    {
        "id": "xai-grok-voice-think-fast-1",
        "provider": "grok",
        "label": "Direct xAI · Grok Voice Think Fast 1.0 (deprecated)",
        "model": "grok-voice-think-fast-1.0",
        "mode": "realtime speech-to-speech",
        "realtime": True,
        "toolCalling": "proposal-only; host approval required",
        "billing": {"unit": "audio_minute", "rateUsd": 0.05},
        "status": "deprecated",
        "notes": "Shown for compatibility only; do not use as the default. Any eligible proposal remains host-approved and never executes directly.",
    },
    {
        "id": "openrouter-grok-voice-pipeline",
        "provider": "openrouter",
        "label": "OpenRouter · Grok voice pipeline",
        "model": "x-ai/grok-4.6",
        "components": {
            "stt": "x-ai/grok-stt-1.0",
            "agent": "x-ai/grok-4.6",
            "tts": "x-ai/grok-voice-tts-1.0",
        },
        "mode": "committed turn: STT → agent → TTS",
        "realtime": "committed-turn",
        "toolCalling": "disabled in V1",
        "billing": {
            "unit": "mixed",
            "sttUsdPerHour": 0.10,
            "ttsUsdPerMillionChars": 15.0,
        },
        "status": "composed",
        "notes": "Bounded committed-turn route. V1 has no model-authored tool proposals or direct execution.",
    },
    {
        "id": "openrouter-gpt-audio-mini",
        "provider": "openrouter",
        "label": "OpenRouter · GPT Audio Mini",
        "model": "openai/gpt-audio-mini",
        "mode": "realtime speech-to-speech",
        "realtime": True,
        "toolCalling": "native function calling",
        "billing": {
            "unit": "audio_tokens",
            "textInputUsdPerMillion": 0.60,
            "textOutputUsdPerMillion": 2.40,
            "audioInputUsdPerMillion": 0.60,
            "audioOutputUsdPerMillion": 2.40,
        },
        "status": "catalog-only",
        "notes": "Catalog entry only: no accepted socket transport exists, so it cannot be selected or started. Usage would be token-priced, not a fixed minute rate.",
    },
)
VOICE_AGENT_IDS = tuple(profile["id"] for profile in VOICE_AGENT_PROFILES)
VOICE_RUNTIME_BACKENDS = {
    "local-modular-cascade": "modular-cascade",
    "xai-grok-voice-think-fast-2": "xai-grok-voice-think-fast-2.0",
    "openrouter-grok-voice-pipeline": "openrouter-grok-voice-pipeline",
}
# Only profiles with a runtime backend can be a default, a role agent or a started
# session; deprecated and catalog-only rows stay visible in the catalog only.
SELECTABLE_AGENT_IDS = tuple(agent_id for agent_id in VOICE_AGENT_IDS if agent_id in VOICE_RUNTIME_BACKENDS)
APP_VERSION = "0.3.8"
# Runtime health may override these values, but the bridge always returns an
# explicit wire declaration to the browser. OpenRouter's composed TTS route is
# PCM at 24 kHz; the local routes currently return 16 kHz PCM. The direct xAI
# route is normalized to the same canonical 16 kHz WS contract: the runtime
# adapter resamples the upstream 24 kHz audio (CANONICAL_INPUT_RATE) and sends
# binary 16 kHz frames, so declaring 24 kHz here played them 1.5x fast.
VOICE_WIRE_DEFAULTS = {
    "local-modular-cascade": {"inputSampleRate": 16000, "outputSampleRate": 16000},
    "xai-grok-voice-think-fast-2": {"inputSampleRate": 16000, "outputSampleRate": 16000},
    "openrouter-grok-voice-pipeline": {"inputSampleRate": 16000, "outputSampleRate": 24000},
}
MAX_CONTROL_RESPONSE_BYTES = 128 * 1024
CONTROL_TOKEN_ENV = "AGENT_GATEWAY_TOKEN"
VOICE_STARTING_TTL_SECONDS = 15
# Long enough to cover a slow microphone-permission interlude between minting
# the admission and opening the socket; the voice runtime caps connect
# lifetime at 300s, so this stays inside the runtime bound.
VOICE_ADMISSION_TICKET_TTL_SECONDS = 240
VOICE_ADMISSION_CLIENT = "kirocrew-web"
VOICE_ADMISSION_VERSION = "1"
VOICE_ADMISSION_RESERVED_QUERY_KEYS = {
    "client",
    "voice_backend",
    "voice_session_id",
    "voice_expires_at",
    "voice_admission_expires_at",
    "voice_admission",
    "voice_admission_v",
    "voice_tool_limit",
}
USAGE_LOCK = threading.RLock()
CONFIG_LOCK = threading.RLock()
# Rolling per-day retention for usage-history.json (today/7-day/30-day readbacks).
HISTORY_MAX_DAYS = 400
VOICE_SESSION_LOCK = threading.RLock()
VOICE_SESSIONS: dict[str, dict[str, Any]] = {}
HHMM_RE = re.compile(r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any):
        return None


def voice_agent_profiles() -> list[dict[str, Any]]:
    return copy.deepcopy(list(VOICE_AGENT_PROFILES))


def _provider(default_model: str = "", enabled: bool = False) -> dict[str, Any]:
    return {"enabled": enabled, "defaultModel": default_model, "allowedModels": []}


def default_config() -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "modelRouting": {
            "defaultProvider": "local",
            "providers": {
                "local": _provider("auto", True),
                "grok": _provider(),
                "openrouter": _provider(),
            },
            "roles": {
                "voice_command": {"provider": "local", "model": "auto"},
                "task_summary": {"provider": "local", "model": "auto"},
                "planning": {"provider": "local", "model": "auto"},
                "background_monitor": {"provider": "local", "model": "auto"},
            },
        },
        "caps": {
            "voiceMinutesPerDay": 30,
            "agentMinutesPerDay": 120,
            "maxTurnMinutes": 20,
            "maxTotalMinutesPerDay": 150,
            "cloudUsdPerDay": 5.0,
            "maxToolCallsPerTurn": 12,
            "requireAuthoritativeCloudUsage": True,
        },
        "voice": {
            "defaultAgentId": "xai-grok-voice-think-fast-2",
            "roleAgents": {
                "voice_command": "xai-grok-voice-think-fast-2",
                "task_summary": "xai-grok-voice-think-fast-2",
                "planning": "xai-grok-voice-think-fast-2",
                "background_monitor": "xai-grok-voice-think-fast-2",
            },
            "outputTarget": "computer",
            "proactiveAnnouncements": True,
            "quietHoursStart": "22:00",
            "quietHoursEnd": "07:00",
            "announceEvents": ["task_complete", "approval", "chat_error", "proactive_notification"],
            "summaryStyle": "brief",
        },
        "integration": {
            "mode": "receipt-only",
            "agenticVoiceControlUrl": "http://127.0.0.1:8890",
            "voiceRuntimeHealthUrl": "http://127.0.0.1:8888",
            "voiceRuntimeWebSocketUrl": "ws://127.0.0.1:8888/ws",
            "trustedTailnetHost": "",
            "phoneTransport": "explicit-authenticated-gateway",
            "tokenConfigured": False,
        },
    }


def _read_config() -> tuple[dict[str, Any], str | None]:
    if not CONFIG_PATH.is_file():
        return default_config(), None
    try:
        stored = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return default_config(), str(exc)
    if not isinstance(stored, dict):
        return default_config(), "config must be a JSON object"
    merged = default_config()
    _deep_merge(merged, stored)
    merged["integration"]["tokenConfigured"] = False
    problems = _sanitize_caps(merged)
    return merged, ("; ".join(problems) if problems else None)


def _sanitize_caps(config: dict[str, Any]) -> list[str]:
    """Replace a hand-edited cap of the wrong type with its default, and say so.

    The policy gate does arithmetic on these values; a string there would raise
    inside a request handler and drop the connection instead of answering.
    """
    defaults = default_config()["caps"]
    caps = config.get("caps")
    if not isinstance(caps, dict):
        config["caps"] = copy.deepcopy(defaults)
        return ["caps must be an object; defaults used"]
    problems = []
    for name, default in defaults.items():
        value = caps.get(name, default)
        if isinstance(default, bool):
            if not isinstance(value, bool):
                caps[name] = default
                problems.append(f"caps.{name} must be true or false; default used")
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            caps[name] = default
            problems.append(f"caps.{name} must be a number; default used")
    return problems


def _redact_remote(value: Any) -> Any:
    """Keep control-plane readback operational and permanently secret-free."""
    secret_names = re.compile(r"(?:api.?key|authorization|bearer|credential|password|secret|token)", re.I)
    if isinstance(value, dict):
        return {
            str(key): _redact_remote(item)
            for key, item in value.items()
            if not secret_names.search(str(key))
            or (isinstance(item, bool) and str(key).lower().endswith("configured"))
        }
    if isinstance(value, list):
        return [_redact_remote(item) for item in value[:64]]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return None


def _control_request(path: str, *, method: str = "GET", payload: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
    """Call only the owner-authenticated Agentic Voice control plane.

    The bearer is process-provided and the optional provider key is forwarded
    only to the gateway's write-only speech profile endpoint. Neither is
    stored, logged, or included in the returned payload.
    """
    config, read_error = _read_config()
    token = _agent_gateway_token()
    control_url = str(config["integration"]["agenticVoiceControlUrl"]).rstrip("/")
    base = {"connected": False, "url": control_url}
    if read_error:
        base["readError"] = read_error
    if not token:
        return 503, {**base, "reason": "control-plane token is not configured"}
    try:
        _private_service_url(
            control_url,
            websocket=False,
            field="agenticVoiceControlUrl",
            trusted_tailnet_host=_config_trusted_tailnet_host(config),
        )
    except ValueError as exc:
        return 400, {**base, "reason": str(exc)}
    if not path.startswith("/control/v1/") or "?" in path or "#" in path:
        return 400, {**base, "reason": "unsupported control-plane path"}
    body = None
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "User-Agent": f"agentic-voice-crew-bridge/{APP_VERSION}",
    }
    if payload is not None:
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = Request(f"{control_url}{path}", data=body, headers=headers, method=method)
    opener = build_opener(ProxyHandler({}), _NoRedirect())
    try:
        with opener.open(request, timeout=3) as response:
            raw = response.read(MAX_CONTROL_RESPONSE_BYTES + 1)
            if len(raw) > MAX_CONTROL_RESPONSE_BYTES:
                return 502, {**base, "reason": "control-plane response exceeded the bounded read limit"}
            value = json.loads(raw.decode("utf-8") or "{}")
        return 200, {**base, "connected": True, "response": _redact_remote(value)}
    except HTTPError as exc:
        try:
            raw = exc.read(MAX_CONTROL_RESPONSE_BYTES + 1)
            value = json.loads(raw.decode("utf-8") or "{}") if len(raw) <= MAX_CONTROL_RESPONSE_BYTES else {}
        except (OSError, UnicodeError, json.JSONDecodeError):
            value = {}
        return exc.code, {**base, "reason": f"control-plane HTTP {exc.code}", "response": _redact_remote(value)}
    except (URLError, TimeoutError, OSError, json.JSONDecodeError, UnicodeError):
        return 503, {**base, "reason": "control-plane unavailable"}


KIROCREW_CONFIG_PATH = Path.home() / ".kiro/crew/config.json"


def kirocrew_dashboard_host() -> str | None:
    """Best-effort Tailnet hostname from the owner's KiroCrew dashboard URL.

    The owner already publishes that origin to phones (mobile links), so it is
    the exact MagicDNS name phone access must trust. Nothing is resolved here;
    a missing or malformed value returns None instead of a guess.
    """
    try:
        value = json.loads(KIROCREW_CONFIG_PATH.read_text(encoding="utf-8"))
        url = value.get("dashboard", {}).get("url", "")
        host = urlparse(str(url)).hostname if url else None
    except (OSError, UnicodeError, json.JSONDecodeError, AttributeError):
        return None
    if not isinstance(host, str) or not host:
        return None
    try:
        return _validated_trusted_tailnet_host(host) or None
    except ValueError:
        return None


def _agent_gateway_token() -> str:
    """Use the process token first, then the exact shared Keychain service."""
    token = os.environ.get(CONTROL_TOKEN_ENV, "").strip()
    return token or credential_store.get_agent_gateway_token()


def voice_control_snapshot() -> dict[str, Any]:
    health_status, health = _control_request("/control/v1/health")
    profiles_status, profiles = _control_request("/control/v1/speech/providers") if health_status == 200 else (0, {})
    return {
        "connected": health_status == 200,
        "health": health.get("response", {}),
        "speechProviders": profiles.get("response", {}) if profiles_status == 200 else None,
        "reason": None if health_status == 200 else health.get("reason", "control-plane unavailable"),
        "source": "authenticated-agentic-voice-control-plane",
    }


def _voice_agent(agent_id: str) -> dict[str, Any] | None:
    return next((profile for profile in VOICE_AGENT_PROFILES if profile["id"] == agent_id), None)


def voice_runtime_health(agent_id: str) -> dict[str, Any]:
    profile = _voice_agent(agent_id)
    if profile is None:
        return {"available": False, "agentId": agent_id, "state": "unknown_agent"}
    backend = VOICE_RUNTIME_BACKENDS.get(agent_id)
    if backend is None:
        if profile.get("status") == "catalog-only":
            state = "catalog_only"
            reason = f"{profile['label']} is catalog-only: no accepted socket transport exists, so it cannot be started."
        else:
            state = "unsupported_legacy_backend"
            reason = "The current Agentic Voice router exposes only the Think Fast 2.0 cloud backend; 1.0 remains deprecated and is not silently substituted."
        return {
            "available": False,
            "agentId": agent_id,
            "requestedBackend": profile["model"],
            "state": state,
            "reason": reason,
            "source": "Agentic Voice runtime health",
        }
    config, _ = _read_config()
    configured_base = config.get("integration", {}).get("voiceRuntimeHealthUrl", "http://127.0.0.1:8888")
    base = str(configured_base).rstrip("/")
    try:
        _private_service_url(
            base,
            websocket=False,
            field="voiceRuntimeHealthUrl",
            trusted_tailnet_host=_config_trusted_tailnet_host(config),
        )
    except ValueError as exc:
        return {"available": False, "agentId": agent_id, "state": "unsafe_runtime_url", "reason": str(exc)}
    request = Request(f"{base}/health?voice_backend={quote(backend, safe='')}", headers={"Accept": "application/json"})
    # Same opener as the control plane: no ambient proxy and no redirect, so a
    # runtime cannot bounce the probe past the loopback/Tailnet allow-list.
    opener = build_opener(ProxyHandler({}), _NoRedirect())
    try:
        with opener.open(request, timeout=3) as response:
            raw = response.read(MAX_CONTROL_RESPONSE_BYTES + 1)
        if len(raw) > MAX_CONTROL_RESPONSE_BYTES:
            raise ValueError("oversize")
        payload = json.loads(raw.decode("utf-8") or "{}")
        if not isinstance(payload, dict):
            raise ValueError("invalid health")
        effective = payload.get("effectiveBackend")
        problems = payload.get("problems")
        reason = None
        if not payload.get("ok"):
            if isinstance(problems, list) and problems and isinstance(problems[0], str):
                reason = problems[0][:1000]
            elif isinstance(payload.get("detail"), str):
                reason = payload["detail"][:1000]
        return {
            "available": bool(payload.get("ok")) and effective == backend,
            "agentId": agent_id,
            "requestedBackend": backend,
            "effectiveBackend": effective,
            "state": payload.get("state"),
            "reason": reason,
            "qualificationReason": payload.get("qualificationReason") if isinstance(payload.get("qualificationReason"), str) else None,
            "sourceRevision": payload.get("sourceRevision") if isinstance(payload.get("sourceRevision"), str) else None,
            "capabilities": _redact_remote(payload.get("capabilities", {})),
            "wire": _wire_from_health(agent_id, payload, _config_trusted_tailnet_host(config)),
            "source": "Agentic Voice runtime health",
        }
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, UnicodeError, json.JSONDecodeError):
        return {"available": False, "agentId": agent_id, "requestedBackend": backend, "state": "runtime_unavailable", "source": "Agentic Voice runtime health"}


def save_voice_provider(provider: str, payload: Any) -> tuple[int, dict[str, Any]]:
    """Forward a reviewed write-only speech profile without retaining its key."""
    if provider not in {"xai", "openrouter"}:
        return 400, {"ok": False, "provider": provider, "reason": "Choose a supported voice provider."}
    if not isinstance(payload, dict):
        return 400, {"ok": False, "reason": "provider configuration must be an object"}
    allowed = {"operationID", "expectedRevision", "model", "voice", "instructions", "enabled", "cloudProcessingAcknowledged", "allowToolProposals", "apiKey", "clearCredential"}
    if set(payload) - allowed:
        return 400, {"ok": False, "reason": "unsupported provider configuration field"}
    if provider == "xai":
        model = payload.get("model")
        if not isinstance(model, str) or not model.startswith("grok-voice-"):
            return 400, {"ok": False, "provider": provider, "reason": "xAI speech profiles require an exact grok-voice model identifier"}
        if model == "grok-voice-think-fast-1.0" and payload.get("enabled"):
            return 409, {"ok": False, "provider": provider, "reason": "grok-voice-think-fast-1.0 is deprecated and cannot be enabled"}
    if provider == "openrouter" and payload.get("model") != "x-ai/grok-4.6":
        return 400, {"ok": False, "provider": provider, "reason": "OpenRouter voice uses the fixed reviewed x-ai/grok-4.6 pipeline."}
    forwarded = dict(payload)
    key = forwarded.get("apiKey")
    if key is not None and (not isinstance(key, str) or not 16 <= len(key) <= 4096 or not key.isascii() or any(ord(char) < 33 or ord(char) > 126 for char in key)):
        return 400, {"ok": False, "reason": "write-only credential format is invalid"}
    _config, read_error = _read_config()
    if read_error:
        # Saving would overwrite the owner's unreadable file with defaults after the
        # remote profile (and any credential) had already been forwarded.
        return 409, {
            "ok": False,
            "provider": provider,
            "credentialForwarded": False,
            "appRoutingUpdated": False,
            "reason": f"config.json is unreadable ({read_error}); fix or remove it before saving a provider profile.",
        }
    status, response = _control_request(f"/control/v1/speech/providers/{provider}", method="PUT", payload=forwarded)
    routing_updated = False
    if status == 200:
        # Keep the app admission gate aligned with the reviewed speech-profile
        # switch. Runtime health and provider qualification still gate calls.
        route_provider = "grok" if provider == "xai" else provider
        try:
            with CONFIG_LOCK:
                config, read_error = _read_config()
                if read_error:
                    raise ValueError(read_error)
                route = config["modelRouting"]["providers"][route_provider]
                route["enabled"] = bool(payload.get("enabled"))
                route["defaultModel"] = str(payload.get("model") or "")
                route["allowedModels"] = [route["defaultModel"]] if route["defaultModel"] else []
                _write_config(config)
            routing_updated = True
        except (OSError, ValueError, TypeError, KeyError):
            # The remote owner-private profile write already committed. Report
            # that exact partial state so a caller does not blindly resubmit a
            # write-only credential or mistake the app routing file for saved.
            return 409, {
                "ok": False,
                "provider": provider,
                "credentialForwarded": key is not None,
                "credentialStoredBy": "Agentic Voice owner-private speech store" if key is not None else None,
                "appRoutingUpdated": False,
                "response": response.get("response", {}),
                "reason": "Provider profile was saved, but app routing was not updated. Reload before retrying; do not resubmit the credential.",
            }
    return status, {
        "ok": status == 200,
        "provider": provider,
        "credentialForwarded": key is not None,
        "credentialStoredBy": "Agentic Voice owner-private speech store" if status == 200 and key is not None else None,
        "appRoutingUpdated": routing_updated,
        "response": response.get("response", {}),
        "reason": response.get("reason") if status != 200 else None,
    }


def _deep_merge(target: dict[str, Any], source: dict[str, Any]) -> None:
    for key, value in source.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            _deep_merge(target[key], value)
        else:
            target[key] = value


def _number(value: Any, name: str, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    value = float(value)
    if value < low or value > high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return value


def _model_id(value: Any, name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    value = value.strip()
    if value and not MODEL_ID_RE.fullmatch(value):
        raise ValueError(f"{name} must be a single exact model ID")
    return value


def _clock_time(value: Any, name: str) -> str:
    if not isinstance(value, str) or not HHMM_RE.fullmatch(value):
        raise ValueError(f"{name} must use 24-hour HH:MM format")
    return value


def validate_config(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("config must be a JSON object")
    clean = copy.deepcopy(default_config())
    routing = payload.get("modelRouting", {})
    if not isinstance(routing, dict):
        raise ValueError("modelRouting must be an object")
    default_provider = routing.get("defaultProvider", clean["modelRouting"]["defaultProvider"])
    if default_provider not in PROVIDERS:
        raise ValueError(f"defaultProvider must be one of {PROVIDERS}")
    clean["modelRouting"]["defaultProvider"] = default_provider

    providers = routing.get("providers", {})
    if not isinstance(providers, dict):
        raise ValueError("modelRouting.providers must be an object")
    for provider in PROVIDERS:
        candidate = providers.get(provider, {})
        if not isinstance(candidate, dict):
            raise ValueError(f"provider config for {provider} must be an object")
        entry = clean["modelRouting"]["providers"][provider]
        entry["enabled"] = bool(candidate.get("enabled", entry["enabled"]))
        entry["defaultModel"] = _model_id(candidate.get("defaultModel", entry["defaultModel"]), f"{provider}.defaultModel")
        allowed = candidate.get("allowedModels", entry["allowedModels"])
        if not isinstance(allowed, list) or len(allowed) > 50:
            raise ValueError(f"{provider}.allowedModels must be a list of at most 50 IDs")
        clean_allowed = []
        for item in allowed:
            model_id = _model_id(item, f"{provider}.allowedModels")
            if model_id:
                clean_allowed.append(model_id)
        entry["allowedModels"] = clean_allowed

    roles = routing.get("roles", {})
    if not isinstance(roles, dict):
        raise ValueError("modelRouting.roles must be an object")
    for role in ROLES:
        candidate = roles.get(role, {})
        if not isinstance(candidate, dict):
            raise ValueError(f"role config for {role} must be an object")
        provider = candidate.get("provider", clean["modelRouting"]["roles"][role]["provider"])
        if provider not in PROVIDERS:
            raise ValueError(f"{role}.provider must be one of {PROVIDERS}")
        clean["modelRouting"]["roles"][role] = {
            "provider": provider,
            "model": _model_id(candidate.get("model", clean["modelRouting"]["roles"][role]["model"]), f"{role}.model"),
        }

    caps = payload.get("caps", {})
    if not isinstance(caps, dict):
        raise ValueError("caps must be an object")
    clean["caps"] = {
        "voiceMinutesPerDay": int(_number(caps.get("voiceMinutesPerDay", 30), "voiceMinutesPerDay", 0, 1440)),
        "agentMinutesPerDay": int(_number(caps.get("agentMinutesPerDay", 120), "agentMinutesPerDay", 0, 10080)),
        "maxTurnMinutes": int(_number(caps.get("maxTurnMinutes", 20), "maxTurnMinutes", 1, 1440)),
        "maxTotalMinutesPerDay": int(_number(caps.get("maxTotalMinutesPerDay", 150), "maxTotalMinutesPerDay", 0, 10080)),
        "cloudUsdPerDay": _number(caps.get("cloudUsdPerDay", 5.0), "cloudUsdPerDay", 0, 100000),
        "maxToolCallsPerTurn": int(_number(caps.get("maxToolCallsPerTurn", 12), "maxToolCallsPerTurn", 0, 1000)),
        "requireAuthoritativeCloudUsage": bool(caps.get("requireAuthoritativeCloudUsage", True)),
    }

    voice = payload.get("voice", {})
    if not isinstance(voice, dict):
        raise ValueError("voice must be an object")
    default_agent_id = voice.get("defaultAgentId", clean["voice"]["defaultAgentId"])
    if default_agent_id not in SELECTABLE_AGENT_IDS:
        raise ValueError(f"defaultAgentId must be one of {SELECTABLE_AGENT_IDS}")
    role_agents = voice.get("roleAgents", clean["voice"]["roleAgents"])
    if not isinstance(role_agents, dict):
        raise ValueError("voice.roleAgents must be an object")
    clean_role_agents = {}
    for role in ROLES:
        agent_id = role_agents.get(role, clean["voice"]["roleAgents"][role])
        if agent_id not in SELECTABLE_AGENT_IDS:
            raise ValueError(f"voice.roleAgents.{role} must be one of {SELECTABLE_AGENT_IDS}")
        clean_role_agents[role] = agent_id
    target = voice.get("outputTarget", "computer")
    if target not in OUTPUT_TARGETS:
        raise ValueError(f"outputTarget must be one of {OUTPUT_TARGETS}")
    events = voice.get("announceEvents", clean["voice"]["announceEvents"])
    if not isinstance(events, list) or any(not isinstance(item, str) or not item for item in events):
        raise ValueError("announceEvents must be a list of non-empty strings")
    clean["voice"] = {
        "defaultAgentId": default_agent_id,
        "roleAgents": clean_role_agents,
        "outputTarget": target,
        "proactiveAnnouncements": bool(voice.get("proactiveAnnouncements", True)),
        "quietHoursStart": _clock_time(voice.get("quietHoursStart", "22:00"), "quietHoursStart"),
        "quietHoursEnd": _clock_time(voice.get("quietHoursEnd", "07:00"), "quietHoursEnd"),
        "announceEvents": events[:20],
        "summaryStyle": str(voice.get("summaryStyle", "brief"))[:40],
    }

    integration = payload.get("integration", {})
    if not isinstance(integration, dict):
        raise ValueError("integration must be an object")
    trusted_tailnet_host = _validated_trusted_tailnet_host(integration.get("trustedTailnetHost", ""))
    control_url = _private_service_url(
        integration.get("agenticVoiceControlUrl", "http://127.0.0.1:8890"),
        websocket=False,
        field="agenticVoiceControlUrl",
        trusted_tailnet_host=trusted_tailnet_host,
    )
    clean["integration"] = {
        "mode": "receipt-only",
        "agenticVoiceControlUrl": control_url,
        "voiceRuntimeHealthUrl": _private_service_url(
            integration.get("voiceRuntimeHealthUrl", "http://127.0.0.1:8888"),
            websocket=False,
            field="voiceRuntimeHealthUrl",
            trusted_tailnet_host=trusted_tailnet_host,
        ),
        "voiceRuntimeWebSocketUrl": _private_service_url(
            integration.get("voiceRuntimeWebSocketUrl", "ws://127.0.0.1:8888/ws"),
            websocket=True,
            field="voiceRuntimeWebSocketUrl",
            trusted_tailnet_host=trusted_tailnet_host,
        ),
        "trustedTailnetHost": trusted_tailnet_host,
        "phoneTransport": str(integration.get("phoneTransport", "explicit-authenticated-gateway"))[:120],
        "tokenConfigured": False,
    }
    return clean


def _validated_trusted_tailnet_host(value: Any) -> str:
    """Validate one owner-configured, lowercase MagicDNS device hostname."""
    if not isinstance(value, str) or len(value) > 253 or value != value.strip() or value != value.lower():
        raise ValueError("integration.trustedTailnetHost must be empty or an exact lowercase MagicDNS hostname")
    if not value:
        return ""
    if not value.endswith(".ts.net") or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+", value):
        raise ValueError("integration.trustedTailnetHost must be empty or an exact lowercase MagicDNS hostname")
    return value


def _config_trusted_tailnet_host(config: dict[str, Any]) -> str:
    integration = config.get("integration")
    value = integration.get("trustedTailnetHost", "") if isinstance(integration, dict) else ""
    try:
        return _validated_trusted_tailnet_host(value)
    except ValueError:
        # A hand-edited legacy/bad config must not broaden the remote boundary.
        return ""


def _matches_trusted_tailnet_host(hostname: str, trusted_tailnet_host: str) -> bool:
    candidate = hostname.rstrip(".").lower()
    return bool(trusted_tailnet_host) and hmac.compare_digest(candidate, trusted_tailnet_host)


def _private_service_url(value: Any, *, websocket: bool, field: str, trusted_tailnet_host: str = "") -> str:
    value = str(value).strip()
    if not value or len(value) > 500:
        raise ValueError(f"{field} is invalid")
    parsed = urlparse(value)
    schemes = {"ws", "wss"} if websocket else {"http", "https"}
    if (
        parsed.scheme not in schemes
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.fragment
        or parsed.params
    ):
        raise ValueError(f"{field} is invalid")
    try:
        parsed.port
    except ValueError as exc:
        raise ValueError(f"{field} is invalid") from exc
    local = _is_loopback_host(parsed.hostname)
    if not local:
        if parsed.scheme not in {"https", "wss"}:
            raise ValueError(f"remote {field} requires TLS")
        if not _matches_trusted_tailnet_host(parsed.hostname, trusted_tailnet_host):
            raise ValueError(f"remote {field} must use the administrator-trusted Tailnet device")
    if websocket and parsed.path.rstrip("/") != "/ws":
        raise ValueError("voiceRuntimeWebSocketUrl must end at /ws")
    if websocket:
        query_keys = {key for key, _ in parse_qsl(parsed.query, keep_blank_values=True)}
        if query_keys & VOICE_ADMISSION_RESERVED_QUERY_KEYS:
            raise ValueError("voiceRuntimeWebSocketUrl must not preconfigure admission parameters")
    elif parsed.query:
        raise ValueError(f"{field} must not include a query")
    return value


# Kept as a small compatibility seam for code that makes voice admission URLs.
def _runtime_url(value: Any, *, websocket: bool, trusted_tailnet_host: str = "") -> str:
    return _private_service_url(
        value,
        websocket=websocket,
        field="voiceRuntimeWebSocketUrl" if websocket else "voiceRuntimeHealthUrl",
        trusted_tailnet_host=trusted_tailnet_host,
    )


def _sample_rate(value: Any, fallback: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 8000 or value > 96000:
        return fallback
    return value


def _wire_from_health(agent_id: str, payload: dict[str, Any], trusted_tailnet_host: str = "") -> dict[str, Any]:
    defaults = VOICE_WIRE_DEFAULTS.get(agent_id, {"inputSampleRate": 16000, "outputSampleRate": 16000})
    supplied = payload.get("wire")
    supplied = supplied if isinstance(supplied, dict) else {}
    return {
        "inputSampleRate": _sample_rate(supplied.get("inputSampleRate"), defaults["inputSampleRate"]),
        "outputSampleRate": _sample_rate(supplied.get("outputSampleRate"), defaults["outputSampleRate"]),
        "channels": 1,
        "format": "pcm_s16le",
        "explicitCommit": True,
        "trustedTailnetHost": trusted_tailnet_host,
    }


def _is_loopback_host(hostname: str) -> bool:
    host = hostname.rstrip(".").lower()
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _atomic_write_json(path: Path, value: Any, *, sort_keys: bool = False) -> None:
    """Write through a unique temp file in the same folder, then replace.

    ThreadingHTTPServer runs handlers concurrently; one shared ``.tmp`` name let
    two writers truncate each other's file or replace a file that was gone.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.stem}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=sort_keys) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def _write_config(config: dict[str, Any]) -> None:
    with CONFIG_LOCK:
        _atomic_write_json(CONFIG_PATH, config)


def _default_usage() -> dict[str, Any]:
    return {
        "date": date.today().isoformat(),
        "agentMinutes": 0.0,
        "voiceMinutes": 0.0,
        "totalMinutes": 0.0,
        "toolCalls": 0,
        "reservations": {},
    }


def _read_usage() -> dict[str, Any]:
    usage = _default_usage()
    try:
        candidate = json.loads(USAGE_PATH.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        candidate = None
    if isinstance(candidate, dict) and candidate.get("date") == usage["date"]:
        usage.update(candidate)
    elif isinstance(candidate, dict) and isinstance(candidate.get("reservations"), dict):
        # A session that was open at midnight keeps its reservation, marked as
        # carried: its hold was booked on the previous day, so releasing it adds
        # the measured use to today instead of subtracting a hold today never had.
        for reservation_id, reservation in candidate["reservations"].items():
            if isinstance(reservation, dict):
                usage["reservations"][reservation_id] = {**reservation, "carried": True}
    reservations = usage.get("reservations")
    if not isinstance(reservations, dict):
        reservations = {}
    now = time.time()
    for reservation_id, reservation in list(reservations.items()):
        try:
            created_at = float(reservation.get("createdAt", now)) if isinstance(reservation, dict) else now
            expires_at = float(reservation.get("expiresAt", created_at + 7200)) if isinstance(reservation, dict) else now
        except (TypeError, ValueError):
            created_at = now
            expires_at = now
        if not isinstance(reservation, dict) or now >= expires_at or now - created_at > 7200:
            reservations.pop(reservation_id, None)
    usage["reservations"] = reservations
    return usage


def _write_usage(usage: dict[str, Any]) -> None:
    with USAGE_LOCK:
        _atomic_write_json(USAGE_PATH, usage)
        # usage.json only ever holds the CURRENT day (it resets on rollover), so
        # every write also folds today's running totals into the rolling history
        # file that the panel's compact usage counter reads.
        _fold_usage_history(_display_usage(usage))


def _usage_history_path() -> Path:
    # Derived from USAGE_PATH at call time so tests that patch USAGE_PATH
    # (and any future data relocation) redirect the history file too.
    return USAGE_PATH.with_name("usage-history.json")


def _usage_day_record(entry: dict[str, Any]) -> dict[str, Any]:
    try:
        return {
            "voiceMinutes": max(0.0, float(entry.get("voiceMinutes") or 0.0)),
            "agentMinutes": max(0.0, float(entry.get("agentMinutes") or 0.0)),
            "totalMinutes": max(0.0, float(entry.get("totalMinutes") or 0.0)),
            "toolCalls": max(0, int(entry.get("toolCalls") or 0)),
        }
    except (TypeError, ValueError):
        return {"voiceMinutes": 0.0, "agentMinutes": 0.0, "totalMinutes": 0.0, "toolCalls": 0}


def _read_usage_history() -> dict[str, Any]:
    """Rolling per-day admitted totals keyed by ISO date (best effort).

    A missing, corrupt, or hand-edited file degrades to an empty history rather
    than failing a policy decision.
    """
    try:
        candidate = json.loads(_usage_history_path().read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        candidate = None
    days = candidate.get("days") if isinstance(candidate, dict) else None
    clean: dict[str, Any] = {}
    if isinstance(days, dict):
        for key, entry in days.items():
            if not isinstance(entry, dict):
                continue
            try:
                parsed = date.fromisoformat(str(key))
            except ValueError:
                continue
            clean[parsed.isoformat()] = _usage_day_record(entry)
    return {"version": 1, "days": clean}


def _fold_usage_history(usage: dict[str, Any]) -> None:
    """Record the current day's running totals (idempotent, best effort)."""
    try:
        day = date.fromisoformat(str(usage.get("date") or ""))
    except ValueError:
        return
    history = _read_usage_history()
    history["days"][day.isoformat()] = _usage_day_record(usage)
    for stale in sorted(history["days"])[: max(0, len(history["days"]) - HISTORY_MAX_DAYS)]:
        history["days"].pop(stale, None)
    _atomic_write_json(_usage_history_path(), history, sort_keys=True)


def _display_usage(usage: dict[str, Any]) -> dict[str, Any]:
    """Counter view for the panel: open reservation holds removed.

    ``policy_reserve`` books the MAXIMUM admitted duration into the counters
    while a session runs, and ``policy_release`` replaces that hold with the
    measured elapsed use. The counters must keep the hold (cap enforcement
    depends on reserved capacity), but the panel's usage counter is a
    duration readback, so display totals subtract open holds.
    """
    reservations = usage.get("reservations")
    if not isinstance(reservations, dict) or not reservations:
        return usage
    holds = {"voiceMinutes": 0.0, "agentMinutes": 0.0}
    for record in reservations.values():
        if not isinstance(record, dict) or record.get("carried"):
            continue
        counter = record.get("counter")
        if counter not in holds:
            continue
        try:
            holds[counter] += max(0.0, float(record.get("minutes") or 0.0))
        except (TypeError, ValueError):
            continue
    total_holds = holds["voiceMinutes"] + holds["agentMinutes"]
    if total_holds <= 0:
        return usage
    display = dict(usage)
    try:
        display["voiceMinutes"] = max(0.0, float(usage.get("voiceMinutes") or 0.0) - holds["voiceMinutes"])
        display["agentMinutes"] = max(0.0, float(usage.get("agentMinutes") or 0.0) - holds["agentMinutes"])
        display["totalMinutes"] = max(0.0, float(usage.get("totalMinutes") or 0.0) - total_holds)
    except (TypeError, ValueError):
        return usage
    return display


def _usage_totals(usage: dict[str, Any]) -> dict[str, Any]:
    """Today / rolling-7-day / rolling-30-day admitted minutes for the panel."""
    usage = _display_usage(usage)
    days = _read_usage_history()["days"]
    try:
        today = date.fromisoformat(str(usage.get("date") or ""))
    except ValueError:
        today = date.today()
    days[today.isoformat()] = _usage_day_record(usage)

    def window(days_back: int) -> dict[str, float]:
        oldest = today - timedelta(days=days_back - 1)
        totals = {"voiceMinutes": 0.0, "agentMinutes": 0.0, "totalMinutes": 0.0}
        for key, entry in days.items():
            try:
                day = date.fromisoformat(key)
            except ValueError:
                continue
            if oldest <= day <= today:
                for field in totals:
                    totals[field] += float(entry.get(field) or 0.0)
        return {field: round(value, 4) for field, value in totals.items()}

    week = window(7)
    month = window(30)
    return {
        "daysTracked": len([key for key in days if key <= today.isoformat()]),
        "voiceMinutes": {
            "today": round(float(usage.get("voiceMinutes") or 0.0), 4),
            "week": week["voiceMinutes"],
            "month": month["voiceMinutes"],
        },
        "totalMinutes": {
            "today": round(float(usage.get("totalMinutes") or 0.0), 4),
            "week": week["totalMinutes"],
            "month": month["totalMinutes"],
        },
    }


def _usage_response() -> dict[str, Any]:
    # Read and fold under the lock: a GET that read before a concurrent
    # reserve and wrote after it would erase that reservation and its hold.
    with USAGE_LOCK:
        usage = _read_usage()
        _write_usage(usage)
    return {
        "source": "app-admission-ledger",
        "enforcement": "app-action-gate-only",
        "admitted": {
            "voiceMinutes": usage["voiceMinutes"],
            "agentMinutes": usage["agentMinutes"],
            "totalMinutes": usage["totalMinutes"],
            "toolCalls": usage["toolCalls"],
        },
        "providerTokens": None,
        "cloudUsd": None,
        "activeReservations": len(usage["reservations"]),
        "totals": _usage_totals(usage),
        "note": "Admitted app actions are tracked locally; provider billing and external voice minutes remain unavailable.",
    }


def _policy_inputs(payload: Any) -> tuple[dict[str, Any], dict[str, Any], str, str, float, int] | tuple[None, None, str, str, float, int]:
    config, _ = _read_config()
    if not isinstance(payload, dict):
        return None, None, "", "", 0.0, 0
    provider = payload.get("provider", config["modelRouting"]["defaultProvider"])
    operation = str(payload.get("operation", "agent_turn"))[:64]
    try:
        requested_minutes = _number(payload.get("requestedMinutes", 0), "requestedMinutes", 0, 1440)
        tool_calls = int(_number(payload.get("toolCalls", 0), "toolCalls", 0, 1000))
    except ValueError:
        return config, None, provider, operation, 0.0, 0
    return config, _read_usage(), provider, operation, requested_minutes, tool_calls


def _evaluate_policy(payload: Any) -> tuple[dict[str, Any], dict[str, Any] | None]:
    config, usage, provider, operation, requested_minutes, tool_calls = _policy_inputs(payload)
    if config is None:
        return {"allowed": False, "reason": "request must be a JSON object"}, None
    if usage is None:
        return {"allowed": False, "reason": "invalid policy request"}, None
    if provider not in PROVIDERS:
        return {"allowed": False, "reason": "provider is not configured"}, None
    provider_config = config["modelRouting"]["providers"][provider]
    if not provider_config["enabled"]:
        return {"allowed": False, "reason": f"{provider} is disabled"}, None
    if provider != "local" and config["caps"]["requireAuthoritativeCloudUsage"]:
        return {
            "allowed": False,
            "reason": "authoritative cloud usage receipt is not connected",
            "usageSource": "unavailable",
            "enforcement": "fail-closed-cloud",
        }, None
    if provider != "local" and config["caps"]["cloudUsdPerDay"] <= 0:
        return {"allowed": False, "reason": "cloud spend cap is 0", "enforcement": "cloud-spend-cap"}, None
    if requested_minutes > config["caps"]["maxTurnMinutes"]:
        return {"allowed": False, "reason": "requested duration exceeds maxTurnMinutes"}, None
    if tool_calls > config["caps"]["maxToolCallsPerTurn"]:
        return {"allowed": False, "reason": "requested tool calls exceed maxToolCallsPerTurn"}, None
    counter = "voiceMinutes" if operation in {"voice", "voice_output"} else "agentMinutes"
    if usage[counter] + requested_minutes > config["caps"][f"{counter}PerDay"]:
        return {"allowed": False, "reason": f"{counter} daily cap reached"}, None
    if usage["totalMinutes"] + requested_minutes > config["caps"]["maxTotalMinutesPerDay"]:
        return {"allowed": False, "reason": "total daily minute cap reached"}, None
    return {
        "allowed": True,
        "operation": operation,
        "provider": provider,
        "usageSource": "app-admission-ledger",
        "enforcement": "app-action-gate-only",
        "warning": "This gate does not cover actions initiated outside this app.",
        **({"cloudSpend": "not-metered: no authoritative usage receipt; only a cap of 0 is enforced"} if provider != "local" else {}),
    }, {"counter": counter, "minutes": requested_minutes, "toolCalls": tool_calls, "usage": usage}


def policy_check(payload: Any) -> dict[str, Any]:
    result, _ = _evaluate_policy(payload)
    return result


def policy_reserve(payload: Any) -> dict[str, Any]:
    with USAGE_LOCK:
        result, details = _evaluate_policy(payload)
        if not result.get("allowed") or details is None:
            return result
        usage = details["usage"]
        minutes = details["minutes"]
        counter = details["counter"]
        usage[counter] += minutes
        usage["totalMinutes"] += minutes
        usage["toolCalls"] += details["toolCalls"]
        reservation_id = uuid.uuid4().hex
        usage["reservations"][reservation_id] = {
            "createdAt": time.time(),
            "expiresAt": time.time() + minutes * 60,
            "counter": counter,
            "minutes": minutes,
            "toolCalls": details["toolCalls"],
        }
        _write_usage(usage)
        return {**result, "reservationId": reservation_id, "usage": _usage_response()["admitted"]}


def policy_release(
    payload: Any,
    *,
    trust_measured_usage: bool = False,
) -> dict[str, Any]:
    with USAGE_LOCK:
        reservation_id = payload.get("reservationId") if isinstance(payload, dict) else None
        usage = _read_usage()
        reservation = usage["reservations"].pop(reservation_id, None) if isinstance(reservation_id, str) else None
        if reservation is None:
            return {"released": False, "reason": "reservation not found or already expired"}
        reserved_minutes = float(reservation["minutes"])
        requested_used = (
            payload.get("usedMinutes")
            if trust_measured_usage and isinstance(payload, dict)
            else None
        )
        try:
            used_minutes = reserved_minutes if requested_used is None else float(requested_used)
        except (TypeError, ValueError):
            used_minutes = reserved_minutes
        if not math.isfinite(used_minutes):
            used_minutes = reserved_minutes
        used_minutes = min(reserved_minutes, max(0.0, used_minutes))
        # While active, counters hold the maximum admitted duration. Replace
        # that hold with measured elapsed use at finalization; never erase a
        # completed call, which would let repeated short sessions bypass caps.
        hold = 0.0 if reservation.get("carried") else reserved_minutes
        usage[reservation["counter"]] = max(
            0.0,
            usage[reservation["counter"]] - hold + used_minutes,
        )
        usage["totalMinutes"] = max(
            0.0,
            usage["totalMinutes"] - hold + used_minutes,
        )
        _write_usage(usage)
        return {
            "released": True,
            "chargedMinutes": used_minutes,
            "usage": _usage_response()["admitted"],
        }


def voice_health() -> dict[str, Any]:
    """Probe Agentic Voice through the same redacted control-plane adapter."""
    status, result = _control_request("/control/v1/health")
    payload = result.get("response", {}) if isinstance(result.get("response"), dict) else {}
    return {
        "connected": status == 200,
        "url": result.get("url"),
        "ok": bool(payload.get("ok")) if status == 200 else False,
        "state": payload.get("state"),
        "backend": payload.get("backend"),
        "locality": payload.get("locality"),
        "reason": None if status == 200 else result.get("reason", "control-plane unavailable"),
    }


def _session_key(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("sessionKey is required")
    value = value.strip()
    if not value or len(value) > 300 or any(ord(char) < 32 for char in value):
        raise ValueError("sessionKey is invalid")
    return value


def _voice_record_expired(record: dict[str, Any], now: float) -> bool:
    try:
        if record.get("state") == "starting":
            deadline = float(record.get("claimExpiresAt", record.get("startedAt", now) + VOICE_STARTING_TTL_SECONDS))
        else:
            deadline = float(record["expiresAt"])
    except (KeyError, TypeError, ValueError):
        return False
    return now >= deadline


def _reconcile_voice_sessions(now: float | None = None) -> int:
    """Discard only expired app-side claims and release their app reservations."""
    current = time.time() if now is None else now
    reservation_ids: list[str] = []
    with VOICE_SESSION_LOCK:
        for session_key, record in list(VOICE_SESSIONS.items()):
            if not isinstance(record, dict) or not _voice_record_expired(record, current):
                continue
            removed = VOICE_SESSIONS.pop(session_key, None)
            reservation_id = removed.get("reservationId") if isinstance(removed, dict) else None
            if isinstance(reservation_id, str):
                reservation_ids.append(reservation_id)
    for reservation_id in reservation_ids:
        policy_release({"reservationId": reservation_id})
    return len(reservation_ids)


def _clear_voice_claim(session_key: str, claim_id: str) -> None:
    with VOICE_SESSION_LOCK:
        current = VOICE_SESSIONS.get(session_key)
        if current and current.get("claimId") == claim_id:
            VOICE_SESSIONS.pop(session_key, None)


def _voice_admission_signature(
    token: str,
    client: str,
    voice_session_id: str,
    backend: str,
    session_expires_at: int,
    admission_expires_at: int,
    version: str,
    tool_limit: int = 12,
) -> str:
    payload = (
        f"voice-admission\n{version}\n{client}\n{voice_session_id}\n"
        f"{backend}\n{session_expires_at}\n{admission_expires_at}\n{tool_limit}"
    ).encode("utf-8")
    return hmac.new(token.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def _voice_websocket_url(
    base: str,
    *,
    voice_session_id: str,
    backend: str,
    session_expires_at: int,
    admission_expires_at: int,
    tool_limit: int,
    token: str,
    trusted_tailnet_host: str = "",
) -> str:
    validated = _runtime_url(base, websocket=True, trusted_tailnet_host=trusted_tailnet_host)
    parsed = urlparse(validated)
    query = parse_qsl(parsed.query, keep_blank_values=True)
    query.extend((
        ("client", VOICE_ADMISSION_CLIENT),
        ("voice_session_id", voice_session_id),
        ("voice_backend", backend),
        ("voice_expires_at", str(session_expires_at)),
        ("voice_admission_expires_at", str(admission_expires_at)),
        ("voice_admission_v", VOICE_ADMISSION_VERSION),
        ("voice_tool_limit", str(tool_limit)),
        ("voice_admission", _voice_admission_signature(
            token,
            VOICE_ADMISSION_CLIENT,
            voice_session_id,
            backend,
            session_expires_at,
            admission_expires_at,
            VOICE_ADMISSION_VERSION,
            tool_limit=tool_limit,
        )),
    ))
    return urlunparse(parsed._replace(query=urlencode(query)))


def session_control_status(session_key: Any) -> dict[str, str]:
    try:
        key = _session_key(session_key)
    except ValueError:
        return {"state": "none", "tooltip": "Voice is stopped"}
    _reconcile_voice_sessions()
    with VOICE_SESSION_LOCK:
        active = VOICE_SESSIONS.get(key)
    if active and active.get("state") != "starting":
        return {"state": "ok", "tooltip": f"Voice active · {active['label']}"[:160]}
    if active:
        return {"state": "starting", "tooltip": "Voice admission is starting"}
    return {"state": "none", "tooltip": "Voice and loop controls"}

def start_voice_session(payload: Any) -> tuple[int, dict[str, Any]]:
    if not isinstance(payload, dict):
        return 400, {"ok": False, "reason": "request must be an object"}
    try:
        session_key = _session_key(payload.get("sessionKey"))
        max_minutes = int(_number(payload.get("maxMinutes", 10), "maxMinutes", 1, 30))
        idle_seconds = int(_number(payload.get("idleSeconds", 45), "idleSeconds", 10, 300))
    except ValueError as exc:
        return 400, {"ok": False, "reason": str(exc)}
    agent_id = payload.get("agentId")
    profile = _voice_agent(agent_id) if isinstance(agent_id, str) else None
    if profile is None or agent_id not in SELECTABLE_AGENT_IDS:
        return 400, {"ok": False, "reason": "choose a current voice profile"}
    config, _ = _read_config()
    trusted_tailnet_host = _config_trusted_tailnet_host(config)
    try:
        websocket_base = _runtime_url(
            config["integration"]["voiceRuntimeWebSocketUrl"],
            websocket=True,
            trusted_tailnet_host=trusted_tailnet_host,
        )
    except (KeyError, ValueError):
        return 503, {"ok": False, "reason": "voice runtime WebSocket URL is invalid"}

    _reconcile_voice_sessions()
    claim_id = uuid.uuid4().hex
    claimed_at = time.time()
    with VOICE_SESSION_LOCK:
        if session_key in VOICE_SESSIONS:
            return 409, {"ok": False, "reason": "voice is already starting or active for this chat"}
        VOICE_SESSIONS[session_key] = {
            "state": "starting",
            "claimId": claim_id,
            "label": profile["label"],
            "startedAt": claimed_at,
            "claimExpiresAt": claimed_at + VOICE_STARTING_TTL_SECONDS,
        }

    try:
        runtime = voice_runtime_health(agent_id)
    except Exception:
        _clear_voice_claim(session_key, claim_id)
        return 503, {"ok": False, "reason": "selected voice runtime is unavailable"}
    if not runtime.get("available"):
        _clear_voice_claim(session_key, claim_id)
        return 503, {"ok": False, "reason": runtime.get("reason") or "selected voice runtime is unavailable", "runtime": runtime}
    token = _agent_gateway_token()
    if not token:
        _clear_voice_claim(session_key, claim_id)
        return 503, {"ok": False, "reason": "voice admission token is unavailable"}

    try:
        reservation = policy_reserve({
            "operation": "voice",
            "provider": profile["provider"],
            "requestedMinutes": max_minutes,
            "toolCalls": 0,
        })
    except Exception:
        _clear_voice_claim(session_key, claim_id)
        return 503, {"ok": False, "reason": "voice policy reservation is unavailable"}
    if not reservation.get("allowed"):
        _clear_voice_claim(session_key, claim_id)
        return 409, {"ok": False, "reason": reservation.get("reason", "voice policy refused the session"), "policy": reservation}

    reservation_id = reservation.get("reservationId")
    safe_reservation_id = reservation_id if isinstance(reservation_id, str) else None
    started_at = time.time()
    expires_at = started_at + max_minutes * 60
    session_expires_at = int(expires_at)
    ticket_expires_at = int(min(expires_at, started_at + VOICE_ADMISSION_TICKET_TTL_SECONDS))
    tool_limit = int(config["caps"]["maxToolCallsPerTurn"])
    try:
        websocket_url = _voice_websocket_url(
            websocket_base,
            voice_session_id=claim_id,
            backend=str(runtime["requestedBackend"]),
            session_expires_at=session_expires_at,
            admission_expires_at=ticket_expires_at,
            tool_limit=tool_limit,
            token=token,
            trusted_tailnet_host=trusted_tailnet_host,
        )
    except (KeyError, TypeError, ValueError):
        _clear_voice_claim(session_key, claim_id)
        if safe_reservation_id:
            policy_release(
                {"reservationId": safe_reservation_id, "usedMinutes": 0},
                trust_measured_usage=True,
            )
        return 503, {"ok": False, "reason": "voice admission ticket could not be created"}

    with VOICE_SESSION_LOCK:
        current = VOICE_SESSIONS.get(session_key)
        if current and current.get("claimId") == claim_id:
            record = {
                "state": "active",
                "voiceSessionId": claim_id,
                "agentId": agent_id,
                "label": profile["label"],
                "startedAt": started_at,
                "expiresAt": expires_at,
                "ticketExpiresAt": ticket_expires_at,
                "maxMinutes": max_minutes,
                "idleSeconds": idle_seconds,
                "toolLimit": tool_limit,
                "reservationId": safe_reservation_id,
            }
            VOICE_SESSIONS[session_key] = record
        else:
            record = None
    if record is None:
        if safe_reservation_id:
            policy_release(
                {"reservationId": safe_reservation_id, "usedMinutes": 0},
                trust_measured_usage=True,
            )
        return 409, {"ok": False, "reason": "voice admission was cancelled"}
    return 200, {
        "ok": True,
        "session": {key: value for key, value in record.items() if key != "reservationId"},
        "webSocketUrl": websocket_url,
        "wire": _wire_from_health(agent_id, runtime, trusted_tailnet_host),
        "policy": {"usageSource": reservation.get("usageSource"), "enforcement": reservation.get("enforcement")},
    }


def stop_voice_session(payload: Any) -> tuple[int, dict[str, Any]]:
    if not isinstance(payload, dict):
        return 400, {"ok": False, "reason": "request must be an object"}
    try:
        session_key = _session_key(payload.get("sessionKey"))
    except ValueError as exc:
        return 400, {"ok": False, "reason": str(exc)}
    requested_voice_session_id = payload.get("voiceSessionId")
    if requested_voice_session_id is not None and (
        not isinstance(requested_voice_session_id, str)
        or not re.fullmatch(r"[0-9a-f]{32}", requested_voice_session_id)
    ):
        return 400, {"ok": False, "reason": "voiceSessionId is invalid"}
    with VOICE_SESSION_LOCK:
        current = VOICE_SESSIONS.get(session_key)
        current_voice_session_id = None
        if isinstance(current, dict):
            current_voice_session_id = current.get("voiceSessionId", current.get("claimId"))
        if requested_voice_session_id and not hmac.compare_digest(str(current_voice_session_id or ""), requested_voice_session_id):
            return 200, {"ok": True, "stopped": False, "reservationDisposition": "superseded"}
        record = VOICE_SESSIONS.pop(session_key, None)
    if record is None:
        return 200, {"ok": True, "stopped": False, "reservationDisposition": "no-active-session"}
    reservation_id = record.get("reservationId")
    started_at = record.get("startedAt")
    elapsed_minutes = (
        max(0.0, time.time() - float(started_at)) / 60.0
        if isinstance(started_at, (int, float))
        else None
    )
    release_payload = {"reservationId": reservation_id}
    if elapsed_minutes is not None:
        release_payload["usedMinutes"] = elapsed_minutes
    released = (
        policy_release(release_payload, trust_measured_usage=True)
        if reservation_id
        else {"released": False}
    )
    reservation_released = bool(released.get("released"))
    return 200, {
        "ok": True,
        "stopped": True,
        "reservationReleased": reservation_released,
        "reservationDisposition": "released" if reservation_released else "already-expired-or-finalized",
    }


class Handler(BaseHTTPRequestHandler):
    server_version = f"AgenticVoiceCrewBridge/{APP_VERSION}"

    def _json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> tuple[Any, str | None, bytes]:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return None, "bad Content-Length", b""
        if length < 0:
            return None, "bad Content-Length", b""
        if length > 262144:
            return None, "body too large", b""
        raw = self.rfile.read(length) if length else b""
        try:
            return json.loads(raw.decode("utf-8") or "{}"), None, raw
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None, "invalid JSON", raw

    def _authorized(self, body: bytes = b"") -> bool:
        path = urlparse(self.path).path
        if path == "/health":
            return True
        return verify_proxy_request(
            self.headers.get("X-KiroCrew-Proxy", ""),
            method=self.command,
            target=self.path,
            body=body,
        )

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
        path = urlparse(self.path).path.rstrip("/") or "/"
        if not self._authorized():
            return self._json(401, {"error": "invalid or missing proxy signature", "code": "invalid_proxy_signature"})
        if path in {"/health", "/api/health"}:
            return self._json(200, {"ok": True, "app": "agentic-voice-crew-bridge", "mode": "receipt-only"})
        if path == "/api/config":
            config, read_error = _read_config()
            return self._json(200, {"config": config, "readError": read_error})
        if path == "/api/voice-agents":
            return self._json(200, {"profiles": voice_agent_profiles(), "source": "app-voice-catalog"})
        if path == "/api/usage":
            return self._json(200, _usage_response())
        if path == "/api/voice/health":
            return self._json(200, voice_health())
        if path == "/api/voice/control":
            return self._json(200, voice_control_snapshot())
        if path == "/api/voice/runtime-health":
            agent_id = (parse_qs(urlparse(self.path).query).get("agentId") or [""])[0]
            return self._json(200, voice_runtime_health(agent_id))
        if path == "/api/session-control/status":
            session_key = (parse_qs(urlparse(self.path).query).get("session_key") or [""])[0]
            return self._json(200, session_control_status(session_key))
        if path == "/api/integration/tailnet-suggest":
            host = kirocrew_dashboard_host()
            return self._json(200, {"ok": bool(host), "host": host or "", "source": "kirocrew-dashboard-url"})
        return self._json(404, {"error": "not found"})

    def do_PUT(self) -> None:  # noqa: N802 - stdlib handler API
        path = urlparse(self.path).path.rstrip("/") or "/"
        payload, error, raw = self._body()
        if not self._authorized(raw):
            return self._json(401, {"error": "invalid or missing proxy signature", "code": "invalid_proxy_signature"})
        if error:
            return self._json(400, {"error": error})
        provider_prefix = "/api/voice/providers/"
        if path.startswith(provider_prefix):
            provider = path[len(provider_prefix):]
            if not provider or "/" in provider:
                return self._json(404, {"error": "not found"})
            status, response = save_voice_provider(provider, payload)
            return self._json(status, response)
        if path != "/api/config":
            return self._json(404, {"error": "not found"})
        try:
            clean = validate_config(payload)
        except ValueError as exc:
            return self._json(400, {"error": str(exc)})
        _write_config(clean)
        return self._json(200, {"config": clean})

    def do_POST(self) -> None:  # noqa: N802 - stdlib handler API
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path not in {
            "/api/policy/check", "/api/policy/reserve", "/api/policy/release",
            "/api/session-control/start", "/api/session-control/stop",
        }:
            if not self._authorized():
                return self._json(401, {"error": "invalid or missing proxy signature", "code": "invalid_proxy_signature"})
            return self._json(404, {"error": "not found"})
        payload, error, raw = self._body()
        if not self._authorized(raw):
            return self._json(401, {"error": "invalid or missing proxy signature", "code": "invalid_proxy_signature"})
        if error:
            return self._json(400, {"error": error})
        if path == "/api/policy/check":
            return self._json(200, policy_check(payload))
        if path == "/api/policy/reserve":
            return self._json(200, policy_reserve(payload))
        if path == "/api/policy/release":
            return self._json(200, policy_release(payload))
        if path == "/api/session-control/start":
            status, response = start_voice_session(payload)
            return self._json(status, response)
        status, response = stop_voice_session(payload)
        return self._json(status, response)

    def log_message(self, fmt: str, *args: Any) -> None:
        # Keep the gateway log useful without echoing request bodies or tokens.
        if os.environ.get("AGENTIC_VOICE_CREW_DEBUG") == "1":
            super().log_message(fmt, *args)


def main() -> None:
    port = int(os.environ.get("PORT") or os.environ.get("AVC_BRIDGE_PORT") or 0)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
