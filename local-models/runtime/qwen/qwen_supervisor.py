#!/usr/bin/env python3
"""qwen_supervisor.py -- load-on-demand / unload-when-idle supervisor for the
local Qwen model servers.

Implements the interface contract in ``AUTONOMY-SPEC.md`` (v1). Stdlib only.
Binds 127.0.0.1 only. Reuses the existing launcher/stop scripts by shelling
out; it never rewrites engine flags.

Endpoints (all JSON):
  GET  /healthz                 -> {"ok": true, "version": 6}
  GET  /status                  -> {"ok": true, "ttl": ..., "models": {...},
                                    "policy": {...}}
  GET  /v1/models               -> OpenAI-compatible advertised model catalog
  POST /ensure {"model","wait"} -> 200 {"ok":true,...,"started":bool,"waited":f}
                                   | 404 unknown_model | 409 policy | 503 timeout
  POST /touch  {"model"}        -> {"ok": true} | 404
  POST /config/idle-ttl {"owner","seconds"}
                                -> persist an owner's idle-unload policy
  POST /stop   {"model"|"all"}  -> {"ok": true, "stopped": [...]} | 404
  POST /v1/chat/completions     -> ensure the requested model, then proxy the
                                   OpenAI-compatible request to its local server
  POST /v1/responses            -> the same lifecycle/proxy contract

Config env: QWEN_IDLE_TTL_SECONDS (600), QWEN_REAP_INTERVAL_SECONDS (30),
QWEN_SUPERVISOR_PORT (8199), QWEN_SUPERVISOR_LOG (<dir>/supervisor.log).
"""

from __future__ import annotations

import http.client
import json
import logging
import logging.handlers
import math
import os
import queue
import select
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DIR = os.path.dirname(os.path.abspath(__file__))
#: 11 queues a distinct route while active chats hold the remaining budget.
#: 10 allows two bounded shared-oMLX routes to stay resident for parallel chats.
#: 9 lets the router release one exact session lease by token, independent of
#: a stalled proxy thread.
#: 8 writes proxy streams non-blocking so a closed router releases its lease
#: promptly even when the upstream SSE stream is still producing.
#: 7 clears a resolved route-busy error when its last proxy request ends.
#: 6 also cancels a proxy request when its downstream client disconnects during
#: a long model prefill.
VERSION = 11
LOG_MAX_BYTES = 2 * 1024 * 1024
LOG_BACKUPS = 3
LOOPBACK = "127.0.0.1"


def _env_num(name: str, default: float) -> float:
    raw = os.environ.get(name, "")
    raw = raw.strip()
    if not raw:
        return float(default)
    try:
        return float(raw)
    except ValueError:
        return float(default)


IDLE_TTL = _env_num("QWEN_IDLE_TTL_SECONDS", 600)
REAP_INTERVAL = _env_num("QWEN_REAP_INTERVAL_SECONDS", 30)
OMLX_OWNER = "nemotron-3.5-bolt-74b-a9b"
TTL_CONFIG_PATH = os.environ.get("QWEN_IDLE_TTL_CONFIG") or os.path.join(DIR, "idle_ttl.json")
MAX_IDLE_TTL_SECONDS = 86_400

#: Per-model idle-TTL overrides, in seconds. ``0`` means never idle-reap the
#: model. The shared oMLX owner is kept warm because prompt-cache loss is much
#: more expensive than its resident memory.
PER_MODEL_TTL = {
    # The shared oMLX server carries an expensive prompt cache. Reaping it after
    # ten idle minutes makes the next short turn pay for a cold load and a full
    # prefill again, which feels like the model is stuck. Keep it warm unless the
    # operator explicitly unloads it.
    OMLX_OWNER: _env_num("QWEN_IDLE_TTL_OMLX_SECONDS", 3600),
}
SUPERVISOR_PORT = int(_env_num("QWEN_SUPERVISOR_PORT", 8199))
LOG_PATH = os.environ.get("QWEN_SUPERVISOR_LOG") or os.path.join(DIR, "supervisor.log")
# Bounded safety nets (not part of the contract surface).
START_MAX_SECONDS = _env_num("QWEN_START_MAX_SECONDS", 240)
#: How long the stop script may run. It bounds its OWN waits at 30s SIGTERM +
#: 60s post-SIGKILL = 90s worst case, so this must be strictly larger -- at the
#: old value of exactly 90 the supervisor killed a legitimately slow unload at
#: the boundary and reported `stop_failed`, which then refused every heavy start.
STOP_SCRIPT_TIMEOUT = _env_num("QWEN_STOP_SCRIPT_TIMEOUT_SECONDS", 200)
STOP_CONFIRM_SECONDS = _env_num("QWEN_STOP_CONFIRM_SECONDS", 45)
# A cancelled prefill releases its proxy lease after the downstream socket
# close reaches every hop. Give that teardown a short bounded window before a
# model switch treats the old route as genuinely busy.
ROUTE_EVICTION_GRACE_SECONDS = _env_num("QWEN_ROUTE_EVICTION_GRACE_SECONDS", 3)
PROBE_TIMEOUT = _env_num("QWEN_PROBE_TIMEOUT_SECONDS", 2.0)
#: Proxy requests may wait this long for active chats to release the remaining
#: route budget. The load itself gets the normal START_MAX_SECONDS window after
#: admission, so a long queued request does not consume the load timeout too.
ADMISSION_MAX_SECONDS = max(
    0.0, _env_num("QWEN_ADMISSION_MAX_SECONDS", 900)
)
ADMISSION_POLL_SECONDS = max(
    0.05, _env_num("QWEN_ADMISSION_POLL_SECONDS", 0.5)
)
MAX_RESIDENT = 2
#: Independent route weights that may remain resident in the shared oMLX
#: process. Two ordinary chat models fit this host and keep a second chat from
#: evicting or blocking an active first chat. A third route evicts one idle LRU
#: route; active routes are never interrupted.
OMLX_MAX_RESIDENT_ROUTES = max(
    1, int(_env_num("QWEN_OMLX_MAX_RESIDENT_ROUTES", 2))
)
OMLX_ROUTE_MEMORY_BUDGET_BYTES = max(
    0, int(_env_num("QWEN_OMLX_ROUTE_MEMORY_BUDGET_GB", 72) * 1_000_000_000)
)
MAX_PROXY_BODY_BYTES = 64 * 1024 * 1024

# Fixed model table (ports / launchers / stop scripts per AUTONOMY-SPEC.md).
MODEL_TABLE = {
    # One oMLX server serves Bolt + Lightning + Solstice on :8095. This entry
    # owns that server's lifecycle; the individual model ids are advertised to
    # Kiro Crew through qwen_models.py.
    "ternary-bonsai-2-27b": {
        "port": 8097,
        "launch": ["launchers/bonsai-server.sh"],
        "stop": ["launchers/bonsai-stop.sh"],
        "pidfile": "bonsai.pid",
        "stdio": "bonsai.log",
        "blocking_launch": False,
        "weight": "LIGHT",
        "weight_detail": "LIGHT(~11.4 GiB)",
    },
    "thinklite-27b-mlx-mtp": {
        "port": 8098,
        "launch": ["launchers/thinklite-mlx-server.sh"],
        "stop": ["launchers/thinklite-mlx-stop.sh"],
        "pidfile": "thinklite-mlx.pid",
        "stdio": "thinklite-mlx.log",
        "blocking_launch": False,
        "weight": "MEDIUM",
        "weight_detail": "MEDIUM(~17 GiB)",
    },
    "nemotron-3.5-bolt-74b-a9b": {
        "port": 8095,
        "launch": ["launchers/bolt-server.sh"],
        "stop": ["launchers/bolt-stop.sh"],
        "pidfile": "bolt.pid",
        "stdio": "bolt.log",
        "blocking_launch": False,
        "multi_model": True,
        "weight": "HEAVY",
        "weight_detail": "HEAVY(~30 GiB)",
    },
}


def _ttl_seconds(value: object) -> float:
    if isinstance(value, bool):
        raise ValueError("idle TTL must be a number")
    seconds = float(value)
    if not math.isfinite(seconds):
        raise ValueError("idle TTL must be finite")
    if seconds != 0 and seconds < 30:
        raise ValueError("idle TTL must be 0 (pinned) or at least 30 seconds")
    if seconds > MAX_IDLE_TTL_SECONDS:
        raise ValueError("idle TTL must be at most 86400 seconds")
    return seconds


def _apply_saved_idle_ttls() -> None:
    try:
        with open(TTL_CONFIG_PATH, "r", encoding="utf-8") as fh:
            payload = json.load(fh)
    except (OSError, ValueError, TypeError):
        return
    if not isinstance(payload, dict):
        return
    for owner, raw in payload.items():
        if owner not in MODEL_TABLE:
            continue
        try:
            PER_MODEL_TTL[owner] = _ttl_seconds(raw)
        except (TypeError, ValueError):
            continue


def _persist_idle_ttls() -> None:
    os.makedirs(os.path.dirname(TTL_CONFIG_PATH), exist_ok=True)
    temp = TTL_CONFIG_PATH + ".tmp"
    advertised_owners = {ALIASES.get(model_id, model_id) for model_id in ADVERTISED_MODELS}
    payload = {
        owner: _num(PER_MODEL_TTL.get(owner, IDLE_TTL))
        for owner in MODEL_TABLE
        if owner in advertised_owners
    }
    with open(temp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, sort_keys=True)
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(temp, TTL_CONFIG_PATH)


_apply_saved_idle_ttls()


#: The oMLX owner is the only heavy process left after the retired Flash route.
HEAVY_EXCLUSIVE = [OMLX_OWNER]

#: Heavy routes inside the shared oMLX owner. They are separate resident model
#: weights, not aliases. Keep at most OMLX_MAX_RESIDENT_ROUTES inside the
#: configured memory budget; an idle LRU route is freed before a third route
#: loads, while an active route is never interrupted.
EXCLUSIVE_ROUTES_BY_OWNER = {
    OMLX_OWNER: frozenset(
        {
            "nemotron-3.5-bolt-74b-a9b",
            "nemotron-3.5-lightning-30b-a3b-mtp",
            "solstice-27b-oQ4e",
            "solstice-27b-oQ6e",
            "qwen3.6-35b-a3b-oq4e-mtp",
            "occamy-1.0-oq6e-mtp",
        }
    )
}


#: Advertised model ids that share ONE server with an owner entry above.
#:
#: oMLX (:8095) is a multi-model server that discovers every model under
#: ``--model-dir`` and does its own LRU residency management, so Bolt,
#: Lightning and Solstice are all served by the single ``bolt-server.sh``
#: process. KiroCrew's ACP harness asks the supervisor's OpenAI-compatible proxy for the
#: ADVERTISED id, which is not the owner id, so the proxy resolves it here.
#:
#: An alias never launches anything of its own: it resolves to the owner entry
#: and only guarantees that owner server is up. Which of the owner's models is
#: actually resident is oMLX's decision (LRU), not the supervisor's.
ALIASES = {
    "nemotron-3.5-lightning-30b-a3b": "nemotron-3.5-bolt-74b-a9b",
    "nemotron-3.5-lightning-30b-a3b-mtp": "nemotron-3.5-bolt-74b-a9b",
    "solstice-27b-oQ4e": "nemotron-3.5-bolt-74b-a9b",
    "solstice-27b-oQ6e": "nemotron-3.5-bolt-74b-a9b",
    "qwen3.8-27b-solstice-oq4e": "nemotron-3.5-bolt-74b-a9b",
    "qwen3.8-27b-solstice-oq6e": "nemotron-3.5-bolt-74b-a9b",
    "qwen3.6-35b-a3b-oq4e-mtp": "nemotron-3.5-bolt-74b-a9b",
    "occamy-1.0-oq6e-mtp": "nemotron-3.5-bolt-74b-a9b",
    "mtplx-bonsai-2-27b-optimized-speed": "ternary-bonsai-2-27b",
}

#: Advertised ids whose text differs from the id their model server accepts.
#:
#: Resolving an alias chooses the right owner process, but the request body still
#: carries the client-facing id. Rewriting that field before proxying keeps the
#: aliases usable without changing the owner's own wire contract.
WIRE_IDS = {
    "nemotron-3.5-lightning-30b-a3b": "nemotron-3.5-lightning-30b-a3b-mtp",
    "qwen3.8-27b-solstice-oq4e": "solstice-27b-oQ4e",
    "qwen3.8-27b-solstice-oq6e": "solstice-27b-oQ6e",
    # mlx_vlm accepts the loaded local checkpoint path; an arbitrary
    # directory basename is treated as a Hugging Face repository id.
    "thinklite-27b-mlx-mtp": "/Users/luisbrel/Models/llm/thinklite-27b-mlx-4bit",
}

#: OpenAI-compatible catalog served by GET /v1/models. KiroCrew advertises these
#: same ids through its local-models provider; the supervisor resolves each to
#: the owner process above and calls ``ensure`` before forwarding a completion.
ADVERTISED_MODELS = {
    "nemotron-3.5-bolt-74b-a9b": {
        "context": 262144,
        "name": "Nemotron 3.5 Bolt 74B",
    },
    "nemotron-3.5-lightning-30b-a3b-mtp": {
        "context": 1048576,
        "name": "Nemotron 3.5 Lightning 30B",
    },
    "solstice-27b-oQ4e": {
        "context": 1048576,
        "name": "Qwen 3.8 Solstice 27B Q4",
    },
    "solstice-27b-oQ6e": {
        "context": 1048576,
        "name": "Qwen 3.8 Solstice 27B Q6",
    },
    "qwen3.8-27b-solstice-oq4e": {
        "context": 1048576,
        "name": "Qwen 3.8 Solstice 27B Q4",
    },
    "qwen3.8-27b-solstice-oq6e": {
        "context": 1048576,
        "name": "Qwen 3.8 Solstice 27B Q6",
    },
    "qwen3.6-35b-a3b-oq4e-mtp": {
        "context": 262144,
        "name": "Qwen 3.6 35B A3B oQ4e MTP",
    },
    "occamy-1.0-oq6e-mtp": {
        "context": 262144,
        "name": "Occamy 1.0 35B A3B oQ6e MTP",
    },
    "ternary-bonsai-2-27b": {
        "context": 262144,
        "name": "Ternary Bonsai 2 27B",
    },
    "mtplx-bonsai-2-27b-optimized-speed": {
        "context": 262144,
        "name": "Ternary Bonsai 2 27B",
    },
    "thinklite-27b-mlx-mtp": {
        "context": 65536,
        "name": "Thinklite 27B MLX 4-bit + MTP",
    },
}


# --------------------------------------------------------------------------- #
# logging
# --------------------------------------------------------------------------- #
_log = logging.getLogger("qwen_supervisor")
_log.setLevel(logging.INFO)
_log.propagate = False

_PROXY_LEASE_LOCK = threading.Lock()
_PROXY_LEASES_BY_TOKEN: dict[str, set["ProxyRequestLease"]] = {}


def _setup_logging() -> None:
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s", datefmt="%Y-%m-%dT%H:%M:%S%z")
    fh = logging.handlers.RotatingFileHandler(
        LOG_PATH, maxBytes=LOG_MAX_BYTES, backupCount=LOG_BACKUPS, encoding="utf-8"
    )
    fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    _log.addHandler(fh)
    _log.addHandler(sh)


def _logevent(event: str, model: str = "", detail: str = "", level: int = logging.INFO) -> None:
    _log.log(level, "event=%s model=%s detail=%s", event, model or "-", detail or "-")


def _num(value):
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


# --------------------------------------------------------------------------- #
# probes
# --------------------------------------------------------------------------- #
def _is_json(text: str) -> bool:
    if not text:
        return False
    try:
        json.loads(text)
        return True
    except ValueError:
        return False


def _http_get(port: int, path: str, timeout: float):
    """Return (status_code, body) or (None, "") on connection failure."""
    url = "http://%s:%d%s" % (LOOPBACK, port, path)
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(65536).decode("utf-8", "replace")
            return int(resp.status), body
    except urllib.error.HTTPError as exc:
        return int(exc.code), ""
    except (urllib.error.URLError, OSError, ValueError):
        return None, ""


def _http_post_json(port: int, path: str, timeout: float):
    """POST an empty JSON request and return (status, decoded JSON).

    ``None`` means the upstream could not be reached or did not return JSON.
    A non-success status keeps its decoded payload so callers can report the
    real oMLX refusal instead of inventing a load result.
    """
    url = "http://%s:%d%s" % (LOOPBACK, port, path)
    request = urllib.request.Request(
        url,
        data=b"{}",
        method="POST",
        headers={"Accept": "application/json", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = int(response.status)
            body = response.read(65536).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        status = int(exc.code)
        try:
            body = exc.read(65536).decode("utf-8", "replace")
        except OSError:
            body = ""
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None, {}
    try:
        payload = json.loads(body) if body else {}
    except ValueError:
        payload = {}
    return status, payload if isinstance(payload, dict) else {}


def _omlx_status(port: int, timeout: float = PROBE_TIMEOUT):
    """Return oMLX's per-route residency facts, or ``None`` if unavailable."""
    code, body = _http_get(port, "/v1/models/status", timeout)
    if code != 200:
        return None
    try:
        payload = json.loads(body)
    except ValueError:
        return None
    if not isinstance(payload, dict) or not isinstance(payload.get("models"), list):
        return None
    return {
        str(item.get("id")): item
        for item in payload["models"]
        if isinstance(item, dict) and item.get("id")
    }


def _port_open(port: int, timeout: float = 0.75) -> bool:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        return sock.connect_ex((LOOPBACK, port)) == 0
    finally:
        sock.close()


def _healthy(port: int) -> bool:
    """Healthy == HTTP 200 with a JSON body on /health (covers llama.cpp
    `{"status":"ok"}` and mlx-lm), falling back to /v1/models for servers
    without a /health route. Connection-refused => down."""
    code, body = _http_get(port, "/health", PROBE_TIMEOUT)
    if code is None:
        return False
    if code == 200:
        if _is_json(body):
            return True
        return '"status":"ok"' in body.replace(" ", "")
    if code == 404:
        code2, body2 = _http_get(port, "/v1/models", PROBE_TIMEOUT)
        return code2 == 200 and _is_json(body2)
    return False


class PolicyError(Exception):
    """Raised when the memory policy cannot be satisfied (conflict not stoppable)."""


class RouteCapacityWait(PolicyError):
    """The route can fit after an active sibling finishes; wait and retry."""


class RouteCapacityImpossible(PolicyError):
    """The requested route cannot fit even with every idle route unloaded."""


# --------------------------------------------------------------------------- #
# model runtime
# --------------------------------------------------------------------------- #
class Model:
    def __init__(self, model_id: str, spec: dict):
        self.id = model_id
        self.port = int(spec["port"])
        self.launch = list(spec["launch"])
        self.stop = list(spec["stop"])
        self.pidfile = os.path.join(DIR, spec["pidfile"])
        self.stdio = spec.get("stdio")
        self.blocking_launch = bool(spec["blocking_launch"])
        self.multi_model = bool(spec.get("multi_model", False))
        self.weight = spec["weight"]
        self.weight_detail = spec["weight_detail"]
        self.state = "down"
        self.pid = None
        self.last_used = None
        self.active_requests = 0
        self.active_routes = {}
        self.route_last_used = {}
        self.starting = False
        self.starting_since = None
        self.stopping = False
        self.stopping_routes = set()
        self.last_error = None


class Supervisor:
    def __init__(self):
        self.models = {mid: Model(mid, spec) for mid, spec in MODEL_TABLE.items()}
        #: Reverse index: owner id -> advertised alias ids it also serves.
        self.aliases_of = {}
        for alias, owner in ALIASES.items():
            if owner in self.models:
                self.aliases_of.setdefault(owner, []).append(alias)
        self.lock = threading.RLock()
        # Waiters release ``lock`` while idle, so a queued route never holds the
        # lifecycle lock and cannot block status, unload, stop, or another chat.
        self.admission = threading.Condition(self.lock)
        self.admission_waiters = {}
        self.policy_lock = threading.Lock()
        # Every owner lifecycle transition is serialized. In particular, a
        # slow stop must not overlap an ensure, a second stop, or the reaper.
        self.lifecycle_lock = threading.Lock()
        self.stop_flag = threading.Event()
        # Thread object -> requested routes leased by that thread. Keying on the
        # object, never its reusable numeric ident, keeps a new request from
        # inheriting a dead predecessor's reconciliation record. Normal requests
        # release in _proxy_openai's finally; this owner record lets status
        # reconcile a teardown that was missed.
        self.request_leases = {}

    # --- alias resolution --------------------------------------------------- #
    def resolve(self, model_id):
        """Map an advertised id to ``(owner Model, requested_id)``.

        Returns ``(None, requested_id)`` for an id this supervisor does not
        serve, so callers can answer ``404 unknown_model``.
        """
        requested = str(model_id or "").strip()
        owner_id = ALIASES.get(requested, requested)
        return self.models.get(owner_id), requested

    # --- pid helpers -------------------------------------------------------- #
    @staticmethod
    def _pid_from_file(path: str):
        try:
            with open(path, "r", encoding="utf-8") as fh:
                raw = fh.read().strip()
        except OSError:
            return None
        if not raw.isdigit():
            return None
        pid = int(raw)
        try:
            os.kill(pid, 0)
        except OSError:
            return None
        # A zombie is DEAD: it holds no memory and no port, but it still answers
        # kill(pid, 0) because its parent has not reaped it. The supervisor
        # spawns the launchers, so it owns the reaping -- without this the
        # stop-confirm loop reports "still alive" forever and the policy refuses
        # every subsequent heavy start.
        if Supervisor._is_zombie(pid):
            Supervisor._reap(pid)
            return None
        return pid

    @staticmethod
    def _is_zombie(pid: int) -> bool:
        """True when ``ps`` reports the process as a zombie (defunct)."""
        try:
            res = subprocess.run(
                ["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True, timeout=5
            )
        except (OSError, subprocess.SubprocessError):
            return False
        return (res.stdout or "").strip().upper().startswith("Z")

    @staticmethod
    def _reap(pid: int) -> None:
        """Collect an exited child so it stops lingering as a zombie."""
        try:
            os.waitpid(pid, os.WNOHANG)
        except OSError:
            pass  # not our child (adopted by init) -- nothing to collect

    @staticmethod
    def _listener_pid(port: int):
        try:
            res = subprocess.run(
                ["lsof", "-nP", "-iTCP:%d" % port, "-sTCP:LISTEN", "-t"],
                capture_output=True,
                text=True,
                timeout=5,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        for line in (res.stdout or "").splitlines():
            line = line.strip()
            if line.isdigit():
                return int(line)
        return None

    def _pid_for(self, m: Model):
        pid = self._pid_from_file(m.pidfile)
        if pid is None and _port_open(m.port):
            pid = self._listener_pid(m.port)
        return pid

    # --- lifecycle ---------------------------------------------------------- #
    def idle_ttl_controls(self) -> dict:
        labels = {
            OMLX_OWNER: "Shared oMLX routes",
            "ternary-bonsai-2-27b": "Ternary Bonsai 2",
            "thinklite-27b-mlx-mtp": "Thinklite 27B MLX MTP",
        }
        models = {
            OMLX_OWNER: [
                "nemotron-3.5-bolt-74b-a9b",
                "nemotron-3.5-lightning-30b-a3b-mtp",
                "qwen3.8-27b-solstice-oq4e",
                "qwen3.8-27b-solstice-oq6e",
                "qwen3.6-35b-a3b-oq4e-mtp",
                "occamy-1.0-oq6e-mtp",
            ],
            "ternary-bonsai-2-27b": ["ternary-bonsai-2-27b"],
            "thinklite-27b-mlx-mtp": ["thinklite-27b-mlx-mtp"],
        }
        advertised_owners = {
            ALIASES.get(model_id, model_id) for model_id in ADVERTISED_MODELS
        }
        with self.lock:
            return {
                owner: {
                    "label": labels[owner],
                    "models": models[owner],
                    "seconds": _num(PER_MODEL_TTL.get(owner, IDLE_TTL)),
                }
                for owner in MODEL_TABLE
                if owner in advertised_owners
            }

    def set_idle_ttl(self, owner_id, seconds):
        """Persist and apply one owner's idle-unload interval."""
        model, _requested = self.resolve(owner_id)
        if model is None:
            return 404, {"ok": False, "error": "unknown_model"}
        owner = model.id
        try:
            ttl = _ttl_seconds(seconds)
        except (TypeError, ValueError) as exc:
            return 400, {"ok": False, "error": "invalid_ttl", "detail": str(exc)}
        with self.lifecycle_lock:
            with self.lock:
                previous = PER_MODEL_TTL.get(owner, IDLE_TTL)
                PER_MODEL_TTL[owner] = ttl
            try:
                _persist_idle_ttls()
            except OSError as exc:
                with self.lock:
                    PER_MODEL_TTL[owner] = previous
                _logevent(
                    "ttl_write_failed",
                    owner,
                    "seconds=%s error=%s" % (_num(ttl), exc),
                    logging.ERROR,
                )
                return 503, {
                    "ok": False,
                    "error": "ttl_write_failed",
                    "detail": str(exc),
                }
        _logevent("ttl_updated", owner, "seconds=%s" % _num(ttl))
        return 200, {
            "ok": True,
            "owner": owner,
            "seconds": _num(ttl),
            "ttl_controls": self.idle_ttl_controls(),
        }

    def _refresh(self, m: Model) -> bool:
        up = _healthy(m.port)
        pid = self._pid_for(m) if up else None
        with self.lock:
            if up:
                m.state = "stopping" if m.stopping else "up"
                if pid is not None:
                    m.pid = pid
            elif m.stopping:
                m.state = "stopping"
            elif m.starting:
                m.state = "starting"
            else:
                m.state = "down"
                m.pid = None
        return up

    @staticmethod
    def _route_id(requested: str) -> str:
        return WIRE_IDS.get(requested, requested)

    def _route_snapshot(self, m: Model, snapshot=None):
        if not m.multi_model:
            return None
        if snapshot is None:
            snapshot = _omlx_status(m.port)
        return snapshot

    def _route_facts(self, m: Model, requested: str, snapshot=None):
        routes = self._route_snapshot(m, snapshot)
        if routes is None:
            return None
        return routes.get(self._route_id(requested))

    def _route_loaded(self, m: Model, requested: str, snapshot=None) -> bool:
        if not m.multi_model:
            return _healthy(m.port)
        facts = self._route_facts(m, requested, snapshot)
        return bool(facts and facts.get("loaded"))

    def _wait_route_loaded(self, m: Model, requested: str, deadline: float) -> bool:
        while True:
            if not m.multi_model:
                if _healthy(m.port):
                    return True
                if time.time() >= deadline:
                    return False
                time.sleep(0.25)
                continue
            snapshot = _omlx_status(m.port)
            if snapshot is not None and self._route_loaded(m, requested, snapshot):
                return True
            if time.time() >= deadline:
                return False
            time.sleep(0.25)

    def _wait_server_healthy(self, m: Model, deadline: float) -> bool:
        while True:
            if _healthy(m.port):
                return True
            if time.time() >= deadline:
                return False
            time.sleep(0.25)

    def _load_route(self, m: Model, requested: str, deadline: float) -> tuple[bool, str]:
        """Load the exact oMLX route. A healthy owner is not a loaded model."""
        if not m.multi_model:
            return _healthy(m.port), ""
        snapshot = _omlx_status(m.port)
        if snapshot is None:
            return False, "oMLX model status is unavailable"
        facts = self._route_facts(m, requested, snapshot)
        if facts and facts.get("loaded"):
            return True, ""
        if facts and facts.get("is_loading"):
            # A previous load request can outlive its HTTP client. Starting a
            # second load for the same route duplicates work and can make the
            # operator believe a model is stuck. Wait for the authoritative
            # residency state instead.
            if self._wait_route_loaded(m, requested, deadline):
                return True, ""
            return False, "model load is still in progress"
        wire_id = self._route_id(requested)
        timeout = max(2.0, min(START_MAX_SECONDS, deadline - time.time() + 5.0))
        status, payload = _http_post_json(
            m.port,
            "/v1/models/%s/load" % urllib.parse.quote(wire_id, safe=""),
            timeout=timeout,
        )
        if status is None:
            # urllib can time out while oMLX is still loading. Poll the
            # authoritative residency endpoint before declaring failure.
            if self._wait_route_loaded(m, requested, deadline):
                return True, ""
            return False, "oMLX load request timed out"
        if status not in (200, 202):
            detail = payload.get("detail") or payload.get("error")
            return False, str(detail or ("oMLX load HTTP %s" % status))
        if self._wait_route_loaded(m, requested, deadline):
            return True, ""
        return False, "model load timed out"

    def status(self) -> dict:
        self._reap_dead_request_leases()
        self._reap_children()  # cheap, and keeps /status honest about pids
        models = {}
        snapshots = {}
        for mid in list(self.models.keys()):
            m = self.models[mid]
            self._refresh(m)
            snapshot = self._route_snapshot(m)
            if snapshot is not None:
                snapshots[m.port] = snapshot
            with self.lock:
                models[mid] = {
                    "port": m.port,
                    "state": m.state,
                    "pid": m.pid,
                    "last_used": m.last_used,
                    "active_requests": m.active_requests,
                    # Effective idle TTL for THIS model: 0 means it is never
                    # idle-reaped (its reload is too expensive to be worth it).
                    "ttl": _num(PER_MODEL_TTL.get(mid, IDLE_TTL)),
                    # Advertised ids served by this same process (oMLX only).
                    "aliases": list(self.aliases_of.get(mid, [])),
                    "stopping": m.stopping,
                    "last_error": m.last_error,
                }
        routes = {}
        for requested in sorted(set(self.models) | set(ALIASES)):
            m, _ = self.resolve(requested)
            if m is None:
                continue
            with self.lock:
                owner_state = m.state
                active = m.active_routes.get(requested, 0)
                operator_last_used = m.route_last_used.get(requested)
            route_stopping = requested in m.stopping_routes
            facts = self._route_facts(m, requested, snapshots.get(m.port))
            if owner_state == "stopping" or route_stopping:
                state = "stopping"
            elif owner_state == "down":
                state = "down"
            elif facts is None and m.multi_model:
                state = "unknown"
            elif m.multi_model and facts and facts.get("is_loading"):
                state = "starting"
            elif self._route_loaded(m, requested, snapshots.get(m.port)):
                state = "ready"
            elif m.multi_model:
                state = "unloaded"
            else:
                state = "ready"
            routes[requested] = {
                "owner": m.id,
                "port": m.port,
                "state": state,
                "loaded": state == "ready",
                "active_requests": active,
                "last_used": (facts or {}).get("last_access") or operator_last_used,
                "estimated_size_bytes": (facts or {}).get("estimated_size"),
                "actual_size_bytes": (facts or {}).get("actual_size"),
                "ttl": _num(PER_MODEL_TTL.get(m.id, IDLE_TTL)),
                "last_error": m.last_error,
            }
        capacity = self.capacity_snapshot(snapshots)
        waiting_reasons = {
            item["model"]: item["reason"] for item in capacity["waiting"]
        }
        for requested, facts in routes.items():
            facts["capacity_waiting"] = waiting_reasons.get(requested)
        return {
            "ok": True,
            "ttl": _num(IDLE_TTL),
            "ttl_config_path": TTL_CONFIG_PATH,
            "ttl_controls": self.idle_ttl_controls(),
            "models": models,
            "routes": routes,
            "aliases": dict(ALIASES),
            "policy": {
                "heavy_exclusive": list(HEAVY_EXCLUSIVE),
                "max_resident": MAX_RESIDENT,
                "omlx_max_resident_routes": OMLX_MAX_RESIDENT_ROUTES,
                "omlx_route_memory_budget_bytes": OMLX_ROUTE_MEMORY_BUDGET_BYTES,
                "admission_timeout_seconds": _num(ADMISSION_MAX_SECONDS),
            },
            "capacity": capacity,
        }

    def capacity_snapshot(self, snapshots=None) -> dict:
        """Return authoritative resident-route, request, and queue capacity."""
        snapshots = snapshots or {}
        residents = []
        unknown = False
        for m in self.models.values():
            exclusive = EXCLUSIVE_ROUTES_BY_OWNER.get(m.id, frozenset())
            if not m.multi_model or not exclusive:
                continue
            snapshot = self._route_snapshot(m, snapshots.get(m.port))
            if snapshot is None:
                unknown = True
                continue
            for wire_id in sorted(exclusive):
                facts = snapshot.get(wire_id) or {}
                if not (facts.get("loaded") or facts.get("is_loading")):
                    continue
                with self.lock:
                    active = self._active_on_route_locked(m, wire_id)
                residents.append(
                    {
                        "id": wire_id,
                        "owner": m.id,
                        "size_bytes": int(
                            facts.get("estimated_size")
                            or facts.get("actual_size")
                            or 0
                        ),
                        "active_requests": active,
                        "is_loading": bool(facts.get("is_loading")),
                        "last_used": float(facts.get("last_access") or 0.0),
                    }
                )

        now_monotonic = time.monotonic()
        with self.lock:
            active_requests = sum(m.active_requests for m in self.models.values())
            waiting = []
            for thread, item in self.admission_waiters.items():
                if not thread.is_alive():
                    continue
                waiting.append(
                    {
                        "model": item["model"],
                        "owner": item["owner"],
                        "reason": item["reason"],
                        "queued_seconds": round(
                            max(0.0, now_monotonic - item["started_monotonic"]),
                            3,
                        ),
                        "remaining_seconds": round(
                            max(0.0, item["deadline_monotonic"] - now_monotonic),
                            3,
                        ),
                    }
                )

        resident_bytes = sum(item["size_bytes"] for item in residents)
        remaining_routes = max(0, OMLX_MAX_RESIDENT_ROUTES - len(residents))
        remaining_bytes = (
            max(0, OMLX_ROUTE_MEMORY_BUDGET_BYTES - resident_bytes)
            if OMLX_ROUTE_MEMORY_BUDGET_BYTES > 0
            else None
        )
        if unknown:
            state = "unknown"
        elif waiting:
            state = "waiting"
        elif remaining_routes <= 0 or remaining_bytes == 0:
            state = "full"
        else:
            state = "available"
        return {
            "max_resident_routes": OMLX_MAX_RESIDENT_ROUTES,
            "max_bytes": OMLX_ROUTE_MEMORY_BUDGET_BYTES,
            "resident_route_count": len(residents),
            "resident_bytes": resident_bytes,
            "remaining_route_slots": remaining_routes,
            "remaining_bytes": remaining_bytes,
            "active_requests": active_requests,
            "queued_admissions": len(waiting),
            "state": state,
            "residents": sorted(residents, key=lambda item: item["id"]),
            "waiting": sorted(waiting, key=lambda item: item["model"]),
        }

    def _admission_wait_start(
        self,
        requested: str,
        owner: str,
        reason: str,
        deadline_monotonic: float,
    ) -> None:
        thread = threading.current_thread()
        with self.admission:
            previous = self.admission_waiters.get(thread)
            self.admission_waiters[thread] = {
                "model": requested,
                "owner": owner,
                "reason": reason,
                "started_monotonic": (
                    previous["started_monotonic"]
                    if previous is not None
                    else time.monotonic()
                ),
                "deadline_monotonic": deadline_monotonic,
            }
        if previous is None:
            _logevent(
                "admission_queued",
                owner,
                "model=%s reason=%s" % (requested, reason),
            )

    def _admission_wait_update(self, reason: str, deadline_monotonic: float) -> None:
        thread = threading.current_thread()
        with self.admission:
            item = self.admission_waiters.get(thread)
            if item is not None:
                item["reason"] = reason
                item["deadline_monotonic"] = deadline_monotonic

    def _admission_wait_end(self, outcome: str) -> None:
        thread = threading.current_thread()
        with self.admission:
            item = self.admission_waiters.pop(thread, None)
            self.admission.notify_all()
        if item is not None:
            _logevent(
                "admission_released",
                item["owner"],
                "model=%s outcome=%s queued=%.1fs"
                % (
                    item["model"],
                    outcome,
                    time.monotonic() - item["started_monotonic"],
                ),
            )

    def _wait_for_admission(
        self,
        deadline_monotonic: float,
        cancel_event: threading.Event | None,
    ) -> bool:
        """Sleep until a lease changes, bounded by the admission deadline."""
        if cancel_event is not None and cancel_event.is_set():
            return False
        remaining = deadline_monotonic - time.monotonic()
        if remaining <= 0:
            return True
        with self.admission:
            self.admission.wait(
                timeout=min(ADMISSION_POLL_SECONDS, max(0.01, remaining))
            )
        return cancel_event is None or not cancel_event.is_set()

    def begin_request(self, model_id):
        """Lease a resolved model for one in-flight proxy request.

        The idle reaper must not treat a long prefill as inactivity. A real
        Kiro Crew turn can spend more than ten minutes reading its mounted
        context before the first streamed token, so ``last_used`` alone cannot
        be the liveness signal.
        """
        m, _requested = self.resolve(model_id)
        if m is None:
            return False
        with self.lock:
            wire_id = self._route_id(model_id)
            if m.stopping or wire_id in m.stopping_routes:
                return False
            m.active_requests += 1
            m.active_routes[model_id] = m.active_routes.get(model_id, 0) + 1
            thread = threading.current_thread()
            owned = self.request_leases.setdefault(thread, [])
            owned.append(model_id)
            now = time.time()
            m.last_used = now
            m.route_last_used[model_id] = now
        return True

    def end_request(self, model_id, *, owner_thread=None) -> None:
        """Release one proxy lease and restart the idle clock.

        A token cancellation releases from the control thread, so it names the
        request thread that owns the entry in ``request_leases`` explicitly.
        """
        m, _requested = self.resolve(model_id)
        if m is None:
            return
        with self.lock:
            if m.active_requests > 0:
                m.active_requests -= 1
            active = m.active_routes.get(model_id, 0)
            if active <= 1:
                m.active_routes.pop(model_id, None)
            else:
                m.active_routes[model_id] = active - 1
            thread = owner_thread or threading.current_thread()
            owned = self.request_leases.get(thread)
            if owned is not None:
                if model_id in owned:
                    owned.remove(model_id)
                if not owned:
                    self.request_leases.pop(thread, None)
            now = time.time()
            m.last_used = now
            m.route_last_used[model_id] = now
            if (
                m.active_requests == 0
                and m.last_error
                and m.last_error.startswith("active model route")
            ):
                m.last_error = None
        with self.admission:
            self.admission.notify_all()

    def _reap_dead_request_leases(self) -> None:
        """Release leases whose owning request thread exited without a finally."""
        with self.lock:
            dead = [
                (thread, list(owned))
                for thread, owned in self.request_leases.items()
                if not thread.is_alive()
            ]
            for thread, owned in dead:
                self.request_leases.pop(thread, None)
                for requested in owned:
                    m, _resolved = self.resolve(requested)
                    if m is None:
                        continue
                    if m.active_requests > 0:
                        m.active_requests -= 1
                    active = m.active_routes.get(requested, 0)
                    if active <= 1:
                        m.active_routes.pop(requested, None)
                    else:
                        m.active_routes[requested] = active - 1
                _logevent(
                    "request_lease_reaped",
                    owned[0] if owned else "-",
                    "thread=%s leases=%d" % (thread.ident, len(owned)),
                    logging.WARNING,
                )
            if dead:
                self.admission.notify_all()

    def _stop_model(self, m: Model) -> bool:
        """Run the matching stop script, then confirm the process is gone and the
        port is closed. Falls back to a SIGTERM of the discovered listener if the
        script left the server alive."""
        with self.lock:
            m.stopping = True
            m.state = "stopping"
            m.starting = False
            m.starting_since = None
            m.last_error = None
        detail = ""
        try:
            res = subprocess.run(
                ["bash", *m.stop],
                cwd=DIR,
                capture_output=True,
                text=True,
                timeout=STOP_SCRIPT_TIMEOUT,
            )
            out = ((res.stdout or "") + (res.stderr or "")).strip().replace("\n", " | ")
            detail = "rc=%s out=%s" % (res.returncode, out)
        except (OSError, subprocess.SubprocessError) as exc:
            detail = "stop_script_error=%s" % exc
        closed = self._await_closed(m)
        if not closed:
            # The stop script could not reach a server it does not manage
            # (e.g. one started outside this supervisor), or the child ignored
            # it. Escalate on the actual listener so the memory policy can never
            # be silently violated: SIGTERM first, then SIGKILL. A model server
            # holds no write-back state, so SIGKILL is safe -- and without it a
            # wedged 84 GiB process blocks every heavy model indefinitely.
            pid = self._listener_pid(m.port)
            if pid is not None:
                for sig, label in ((signal.SIGTERM, "sigterm"), (signal.SIGKILL, "sigkill")):
                    try:
                        os.kill(pid, sig)
                        detail += " fallback_%s_pid=%d" % (label, pid)
                    except OSError as exc:
                        detail += " fallback_%s_error=%s" % (label, exc)
                        break
                    closed = self._await_closed(m)
                    if closed:
                        break
        with self.lock:
            if closed:
                m.state = "down"
                m.pid = None
                m.last_used = None
                m.active_routes.clear()
                # A confirmed process stop terminates every request it was
                # serving. Proxy threads normally unwind and release their own
                # leases, but a half-closed upstream socket can take up to the
                # 600 s client timeout to notice; keeping the count from the
                # dead process would make the next start look permanently busy.
                m.active_requests = 0
            else:
                m.state = "up"
                m.last_error = detail or "unload did not close the listener"
            m.stopping = False
            m.stopping_routes.clear()
        _logevent(
            "stop_confirmed" if closed else "stop_failed",
            m.id,
            "%s port_closed=%s" % (detail, closed),
            logging.INFO if closed else logging.ERROR,
        )
        return closed

    def _await_closed(self, m: Model) -> bool:
        """True once the recorded pid is dead and the port is closed (bounded)."""
        deadline = time.time() + STOP_CONFIRM_SECONDS
        while time.time() < deadline:
            if self._pid_from_file(m.pidfile) is None and not _port_open(m.port):
                return True
            time.sleep(0.5)
        return self._pid_from_file(m.pidfile) is None and not _port_open(m.port)

    def _launch(self, m: Model):
        """Start a model. Returns (ok, detail)."""
        # Never start a second server on a port that already has one: this is
        # the double-load guard for the "stop failed but the old server is still
        # binding" case, where a second launch would hold a second copy of the
        # weights and blow the memory budget.
        if _port_open(m.port):
            _logevent("launch_refused", m.id, "port=%d already in use" % m.port, logging.WARNING)
            return False, "port_in_use"
        _logevent(
            "launch",
            m.id,
            "cmd=bash %s port=%d weight=%s" % (" ".join(m.launch), m.port, m.weight_detail),
        )
        if m.blocking_launch:
            # A launcher that daemonizes itself and returns promptly, so
            # the supervisor must not wait on it. No current entry uses
            # this path (every launcher execs), but the capability stays.
            try:
                res = subprocess.run(
                    ["bash", *m.launch], cwd=DIR, capture_output=True, text=True, timeout=90
                )
            except (OSError, subprocess.SubprocessError) as exc:
                return False, "launch_error=%s" % exc
            out = ((res.stdout or "") + (res.stderr or "")).strip().replace("\n", " | ")
            if res.returncode != 0:
                return False, "rc=%s out=%s" % (res.returncode, out)
            _logevent("launch_ok", m.id, out)
            return True, out

        # Detached launch in its own session (own process group).
        stdio = subprocess.DEVNULL
        opened = None
        if m.stdio:
            try:
                opened = open(os.path.join(DIR, m.stdio), "ab", buffering=0)
                stdio = opened
            except OSError as exc:
                return False, "stdio_open_error=%s" % exc
        try:
            proc = subprocess.Popen(
                ["bash", *m.launch],
                cwd=DIR,
                stdin=subprocess.DEVNULL,
                stdout=stdio,
                stderr=stdio,
                start_new_session=True,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            if opened is not None:
                opened.close()
            return False, "launch_error=%s" % exc
        if opened is not None:
            opened.close()  # child keeps its own dup
        with self.lock:
            m.pid = proc.pid
        # Record pid so the matching stop script (which reads the pidfile) works.
        try:
            with open(m.pidfile, "w", encoding="utf-8") as fh:
                fh.write(str(proc.pid))
        except OSError as exc:
            _logevent("pidfile_write_failed", m.id, str(exc), logging.WARNING)
        _logevent("launch_ok", m.id, "pid=%d" % proc.pid)
        return True, "pid=%d" % proc.pid

    def _watch_start(self, m: Model, started_at: float) -> None:
        deadline = started_at + START_MAX_SECONDS
        while not self.stop_flag.is_set() and time.time() < deadline:
            if _healthy(m.port):
                pid = self._pid_for(m)
                with self.lock:
                    m.state = "up"
                    if pid is not None:
                        m.pid = pid
                    m.starting = False
                    m.starting_since = None
                _logevent(
                    "server_up",
                    m.id,
                    "weight=%s pid=%s load=%.1fs"
                    % (m.weight_detail, m.pid, time.time() - started_at),
                )
                return
            time.sleep(1.0)
        up = _healthy(m.port)
        pid = self._pid_for(m) if up else None
        with self.lock:
            m.starting = False
            m.starting_since = None
            m.state = "up" if up else "down"
            if up and pid is not None:
                m.pid = pid
        if not up:
            _logevent(
                "model_start_timeout",
                m.id,
                "weight=%s max=%.0fs" % (m.weight_detail, START_MAX_SECONDS),
                logging.WARNING,
            )

    def _occupying(self, target: Model):
        """Models that already hold (or are about to hold) memory: healthy ones
        plus in-flight starts. Counting in-flight starts closes the race where
        two heavy models are launched concurrently."""
        out = []
        for m in self.models.values():
            if m is target:
                continue
            if _healthy(m.port) or m.starting:
                out.append(m)
        return out

    def _enforce_policy(self, target: Model) -> None:
        """Stop conflicting residents so `target` can start. Raises PolicyError
        if a required stop does not take effect. Caller holds `policy_lock`."""
        occupants = self._occupying(target)
        stops = []
        if target.weight == "HEAVY":
            for m in occupants:
                if m.weight == "HEAVY":
                    with self.lock:
                        active = m.active_requests
                    if active:
                        # A heavy load can take a minute and a long prefill can
                        # hold the lease much longer. Evicting it here would
                        # kill the request, waste the load, and let two clients
                        # alternate heavy models until both time out. Refuse the
                        # competing route while the resident model is active.
                        raise PolicyError(
                            "active heavy model %s has %d request(s)" % (m.id, active)
                        )
                    stops.append(m)
        remaining = [m for m in occupants if m not in stops]
        while len(remaining) + 1 > MAX_RESIDENT and remaining:
            lru = min(remaining, key=lambda x: (x.last_used if x.last_used is not None else 0.0))
            stops.append(lru)
            remaining.remove(lru)
        for m in stops:
            _logevent(
                "policy_evict",
                m.id,
                "reason=heavy_exclusive target=%s freeing=%s" % (target.id, m.weight_detail),
                logging.WARNING,
            )
            if not self._stop_model(m):
                raise PolicyError("could not stop %s" % m.id)

    def _active_on_route(self, m: Model, wire_id: str) -> int:
        """Count proxy leases whose requested alias resolves to *wire_id*."""
        with self.lock:
            return self._active_on_route_locked(m, wire_id)

    def _active_on_route_locked(self, m: Model, wire_id: str) -> int:
        """Route lease count; caller holds ``self.lock``."""
        return sum(
            count
            for requested, count in m.active_routes.items()
            if self._route_id(requested) == wire_id
        )

    def _route_policy(self, m: Model, requested: str) -> list[str]:
        """Keep the shared oMLX owner within its route and memory budgets.

        Two ordinary local-model chats should not force each other to unload.
        oMLX can keep multiple route weights resident, so capacity is enforced
        by both count and estimated bytes. If the target is not resident, an
        idle least-recently-used sibling is freed only when a third route or
        the memory ceiling requires it. Active sibling requests are never
        interrupted.
        """
        exclusive = EXCLUSIVE_ROUTES_BY_OWNER.get(m.id, frozenset())
        if not m.multi_model or not exclusive:
            return []
        self._reap_dead_request_leases()
        target_wire = self._route_id(requested)
        snapshot = _omlx_status(m.port)
        if snapshot is None:
            raise PolicyError("oMLX model status is unavailable")

        target_facts = snapshot.get(target_wire) or {}
        target_size = int(
            target_facts.get("estimated_size")
            or target_facts.get("actual_size")
            or 0
        )
        if (
            OMLX_ROUTE_MEMORY_BUDGET_BYTES > 0
            and target_size > OMLX_ROUTE_MEMORY_BUDGET_BYTES
        ):
            raise RouteCapacityImpossible(
                "%s needs %d bytes, above the %d-byte oMLX budget"
                % (
                    target_wire,
                    target_size,
                    OMLX_ROUTE_MEMORY_BUDGET_BYTES,
                )
            )
        residents = []
        for wire_id in sorted(exclusive):
            if wire_id == target_wire:
                continue
            facts = snapshot.get(wire_id) or {}
            if not (facts.get("loaded") or facts.get("is_loading")):
                continue
            residents.append(
                {
                    "id": wire_id,
                    "facts": facts,
                    "size": int(
                        facts.get("estimated_size")
                        or facts.get("actual_size")
                        or 0
                    ),
                    "last_used": float(facts.get("last_access") or 0.0),
                }
            )

        needed_slots = 1

        def over_budget(candidates) -> bool:
            route_count = len(candidates) + needed_slots
            total_size = sum(item["size"] for item in candidates) + target_size
            return (
                route_count > OMLX_MAX_RESIDENT_ROUTES
                or (
                    OMLX_ROUTE_MEMORY_BUDGET_BYTES > 0
                    and total_size > OMLX_ROUTE_MEMORY_BUDGET_BYTES
                )
            )

        if not over_budget(residents):
            return []

        evicted = []
        while over_budget(residents):
            idle = [
                item
                for item in residents
                if self._active_on_route(m, item["id"]) == 0
                and not item["facts"].get("is_loading")
            ]
            if not idle:
                active = [
                    "%s(%d)" % (item["id"], self._active_on_route(m, item["id"]))
                    for item in residents
                    if self._active_on_route(m, item["id"]) > 0
                ]
                detail = ", ".join(active) or "routes are loading"
                raise RouteCapacityWait(
                    "active model routes hold the remaining oMLX budget: %s" % detail
                )
            victim = min(idle, key=lambda item: item["last_used"])
            wire_id = victim["id"]
            # Reserve before the final lease check so a new request cannot slip
            # in after validation and lose its accounting during unload.
            with self.lock:
                active = self._active_on_route_locked(m, wire_id)
                if active:
                    raise RouteCapacityWait(
                        "active model route %s has %d request(s)" % (wire_id, active)
                    )
                if wire_id in m.stopping_routes:
                    raise RouteCapacityWait(
                        "model route %s is already stopping" % wire_id
                    )
                m.stopping_routes.add(wire_id)
            code, payload = self._unload_route_locked(m, wire_id, reserved=True)
            if code != 200:
                detail = payload.get("detail") or payload.get("error") or code
                raise PolicyError("could not unload %s: %s" % (wire_id, detail))
            _logevent(
                "policy_evict_route",
                m.id,
                "reason=shared_route_budget target=%s freed=%s" % (requested, wire_id),
                logging.WARNING,
            )
            evicted.append(wire_id)
            residents = [item for item in residents if item["id"] != wire_id]
        return evicted

    def _unload_route_locked(self, m: Model, requested: str, *, reserved: bool = False):
        """Unload one oMLX route. Caller holds ``lifecycle_lock``."""
        wire_id = self._route_id(requested)
        if not reserved:
            with self.lock:
                if m.stopping or wire_id in m.stopping_routes:
                    return 409, {"ok": False, "error": "stopping", "model": requested}
                active = self._active_on_route_locked(m, wire_id)
                if active:
                    return 409, {
                        "ok": False,
                        "error": "active_requests",
                        "model": requested,
                        "detail": "model route has %d active request(s)" % active,
                    }
                m.stopping_routes.add(wire_id)
        try:
            if not _healthy(m.port):
                return 200, {"ok": True, "model": requested, "unloaded": False}
            snapshot = _omlx_status(m.port)
            if snapshot is None:
                return 503, {
                    "ok": False,
                    "error": "status_unavailable",
                    "model": requested,
                }
            if not self._route_loaded(m, requested, snapshot):
                return 200, {"ok": True, "model": requested, "unloaded": False}
            m.last_error = None
            wire_id = self._route_id(requested)
            status, payload = _http_post_json(
                m.port,
                "/v1/models/%s/unload" % urllib.parse.quote(wire_id, safe=""),
                timeout=STOP_SCRIPT_TIMEOUT,
            )
            if status not in (200, 202):
                detail = payload.get("detail") or payload.get("error")
                raise RuntimeError(str(detail or ("oMLX unload HTTP %s" % status)))
            deadline = time.time() + STOP_CONFIRM_SECONDS
            while time.time() < deadline:
                snapshot = _omlx_status(m.port)
                if snapshot is not None and not self._route_loaded(m, requested, snapshot):
                    with self.lock:
                        # Route reservation prevents new leases. Preserve any
                        # record that still exists rather than erasing a live
                        # request's accounting.
                        if self._active_on_route_locked(m, wire_id) == 0:
                            m.active_routes.pop(requested, None)
                            m.route_last_used.pop(requested, None)
                    return 200, {"ok": True, "model": requested, "unloaded": True}
                time.sleep(0.25)
            raise TimeoutError("model unload did not finish in %ss" % STOP_CONFIRM_SECONDS)
        except (OSError, RuntimeError, TimeoutError) as exc:
            with self.lock:
                m.last_error = str(exc)
            _logevent(
                "unload_failed",
                m.id,
                "model=%s error=%s" % (requested, exc),
                logging.ERROR,
            )
            return 503, {"ok": False, "error": "unload_failed", "detail": str(exc)}
        finally:
            with self.lock:
                m.stopping_routes.discard(wire_id)
            self._refresh(m)

    # --- endpoints ---------------------------------------------------------- #
    def ensure(
        self,
        model_id,
        wait,
        *,
        admission_wait=None,
        cancel_event: threading.Event | None = None,
    ):
        m, requested = self.resolve(model_id)
        if m is None:
            return 404, {"ok": False, "error": "unknown_model"}
        # `requested` is what the caller asked for (possibly an alias);
        # `m.id` owns the process. Both are reported so a canary can tell the
        # two apart without this hook pretending to know which weights oMLX
        # currently holds resident.
        served = requested
        owner = m.id
        try:
            wait = float(wait)
        except (TypeError, ValueError):
            wait = 60.0
        wait = max(0.0, wait)
        try:
            admission_wait = (
                wait if admission_wait is None else float(admission_wait)
            )
        except (TypeError, ValueError):
            admission_wait = wait
        admission_wait = min(
            ADMISSION_MAX_SECONDS,
            max(0.0, admission_wait),
        )
        started_at = time.time()
        admission_started_at = time.monotonic()
        admission_deadline = admission_started_at + admission_wait
        server_started = False
        evicted = []
        queued = False

        def ready_payload() -> tuple[int, dict]:
            pid = self._pid_for(m)
            with self.lock:
                m.state = "up"
                if pid is not None:
                    m.pid = pid
            queue_seconds = (
                time.monotonic() - admission_started_at if queued else 0.0
            )
            return 200, {
                "ok": True,
                "model": served,
                "owner": owner,
                "state": "ready",
                "started": server_started,
                "server_started": server_started,
                "waited": round(time.time() - started_at, 3),
                "admission_waited": round(queue_seconds, 3),
                "evicted_routes": evicted,
            }

        try:
            while True:
                if cancel_event is not None and cancel_event.is_set():
                    return 499, {
                        "ok": False,
                        "error": "cancelled",
                        "model": served,
                    }
                if m.stopping:
                    return 409, {
                        "ok": False,
                        "error": "stopping",
                        "model": served,
                    }
                now = time.time()
                with self.lock:
                    m.last_used = now  # ALWAYS refresh, even when already up
                    m.route_last_used[requested] = now

                # Existing chats on the same route share this weight and never
                # enter the queue. This fast path also lets a waiter observe a
                # route another thread loaded while it was asleep.
                if _healthy(m.port) and self._route_loaded(m, requested):
                    return ready_payload()

                remaining_admission = admission_deadline - time.monotonic()
                if remaining_admission <= 0 and queued:
                    self._admission_wait_update(
                        "capacity queue expired", admission_deadline
                    )
                    detail = (
                        "route capacity did not become available within %.0fs"
                        % admission_wait
                    )
                    with self.lock:
                        m.last_error = detail
                    _logevent(
                        "admission_queue_timeout",
                        m.id,
                        "model=%s waited=%.1f reason=%s"
                        % (
                            requested,
                            time.monotonic() - admission_started_at,
                            self.capacity_snapshot().get("state"),
                        ),
                        logging.WARNING,
                    )
                    return 503, {
                        "ok": False,
                        "error": "capacity_timeout",
                        "model": served,
                        "detail": detail,
                        "capacity": self.capacity_snapshot(),
                    }

                # Never hold the lifecycle lock while waiting. A queued route
                # must not block status, unload, stop, or another active turn.
                if not self.lifecycle_lock.acquire(timeout=0.25):
                    if not self._wait_for_admission(
                        admission_deadline, cancel_event
                    ):
                        return 499, {
                            "ok": False,
                            "error": "cancelled",
                            "model": served,
                        }
                    continue
                policy_wait: RouteCapacityWait | None = None
                try:
                    if m.stopping:
                        return 409, {
                            "ok": False,
                            "error": "stopping",
                            "model": served,
                        }
                    now = time.time()
                    with self.lock:
                        m.last_used = now
                        m.route_last_used[requested] = now
                        m.last_error = None

                    if not _healthy(m.port):
                        initiator = False
                        with self.lock:
                            if not m.starting:
                                m.starting = True
                                m.starting_since = now
                                m.state = "starting"
                                initiator = True
                        if initiator:
                            # Hold policy_lock across enforcement and launch so
                            # a competing heavy start cannot slip between them.
                            with self.policy_lock:
                                try:
                                    self._enforce_policy(m)
                                except PolicyError as exc:
                                    with self.lock:
                                        m.starting = False
                                        m.starting_since = None
                                        m.state = "down"
                                        m.last_error = str(exc)
                                    _logevent(
                                        "policy_refuse",
                                        m.id,
                                        str(exc),
                                        logging.WARNING,
                                    )
                                    return 409, {
                                        "ok": False,
                                        "error": "policy",
                                        "detail": str(exc),
                                    }
                                ok, detail = self._launch(m)
                            if not ok:
                                with self.lock:
                                    m.starting = False
                                    m.starting_since = None
                                    m.state = "down"
                                    m.last_error = detail
                                _logevent(
                                    "launch_failed", m.id, detail, logging.ERROR
                                )
                                return 503, {
                                    "ok": False,
                                    "error": "start_failed",
                                    "model": served,
                                }
                            threading.Thread(
                                target=self._watch_start,
                                args=(m, now),
                                daemon=True,
                            ).start()
                            server_started = True
                        server_deadline = time.time() + wait
                        if not self._wait_server_healthy(m, server_deadline):
                            with self.lock:
                                m.state = "down"
                            _logevent(
                                "ensure_timeout",
                                m.id,
                                "model=%s initiator=%s wait=%.1f server=down"
                                % (requested, initiator, wait),
                                logging.WARNING,
                            )
                            return 503, {
                                "ok": False,
                                "error": "timeout",
                                "model": served,
                                "detail": "model server did not start",
                            }

                    if self._route_loaded(m, requested):
                        return ready_payload()
                    try:
                        evicted = self._route_policy(m, requested)
                    except RouteCapacityImpossible as exc:
                        with self.lock:
                            m.last_error = str(exc)
                        _logevent(
                            "capacity_impossible",
                            m.id,
                            "model=%s detail=%s" % (requested, exc),
                            logging.WARNING,
                        )
                        return 507, {
                            "ok": False,
                            "error": "capacity_impossible",
                            "model": served,
                            "detail": str(exc),
                            "capacity": self.capacity_snapshot(),
                        }
                    except RouteCapacityWait as exc:
                        policy_wait = exc
                        with self.lock:
                            m.last_error = str(exc)
                    except PolicyError as exc:
                        with self.lock:
                            m.last_error = str(exc)
                        _logevent(
                            "policy_refuse", m.id, str(exc), logging.WARNING
                        )
                        return 409, {
                            "ok": False,
                            "error": "policy",
                            "detail": str(exc),
                        }

                    if policy_wait is None:
                        load_deadline = time.time() + wait
                        loaded, detail = self._load_route(
                            m, requested, load_deadline
                        )
                        if not loaded:
                            with self.lock:
                                m.last_error = detail
                            _logevent(
                                "model_load_failed",
                                m.id,
                                "model=%s detail=%s" % (requested, detail),
                                logging.ERROR,
                            )
                            return 503, {
                                "ok": False,
                                "error": "load_failed",
                                "model": served,
                                "detail": detail,
                            }
                        return ready_payload()
                finally:
                    self.lifecycle_lock.release()

                reason = str(policy_wait)
                self._admission_wait_start(
                    requested,
                    owner,
                    reason,
                    admission_deadline,
                )
                queued = True
                if not self._wait_for_admission(
                    admission_deadline, cancel_event
                ):
                    return 499, {
                        "ok": False,
                        "error": "cancelled",
                        "model": served,
                    }
        finally:
            self._admission_wait_end(
                "cancelled"
                if cancel_event is not None and cancel_event.is_set()
                else "ready"
            )

    def touch(self, model_id):
        self._reap_children()  # doctor/keepalive probes also clear zombies
        m, _requested = self.resolve(model_id)
        if m is None:
            return 404, {"ok": False, "error": "unknown_model"}
        up = _healthy(m.port)
        with self.lock:
            m.last_used = time.time()  # ALWAYS refresh
            if up:
                m.state = "up"
        return 200, {"ok": True}

    def stop(self, model_id):
        with self.lifecycle_lock:
            if model_id == "all":
                targets = list(self.models.values())
            else:
                target, _requested = self.resolve(model_id)
                if target is None:
                    return 404, {"ok": False, "error": "unknown_model"}
                # An alias shares its owner's process: stopping either stops the
                # whole oMLX server (the only way to actually free that RAM).
                targets = [target]
            before_up = {m.id for m in self.models.values() if _healthy(m.port)}
            failures = []
            for m in targets:
                if not self._stop_model(m):
                    failures.append(m.id)
            stopped = [
                m.id for m in self.models.values()
                if m.id in before_up and not _healthy(m.port)
            ]
            if failures:
                return 503, {
                    "ok": False,
                    "error": "stop_failed",
                    "stopped": stopped,
                    "failed": failures,
                }
            return 200, {"ok": True, "stopped": stopped}

    def unload(self, model_id):
        """Unload one advertised route without stopping an unrelated alias."""
        m, requested = self.resolve(model_id)
        if m is None:
            return 404, {"ok": False, "error": "unknown_model"}
        if not m.multi_model:
            return self.stop(requested)
        with self.lifecycle_lock:
            return self._unload_route_locked(m, requested)

    # --- reaper ------------------------------------------------------------- #
    def reap_once(self) -> None:
        now = time.time()
        with self.lock:
            candidates = [
                m for m in self.models.values() if m.state == "up" and m.last_used is not None
            ]
        for m in candidates:
            if self.stop_flag.is_set():
                return
            if not _healthy(m.port):
                continue
            with self.lock:
                if m.active_requests:
                    continue
                idle = now - (m.last_used if m.last_used is not None else now)
            ttl = PER_MODEL_TTL.get(m.id, IDLE_TTL)
            if ttl <= 0:
                # 0 = never idle-reap this model (its reload is too expensive).
                continue
            if idle <= ttl:
                continue
            with self.lifecycle_lock:
                # Re-check under the lifecycle lock: a request, manual unload or
                # competing start may have changed the idle state while waiting.
                with self.lock:
                    if m.active_requests or m.starting or m.stopping:
                        continue
                    refreshed_idle = now - (m.last_used if m.last_used is not None else now)
                if refreshed_idle <= ttl or not _healthy(m.port):
                    continue
                _logevent(
                    "reap_idle",
                    m.id,
                    "idle=%.0fs ttl=%.0fs freeing=%s" % (refreshed_idle, ttl, m.weight_detail),
                    logging.WARNING,
                )
                if self._stop_model(m):
                    _logevent("reap_unload", m.id, "freed=%s" % m.weight_detail, logging.WARNING)

    def _reap_children(self) -> None:
        """Collect every exited child so none can linger as a zombie.

        The supervisor Popen's the launchers, so their exit is its to collect.
        `_pid_from_file` only notices a zombie for a pid it is asked about, and
        that never happens while no pidfile exists -- which is exactly how a
        defunct `bash bolt-server.sh` sat under the supervisor for three hours.
        WNOHANG on -1 collects anything that already exited and returns at once.
        """
        while True:
            try:
                pid, _status = os.waitpid(-1, os.WNOHANG)
            except (ChildProcessError, OSError):
                return  # no children left (or none of ours)
            if pid == 0:
                return
            _logevent("reaped_child", "", "pid=%d" % pid)

    def reaper_loop(self) -> None:
        while not self.stop_flag.wait(REAP_INTERVAL):
            try:
                self._reap_children()
                self.reap_once()
            except Exception as exc:  # noqa: BLE001 - keep the reaper alive
                _logevent("reaper_error", "", str(exc), logging.ERROR)


class ProxyRequestLease:
    """One proxy request lease that a session-token control can cancel."""

    def __init__(self, supervisor: Supervisor, requested: str, token: str) -> None:
        self.supervisor = supervisor
        self.requested = requested
        self.token = token
        self.owner_thread = threading.current_thread()
        self.event = threading.Event()
        self._lock = threading.Lock()
        self._upstream = None
        self._released = False

    def register(self) -> None:
        if not self.token:
            return
        with _PROXY_LEASE_LOCK:
            _PROXY_LEASES_BY_TOKEN.setdefault(self.token, set()).add(self)

    def bind_upstream(self, upstream) -> None:
        with self._lock:
            self._upstream = upstream
            cancelled = self.event.is_set()
        if cancelled:
            self._shutdown_upstream(upstream)

    def cancel(self) -> None:
        self.event.set()
        with self._lock:
            upstream = self._upstream
        if upstream is not None:
            self._shutdown_upstream(upstream)
        self.release()

    def release(self) -> None:
        with self._lock:
            if self._released:
                return
            self._released = True
        if self.token:
            with _PROXY_LEASE_LOCK:
                leases = _PROXY_LEASES_BY_TOKEN.get(self.token)
                if leases is not None:
                    leases.discard(self)
                    if not leases:
                        _PROXY_LEASES_BY_TOKEN.pop(self.token, None)
        self.supervisor.end_request(self.requested, owner_thread=self.owner_thread)

    @staticmethod
    def _shutdown_upstream(upstream) -> None:
        sock = getattr(upstream, "sock", None)
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        try:
            upstream.close()
        except OSError:
            pass


def _cancel_proxy_leases(token: str) -> int:
    if not token:
        return 0
    with _PROXY_LEASE_LOCK:
        leases = tuple(_PROXY_LEASES_BY_TOKEN.get(token, ()))
    for lease in leases:
        lease.cancel()
    return len(leases)


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #
class Handler(BaseHTTPRequestHandler):
    server_version = f"qwen-supervisor/{VERSION}"
    protocol_version = "HTTP/1.1"
    supervisor = None  # set in main()

    def log_message(self, fmt, *args):  # silence default stderr access log
        return

    def handle_one_request(self):
        """Serve one request, treating a dropped client as normal.

        A dashboard that cancels a request (or a curl that times out) leaves the
        socket closed mid-response. BaseHTTPRequestHandler lets that surface as
        a BrokenPipeError/ConnectionResetError traceback in stderr, which buries
        the real failures. A client hanging up is not a supervisor error.
        """
        try:
            super().handle_one_request()
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def _send(self, code: int, payload: dict) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except OSError:
            pass

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            return None
        if length <= 0:
            return {}
        try:
            raw = self.rfile.read(length)
        except OSError:
            return None
        try:
            body = json.loads(raw.decode("utf-8", "replace"))
        except ValueError:
            return None
        return body if isinstance(body, dict) else None

    def _read_body(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            return None, 400
        if length > MAX_PROXY_BODY_BYTES:
            return None, 413
        if length <= 0:
            return b"{}", None
        try:
            return self.rfile.read(length), None
        except OSError:
            return None, 400

    def _model_catalog(self) -> None:
        data = []
        for model_id, facts in ADVERTISED_MODELS.items():
            data.append(
                {
                    "id": model_id,
                    "object": "model",
                    "owned_by": "qwen-local",
                    "name": facts["name"],
                    "context_length": facts["context"],
                }
            )
        self._send(200, {"object": "list", "data": data})

    def _client_disconnected(self) -> bool:
        """Whether the downstream ACP proxy closed during a silent prefill."""
        cancel_event = getattr(self, "_proxy_cancel_event", None)
        if cancel_event is not None and cancel_event.is_set():
            return True
        try:
            readable, _, _ = select.select([self.connection], [], [], 0)
            if not readable:
                return False
            return self.connection.recv(1, socket.MSG_PEEK) == b""
        except (OSError, ValueError):
            return True

    def _write_stream_bytes(self, data: bytes) -> None:
        """Write proxy bytes while noticing a downstream close during backpressure."""
        remaining = memoryview(data)
        while remaining:
            if self._client_disconnected():
                raise ConnectionResetError("downstream client disconnected during stream")
            _, writable, _ = select.select([], [self.connection], [], 0.25)
            if not writable:
                continue
            try:
                sent = self.connection.send(remaining)
            except BlockingIOError:
                continue
            if sent <= 0:
                raise ConnectionResetError("downstream client closed during stream")
            remaining = remaining[sent:]

    def _iter_upstream(self, response):
        """Yield upstream bytes and cancel them when the client presses Stop.

        Reading ``response.read`` in this handler blocks until the model's first
        token. A stopped request therefore kept its lease (and made the next
        model switch look busy) for the whole prefill. A short reader thread
        keeps the socket read off this thread; a downstream close closes the
        upstream response and unwinds through ``_proxy_openai``'s ``finally``,
        releasing the route lease immediately.
        """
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
                    chunk = response.read(8192)
                    if not chunk:
                        emit(("end", None))
                        return
                    if not emit(("data", chunk)):
                        return
            except BaseException as exc:  # relayed to the request thread
                cancel_event = getattr(self, "_proxy_cancel_event", None)
                if stop.is_set() or (cancel_event is not None and cancel_event.is_set()):
                    # Closing the shared HTTPResponse while this reader is in
                    # read() can surface a protocol-teardown AttributeError.
                    # It is the expected tail of a client/Stop cancellation,
                    # not an upstream failure worth reporting as a traceback.
                    return
                emit(("error", exc))

        reader = threading.Thread(
            target=pump,
            name="local-model-upstream",
            daemon=True,
        )
        reader.start()
        try:
            while True:
                try:
                    kind, value = chunks.get(timeout=0.25)
                except queue.Empty:
                    if self._client_disconnected():
                        raise ConnectionResetError("client disconnected during model prefill")
                    continue
                if kind == "end":
                    return
                if kind == "error":
                    raise value
                yield value
        finally:
            stop.set()
            response.close()
            reader.join(timeout=1.0)

    def _open_upstream(self, connection, method: str, path: str, body: bytes, headers: dict):
        """Open *connection* while watching the downstream client.

        ``getresponse`` waits for the model's response headers, which oMLX does
        not send until prefill reaches its first generated token. Keep that call
        off this thread so a stopped request can close the upstream socket
        immediately instead of leaving the route lease active for the prefill.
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
                connection.request(method, path, body=body, headers=headers)
                emit(("response", connection.getresponse()))
            except BaseException as exc:  # relayed to the request thread
                emit(("error", exc))

        reader = threading.Thread(
            target=request_and_open,
            name="local-model-upstream-open",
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
                        raise ConnectionResetError("client disconnected before model headers")
                    continue
                if kind == "error":
                    raise value
                return value
        finally:
            stop.set()
            reader.join(timeout=1.0)

    def _proxy_openai(self, path: str, raw: bytes) -> None:
        """Ensure the requested model, then stream its loopback response."""
        try:
            body = json.loads(raw.decode("utf-8", "replace"))
        except ValueError:
            self._send(400, {"error": {"message": "invalid JSON request body"}})
            return
        if not isinstance(body, dict):
            self._send(400, {"error": {"message": "JSON request body must be an object"}})
            return
        model_id = body.get("model")
        model, requested = self.supervisor.resolve(model_id)
        if model is None:
            self._send(
                404,
                {"error": {"message": "unknown local model", "model": model_id}},
            )
            return
        # Lease before ensure(): a cold load plus prefill belongs to this
        # request too, and the reaper must not kill it between model_up and the
        # first upstream byte.
        if not self.supervisor.begin_request(requested):
            self._send(
                409,
                {"ok": False, "error": "stopping", "model": requested},
            )
            return
        request_lease = ProxyRequestLease(
            self.supervisor,
            requested,
            self.headers.get("X-KiroCrew-Cancel-Token", "").strip(),
        )
        request_lease.register()
        self._proxy_cancel_event = request_lease.event
        upstream = None
        response_started = False
        try:
            code, payload = self.supervisor.ensure(
                requested,
                START_MAX_SECONDS,
                admission_wait=ADMISSION_MAX_SECONDS,
                cancel_event=request_lease.event,
            )
            if code != 200:
                self._send(code, payload)
                return

            wire_model = WIRE_IDS.get(requested, requested)
            if wire_model != body.get("model"):
                body["model"] = wire_model
                raw = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

            headers = {}
            for name in (
                "Content-Type",
                "Accept",
                "Authorization",
                "X-KiroCrew-Cancel-Token",
            ):
                value = self.headers.get(name)
                if value:
                    headers[name] = value
            upstream = http.client.HTTPConnection(LOOPBACK, model.port, timeout=600)
            request_lease.bind_upstream(upstream)
            response = self._open_upstream(upstream, "POST", path, raw, headers)
            self.send_response(response.status)
            response_started = True
            for name in ("Content-Type", "Content-Encoding", "Cache-Control"):
                value = response.getheader(name)
                if value:
                    self.send_header(name, value)
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.flush()
            downstream = getattr(self, "connection", None)
            if downstream is not None:
                downstream.setblocking(False)
            self.close_connection = True
            for chunk in self._iter_upstream(response):
                self._write_stream_bytes(chunk)
        except (BrokenPipeError, ConnectionResetError):
            _logevent("proxy_cancelled", requested, "path=%s" % path)
        except (OSError, http.client.HTTPException) as exc:
            _logevent(
                "proxy_error",
                requested,
                "path=%s error=%s" % (path, type(exc).__name__),
                logging.ERROR,
            )
            if not response_started:
                self._send(502, {"error": {"message": "local model proxy failed"}})
        finally:
            if upstream is not None:
                upstream.close()
            request_lease.release()

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/healthz":
            self._send(200, {"ok": True, "version": VERSION})
        elif path == "/status":
            self._send(200, self.supervisor.status())
        elif path == "/capacity":
            self._send(
                200,
                {
                    "ok": True,
                    "capacity": self.supervisor.capacity_snapshot(),
                },
            )
        elif path == "/v1/models":
            self._model_catalog()
        else:
            self._send(404, {"ok": False, "error": "not_found"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path == "/__kirocrew/cancel":
            body = self._read_json()
            if body is None:
                self._send(400, {"ok": False, "error": "bad_request"})
                return
            token = body.get("token")
            if not isinstance(token, str) or not token or len(token) > 512:
                self._send(400, {"ok": False, "error": "bad_request"})
                return
            cancelled = _cancel_proxy_leases(token)
            _logevent("proxy_cancel", "-", "matched=%d" % cancelled)
            self._send(200, {"ok": True, "cancelled": cancelled})
            return
        if path in ("/v1/chat/completions", "/v1/responses"):
            raw, error_code = self._read_body()
            if error_code is not None:
                self.close_connection = True
                message = (
                    "request body too large" if error_code == 413 else "unreadable request body"
                )
                self._send(error_code, {"error": {"message": message}})
                return
            self._proxy_openai(path, raw)
            return
        body = self._read_json()
        if body is None:
            self._send(400, {"ok": False, "error": "bad_request"})
            return
        if path == "/ensure":
            code, payload = self.supervisor.ensure(
                body.get("model"),
                body.get("wait", 60.0),
                admission_wait=body.get("admission_wait", body.get("wait", 60.0)),
            )
        elif path == "/touch":
            code, payload = self.supervisor.touch(body.get("model"))
        elif path == "/config/idle-ttl":
            code, payload = self.supervisor.set_idle_ttl(
                body.get("owner"), body.get("seconds")
            )
        elif path == "/stop":
            code, payload = self.supervisor.stop(body.get("model"))
        elif path == "/unload":
            code, payload = self.supervisor.unload(body.get("model"))
        else:
            code, payload = 404, {"ok": False, "error": "not_found"}
        self._send(code, payload)


def main() -> int:
    _setup_logging()
    sup = Supervisor()
    for m in sup.models.values():
        _logevent(
            "probe_init", m.id, "port=%d state=%s" % (m.port, "up" if _healthy(m.port) else "down")
        )
    for alias, owner in ALIASES.items():
        _logevent("alias", alias, "owner=%s" % owner)
    Handler.supervisor = sup
    try:
        httpd = ThreadingHTTPServer((LOOPBACK, SUPERVISOR_PORT), Handler)
    except OSError as exc:
        _logevent(
            "bind_failed",
            "",
            "bind=%s:%d error=%s" % (LOOPBACK, SUPERVISOR_PORT, exc),
            logging.ERROR,
        )
        return 1
    httpd.daemon_threads = True

    def _shutdown(signum, _frame):
        _logevent("shutdown_signal", "", "signal=%d" % signum)
        sup.stop_flag.set()
        threading.Thread(target=httpd.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)
    try:
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
    except (AttributeError, ValueError):
        pass

    threading.Thread(target=sup.reaper_loop, daemon=True).start()
    _logevent(
        "supervisor_start",
        "",
        "bind=%s:%d ttl=%.0f interval=%.0f log=%s"
        % (LOOPBACK, SUPERVISOR_PORT, IDLE_TTL, REAP_INTERVAL, LOG_PATH),
    )
    try:
        httpd.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    _logevent("supervisor_stop", "", "bye")
    return 0


if __name__ == "__main__":
    sys.exit(main())
