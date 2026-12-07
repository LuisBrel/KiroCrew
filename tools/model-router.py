#!/usr/bin/env python3
"""Loopback Anthropic gateway for Claude Code.

This proxy deliberately exposes only the configured OpenRouter, DeepSeek,
LM Studio and Local Models routes. For Anthropic-compatible backends it
forwards Claude's Anthropic Messages payload unchanged, replacing only the
provider model id. For OpenAI-compatible local and DeepSeek backends it
translates between Anthropic and OpenAI formats. DEEPSEEK_ROUTING=direct|
openrouter selects the DeepSeek path.
"""

from __future__ import annotations

import http.client
import json
import os
import queue
import select
import socket
import subprocess
import sys
import threading
import time
from contextlib import contextmanager, nullcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

PORT = int(os.environ.get("MODEL_ROUTER_PORT", "8787"))
OPENROUTER_MESSAGES = "https://openrouter.ai/api/v1/messages"
LMSTUDIO_MESSAGES = "http://127.0.0.1:1234/v1/messages"
LMSTUDIO_MODELS_API = "http://127.0.0.1:1234/api/v1/models"
LOCAL_MODELS_CHAT = "http://127.0.0.1:8199/v1/chat/completions"
LOCAL_MODELS_STATUS = "http://127.0.0.1:8199/status"
LOCAL_MODELS_STOP = "http://127.0.0.1:8199/stop"
LOCAL_MODELS_CANCEL = "http://127.0.0.1:8199/__kirocrew/cancel"
DEEPSEEK_CHAT = "https://api.deepseek.com/chat/completions"
LONG_LOCAL_TIMEOUT = 1200
LMSTUDIO_LOAD_TTL_SECONDS = 600
LMSTUDIO_MODEL_ADMISSION_TIMEOUT_SECONDS = 900
LOCAL_MODELS_RELEASE_TIMEOUT_SECONDS = 900
LOCAL_MODELS_RELEASE_POLL_SECONDS = 0.5
TASK_CLASS_HEADER = "X-KiroCrew-Task-Class"
BACKGROUND_TASK_CLASS = "background"
#: KiroCrew's background worker. It may stay resident beside one foreground
#: model, so internal maintenance never has to evict the chat model.
LMSTUDIO_BACKGROUND_MODEL = "lfm2.5-2.6b"

# Edit/rewrite turns are deterministic output, so the ngram-mod speculator
# variant (same GGUF weights, --spec-type ngram-mod) is ~2.2x faster there
# while costing ~11% on prose. A switch is a full engine reload because only one
# Qwen variant can be resident, so the router switches on the first edit-class
# request and keeps every Qwen request on the variant for a hold window after
# the last edit-class request. Set KIROCREW_NGRAM_EDIT_ROUTE=0 in the router
# environment to disable the route; KIROCREW_NGRAM_HOLD_SECONDS overrides the
# hold window (0 = per-request switching, no hysteresis).
NGRAM_EDIT_ROUTE_ENABLED = os.environ.get(
    "KIROCREW_NGRAM_EDIT_ROUTE", "1"
).strip().lower() not in {"0", "false", "no", "off"}


def _env_seconds(name: str, default: float) -> float:
    try:
        return max(0.0, float(os.environ.get(name, default)))
    except (TypeError, ValueError):
        return default


NGRAM_EDIT_HOLD_SECONDS = _env_seconds("KIROCREW_NGRAM_HOLD_SECONDS", 600.0)
NGRAM_EDIT_ROUTE_BASE = "claude-qwen3.8-flash-next-local"
NGRAM_EDIT_ROUTE_MODEL = "claude-qwen3.8-flash-next-ngram-local"
NGRAM_EDIT_ROUTE_TARGET = "qwen3.8-flash-next-v31-ngram"
NGRAM_EDIT_TASK_CLASSES = frozenset(
    {"edit", "rewrite", "patch", "refactor", "transform"}
)
_NGRAM_ROUTE_LOCK = threading.Lock()
_NGRAM_ROUTE_STATE = {"target": None, "last_edit": 0.0}

_LMSTUDIO_LOAD_LOCK = threading.Lock()
_LMSTUDIO_STATE = threading.Condition()
_LMSTUDIO_ACTIVE_MODELS: dict[str, int] = {}
_LMSTUDIO_WAITERS = 0
_LMSTUDIO_REST_LOADED: set[str] = set()
_LOCAL_MEMORY_STATE = threading.Condition()
_LOCAL_MODELS_ACTIVE = 0
_LMSTUDIO_EXCLUSIVE_ACTIVE: dict[str, int] = {}
_LOCAL_MEMORY_WAITERS = 0
_REQUEST_PRIORITY = threading.Condition()
_FOREGROUND_REQUESTS = 0
_BACKGROUND_REQUESTS = 0
_BACKGROUND_PREEMPT = threading.Event()

# Claude Code can stop consuming an SSE response without closing its HTTP
# connection. That leaves the upstream model request alive during prefill, so
# KiroCrew signals this router with the per-session token carried on the model
# request. Only requests registered under the same token are interrupted.
_LOCAL_CANCEL_LOCK = threading.Lock()
_LOCAL_CANCEL_REQUESTS: dict[str, set["_LocalCancelLease"]] = {}

# DeepSeek routing switch: "direct" = api.deepseek.com, "openrouter" = via OpenRouter.
# Set in the environment (see ~/.zshrc); change it and restart the agent to switch.
DEEPSEEK_ROUTING = os.environ.get("DEEPSEEK_ROUTING", "direct").lower()
if DEEPSEEK_ROUTING not in {"direct", "openrouter"}:
    DEEPSEEK_ROUTING = "direct"

# Local models run with reasoning enabled by default. Claude Code does not
# classify the custom local ids as effort-capable, so KiroCrew cannot carry a
# per-chat value through to this adapter. "auto" keeps each model's native
# early-exit reasoning policy active; "high" forces its high profile. Operators
# can still disable thinking explicitly with
# LOCAL_MODELS_REASONING_DEFAULT=off.
LOCAL_MODELS_REASONING_DEFAULT = os.environ.get(
    "LOCAL_MODELS_REASONING_DEFAULT", "high"
).strip().lower()
if LOCAL_MODELS_REASONING_DEFAULT not in {"auto", "high", "off"}:
    LOCAL_MODELS_REASONING_DEFAULT = "auto"

MODELS = {
    "z-ai/glm-5.3": {
        "provider": "openrouter",
        "target": "z-ai/glm-5.3",
        "display_name": "OpenRouter · GLM 5.3",
        "context_length": 1_048_576,
        "max_output_tokens": 32_000,
    },
    "claude-glm-flash": {
        "provider": "openrouter",
        "target": "z-ai/glm-5.3-flash",
        "display_name": "OpenRouter · GLM 5.3 Flash",
        "context_length": 1_310_720,
        "max_output_tokens": 32_000,
    },
    "claude-glm-flashx": {
        "provider": "openrouter",
        "target": "z-ai/glm-5.3-flashx",
        "display_name": "OpenRouter · GLM 5.3 FlashX",
        "context_length": 1_048_576,
        "max_output_tokens": 32_000,
    },
    "glm-ocr": {
        "provider": "local",
        "target": "glm-ocr-mlx-8bit",
        "display_name": "OCR · GLM-OCR 0.9B MLX 8-bit",
        "context_length": 131072,
        "max_output_tokens": 16384,
        "request_timeout_seconds": 600,
    },
    "solstice": {
        "provider": "local",
        "target": "solstice-27b-oQ6e",
        "display_name": "Uncensored · Qwen 3.8 Solstice 27B Q6",
        "context_length": 250000,
        "max_output_tokens": 32768,
        # Solstice's own ladder: high maps to its L7 first-principles mode.
        "reasoning": {"kind": "levels", "high": "7"},
    },
    "occamy": {
        "provider": "local",
        "target": "occamy-1.0-oq6e-mtp",
        "display_name": "Co-work · Occamy 1.0 35B A3B oQ6e MTP",
        "context_length": 262144,
        "max_output_tokens": 65536,
        "reasoning": {"kind": "toggle"},
        "preserve_thinking": True,
    },
    "inkling[1m]": {
        "provider": "local",
        "target": "inkling-2-mini-oq4e-mtp",
        "display_name": "Deep SWE · Inkling 2 Mini 26B A5.4B oQ4e MTP",
        "context_length": 1048576,
        "max_output_tokens": 65536,
        # Map router "high" profile to Inkling's effort_map "high" (0.9), capped below xhigh (0.99).
        "reasoning": {"kind": "levels", "high": "high"},
        "preserve_thinking": True,
    },
    "tiel": {
        "provider": "local",
        "target": "tiel-coder-35b-a3b-oq6e-mtp",
        "display_name": "Fast Coder · Tiel-Coder 35B A3B oQ6e MTP",
        "context_length": 262144,
        "max_output_tokens": 65536,
        "reasoning": {"kind": "toggle"},
        "preserve_thinking": True,
    },
}

# Preserve compatibility aliases while keeping the advertised model picker clean.
for _legacy_id, _canonical_id in (
    ("claude-glm-ocr-local", "glm-ocr"),
    ("claude-local-solstice", "solstice"),
    ("claude-local-solstice-q6", "solstice"),
    ("claude-local-occamy", "occamy"),
    ("claude-local-inkling", "inkling[1m]"),
    ("claude-local-inkling[1m]", "inkling[1m]"),
    ("inkling", "inkling[1m]"),
    ("claude-local-tiel-coder", "tiel"),
):
    MODELS[_legacy_id] = {**MODELS[_canonical_id], "advertise": False}


def _json_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


class _LocalCancelLease:
    """One request's cancellation event and its live upstream socket."""

    def __init__(self) -> None:
        self.event = threading.Event()
        self._lock = threading.Lock()
        self._sockets: set[socket.socket] = set()

    def is_set(self) -> bool:
        return self.event.is_set()

    def attach(self, connected_socket: socket.socket) -> None:
        with self._lock:
            self._sockets.add(connected_socket)
            cancelled = self.event.is_set()
        if cancelled:
            self._shutdown(connected_socket)

    def cancel(self) -> None:
        self.event.set()
        with self._lock:
            sockets = tuple(self._sockets)
        for connected_socket in sockets:
            self._shutdown(connected_socket)

    @staticmethod
    def _shutdown(connected_socket: socket.socket) -> None:
        try:
            connected_socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


@contextmanager
def _local_cancel_lease(token: str):
    """Register one cancellable local-model request for *token*."""
    lease = _LocalCancelLease()
    if token:
        with _LOCAL_CANCEL_LOCK:
            _LOCAL_CANCEL_REQUESTS.setdefault(token, set()).add(lease)
    try:
        yield lease
    finally:
        if token:
            with _LOCAL_CANCEL_LOCK:
                leases = _LOCAL_CANCEL_REQUESTS.get(token)
                if leases is not None:
                    leases.discard(lease)
                    if not leases:
                        _LOCAL_CANCEL_REQUESTS.pop(token, None)


def _cancel_local_requests(token: str) -> int:
    """Wake every in-flight local-model request carrying *token*."""
    if not token:
        return 0
    with _LOCAL_CANCEL_LOCK:
        leases = tuple(_LOCAL_CANCEL_REQUESTS.get(token, ()))
    for lease in leases:
        lease.cancel()
    return len(leases)


def _cancel_local_supervisor(token: str) -> int:
    """Release the matching supervisor lease as well as the router stream."""
    request = Request(
        LOCAL_MODELS_CANCEL,
        data=_json_bytes({"token": token}),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=1.0) as response:
            payload = json.loads(response.read(4096))
    except (HTTPError, URLError, TimeoutError, ValueError, OSError):
        return 0
    return int(payload.get("cancelled", 0)) if isinstance(payload, dict) else 0


def _strip_context_suffix(model: str) -> str:
    return model.removesuffix("[1m]")


def _lmstudio_headers() -> dict[str, str]:
    headers: dict[str, str] = {}
    api_key = os.environ.get("LMSTUDIO_API_KEY", "").strip()
    if api_key:
        headers["x-api-key"] = api_key
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _lmstudio_loaded_instances() -> dict[str, list[dict[str, object]]]:
    """Return every resident LM Studio instance, including duplicate ids.

    JIT loading works for most LM Studio models but can cancel an MLX load
    before it completes (observed with Gemma 4 12B). Loading explicitly gives
    those models a deterministic path. The API answer is also the memory
    ledger: an unavailable answer must stop a load because loading beside an
    unknown resident model can exhaust unified memory. Duplicate instances
    under one model key count separately: leaving a second copy resident would
    otherwise make the router report a ready model while retaining the full
    model twice.
    """
    # LM Studio answers this listing slowly while it is loading or unloading a
    # model, so one 3s probe turned every busy moment into a failed request
    # ("resident-model state is unavailable"). Retry with a realistic timeout;
    # an unreachable server is still reported, just not on the first hiccup.
    data = None
    for attempt in range(3):
        request = Request(
            LMSTUDIO_MODELS_API,
            headers=_lmstudio_headers(),
            method="GET",
        )
        try:
            with urlopen(request, timeout=10) as response:
                data = json.loads(response.read())
            break
        except (HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError):
            if attempt < 2:
                time.sleep(1.0 + attempt)
    if not isinstance(data, dict):
        raise RuntimeError("LM Studio resident-model state is unavailable") from None
    loaded: dict[str, list[dict[str, object]]] = {}
    for item in data.get("models") or []:
        if not isinstance(item, dict) or not item.get("loaded_instances"):
            continue
        key = str(item.get("key") or item.get("id") or "")
        if not key:
            continue
        for instance in item.get("loaded_instances") or []:
            if not isinstance(instance, dict):
                continue
            instance_id = str(instance.get("id") or instance.get("instance_id") or key)
            context_length: int | None = None
            config = instance.get("config")
            if isinstance(config, dict):
                try:
                    context_length = int(config["context_length"])
                except (KeyError, TypeError, ValueError):
                    pass
            loaded.setdefault(key, []).append(
                {"id": instance_id, "context_length": context_length}
            )
    return loaded


def _lmstudio_exclusive_ready(
    loaded: dict[str, list[dict[str, object]]],
    model: str,
    context_length: int,
) -> bool:
    """Whether the target and, at most, its background companion are resident."""
    instances = loaded.get(model) or []
    if len(instances) != 1 or instances[0].get("context_length") != context_length:
        return False
    extras = set(loaded) - {model}
    if model == LMSTUDIO_BACKGROUND_MODEL:
        # The background worker can be preloaded beside exactly one user model.
        return len(extras) <= 1 and all(len(loaded[key]) == 1 for key in extras)
    return extras <= {LMSTUDIO_BACKGROUND_MODEL} and all(
        len(loaded[key]) == 1 for key in extras
    )


def _lmstudio_temp_dir() -> Path:
    """The scratch parent LM Studio uses while composing a model chat template."""
    return Path.home() / ".lmstudio" / ".internal" / "temp"


def _lmstudio_rest(path: str, payload: dict[str, object], timeout: int) -> dict:
    """Call the authenticated native v1 API used when the CLI passkey is stale."""
    headers = _lmstudio_headers()
    headers["Content-Type"] = "application/json"
    request = Request(
        f"http://127.0.0.1:1234{path}",
        data=_json_bytes(payload),
        headers=headers,
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read())
    except HTTPError as exc:
        try:
            detail = exc.read(2_000).decode("utf-8", errors="replace")
        except OSError:
            detail = ""
        raise RuntimeError(f"LM Studio REST {path} failed: {detail or exc.reason}") from None
    except (URLError, TimeoutError, ValueError) as exc:
        raise RuntimeError(f"LM Studio REST {path} failed: {exc}") from None
    if not isinstance(result, dict):
        raise RuntimeError(  # noqa: TRY004 - protocol failure, not caller type misuse
            f"LM Studio REST {path} returned an invalid response"
        )
    return result


def _lmstudio_rest_unload(instance_id: str) -> None:
    _lmstudio_rest(
        "/api/v1/models/unload",
        {"instance_id": instance_id},
        timeout=120,
    )


def _lmstudio_rest_load(
    model: str,
    context_length: int,
    *,
    timeout: int = 180,
) -> None:
    result = _lmstudio_rest(
        "/api/v1/models/load",
        {"model": model, "context_length": context_length},
        timeout=timeout,
    )
    if result.get("status") != "loaded":
        raise RuntimeError(f"LM Studio REST load did not confirm {model}")


def _unload_lmstudio_model(
    model: str,
    instances: list[dict[str, object]],
    lms_bin: str | None,
) -> None:
    """Unload every instance, falling back to REST when the CLI key is stale."""
    cli_error: str | None = None
    if lms_bin and os.path.isfile(lms_bin):
        try:
            completed = subprocess.run(
                [lms_bin, "unload", model],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
                check=False,
            )
        except subprocess.TimeoutExpired:
            cli_error = "CLI unload timed out"
        else:
            if completed.returncode != 0:
                cli_error = (completed.stderr or completed.stdout or "").strip()[-500:]

    remaining = _lmstudio_loaded_instances().get(model) or []
    original_ids = {
        str(instance.get("id"))
        for instance in instances
        if instance.get("id")
    }
    rest_errors: list[str] = []
    for instance in remaining:
        instance_id = str(instance.get("id") or "")
        if original_ids and instance_id not in original_ids:
            continue
        try:
            _lmstudio_rest_unload(instance_id)
        except RuntimeError as exc:
            rest_errors.append(str(exc))

    still_loaded = _lmstudio_loaded_instances().get(model) or []
    if still_loaded:
        details = "; ".join(
            item for item in [cli_error, *rest_errors] if item
        )[-800:]
        raise RuntimeError(f"LM Studio could not unload {model}: {details}")


def _unload_rest_loaded_model(model: str) -> None:
    """Release a REST-fallback model after its last live request.

    The native load endpoint does not accept the CLI's idle-TTL option. A model
    loaded by the fallback is therefore kept only for the request it rescued,
    rather than left resident indefinitely after a stale CLI credential.
    """
    with _LMSTUDIO_LOAD_LOCK:
        if model not in _LMSTUDIO_REST_LOADED:
            return
        instances = _lmstudio_loaded_instances().get(model) or []
        try:
            if instances:
                lms_bin = os.environ.get(
                    "LMSTUDIO_LMS_BIN",
                    os.path.expanduser("~/.lmstudio/bin/lms"),
                )
                _unload_lmstudio_model(model, instances, lms_bin)
        except RuntimeError as exc:
            print(f"model-router: {exc}", file=sys.stderr, flush=True)
        else:
            _LMSTUDIO_REST_LOADED.discard(model)


def _ensure_lmstudio_model(
    model: str,
    context_length: int,
    *,
    load_timeout_seconds: int = 180,
) -> None:
    """Keep one foreground model and the optional background worker resident."""
    with _LMSTUDIO_LOAD_LOCK:
        loaded = _lmstudio_loaded_instances()
        if _lmstudio_exclusive_ready(loaded, model, context_length):
            return
        lms_bin = os.environ.get(
            "LMSTUDIO_LMS_BIN",
            os.path.expanduser("~/.lmstudio/bin/lms"),
        )
        if not os.path.isfile(lms_bin):
            lms_bin = None
        keep = {model}
        if model == LMSTUDIO_BACKGROUND_MODEL:
            foreground = set(loaded) - {LMSTUDIO_BACKGROUND_MODEL}
            if len(foreground) == 1:
                keep.update(foreground)
        else:
            keep.add(LMSTUDIO_BACKGROUND_MODEL)
        for resident_model in sorted(set(loaded) - keep):
            _unload_lmstudio_model(
                resident_model,
                loaded.get(resident_model) or [],
                lms_bin,
            )
        loaded = _lmstudio_loaded_instances()
        if _lmstudio_exclusive_ready(loaded, model, context_length):
            return
        if model in loaded:
            _unload_lmstudio_model(model, loaded.get(model) or [], lms_bin)
        temp_dir = _lmstudio_temp_dir()
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_dir.chmod(0o700)
        cli_error: str | None = None
        if lms_bin:
            try:
                completed = subprocess.run(
                    [
                        lms_bin,
                        "load",
                        model,
                        "--context-length",
                        str(context_length),
                        "--ttl",
                        str(LMSTUDIO_LOAD_TTL_SECONDS),
                        "--yes",
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=load_timeout_seconds,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                cli_error = "CLI load timed out"
            else:
                if completed.returncode != 0:
                    cli_error = (completed.stderr or completed.stdout or "").strip()[-500:]
        else:
            cli_error = "CLI is not installed at the configured path"

        resident = _lmstudio_loaded_instances()
        if _lmstudio_exclusive_ready(resident, model, context_length):
            _LMSTUDIO_REST_LOADED.discard(model)
            return

        try:
            _lmstudio_rest_load(
                model,
                context_length,
                timeout=load_timeout_seconds,
            )
        except RuntimeError as exc:
            detail = "; ".join(
                item for item in [cli_error, str(exc)] if item
            )[-800:]
            raise RuntimeError(f"LM Studio could not load {model}: {detail}") from None
        _LMSTUDIO_REST_LOADED.add(model)

        resident = _lmstudio_loaded_instances()
        if not _lmstudio_exclusive_ready(resident, model, context_length):
            raise RuntimeError(f"LM Studio loaded {model}, but resident model/context verification failed")



# --- dynamic LM Studio discovery -------------------------------------------
# A model downloaded into LM Studio should be callable without editing MODELS.
# Resolution accepts both "lmstudio/<key>" and the bare key, and is cached so
# the hot path does not pay an HTTP round-trip per request.
_LMSTUDIO_DISCOVERY = {"ts": 0.0, "models": {}}
_LMSTUDIO_DISCOVERY_TTL = 20.0


def _lmstudio_catalog() -> dict:
    now = time.time()
    cache = _LMSTUDIO_DISCOVERY
    if now - cache["ts"] < _LMSTUDIO_DISCOVERY_TTL and cache["models"]:
        return cache["models"]
    found = {}
    try:
        with urlopen(LMSTUDIO_MODELS_API, timeout=10.0) as response:
            payload = json.loads(response.read() or b"{}")
        for item in payload.get("models") or []:
            key = item.get("key")
            if not key or item.get("type") not in (None, "llm"):
                continue
            found[key] = item
    except Exception:
        return cache["models"]
    cache["ts"] = now
    cache["models"] = found
    return found


# --- dynamic oMLX/supervisor discovery -------------------------------------
# Models launched by the Local Models supervisor (oMLX owners + aliases) are
# served on per-model ports and are not in MODELS. Resolve them by asking the
# supervisor, so a newly added launcher is callable without editing the table.
_SUPERVISOR_DISCOVERY = {"ts": 0.0, "models": {}}
_SUPERVISOR_DISCOVERY_TTL = 20.0


def _supervisor_catalog() -> dict:
    now = time.time()
    cache = _SUPERVISOR_DISCOVERY
    if now - cache["ts"] < _SUPERVISOR_DISCOVERY_TTL and cache["models"]:
        return cache["models"]
    found = {}
    try:
        with urlopen(LOCAL_MODELS_STATUS, timeout=5.0) as response:
            payload = json.loads(response.read() or b"{}")
        for section in ("models", "aliases", "routes"):
            block = payload.get(section) or {}
            if isinstance(block, dict):
                for name, meta in block.items():
                    found[name] = meta if isinstance(meta, dict) else {}
    except Exception:
        return cache["models"]
    cache["ts"] = now
    cache["models"] = found
    return found


def _supervisor_context(name: str) -> int:
    """Per-model context from crew config, else the supervisor default."""
    try:
        with open(os.path.expanduser("~/.kiro/crew/config.json"), encoding="utf-8") as fh:
            tokens = (json.load(fh).get("agent") or {}).get("model_context_tokens") or {}
    except Exception:
        tokens = {}
    for key in ("local-models/%s" % name, name):
        value = tokens.get(key)
        if isinstance(value, (int, float)) and value > 0:
            return int(value)
    return 32768


def _dynamic_route(model_id: str):
    """Resolve a model that is not in MODELS (e.g. a fresh LM Studio download)."""
    candidates = [model_id]
    if model_id.startswith("lmstudio/"):
        candidates.insert(0, model_id.split("/", 1)[1])
    catalog = _lmstudio_catalog()
    for key in candidates:
        item = catalog.get(key)
        if item:
            return {
                "display_name": "LM Studio · %s" % (item.get("display_name") or key),
                "provider": "lmstudio",
                "target": key,
                "context_length": int(item.get("max_context_length") or 32768),
                "max_output_tokens": 8192,
                "advertise": False,
                "discovered": True,
            }
    supervisor = _supervisor_catalog()
    for key in candidates:
        if key in supervisor:
            return {
                "display_name": key,
                "provider": "local",
                "target": key,
                "context_length": _supervisor_context(key),
                "max_output_tokens": 8192,
                "advertise": False,
                "discovered": True,
            }
    return None


def _ngram_edit_route(requested: str, route: dict, task_class: str) -> dict | None:
    """Pick the ngram-speculator route for deterministic edit/rewrite turns.

    Only the default Qwen3.8 local route is remapped, and never an explicitly
    pinned route. An edit-class request switches to the variant; every Qwen
    request stays there for NGRAM_EDIT_HOLD_SECONDS after the last edit-class
    request so one edit burst pays at most one engine reload. If the supervisor
    stops advertising the variant (idle-reaped, or not registered yet) the
    helper silently falls back to production MTP instead of failing requests.
    """
    if not NGRAM_EDIT_ROUTE_ENABLED:
        return None
    if requested != NGRAM_EDIT_ROUTE_BASE or route.get("provider") != "local":
        return None
    now = time.monotonic()
    with _NGRAM_ROUTE_LOCK:
        if task_class in NGRAM_EDIT_TASK_CLASSES:
            _NGRAM_ROUTE_STATE["last_edit"] = now
            keep = True
            reason = "edit-class"
        else:
            last_edit = _NGRAM_ROUTE_STATE["last_edit"]
            keep = bool(last_edit) and now - last_edit <= NGRAM_EDIT_HOLD_SECONDS
            reason = "hold=%.0fs" % NGRAM_EDIT_HOLD_SECONDS
        if not keep:
            _NGRAM_ROUTE_STATE["target"] = None
            return None
    if NGRAM_EDIT_ROUTE_TARGET not in _supervisor_catalog():
        return None
    with _NGRAM_ROUTE_LOCK:
        if _NGRAM_ROUTE_STATE["target"] != NGRAM_EDIT_ROUTE_MODEL:
            _NGRAM_ROUTE_STATE["target"] = NGRAM_EDIT_ROUTE_MODEL
            print(
                "model-router: ngram edit-route task_class=%s reason=%s %s -> %s"
                % (task_class, reason, NGRAM_EDIT_ROUTE_BASE, NGRAM_EDIT_ROUTE_TARGET),
                file=sys.stderr,
                flush=True,
            )
    return MODELS[NGRAM_EDIT_ROUTE_MODEL]


def _release_local_models_for_lmstudio(
    *,
    timeout_seconds: float = LOCAL_MODELS_RELEASE_TIMEOUT_SECONDS,
    cancel_event: threading.Event | None = None,
) -> None:
    """Wait for Local Models to go idle, then release its oMLX weights."""
    deadline = time.monotonic() + max(0.0, timeout_seconds)
    last_active = 0
    while True:
        if cancel_event is not None and cancel_event.is_set():
            raise RuntimeError(
                "Qwen3.8 Flash Next admission was cancelled while waiting "
                "for local-model memory"
            )
        try:
            with urlopen(LOCAL_MODELS_STATUS, timeout=3) as response:
                status = json.loads(response.read(256 * 1024))
        except HTTPError as exc:
            raise RuntimeError(
                f"Local Models status refused the memory preflight: HTTP {exc.code}"
            ) from None
        except (URLError, TimeoutError, ValueError, json.JSONDecodeError):
            raise RuntimeError("Local Models status is unavailable") from None
        if not isinstance(status, dict):
            raise RuntimeError("Local Models status returned an invalid response")
        models = status.get("models") or {}
        last_active = sum(
            int(item.get("active_requests") or 0)
            for item in models.values()
            if isinstance(item, dict)
        )
        if not last_active:
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RuntimeError(
                "Qwen3.8 Flash Next waited "
                f"{timeout_seconds:.0f}s for local-model memory, but "
                f"{last_active} Local Models request(s) remain active."
            )
        delay = min(LOCAL_MODELS_RELEASE_POLL_SECONDS, remaining)
        if cancel_event is not None:
            cancel_event.wait(delay)
        else:
            time.sleep(delay)

    request = Request(
        LOCAL_MODELS_STOP,
        data=_json_bytes({"model": "all"}),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=360) as response:
            result = json.loads(response.read(64 * 1024))
    except HTTPError as exc:
        try:
            detail = json.loads(exc.read(64 * 1024)).get("detail")
        except (ValueError, OSError):
            detail = None
        raise RuntimeError(
            f"Local Models could not free memory: {detail or f'HTTP {exc.code}'}"
        ) from None
    except (URLError, TimeoutError, ValueError, json.JSONDecodeError):
        raise RuntimeError("Local Models did not confirm memory release") from None
    if not isinstance(result, dict) or result.get("ok") is not True:
        raise RuntimeError("Local Models did not confirm memory release")


@contextmanager
def _local_model_memory_request(
    *,
    exclusive_model: str | None = None,
    cancel_event: threading.Event | None = None,
):
    """Serialize the 91 GB Flash Next checkpoint against Local Models calls.

    Local-model chats wait while an exclusive LM Studio checkpoint is loading or
    active. Flash Next waits for active Local Models calls and then reserves the
    memory before it unloads oMLX, closing the race where a new local chat could
    start between the memory check and the LM Studio load.
    """
    global _LOCAL_MEMORY_WAITERS, _LOCAL_MODELS_ACTIVE
    deadline = time.monotonic() + LMSTUDIO_MODEL_ADMISSION_TIMEOUT_SECONDS
    exclusive_reserved = False

    def release_exclusive_barrier() -> None:
        nonlocal exclusive_reserved
        if not exclusive_reserved or exclusive_model is None:
            return
        remaining = _LMSTUDIO_EXCLUSIVE_ACTIVE.get(exclusive_model, 0) - 1
        if remaining > 0:
            _LMSTUDIO_EXCLUSIVE_ACTIVE[exclusive_model] = remaining
        else:
            _LMSTUDIO_EXCLUSIVE_ACTIVE.pop(exclusive_model, None)
        exclusive_reserved = False
        _LOCAL_MEMORY_STATE.notify_all()

    with _LOCAL_MEMORY_STATE:
        _LOCAL_MEMORY_WAITERS += 1
        try:
            if exclusive_model is not None:
                # Reserve the exclusivity barrier before draining Local Models.
                # New local chats then wait too, instead of extending the live
                # set while Flash Next is already queued.
                _LMSTUDIO_EXCLUSIVE_ACTIVE[exclusive_model] = (
                    _LMSTUDIO_EXCLUSIVE_ACTIVE.get(exclusive_model, 0) + 1
                )
                exclusive_reserved = True
            while True:
                if exclusive_model is None:
                    blocked = bool(_LMSTUDIO_EXCLUSIVE_ACTIVE)
                else:
                    blocked = _LOCAL_MODELS_ACTIVE > 0 or any(
                        resident != exclusive_model
                        for resident in _LMSTUDIO_EXCLUSIVE_ACTIVE
                    )
                if not blocked:
                    break
                if cancel_event is not None and cancel_event.is_set():
                    raise RuntimeError(
                        "request cancelled while waiting for local model memory"
                    )
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise RuntimeError(
                        "timed out waiting for local model memory"
                    )
                _LOCAL_MEMORY_STATE.wait(min(0.5, remaining))
            if exclusive_model is None:
                _LOCAL_MODELS_ACTIVE += 1
        except BaseException:
            release_exclusive_barrier()
            raise
        finally:
            _LOCAL_MEMORY_WAITERS -= 1
    try:
        yield
    finally:
        with _LOCAL_MEMORY_STATE:
            if exclusive_model is None:
                _LOCAL_MODELS_ACTIVE = max(0, _LOCAL_MODELS_ACTIVE - 1)
            else:
                release_exclusive_barrier()
            _LOCAL_MEMORY_STATE.notify_all()


@contextmanager
def _lmstudio_model_request(
    model: str,
    context_length: int,
    *,
    release_local_models: bool = False,
    load_timeout_seconds: int = 180,
    cancel_event: threading.Event | None = None,
):
    """Reserve the model for one live request without blocking same-model parallelism."""
    global _LMSTUDIO_WAITERS
    deadline = time.monotonic() + LMSTUDIO_MODEL_ADMISSION_TIMEOUT_SECONDS
    with _LMSTUDIO_STATE:
        _LMSTUDIO_WAITERS += 1
        try:
            while any(
                count
                for resident, count in _LMSTUDIO_ACTIVE_MODELS.items()
                if resident != model
            ):
                if cancel_event is not None and cancel_event.is_set():
                    raise RuntimeError(
                        "LM Studio request cancelled while waiting for another model"
                    )
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise RuntimeError(
                        "timed out waiting for the active LM Studio model"
                    )
                _LMSTUDIO_STATE.wait(min(0.5, remaining))
        finally:
            _LMSTUDIO_WAITERS -= 1
        _LMSTUDIO_ACTIVE_MODELS[model] = _LMSTUDIO_ACTIVE_MODELS.get(model, 0) + 1
    try:
        if release_local_models:
            with _local_model_memory_request(
                exclusive_model=model,
                cancel_event=cancel_event,
            ):
                _release_local_models_for_lmstudio(cancel_event=cancel_event)
                _ensure_lmstudio_model(
                    model,
                    context_length,
                    load_timeout_seconds=load_timeout_seconds,
                )
                yield
        else:
            _ensure_lmstudio_model(
                model,
                context_length,
                load_timeout_seconds=load_timeout_seconds,
            )
            yield
    finally:
        with _LMSTUDIO_STATE:
            remaining = _LMSTUDIO_ACTIVE_MODELS[model] - 1
            if remaining:
                _LMSTUDIO_ACTIVE_MODELS[model] = remaining
            else:
                _LMSTUDIO_ACTIVE_MODELS.pop(model, None)
            _LMSTUDIO_STATE.notify_all()
        if not remaining:
            _unload_rest_loaded_model(model)


@contextmanager
def _request_priority(background: bool):
    """Serialize foreground and maintenance work without hiding model switches.

    Background work starts only while the user is idle. A foreground request
    marks the running maintenance turn for cancellation and waits for that
    stream to release before it selects a model. The event exported to the
    handler lets the streaming relay notice this without waiting for a token.
    """
    global _BACKGROUND_REQUESTS, _FOREGROUND_REQUESTS
    with _REQUEST_PRIORITY:
        if background:
            while _FOREGROUND_REQUESTS:
                _REQUEST_PRIORITY.wait()
            _BACKGROUND_REQUESTS += 1
            _BACKGROUND_PREEMPT.clear()
        else:
            _FOREGROUND_REQUESTS += 1
            if _BACKGROUND_REQUESTS:
                _BACKGROUND_PREEMPT.set()
                while _BACKGROUND_REQUESTS:
                    _REQUEST_PRIORITY.wait(timeout=0.25)
    try:
        yield _BACKGROUND_PREEMPT if background else None
    finally:
        with _REQUEST_PRIORITY:
            if background:
                _BACKGROUND_REQUESTS -= 1
            else:
                _FOREGROUND_REQUESTS -= 1
            _REQUEST_PRIORITY.notify_all()


def _request_priority_snapshot() -> dict[str, object]:
    """Return bounded, content-free request-priority diagnostics."""
    with _REQUEST_PRIORITY:
        return {
            "foreground_requests": _FOREGROUND_REQUESTS,
            "background_requests": _BACKGROUND_REQUESTS,
            "background_preempted": _BACKGROUND_PREEMPT.is_set(),
        }


def _local_memory_snapshot() -> dict[str, object]:
    """Return content-free provider-memory admission diagnostics."""
    with _LMSTUDIO_STATE:
        lmstudio = {
            "active_models": dict(_LMSTUDIO_ACTIVE_MODELS),
            "waiting_requests": _LMSTUDIO_WAITERS,
        }
    with _LOCAL_MEMORY_STATE:
        local_memory = {
            "local_models_active_requests": _LOCAL_MODELS_ACTIVE,
            "exclusive_lmstudio_models": dict(_LMSTUDIO_EXCLUSIVE_ACTIVE),
            "waiting_requests": _LOCAL_MEMORY_WAITERS,
        }
    return {
        "lmstudio": lmstudio,
        "local_models": local_memory,
        "admission_timeout_seconds": LMSTUDIO_MODEL_ADMISSION_TIMEOUT_SECONDS,
    }


import re

_BILLING_HDR_RE = re.compile(r"x-anthropic-billing-header:[^\n]*\n?", re.IGNORECASE)


def _clean_system_text(text: str) -> str:
    """Strip per-turn volatile billing hashes (cch=...) that bust OMLX's KV prefix cache."""
    if "x-anthropic-billing-header" in text:
        text = _BILLING_HDR_RE.sub("", text)
    return text.strip()


def _compact_schema_descriptions(schema: object, max_prop_desc: int = 60) -> object:
    """Recursively trim verbose JSON-schema prose while keeping all types, keys, enums, and required."""
    if not isinstance(schema, dict):
        return schema
    out: dict = {}
    for k, v in schema.items():
        if k in ("$schema", "title"):
            continue
        if k == "description" and isinstance(v, str) and len(v) > max_prop_desc:
            first_line = v.strip().splitlines()[0]
            clipped = first_line[: max_prop_desc - 3].rstrip() if len(first_line) > max_prop_desc else first_line
            out[k] = clipped + ("..." if len(v.strip()) > len(clipped) else "")
        elif k == "properties" and isinstance(v, dict):
            out[k] = {pk: _compact_schema_descriptions(pv, max_prop_desc) for pk, pv in v.items()}
        elif k in ("items", "additionalProperties") and isinstance(v, dict):
            out[k] = _compact_schema_descriptions(v, max_prop_desc)
        else:
            out[k] = v
    return out


def _compact_system_reminder(text: str) -> tuple[str, bool]:
    """Compact static Claude Code <system-reminder> attachments; return (compacted, is_static)."""
    if "Today's date is" in text or "<total_tokens>" in text or "You are powered by the model" in text:
        return text, False
    if "deferred tools are now available via ToolSearch" in text:
        names = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("<") and not ln.strip().startswith("The following")]
        return f"<system-reminder>\nDeferred tools (load via ToolSearch): {', '.join(names)}\n</system-reminder>", True
    if "skills are available for use with the Skill tool" in text:
        out_lines = ["<system-reminder>", "Skills available via Skill tool (load full instructions on demand):"]
        for ln in text.splitlines():
            s = ln.strip()
            if s.startswith("- ") and ":" in s:
                k, v = s.split(":", 1)
                v = v.strip()
                out_lines.append(f"{k}: {v[:72].rstrip() + ('...' if len(v) > 75 else '')}")
        out_lines.append("</system-reminder>")
        return "\n".join(out_lines), True
    if "# MCP Server Instructions" in text:
        blocks = text.split("\n## ")
        out_b = [blocks[0].strip()]
        for b in blocks[1:]:
            b_clean = b.strip()
            if len(b_clean) > 320:
                b_clean = b_clean[:317].rsplit("\n", 1)[0].rstrip() + "..."
            out_b.append("## " + b_clean)
        return "\n".join(out_b), True
    if "Available agent types for the Agent tool" in text:
        out_lines = ["<system-reminder>", "Available Agent tool types:"]
        for ln in text.splitlines():
            s = ln.strip()
            if s.startswith("- ") and ":" in s:
                k, v = s.split(":", 1)
                v = v.strip()
                out_lines.append(f"{k}: {v[:80].rstrip() + ('...' if len(v) > 83 else '')}")
        out_lines.append("</system-reminder>")
        return "\n".join(out_lines), True
    if "Codebase and user instructions" in text or "# Environment" in text:
        return text, True
    return text, False


def _compact_kirocrew_block(text: str) -> tuple[str, str]:
    """Split KiroCrew's Turn-1 wrapper into a cacheable static prefix + compact volatile suffix.

    1. Everything up to [END AGENT SYSTEM PROMPT] is static conductor rules.
    2. [CRITICAL RULES ... [END CRITICAL RULES] and [USER PROFILE ... [End of memory]
       are hoisted ahead of volatile [CURRENT DATE] into the static prefix.
    3. ## Available Skills (42.9 KB) is compacted to a 1-line-per-skill index
       and hoisted into the static prefix so OMLX caches it across new chats.
    4. ## Recent History is capped at 2,500 chars (newest entries first).
    """
    marker = "[END AGENT SYSTEM PROMPT]"
    static_part, rest = text.split(marker, 1)
    static_part = static_part.rstrip() + "\n" + marker

    skills_hdr = "## Available Skills"
    skills_block = ""
    learned_block = ""
    if skills_hdr in rest:
        before_skills, after_skills = rest.split(skills_hdr, 1)
        end_skills_marker = "[End of skills]"
        if end_skills_marker in after_skills:
            skills_raw, after_end_skills = after_skills.split(end_skills_marker, 1)
        else:
            skills_raw, after_end_skills = after_skills, ""
        lines = skills_raw.splitlines()
        compact_lines: list[str] = [skills_hdr]
        for ln in lines:
            if ln.startswith("- **") and "**:" in ln:
                name_part, desc_part = ln.split("**:", 1)
                desc_clean = desc_part.strip()
                if " -> `" in desc_clean:
                    desc_body, _ = desc_clean.rsplit(" -> `", 1)
                else:
                    desc_body = desc_clean
                if len(desc_body) > 96:
                    desc_body = desc_body[:93].rstrip() + "..."
                compact_lines.append(f"{name_part}**: {desc_body}")
            elif ln.startswith("Search this agent's scope") or (not ln.strip() and len(compact_lines) < 4):
                compact_lines.append(ln)
        if end_skills_marker in after_skills:
            compact_lines.append(end_skills_marker)
        skills_block = "\n".join(compact_lines).strip()
        learned_raw = after_end_skills.strip()
        if len(learned_raw) > 5000:
            learned_raw = learned_raw[:5000].rsplit("\n", 1)[0] + "\n...[older learned corrections truncated]"
        learned_block = learned_raw
        rest = before_skills.strip()

    # Hoist static [CRITICAL RULES] and [USER PROFILE .. [End of memory] ahead of volatile [CURRENT DATE]
    crit_end = "[END CRITICAL RULES]"
    hoisted_crit = ""
    if crit_end in rest:
        c_part, rest = rest.split(crit_end, 1)
        hoisted_crit = (c_part.rstrip() + "\n" + crit_end).strip()
        rest = rest.strip()

    prof_start = "[USER PROFILE]"
    mem_end = "[End of memory]"
    hoisted_mem = ""
    if prof_start in rest and mem_end in rest:
        p_idx = rest.find(prof_start)
        m_idx = rest.find(mem_end, p_idx)
        if m_idx != -1:
            end_pos = m_idx + len(mem_end)
            hoisted_mem = rest[p_idx:end_pos].strip()
            if len(hoisted_mem) > 6000:
                hoisted_mem = hoisted_mem[:6000].rsplit("\n", 1)[0] + "\n[End of memory]"
            rest = (rest[:p_idx].rstrip() + "\n\n" + rest[end_pos:].lstrip()).strip()

    hist_hdr = "## Recent History"
    if hist_hdr in rest:
        before_hist, after_hist = rest.split(hist_hdr, 1)
        if len(after_hist) > 2500:
            after_hist = after_hist[:2500].rsplit("\n", 1)[0] + "\n...[older history truncated; use memory/history files if needed]"
        rest = (before_hist.rstrip() + "\n\n" + hist_hdr + after_hist).strip()

    static_parts = [static_part]
    if hoisted_crit:
        static_parts.append(hoisted_crit)
    if hoisted_mem:
        static_parts.append(hoisted_mem)
    if skills_block:
        static_parts.append(skills_block)
    if learned_block:
        static_parts.append(learned_block)
    return "\n\n".join(static_parts), rest.strip()


def _anthropic_to_openai(payload: dict, *, stream: bool = False) -> dict:
    """Convert an Anthropic Messages request to DeepSeek's OpenAI-compatible format."""
    out: dict = {"model": payload["model"], "stream": stream}
    if stream:
        out["stream_options"] = {"include_usage": True}

    # Claude's control reaches LM Studio natively, but an OpenAI-compatible oMLX
    # route needs the model template's own switches. Preserve the router's
    # model-specific high/off profile in the template kwargs.
    template_kwargs: dict[str, object] = {}
    preserve_thinking = payload.get("_kirocrew_preserve_thinking") is True
    thinking = payload.get("thinking")
    if isinstance(thinking, dict) and thinking.get("type") == "disabled":
        template_kwargs.update(
            {
                "enable_thinking": False,
                "preserve_thinking": preserve_thinking,
            }
        )
    elif isinstance(thinking, dict) and thinking.get("type") == "enabled":
        template_kwargs.update(
            {
                "enable_thinking": True,
                "preserve_thinking": preserve_thinking,
            }
        )
        budget = thinking.get("budget_tokens")
        if isinstance(budget, int) and not isinstance(budget, bool) and budget > 0:
            out["thinking_budget"] = budget
    output_config = payload.get("output_config")
    if isinstance(output_config, dict):
        effort = output_config.get("effort")
        if isinstance(effort, str) and effort:
            template_kwargs["reasoning_effort"] = effort
    if template_kwargs:
        out["chat_template_kwargs"] = template_kwargs

    messages: list[dict] = []
    system_parts: list[str] = []
    system = payload.get("system")
    if isinstance(system, str) and system.strip():
        system_parts.append(system)
    elif isinstance(system, list):
        text = "".join(
            b.get("text", "") for b in system if isinstance(b, dict) and b.get("type") == "text"
        )
        if text:
            system_parts.append(text)

    for msg in payload.get("messages") or []:
        if not isinstance(msg, dict):
            continue
        role = msg.get("role", "user")
        content = msg.get("content")
        if role == "system":
            if isinstance(content, str) and content.strip():
                system_parts.append(content)
            elif isinstance(content, list):
                text = "".join(
                    block.get("text", "")
                    for block in content
                    if isinstance(block, dict) and block.get("type") == "text"
                )
                if text:
                    system_parts.append(text)
            continue
        if isinstance(content, str):
            if (
                role == "user"
                and not messages
                and os.environ.get("KIROCREW_CONTEXT_COMPACT", "1") != "0"
                and "[END AGENT SYSTEM PROMPT]" in content
                and "## Available Skills" in content
            ):
                static_blk, volatile_blk = _compact_kirocrew_block(content)
                system_parts.append(static_blk)
                content = volatile_blk
            messages.append({"role": role, "content": content})
            continue
        if not isinstance(content, list):
            messages.append({"role": role, "content": ""})
            continue

        text_parts: list[str] = []
        reasoning_parts: list[str] = []
        tool_calls: list[dict] = []
        image_parts: list[dict] = []
        for block in content:
            if not isinstance(block, dict):
                continue
            btype = block.get("type")
            if btype == "text":
                text_parts.append(block.get("text", ""))
            elif btype == "image":
                # Anthropic image block -> OpenAI-compatible image_url part. Local
                # vision servers (mlx-vlm) accept both data URLs and remote URLs.
                source = block.get("source") or {}
                src_type = source.get("type")
                if src_type == "base64" and source.get("data"):
                    image_parts.append(
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": "data:%s;base64,%s"
                                % (
                                    source.get("media_type") or "image/png",
                                    source.get("data"),
                                )
                            },
                        }
                    )
                elif src_type == "url" and source.get("url"):
                    image_parts.append(
                        {"type": "image_url", "image_url": {"url": source["url"]}}
                    )
            elif btype == "thinking" and role == "assistant":
                reasoning = block.get("thinking")
                if isinstance(reasoning, str) and reasoning:
                    reasoning_parts.append(reasoning)
            elif btype == "tool_use":
                tool_calls.append(
                    {
                        "id": block.get("id") or f"toolu_{len(tool_calls)}",
                        "type": "function",
                        "function": {
                            "name": block.get("name", ""),
                            "arguments": json.dumps(block.get("input") or {}),
                        },
                    }
                )
            elif btype == "tool_result":
                result = block.get("content")
                if isinstance(result, list):
                    result_text = "".join(
                        x.get("text", "")
                        for x in result
                        if isinstance(x, dict) and x.get("type") == "text"
                    )
                else:
                    result_text = "" if result is None else str(result)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": block.get("tool_use_id"),
                        "content": result_text,
                    }
                )

        if (
            role == "user"
            and not messages
            and text_parts
            and os.environ.get("KIROCREW_CONTEXT_COMPACT", "1") != "0"
        ):
            if "[END AGENT SYSTEM PROMPT]" in text_parts[0] and "## Available Skills" in text_parts[0]:
                static_blk, volatile_blk = _compact_kirocrew_block(text_parts[0])
                system_parts.append(static_blk)
                text_parts[0] = volatile_blk
            kept_user_parts: list[str] = []
            for tp in text_parts:
                if "<system-reminder>" in tp:
                    comp_sr, is_static = _compact_system_reminder(tp)
                    if is_static:
                        system_parts.append(comp_sr)
                    else:
                        kept_user_parts.append(comp_sr)
                else:
                    kept_user_parts.append(tp)
            text_parts = kept_user_parts

        if tool_calls:
            assistant_message = {
                "role": "assistant",
                "content": "".join(text_parts) or None,
                "tool_calls": tool_calls,
            }
            if reasoning_parts:
                assistant_message["reasoning_content"] = "".join(reasoning_parts)
            messages.append(assistant_message)
        elif image_parts:
            blocks = []
            joined_text = "".join(text_parts)
            if joined_text:
                blocks.append({"type": "text", "text": joined_text})
            blocks.extend(image_parts)
            messages.append({"role": role, "content": blocks})
        elif text_parts:
            assistant_message = {"role": role, "content": "".join(text_parts)}
            if reasoning_parts:
                assistant_message["reasoning_content"] = "".join(reasoning_parts)
            messages.append(assistant_message)

    compact_on = os.environ.get("KIROCREW_CONTEXT_COMPACT", "1") != "0"
    if system_parts:
        cleaned_sys = [_clean_system_text(s) if compact_on else s for s in system_parts]
        messages.insert(0, {"role": "system", "content": "\n\n".join(s for s in cleaned_sys if s)})
    out["messages"] = messages
    if payload.get("max_tokens") is not None:
        out["max_tokens"] = int(payload["max_tokens"])
    if payload.get("temperature") is not None:
        out["temperature"] = payload["temperature"]
    if payload.get("top_p") is not None:
        out["top_p"] = payload["top_p"]
    if payload.get("stop_sequences"):
        out["stop"] = payload["stop_sequences"]

    tools = [t for t in (payload.get("tools") or []) if isinstance(t, dict)]
    if tools:
        converted_tools = []
        for t in tools:
            desc = t.get("description") or ""
            schema = t.get("input_schema") or {"type": "object", "properties": {}}
            if compact_on:
                if len(desc) > 120:
                    first_p = desc.strip().split("\n\n", 1)[0].replace("\n", " ")
                    desc = (first_p[:117].rstrip() + "...") if len(first_p) > 120 else first_p
                schema = _compact_schema_descriptions(schema, 60)
            converted_tools.append(
                {
                    "type": "function",
                    "function": {
                        "name": t.get("name", ""),
                        "description": desc,
                        "parameters": schema,
                    },
                }
            )
        out["tools"] = converted_tools

    tool_choice = payload.get("tool_choice")
    if isinstance(tool_choice, dict):
        ttype = tool_choice.get("type")
        if ttype == "any":
            out["tool_choice"] = {"type": "required"}
        elif ttype == "tool" and tool_choice.get("name"):
            out["tool_choice"] = {"type": "function", "function": {"name": tool_choice["name"]}}
        else:
            out["tool_choice"] = "auto"

    return out


def _prepare_local_payload(payload: dict, route: dict) -> None:
    """Apply a bounded, reasoning-enabled profile for one local route.

    KiroCrew's Claude backend cannot advertise effort for these custom model
    ids, so the router supplies a deterministic default instead of depending on
    a control the UI does not expose. Auto mode leaves model-native effort
    selection intact so templates with early exit, including agentic tool use,
    can choose the necessary depth. Unsupported models stay explicitly off.
    """
    payload.pop("output_config", None)
    payload["_kirocrew_preserve_thinking"] = route.get("preserve_thinking") is True
    if route.get("omit_tool_choice"):
        payload.pop("tool_choice", None)
    reasoning = route.get("reasoning")
    # Honor an explicit client opt-out BEFORE applying the route-profile default.
    # Previously a client `thinking: {"type": "disabled"}` was silently upgraded to
    # enabled for routes with a reasoning profile, so the visible chain-of-thought
    # consumed the whole output budget and the final answer came back empty.
    requested_thinking = payload.get("thinking")
    if isinstance(requested_thinking, dict) and requested_thinking.get("type") == "disabled":
        return
    if LOCAL_MODELS_REASONING_DEFAULT == "off" or not isinstance(reasoning, dict):
        payload["thinking"] = {"type": "disabled"}
        return

    requested_output = int(payload.get("max_tokens") or 4_096)
    if LOCAL_MODELS_REASONING_DEFAULT == "high":
        budget_tokens = min(8_192, max(2_048, requested_output // 2))
    else:
        budget_tokens = min(2_048, max(1_024, requested_output // 2))
    explicit_cap = payload.get("max_tokens") is not None
    if explicit_cap:
        # A client-set max_tokens is a contract, not a hint: the reasoning
        # budget must fit inside it, never inflate it.
        budget_tokens = max(1, min(budget_tokens, requested_output - 1))
    payload["thinking"] = {"type": "enabled", "budget_tokens": budget_tokens}
    payload["max_tokens"] = (
        requested_output if explicit_cap else max(requested_output, budget_tokens + 256)
    )
    if LOCAL_MODELS_REASONING_DEFAULT == "high" and reasoning.get("kind") == "levels":
        effort = reasoning.get("high")
        if isinstance(effort, str) and effort:
            payload["output_config"] = {"effort": effort}


_ANTHROPIC_ERROR_TYPES = {
    400: "invalid_request_error",
    401: "authentication_error",
    403: "permission_error",
    404: "not_found_error",
    413: "request_too_large",
    429: "rate_limit_error",
    503: "overloaded_error",
    529: "overloaded_error",
}

# oMLX documents these structured codes as a rejected or aborted prefill.
# Retrying the identical request immediately can recreate the memory pressure.
_PREFILL_MEMORY_CODES = frozenset({"prefill_memory_aborted", "prefill_memory_exceeded"})


def _openai_stream_error_status(event: dict) -> int:
    error = event.get("error")
    if isinstance(error, dict):
        for key in ("omlx_code", "code"):
            code = error.get(key)
            if isinstance(code, str) and code in _PREFILL_MEMORY_CODES:
                return 400
    return 502


def _anthropic_error(status: int, body: bytes) -> tuple[int, dict]:
    """Turn a failed OpenAI-compatible upstream reply into an Anthropic error.

    ``_openai_to_anthropic`` only understands completions. Fed an error body it
    used to fabricate a successful, empty assistant message, so a model that was
    still loading, stopping or refused admission looked to Claude Code like a
    model that answered with nothing. A real error status is retried by Claude
    Code (5xx/429/529) instead of being treated as a finished turn.
    """
    message = ""
    try:
        data = json.loads(body)
    except (ValueError, UnicodeError):
        data = None
        message = body[:300].decode("utf-8", errors="replace")
    if isinstance(data, dict):
        error = data.get("error")
        detail = data.get("detail")
        if isinstance(error, dict):
            message = str(error.get("message") or error.get("detail") or "")
        elif isinstance(error, str):
            message = error
        if isinstance(detail, str) and detail and detail not in message:
            message = f"{message}: {detail}" if message else detail
        if not message:
            message = str(data.get("message") or "")
    if status == 409 or status == 408:
        # The supervisor answers 409 while a route is stopping/active; both are
        # transient, so present them as retryable "overloaded" errors.
        status = 503
    if status < 400:
        status = 502
    return status, {
        "type": "error",
        "error": {
            "type": _ANTHROPIC_ERROR_TYPES.get(status, "api_error"),
            "message": message or f"local model backend returned HTTP {status}",
        },
    }


def _anthropic_usage(usage: dict | None) -> dict:
    """Map an OpenAI-style usage block onto Anthropic's cache-aware shape.

    Anthropic bills non-cached input at full price and reports cache hits
    separately. DeepSeek returns prompt_cache_hit_tokens / prompt_cache_miss_tokens
    (with prompt_tokens = hit + miss); OpenRouter may return
    prompt_tokens_details.cached_tokens. Dropping those fields made a warm prefix
    indistinguishable from a cold one, so cache regressions were invisible.
    """
    usage = usage or {}
    prompt_tokens = int(usage.get("prompt_tokens") or 0)
    completion_tokens = int(usage.get("completion_tokens") or 0)
    cached = usage.get("prompt_cache_hit_tokens")
    if cached is None:
        details = usage.get("prompt_tokens_details")
        if isinstance(details, dict):
            cached = details.get("cached_tokens")
    cached = int(cached or 0)
    miss = usage.get("prompt_cache_miss_tokens")
    if miss is None:
        miss = max(prompt_tokens - cached, 0)
    return {
        "input_tokens": int(miss),
        "output_tokens": completion_tokens,
        "cache_read_input_tokens": cached,
        "cache_creation_input_tokens": 0,
    }


def _openai_to_anthropic(body: bytes, requested_model: str) -> tuple[int, dict]:
    """Convert a non-streaming OpenAI chat completion to an Anthropic Messages response."""
    data = json.loads(body)
    if isinstance(data, dict) and not data.get("choices") and data.get("error"):
        # HTTP 200 carrying an error object is still an error, not an empty turn.
        return _anthropic_error(502, body)
    choices = data.get("choices") or [{}]
    choice = choices[0] if choices else {}
    message = choice.get("message") or {}
    if choice.get("finish_reason") == "error":
        return _anthropic_error(502, _json_bytes({"error": {"message": "Local model completion failed."}}))

    content: list[dict] = []
    reasoning = message.get("reasoning_content") or message.get("reasoning")
    if isinstance(reasoning, str) and reasoning:
        content.append({"type": "thinking", "thinking": reasoning, "signature": ""})
    text = message.get("content")
    if text:
        content.append({"type": "text", "text": text})
    for tc in message.get("tool_calls") or []:
        fn = tc.get("function") or {}
        raw_args = fn.get("arguments") or "{}"
        try:
            args = json.loads(raw_args)
        except (json.JSONDecodeError, TypeError):
            args = {"_raw_arguments": raw_args}
        content.append(
            {
                "id": tc.get("id") or "toolu_unmapped",
                "type": "tool_use",
                "name": fn.get("name") or "",
                "input": args,
            }
        )
    if not content:
        content.append({"type": "text", "text": ""})

    finish = choice.get("finish_reason") or "stop"
    stop_reason = {"stop": "end_turn", "length": "max_tokens", "tool_calls": "tool_use"}.get(
        finish, "end_turn"
    )
    if finish == "stop" and any(b.get("type") == "tool_use" for b in content):
        # Local OpenAI-compatible servers (oMLX, llama.cpp) often finish a tool turn
        # with "stop"; without tool_use Claude Code ends the turn and never runs it.
        stop_reason = "tool_use"

    usage = data.get("usage") or {}
    return 200, {
        "id": f"msg_{data.get('id') or 'deepseek'}",
        "type": "message",
        "role": "assistant",
        "model": requested_model,
        "content": content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": _anthropic_usage(usage),
    }


#: A local model can spend many minutes in prefill (a 150K-token context with a
#: cold prompt cache runs at a few hundred tokens/s) or waiting for memory
#: admission before it emits a single byte. Claude Code's SDK only arms its
#: request timeout until response headers arrive, so a response that never
#: starts is reported as "Request timed out" / "Connection lost" after ten
#: minutes. Once a streaming local request has waited this long without an
#: upstream byte, the router opens the SSE response itself and sends Anthropic
#: ``ping`` events. Fast failures (load errors, admission refusals) still
#: return a real HTTP status because they happen before this threshold.
KEEPALIVE_START_AFTER_SECONDS = 4.0
KEEPALIVE_INTERVAL_SECONDS = 5.0


class RouterHandler(BaseHTTPRequestHandler):
    def handle_one_request(self) -> None:
        """Close quietly when a client resets before sending a request line."""
        # Per-request streaming state. The handler instance is reused for
        # keep-alive connections, so it must be reset for every request.
        self._stream_lock = threading.RLock()
        self._stream_started = False
        self._keepalive = None
        try:
            super().handle_one_request()
        except ConnectionResetError:
            self.close_connection = True
        finally:
            self._stop_keepalive()

    protocol_version = "HTTP/1.1"

    def log_message(self, _format: str, *_args: object) -> None:
        return

    def _start_keepalive(self) -> None:
        """Begin pinging the client while upstream has produced no bytes."""
        stop = threading.Event()

        def run() -> None:
            if stop.wait(KEEPALIVE_START_AFTER_SECONDS):
                return
            while not stop.is_set():
                with self._stream_lock:
                    if stop.is_set():
                        return
                    try:
                        self._start_stream()
                        self._write_sse("ping", {"type": "ping"})
                    except BaseException:
                        # The client went away. The request thread notices
                        # through _client_disconnected and cancels upstream.
                        return
                if stop.wait(KEEPALIVE_INTERVAL_SECONDS):
                    return

        thread = threading.Thread(
            target=run, name="model-router-keepalive", daemon=True
        )
        self._keepalive = (stop, thread)
        thread.start()

    def _signal_keepalive_stop(self) -> None:
        """Tell the pinger to stop after its current frame, without joining.

        The relay calls this the moment real upstream bytes arrive. Joining
        here would charge up to ``KEEPALIVE_INTERVAL_SECONDS`` of the client's
        silence budget to a thread that is merely parked in ``stop.wait``.
        """
        handle = getattr(self, "_keepalive", None)
        if handle is not None:
            handle[0].set()

    def _stop_keepalive(self) -> None:
        """Stop the pinger; idempotent. Never returns while it is mid-write."""
        handle = getattr(self, "_keepalive", None)
        if handle is None:
            return
        self._keepalive = None
        stop, thread = handle
        stop.set()
        if thread is not threading.current_thread():
            thread.join(timeout=5.0)

    def _send_stream_error(self, status: int, payload: object) -> None:
        """Report an error inside an SSE response that is already open.

        Once the status line has gone out, a second HTTP response would be
        written into the middle of the event stream and corrupt it.
        """
        message = ""
        raw = payload
        if isinstance(raw, bytes):
            try:
                raw = json.loads(raw)
            except (ValueError, UnicodeError):
                message = raw.decode("utf-8", errors="replace")[:500]
                raw = None
        if isinstance(raw, dict):
            error = raw.get("error")
            if isinstance(error, dict):
                message = str(error.get("message") or message)
            elif isinstance(error, str):
                message = error
        error_type = "overloaded_error" if status in (429, 503, 529) else "api_error"
        try:
            with self._stream_lock:
                self._write_sse(
                    "error",
                    {
                        "type": "error",
                        "error": {
                            "type": error_type,
                            "message": message or f"local model backend returned HTTP {status}",
                        },
                    },
                )
        except BaseException:
            pass
        self.close_connection = True

    def _send(self, status: int, payload: object, content_type: str = "application/json") -> None:
        self._stop_keepalive()
        if getattr(self, "_stream_started", False):
            self._send_stream_error(status, payload)
            return
        if isinstance(payload, bytes):
            body = payload
        elif content_type == "application/json":
            body = _json_bytes(payload)
        else:
            body = str(payload).encode()
        self.send_response(status)
        if status in (429, 503, 529):
            self.send_header("Retry-After", "15")
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if status >= 400:
            # An error can be sent before the request body was read (or while
            # reading it failed). On a keep-alive connection the unread body
            # would be parsed as the next request line, which is what produced
            # the "Request-URI Too Long" / BrokenPipe tracebacks in the log.
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        self.wfile.write(body)

    def _read_request_body(self) -> bytes:
        """Read both Content-Length and Node/undici-style chunked bodies."""
        transfer_encoding = self.headers.get("Transfer-Encoding", "").lower()
        if "chunked" in transfer_encoding:
            chunks: list[bytes] = []
            total = 0
            while True:
                size_line = self.rfile.readline()
                if not size_line:
                    raise ValueError("incomplete chunked request body")
                size_text = size_line.split(b";", 1)[0].strip()
                try:
                    size = int(size_text, 16)
                except ValueError as exc:
                    raise ValueError("invalid chunked request size") from exc
                if size == 0:
                    while True:
                        trailer = self.rfile.readline()
                        if trailer in {b"", b"\r\n", b"\n"}:
                            return b"".join(chunks)
                if total + size > 25 * 1024 * 1024:
                    raise ValueError("request body is too large")
                chunk = self.rfile.read(size)
                if len(chunk) != size or self.rfile.read(2) != b"\r\n":
                    raise ValueError("incomplete chunked request body")
                chunks.append(chunk)
                total += size

        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 25 * 1024 * 1024:
            raise ValueError("invalid request body length")
        body = self.rfile.read(length)
        if len(body) != length:
            raise ValueError("incomplete request body")
        return body

    def _start_stream(self) -> None:
        """Start an SSE response whose body ends when this connection closes.

        Idempotent: the keepalive pinger may already have opened the stream
        while the model was still prefilling.
        """
        with self._stream_lock:
            if self._stream_started:
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.flush()
            # Stream writes go directly to the socket below. Non-blocking mode
            # lets a session cancellation interrupt a client that stopped
            # reading without closing its HTTP connection.
            self.connection.setblocking(False)
            self.close_connection = True
            self._stream_started = True

    def _write_stream_bytes(self, data: bytes) -> None:
        """Write stream bytes while remaining responsive to cancellation.

        Holds the stream lock for the whole frame: since the keepalive pinger
        may write while a relay is waiting for upstream bytes, two threads can
        be inside this method at once and an unlocked write would interleave a
        ``ping`` frame into the middle of a ``content_block_delta``. The lock is
        re-entrant, so the pinger's own ``_start_stream``/``_write_sse`` calls
        (which already hold it) keep working.
        """
        with self._stream_lock:
            self._write_stream_bytes_locked(data)

    def _write_stream_bytes_locked(self, data: bytes) -> None:
        """Body of :meth:`_write_stream_bytes`; caller holds ``_stream_lock``."""
        remaining = memoryview(data)
        while remaining:
            if self._client_disconnected():
                raise ConnectionResetError("client disconnected during streamed response")
            _, writable, _ = select.select([], [self.connection], [], 0.25)
            if not writable:
                continue
            try:
                sent = self.connection.send(remaining)
            except BlockingIOError:
                continue
            if sent <= 0:
                raise ConnectionResetError("client closed during streamed response")
            remaining = remaining[sent:]

    def _write_sse(self, event: str, payload: object) -> None:
        frame = (
            f"event: {event}\n".encode()
            + b"data: "
            + _json_bytes(payload)
            + b"\n\n"
        )
        self._write_stream_bytes(frame)

    def _relay_anthropic_stream(self, response: object) -> None:
        """Relay an Anthropic SSE stream without buffering the whole turn."""
        self._start_stream()
        first = True
        for chunk in self._iter_upstream(response):
            if first:
                # Upstream headers are NOT activity: a local model sends them
                # immediately and then prefills for minutes. Only real bytes
                # mean the silence is over, so the pinger keeps going until now.
                self._signal_keepalive_stop()
                first = False
            self._write_stream_bytes(chunk)

    def _client_disconnected(self) -> bool:
        """Whether Claude Code closed the downstream socket.

        A local model can spend a minute in prefill before its first SSE byte.
        Reading upstream synchronously in this thread would leave the upstream
        request alive that whole time after the user pressed Stop, because no
        downstream write occurs to reveal the broken pipe.
        """
        cancel_event = getattr(self, "_local_cancel_event", None)
        if cancel_event is not None and cancel_event.is_set():
            return True
        preempt_event = getattr(self, "_background_preempt_event", None)
        if preempt_event is not None and preempt_event.is_set():
            return True
        try:
            readable, _, _ = select.select([self.connection], [], [], 0)
            if not readable:
                return False
            return self.connection.recv(1, socket.MSG_PEEK) == b""
        except (OSError, ValueError):
            return True

    def _iter_upstream(self, response: object):
        """Yield upstream bytes while noticing a downstream Stop during prefill."""
        chunks: queue.Queue[tuple[str, object]] = queue.Queue(maxsize=128)
        stop = threading.Event()

        def emit(item: tuple[str, object]) -> bool:
            while not stop.is_set():
                try:
                    chunks.put(item, timeout=0.1)
                    return True
                except queue.Full:
                    continue
            return False

        def pump() -> None:
            try:
                while True:
                    chunk = response.read(16 * 1024)
                    if not chunk:
                        emit(("end", None))
                        return
                    if not emit(("data", chunk)):
                        return
            except BaseException as exc:  # relayed to the request thread
                emit(("error", exc))

        reader = threading.Thread(
            target=pump,
            name="model-router-upstream",
            daemon=True,
        )
        reader.start()
        try:
            while True:
                try:
                    kind, value = chunks.get(timeout=0.25)
                except queue.Empty:
                    if self._client_disconnected():
                        raise ConnectionResetError("client disconnected during upstream prefill")
                    continue
                if self._client_disconnected():
                    raise ConnectionResetError("client cancelled during upstream prefill")
                if kind == "end":
                    return
                if kind == "error":
                    raise value
                yield value
        finally:
            stop.set()
            response.close()
            reader.join(timeout=1.0)

    def _iter_upstream_lines(self, response: object):
        """Line-oriented twin of :meth:`_iter_upstream` for OpenAI SSE."""
        chunks: queue.Queue[tuple[str, object]] = queue.Queue(maxsize=128)
        stop = threading.Event()

        def emit(item: tuple[str, object]) -> bool:
            while not stop.is_set():
                try:
                    chunks.put(item, timeout=0.1)
                    return True
                except queue.Full:
                    continue
            return False

        def pump() -> None:
            try:
                while True:
                    line = response.readline()
                    if not line:
                        emit(("end", None))
                        return
                    if not emit(("data", line)):
                        return
            except BaseException as exc:  # relayed to the request thread
                emit(("error", exc))

        reader = threading.Thread(
            target=pump,
            name="model-router-upstream-lines",
            daemon=True,
        )
        reader.start()
        try:
            while True:
                try:
                    kind, value = chunks.get(timeout=0.25)
                except queue.Empty:
                    if self._client_disconnected():
                        raise ConnectionResetError("client disconnected during upstream prefill")
                    continue
                if self._client_disconnected():
                    raise ConnectionResetError("client cancelled during upstream prefill")
                if kind == "end":
                    return
                if kind == "error":
                    raise value
                yield value
        finally:
            stop.set()
            response.close()
            reader.join(timeout=1.0)

    def _open_http_response(
        self,
        connection: http.client.HTTPConnection,
        path: str,
        body: bytes,
        headers: dict[str, str],
        on_connected=None,
    ):
        """Open a loopback provider response without blocking Stop on prefill.

        oMLX and LM Studio may withhold response headers until the model emits
        its first token. Running request/getresponse in a reader thread lets
        this handler notice the closed ACP connection and shut the provider
        socket before that first token.
        """
        opened: queue.Queue[tuple[str, object]] = queue.Queue(maxsize=1)
        stop = threading.Event()

        def emit(item: tuple[str, object]) -> bool:
            while not stop.is_set():
                try:
                    opened.put(item, timeout=0.1)
                    return True
                except queue.Full:
                    continue
            return False

        def request_and_open() -> None:
            try:
                connection.request("POST", path, body=body, headers=headers)
                if on_connected is not None and connection.sock is not None:
                    on_connected(connection.sock)
                emit(("response", connection.getresponse()))
            except BaseException as exc:  # relayed to the request thread
                emit(("error", exc))

        reader = threading.Thread(
            target=request_and_open,
            name="model-router-upstream-open",
            daemon=True,
        )
        reader.start()
        start_t = time.time()
        last_log = start_t
        try:
            while True:
                try:
                    kind, value = opened.get(timeout=0.25)
                except queue.Empty:
                    now = time.time()
                    if now - last_log >= 10.0:
                        last_log = now
                        print(
                            f"model-router: waiting for upstream model response/load... elapsed={round(now - start_t, 1)}s",
                            file=sys.stderr,
                            flush=True,
                        )
                    if self._client_disconnected():
                        sock = getattr(connection, "sock", None)
                        if sock is not None:
                            try:
                                sock.shutdown(socket.SHUT_RDWR)
                            except OSError:
                                pass
                        connection.close()
                        raise ConnectionResetError("client disconnected before provider headers")
                    continue
                if kind == "error":
                    raise value
                return value
        finally:
            stop.set()
            reader.join(timeout=1.0)

    def _relay_openai_stream(self, response: object, requested_model: str) -> None:
        """Translate an OpenAI SSE stream into Anthropic Messages SSE events.

        Tool calls are forwarded as Anthropic ``tool_use`` content blocks. Text
        and provider reasoning are forwarded as separate Anthropic content
        blocks so Claude Code can preserve and display reasoning turns.
        """
        self._start_stream()
        message_id = f"msg_router_{os.getpid()}_{threading.get_ident()}"
        self._write_sse(
            "message_start",
            {
                "type": "message_start",
                "message": {
                    "id": message_id,
                    "type": "message",
                    "role": "assistant",
                    "model": requested_model,
                    "content": [],
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": {"input_tokens": 0, "output_tokens": 0},
                },
            },
        )

        block_index = -1
        open_block: str | None = None
        tool_blocks: dict[int, int] = {}
        tool_ids: dict[int, str] = {}
        finish_reason = "stop"
        output_tokens = 0
        input_tokens = 0
        last_usage: dict | None = None
        text_chars = 0
        reasoning_chars = 0
        tool_call_deltas = 0

        def close_block() -> None:
            nonlocal open_block
            if open_block is None:
                return
            if open_block == "thinking":
                self._write_sse(
                    "content_block_delta",
                    {
                        "type": "content_block_delta",
                        "index": block_index,
                        "delta": {"type": "signature_delta", "signature": ""},
                    },
                )
            self._write_sse("content_block_stop", {"type": "content_block_stop", "index": block_index})
            open_block = None

        def start_thinking_block() -> None:
            nonlocal block_index, open_block
            if open_block == "thinking":
                return
            close_block()
            block_index += 1
            open_block = "thinking"
            self._write_sse(
                "content_block_start",
                {
                    "type": "content_block_start",
                    "index": block_index,
                    "content_block": {
                        "type": "thinking",
                        "thinking": "",
                        "signature": "",
                    },
                },
            )

        def start_text_block() -> None:
            nonlocal block_index, open_block
            if open_block == "text":
                return
            close_block()
            block_index += 1
            open_block = "text"
            self._write_sse(
                "content_block_start",
                {
                    "type": "content_block_start",
                    "index": block_index,
                    "content_block": {"type": "text", "text": ""},
                },
            )

        first_line = True
        for raw_line in self._iter_upstream_lines(response):
            if first_line:
                # Same rule as the Anthropic relay: headers are not activity.
                self._signal_keepalive_stop()
                first_line = False
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                event = json.loads(data)
            except json.JSONDecodeError:
                continue
            if not isinstance(event, dict):
                continue

            if event.get("error"):
                _, failure = _anthropic_error(_openai_stream_error_status(event), _json_bytes(event))
                self._write_sse("error", failure)
                self.close_connection = True
                return

            usage = event.get("usage")
            if isinstance(usage, dict):
                last_usage = usage
                input_tokens = int(usage.get("prompt_tokens") or input_tokens or 0)
                output_tokens = int(usage.get("completion_tokens") or output_tokens or 0)

            choices = event.get("choices")
            if not isinstance(choices, list) or not choices:
                continue
            choice = choices[0] if isinstance(choices[0], dict) else {}
            if choice.get("finish_reason") == "error":
                _, failure = _anthropic_error(502, _json_bytes({"error": {"message": "Local model stream failed."}}))
                self._write_sse("error", failure)
                self.close_connection = True
                return
            finish_reason = choice.get("finish_reason") or finish_reason
            delta = choice.get("delta") if isinstance(choice.get("delta"), dict) else {}

            reasoning = delta.get("reasoning_content") or delta.get("reasoning")
            if isinstance(reasoning, str) and reasoning:
                reasoning_chars += len(reasoning)
                start_thinking_block()
                self._write_sse(
                    "content_block_delta",
                    {
                        "type": "content_block_delta",
                        "index": block_index,
                        "delta": {"type": "thinking_delta", "thinking": reasoning},
                    },
                )

            text = delta.get("content")
            if isinstance(text, str) and text:
                text_chars += len(text)
                start_text_block()
                self._write_sse(
                    "content_block_delta",
                    {
                        "type": "content_block_delta",
                        "index": block_index,
                        "delta": {"type": "text_delta", "text": text},
                    },
                )

            tool_calls = delta.get("tool_calls")
            if not isinstance(tool_calls, list):
                continue
            for tool_call in tool_calls:
                if not isinstance(tool_call, dict):
                    continue
                tool_key = int(tool_call.get("index") or 0)
                call_id = tool_call.get("id")
                if isinstance(call_id, str) and call_id:
                    # Some local servers omit ``index`` (or repeat 0) for parallel
                    # calls; a new id is a new call, never more arguments for the old.
                    known = tool_ids.get(tool_key)
                    if known is not None and known != call_id:
                        tool_key = max(tool_ids) + 1
                    tool_ids[tool_key] = call_id
                function = (
                    tool_call.get("function")
                    if isinstance(tool_call.get("function"), dict)
                    else {}
                )
                if tool_key not in tool_blocks:
                    close_block()
                    block_index += 1
                    open_block = "tool"
                    tool_blocks[tool_key] = block_index
                    self._write_sse(
                        "content_block_start",
                        {
                            "type": "content_block_start",
                            "index": block_index,
                            "content_block": {
                                "type": "tool_use",
                                "id": tool_call.get("id") or f"toolu_{tool_key}",
                                "name": function.get("name") or "",
                                "input": {},
                            },
                        },
                    )
                tool_call_deltas += 1
                arguments = function.get("arguments")
                if isinstance(arguments, str) and arguments:
                    self._write_sse(
                        "content_block_delta",
                        {
                            "type": "content_block_delta",
                            "index": tool_blocks[tool_key],
                            "delta": {"type": "input_json_delta", "partial_json": arguments},
                        },
                    )

        if block_index == -1:
            # An empty upstream reply must still be a well-formed message.
            start_text_block()
        close_block()
        stop_reason = {
            "stop": "end_turn",
            "length": "max_tokens",
            "tool_calls": "tool_use",
        }.get(finish_reason, "end_turn")
        if tool_blocks and stop_reason == "end_turn":
            stop_reason = "tool_use"
        self._write_sse(
            "message_delta",
            {
                "type": "message_delta",
                "delta": {"stop_reason": stop_reason, "stop_sequence": None},
                "usage": (
                    _anthropic_usage(last_usage)
                    if last_usage is not None
                    else {"input_tokens": input_tokens, "output_tokens": output_tokens}
                ),
            },
        )
        self._write_sse("message_stop", {"type": "message_stop"})
        if requested_model == "claude-qwen3.8-flash-next-local":
            print(
                "model-router: flash stream summary "
                f"text_chars={text_chars} reasoning_chars={reasoning_chars} "
                f"tool_call_deltas={tool_call_deltas} "
                f"finish_reason={finish_reason}",
                file=sys.stderr,
                flush=True,
            )

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in {"/", "/health", "/healthz"}:
            self._send(
                200,
                {
                    "status": "ok",
                    "router": "model-router",
                    "openrouter_key_configured": bool(
                        os.environ.get("OPENROUTER_API_KEY", "").strip()
                    ),
                    "lmstudio_key_configured": bool(os.environ.get("LMSTUDIO_API_KEY", "").strip()),
                    "deepseek_routing": DEEPSEEK_ROUTING,
                    "deepseek_key_configured": bool(os.environ.get("DEEPSEEK_API_KEY", "").strip()),
                    "lmstudio_endpoint": "http://127.0.0.1:1234",
                    "local_models_endpoint": "http://127.0.0.1:8199",
                    "local_reasoning_default": LOCAL_MODELS_REASONING_DEFAULT,
                    "lmstudio_background_model": LMSTUDIO_BACKGROUND_MODEL,
                    "request_priority": _request_priority_snapshot(),
                    "model_memory": _local_memory_snapshot(),
                },
            )
            return
        if path in {"/v1/models", "/models"}:
            data = []
            for model_id, item in MODELS.items():
                if item.get("advertise") is False:
                    continue
                if item["provider"] == "deepseek":
                    direct = DEEPSEEK_ROUTING == "direct"
                    display = (
                        ("DeepSeek Direct" if direct else "OpenRouter")
                        + " · "
                        + item["display_name"]
                    )
                    owned_by = "deepseek" if direct else "openrouter"
                else:
                    display = item["display_name"]
                    owned_by = item["provider"]
                data.append(
                    {
                        "id": model_id,
                        "object": "model",
                        "owned_by": owned_by,
                        "display_name": display,
                        "context_length": item["context_length"],
                        "max_context_length": item["context_length"],
                        "max_output_tokens": item["max_output_tokens"],
                    }
                )
            routed_targets = {item.get("target") for item in MODELS.values()}
            for key, item in _lmstudio_catalog().items():
                if key in MODELS or key in routed_targets:
                    continue
                context = int(item.get("max_context_length") or 32768)
                data.append(
                    {
                        "id": "lmstudio/%s" % key,
                        "object": "model",
                        "owned_by": "lmstudio",
                        "display_name": "LM Studio · %s" % (item.get("display_name") or key),
                        "context_length": context,
                        "max_context_length": context,
                        "max_output_tokens": 8192,
                        "discovered": True,
                    }
                )
            self._send(200, {"object": "list", "data": data})
            return
        self._send(404, {"type": "error", "error": {"type": "not_found", "message": "Not found"}})

    def do_POST(self) -> None:
        self._local_cancel_event = None
        self._background_preempt_event = None
        path = self.path.split("?", 1)[0]
        if path == "/__kirocrew/cancel":
            try:
                request = json.loads(self._read_request_body())
            except (ValueError, UnicodeError):
                self._send(
                    400,
                    {"type": "error", "error": {"type": "invalid_request_error"}},
                )
                return
            token = request.get("token") if isinstance(request, dict) else None
            if not isinstance(token, str) or not token or len(token) > 512:
                self._send(
                    400,
                    {"type": "error", "error": {"type": "invalid_request_error"}},
                )
                return
            cancelled = _cancel_local_requests(token)
            upstream_cancelled = _cancel_local_supervisor(token)
            print(
                "model-router: cancel requested "
                f"matched={cancelled} upstream={upstream_cancelled}",
                file=sys.stderr,
                flush=True,
            )
            self._send(
                200,
                {
                    "ok": True,
                    "cancelled": cancelled,
                    "upstream_cancelled": upstream_cancelled,
                },
            )
            return
        if path != "/v1/messages":
            self._send(
                404, {"type": "error", "error": {"type": "not_found", "message": "Not found"}}
            )
            return
        try:
            payload = json.loads(self._read_request_body())
            requested = _strip_context_suffix(str(payload.get("model", "")))
            route = MODELS.get(requested)
            if route is None:
                route = _dynamic_route(requested)
            if route is None:
                self._send(
                    400,
                    {
                        "type": "error",
                        "error": {
                            "type": "invalid_request_error",
                            "message": (
                                f"Model '{requested}' is not available. "
                                "A model downloaded in LM Studio resolves as "
                                f"'lmstudio/<key>' (or its bare key); check GET /v1/models."
                            ),
                        },
                    },
                )
                return
            # Edit/rewrite traffic takes the ngram speculator variant (same
            # weights, deterministic edits); explicitly pinned routes are never
            # remapped. See _ngram_edit_route().
            task_class = self.headers.get(TASK_CLASS_HEADER, "").strip().lower()
            ngram_route = _ngram_edit_route(requested, route, task_class)
            if ngram_route is not None:
                route = ngram_route

            if route["provider"] == "deepseek":
                provider = DEEPSEEK_ROUTING  # "direct" or "openrouter"
                target_id = route["targets"][provider]
            else:
                provider = route["provider"]  # "openrouter" or "lmstudio"
                target_id = route["target"]
            payload["model"] = target_id
            if provider in {"lmstudio", "local"}:
                _prepare_local_payload(payload, route)
            if payload.get("max_tokens") is not None:
                requested_output = int(payload["max_tokens"])
                payload["max_tokens"] = min(
                    max(1, requested_output),
                    int(route["max_output_tokens"]),
                )

            if provider == "openrouter" and target_id.startswith("z-ai/glm"):
                # GLM requires reasoning on OpenRouter. Claude Code may
                # explicitly disable thinking for low-effort turns, so add a
                # bounded provider-compatible budget only for this route.
                thinking = payload.get("thinking")
                if not isinstance(thinking, dict) or thinking.get("type") == "disabled":
                    requested_tokens = int(payload.get("max_tokens", 4_096) or 4_096)
                    budget_tokens = min(8_192, max(1_024, requested_tokens // 4))
                    payload["max_tokens"] = max(requested_tokens, budget_tokens + 256)
                    payload["thinking"] = {"type": "enabled", "budget_tokens": budget_tokens}

            headers = {
                "Content-Type": "application/json",
                "anthropic-version": self.headers.get("anthropic-version", "2023-06-01"),
            }
            cancel_header = self.headers.get("X-KiroCrew-Cancel-Token", "").strip()
            if provider == "local" and cancel_header:
                headers["X-KiroCrew-Cancel-Token"] = cancel_header
            wants_stream = bool(payload.get("stream"))
            if wants_stream:
                headers["Accept"] = "text/event-stream"
            if provider == "openrouter":
                api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
                if not api_key:
                    raise RuntimeError("OPENROUTER_API_KEY is not available to the gateway")
                headers["Authorization"] = f"Bearer {api_key}"
                body = _json_bytes(payload)
                target = OPENROUTER_MESSAGES
            elif provider == "direct":  # DeepSeek via api.deepseek.com
                api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
                if not api_key:
                    raise RuntimeError("DEEPSEEK_API_KEY is not available to the gateway")
                headers["Authorization"] = f"Bearer {api_key}"
                body = _json_bytes(_anthropic_to_openai(payload, stream=wants_stream))
                target = DEEPSEEK_CHAT
            elif provider == "local":
                headers["Authorization"] = "Bearer local"
                body = _json_bytes(_anthropic_to_openai(payload, stream=wants_stream))
                target = LOCAL_MODELS_CHAT
            else:  # lmstudio
                headers.update(_lmstudio_headers())
                if "x-api-key" not in headers:
                    headers["x-api-key"] = "lmstudio"
                if route.get("openai_compatible") is True:
                    outbound = _anthropic_to_openai(payload, stream=wants_stream)
                    roles = [str(message.get("role") or "") for message in outbound.get("messages") or []]
                    print(
                        "model-router: flash request shape "
                        f"messages={len(roles)} roles={','.join(roles)} "
                        f"system_index={roles.index('system') if 'system' in roles else -1} "
                        f"tools={len(outbound.get('tools') or [])} "
                        f"max_tokens={outbound.get('max_tokens')} stream={wants_stream}",
                        file=sys.stderr,
                        flush=True,
                    )
                    body = _json_bytes(outbound)
                else:
                    body = _json_bytes(payload)
                target = LMSTUDIO_MESSAGES

            timeout = int(
                route.get("request_timeout_seconds")
                or (LONG_LOCAL_TIMEOUT if provider == "local" else 180)
            )
            response = None
            connection = None
            cancel_token = self.headers.get("X-KiroCrew-Cancel-Token", "").strip()
            is_background = task_class == BACKGROUND_TASK_CLASS
            try:
                if wants_stream and provider in {"lmstudio", "local"}:
                    self._start_keepalive()
                cancel_lease = (
                    _local_cancel_lease(cancel_token)
                    if provider in {"lmstudio", "local"}
                    else nullcontext(None)
                )
                with cancel_lease as local_cancel:
                    cancel_event = getattr(local_cancel, "event", None)
                    lease = _lmstudio_model_request(
                        target_id,
                        int(route["context_length"]),
                        release_local_models=route.get("release_local_models") is True,
                        load_timeout_seconds=int(
                            route.get("load_timeout_seconds") or 180
                        ),
                        cancel_event=cancel_event,
                    ) if provider == "lmstudio" else nullcontext()
                    local_memory = (
                        _local_model_memory_request(cancel_event=cancel_event)
                        if provider == "local"
                        else nullcontext()
                    )
                    with (
                        _request_priority(is_background) as preempt_event,
                        lease,
                        local_memory,
                    ):
                        self._background_preempt_event = preempt_event
                        self._local_cancel_event = cancel_event
                        if provider in {"lmstudio", "local"}:
                            # Ask upstream to close after this response. The
                            # supervisor counts open provider sockets as active
                            # requests, so a pooled socket keeps an exclusive
                            # model "busy" forever and blocks every switch.
                            headers = {**headers, "Connection": "close"}
                            connection = http.client.HTTPConnection(
                                "127.0.0.1",
                                1234 if provider == "lmstudio" else 8199,
                                timeout=timeout,
                            )
                            response = self._open_http_response(
                                connection,
                            (
                                "/v1/chat/completions"
                                if provider == "local" or route.get("openai_compatible") is True
                                else "/v1/messages"
                            ),
                                body,
                                headers,
                                on_connected=(
                                    local_cancel.attach if local_cancel is not None else None
                                ),
                            )
                        else:
                            request = Request(target, data=body, headers=headers, method="POST")
                            response = urlopen(request, timeout=timeout)
                        content_type = response.headers.get("Content-Type", "application/json")
                        is_sse = "text/event-stream" in content_type.lower()
                        if is_sse and wants_stream:
                            # Headers are not bytes: keep the pinger alive and
                            # let the relay stop it when upstream actually
                            # speaks. Stopping here was the bug — a local model
                            # sends 200 + text/event-stream immediately and then
                            # prefills for minutes, so the pinger died exactly
                            # when it was needed.
                            if (
                                provider in {"local", "direct"}
                                or route.get("openai_compatible") is True
                            ):
                                self._relay_openai_stream(response, requested)
                            else:
                                self._relay_anthropic_stream(response)
                            return
                        response_body = response.read()
                        upstream_status = int(getattr(response, "status", 200) or 200)
                        if (
                            route["provider"] == "deepseek" and provider == "direct"
                        ) or provider == "local" or route.get("openai_compatible") is True:
                            if upstream_status >= 400:
                                status, converted = _anthropic_error(
                                    upstream_status, response_body
                                )
                                print(
                                    "model-router: upstream error "
                                    f"provider={provider} model={target_id} "
                                    f"status={upstream_status} -> {status}",
                                    file=sys.stderr,
                                    flush=True,
                                )
                            else:
                                status, converted = _openai_to_anthropic(
                                    response_body, requested
                                )
                            self._send(status, converted)
                        else:
                            self._send(response.status, response_body, content_type.split("; ", 1)[0])
            finally:
                self._stop_keepalive()
                if response is not None:
                    response.close()
                if connection is not None:
                    connection.close()
        except (BrokenPipeError, ConnectionResetError):
            # The client cancelled or disconnected. Leaving the urlopen context
            # closes the upstream socket, which is what tells LM Studio/oMLX to
            # stop producing tokens instead of continuing an abandoned request.
            return
        except HTTPError as exc:
            error_body = exc.read()
            self._send(
                exc.code,
                error_body,
                exc.headers.get("Content-Type", "application/json").split("; ", 1)[0],
            )
        except (URLError, TimeoutError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
            self._send(
                502,
                {"type": "error", "error": {"type": "gateway_error", "message": str(exc)}},
            )


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), RouterHandler).serve_forever()
