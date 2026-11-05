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
    "LOCAL_MODELS_REASONING_DEFAULT", "auto"
).strip().lower()
if LOCAL_MODELS_REASONING_DEFAULT not in {"auto", "high", "off"}:
    LOCAL_MODELS_REASONING_DEFAULT = "auto"

MODELS = {
    "claude-deepseek-v4-pro": {
        "provider": "deepseek",
        "targets": {"direct": "deepseek-v4-pro", "openrouter": "deepseek/deepseek-v4-pro"},
        "display_name": "DeepSeek V4 Pro",
        "context_length": 1_048_576,
        "max_output_tokens": 384_000,
    },
    "claude-deepseek-v4-flash": {
        "provider": "deepseek",
        "targets": {"direct": "deepseek-flash", "openrouter": "deepseek/deepseek-v4-flash"},
        "display_name": "DeepSeek V4 Flash",
        "context_length": 1_048_576,
        "max_output_tokens": 393_216,
    },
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
    "claude-gemma-4-12b-local": {
        "provider": "lmstudio",
        "target": "google/gemma-4-12b",
        "display_name": "LM Studio · Gemma 4 12B",
        "context_length": 262_144,
        "max_output_tokens": 32_000,
        "reasoning": {"kind": "toggle"},
    },
    "claude-lfm2.5-2.6b-local": {
        "provider": "lmstudio",
        "target": "lfm2.5-2.6b",
        "display_name": "LM Studio · LFM 2.5 2.6B",
        "context_length": 131_072,
        "max_output_tokens": 32_000,
        # LM Studio's streamed Anthropic adapter mis-handles explicit
        # tool_choice for these models; tool descriptions still steer calls.
        "omit_tool_choice": True,
    },
    "claude-lfm2.5-24b-a2b-local": {
        "provider": "lmstudio",
        "target": "lfm2.5-24b-a2b-mlx",
        "display_name": "LM Studio · LFM 2.5 24B A2B",
        "context_length": 131_072,
        "max_output_tokens": 32_000,
        "omit_tool_choice": True,
    },
    "claude-qwen3.8-flash-next-local": {
        "provider": "lmstudio",
        "target": "qwen3.8-flash-next-ud@q3_k_xl",
        "display_name": "LM Studio · Qwen3.8 Flash Next",
        "context_length": 262_144,
        "max_output_tokens": 32_768,
        "reasoning": {"kind": "toggle"},
        "preserve_thinking": True,
        # The 91 GB checkpoint cannot coexist with the resident oMLX weights.
        # Refuse while a local-model request is active; otherwise release those
        # owners before LM Studio begins its longer cold load.
        "release_local_models": True,
        "load_timeout_seconds": 900,
        "request_timeout_seconds": 1_200,
        # LM Studio's native Anthropic adapter can place a late system block
        # after assistant/tool history. Flash Next's Jinja template rejects that
        # shape. Route through LM Studio's OpenAI endpoint instead so the normal
        # Anthropic-to-OpenAI conversion keeps system first.
        "openai_compatible": True,
    },
    "claude-local-nemotron-bolt": {
        "provider": "local",
        "target": "nemotron-3.5-bolt-74b-a9b",
        "display_name": "Local Models · Nemotron 3.5 Bolt 74B",
        "context_length": 262_144,
        "max_output_tokens": 32_000,
        "reasoning": {"kind": "toggle"},
    },
    "claude-local-nemotron-lightning": {
        "provider": "local",
        "target": "nemotron-3.5-lightning-30b-a3b-mtp",
        "display_name": "Local Models · Nemotron 3.5 Lightning 30B",
        "context_length": 1_048_576,
        "max_output_tokens": 131_072,
        "reasoning": {"kind": "toggle"},
    },
    "claude-local-solstice": {
        "provider": "local",
        "target": "qwen3.8-27b-solstice-oq4e",
        "display_name": "Local Models · Qwen 3.8 Solstice 27B Q4",
        "context_length": 1_048_576,
        "max_output_tokens": 32_000,
        # Solstice's own ladder: high maps to its L7 first-principles mode.
        "reasoning": {"kind": "levels", "high": "7"},
    },
    "claude-local-solstice-q6": {
        "provider": "local",
        "target": "qwen3.8-27b-solstice-oq6e",
        "display_name": "Local Models · Qwen 3.8 Solstice 27B Q6",
        "context_length": 1_048_576,
        "max_output_tokens": 32_000,
        # Solstice's own ladder: high maps to its L7 first-principles mode.
        "reasoning": {"kind": "levels", "high": "7"},
    },
    "claude-local-qwen36": {
        "provider": "local",
        "target": "qwen3.6-35b-a3b-oq4e-mtp",
        "display_name": "Local Models · Qwen 3.6 35B A3B oQ4e MTP",
        "context_length": 262_144,
        "max_output_tokens": 32_768,
        "reasoning": {"kind": "toggle"},
        "preserve_thinking": True,
    },
    "claude-local-occamy": {
        "provider": "local",
        "target": "occamy-1.0-oq6e-mtp",
        "display_name": "Local Models · Occamy 1.0 35B A3B oQ6e MTP",
        "context_length": 262_144,
        "max_output_tokens": 32_768,
        "reasoning": {"kind": "toggle"},
        "preserve_thinking": True,
    },
    "claude-local-bonsai": {
        "provider": "local",
        "target": "mtplx-bonsai-2-27b-optimized-speed",
        "display_name": "Local Models · Ternary Bonsai 2 27B",
        "context_length": 262_144,
        "max_output_tokens": 32_000,
        # Bonsai exposes low/medium/xhigh; xhigh is its closest level to high.
        "reasoning": {"kind": "levels", "high": "xhigh"},
    },
}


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
    request = Request(
        LMSTUDIO_MODELS_API,
        headers=_lmstudio_headers(),
        method="GET",
    )
    try:
        with urlopen(request, timeout=3) as response:
            data = json.loads(response.read())
    except (HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError):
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
            messages.append({"role": role, "content": content})
            continue
        if not isinstance(content, list):
            messages.append({"role": role, "content": ""})
            continue

        text_parts: list[str] = []
        reasoning_parts: list[str] = []
        tool_calls: list[dict] = []
        for block in content:
            if not isinstance(block, dict):
                continue
            btype = block.get("type")
            if btype == "text":
                text_parts.append(block.get("text", ""))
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

        if tool_calls:
            assistant_message = {
                "role": "assistant",
                "content": "".join(text_parts) or None,
                "tool_calls": tool_calls,
            }
            if reasoning_parts:
                assistant_message["reasoning_content"] = "".join(reasoning_parts)
            messages.append(assistant_message)
        elif text_parts:
            assistant_message = {"role": role, "content": "".join(text_parts)}
            if reasoning_parts:
                assistant_message["reasoning_content"] = "".join(reasoning_parts)
            messages.append(assistant_message)

    if system_parts:
        messages.insert(0, {"role": "system", "content": "\n\n".join(system_parts)})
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
        out["tools"] = [
            {
                "type": "function",
                "function": {
                    "name": t.get("name", ""),
                    "description": t.get("description") or "",
                    "parameters": t.get("input_schema") or {"type": "object", "properties": {}},
                },
            }
            for t in tools
        ]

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
    if LOCAL_MODELS_REASONING_DEFAULT == "off" or not isinstance(reasoning, dict):
        payload["thinking"] = {"type": "disabled"}
        return

    requested_output = int(payload.get("max_tokens") or 4_096)
    if LOCAL_MODELS_REASONING_DEFAULT == "high":
        budget_tokens = min(8_192, max(2_048, requested_output // 2))
    else:
        budget_tokens = min(2_048, max(1_024, requested_output // 2))
    payload["thinking"] = {"type": "enabled", "budget_tokens": budget_tokens}
    payload["max_tokens"] = max(requested_output, budget_tokens + 256)
    if LOCAL_MODELS_REASONING_DEFAULT == "high" and reasoning.get("kind") == "levels":
        effort = reasoning.get("high")
        if isinstance(effort, str) and effort:
            payload["output_config"] = {"effort": effort}


def _openai_to_anthropic(body: bytes, requested_model: str) -> tuple[int, dict]:
    """Convert a non-streaming OpenAI chat completion to an Anthropic Messages response."""
    data = json.loads(body)
    choices = data.get("choices") or [{}]
    choice = choices[0] if choices else {}
    message = choice.get("message") or {}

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
        "usage": {
            "input_tokens": usage.get("prompt_tokens", 0),
            "output_tokens": usage.get("completion_tokens", 0),
        },
    }


class RouterHandler(BaseHTTPRequestHandler):
    def handle_one_request(self) -> None:
        """Close quietly when a client resets before sending a request line."""
        try:
            super().handle_one_request()
        except ConnectionResetError:
            self.close_connection = True

    protocol_version = "HTTP/1.1"

    def log_message(self, _format: str, *_args: object) -> None:
        return

    def _send(self, status: int, payload: object, content_type: str = "application/json") -> None:
        if isinstance(payload, bytes):
            body = payload
        elif content_type == "application/json":
            body = _json_bytes(payload)
        else:
            body = str(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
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
        """Start an SSE response whose body ends when this connection closes."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.flush()
        # Stream writes go directly to the socket below. Non-blocking mode lets
        # a session cancellation interrupt a client that stopped reading
        # without closing its HTTP connection.
        self.connection.setblocking(False)
        self.close_connection = True

    def _write_stream_bytes(self, data: bytes) -> None:
        """Write stream bytes while remaining responsive to cancellation."""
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
        for chunk in self._iter_upstream(response):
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
        try:
            while True:
                try:
                    kind, value = opened.get(timeout=0.25)
                except queue.Empty:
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

        for raw_line in self._iter_upstream_lines(response):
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

            usage = event.get("usage")
            if isinstance(usage, dict):
                input_tokens = int(usage.get("prompt_tokens") or input_tokens or 0)
                output_tokens = int(usage.get("completion_tokens") or output_tokens or 0)

            choices = event.get("choices")
            if not isinstance(choices, list) or not choices:
                continue
            choice = choices[0] if isinstance(choices[0], dict) else {}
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
                "usage": {"input_tokens": input_tokens, "output_tokens": output_tokens},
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
                self._send(
                    400,
                    {
                        "type": "error",
                        "error": {
                            "type": "invalid_request_error",
                            "message": f"Model '{requested}' is not available on the configured backends.",
                        },
                    },
                )
                return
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
                body = _json_bytes(_anthropic_to_openai(payload))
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
            is_background = (
                self.headers.get(TASK_CLASS_HEADER, "").strip().lower()
                == BACKGROUND_TASK_CLASS
            )
            try:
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
                            if provider == "local" or route.get("openai_compatible") is True:
                                self._relay_openai_stream(response, requested)
                            else:
                                self._relay_anthropic_stream(response)
                            return
                        response_body = response.read()
                        if (
                            route["provider"] == "deepseek" and provider == "direct"
                        ) or provider == "local" or route.get("openai_compatible") is True:
                            status, converted = _openai_to_anthropic(response_body, requested)
                            self._send(status, converted)
                        else:
                            self._send(response.status, response_body, content_type.split("; ", 1)[0])
            finally:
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
