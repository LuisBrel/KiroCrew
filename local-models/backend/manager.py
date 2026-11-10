"""Runtime adapter for the private local-model supervisor."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

APP_ROOT = Path(__file__).resolve().parent.parent
BUNDLED_RUNTIME = APP_ROOT / "runtime" / "qwen"
SERVICE_LABEL = "com.luisbrel.kirocrew-local-models"
LOOPBACK = "127.0.0.1"
MAX_WAIT_SECONDS = 240
STATUS_TIMEOUT = 3
# The supervisor waits for the stop script and then independently confirms the
# listener is closed. A 25-second client timeout made every slow Metal teardown
# look like a failure while the unload continued in the background.
ACTION_TIMEOUT = 360

MODEL_ALIASES = {
    "bolt": "nemotron-3.5-bolt-74b-a9b",
    "nemotron-3.5-bolt-74b-a9b": "nemotron-3.5-bolt-74b-a9b",
    "lightning": "nemotron-3.5-lightning-30b-a3b",
    "nemotron-3.5-lightning-30b-a3b-mtp": "nemotron-3.5-lightning-30b-a3b-mtp",
    "nemotron-3.5-lightning-30b-a3b": "nemotron-3.5-lightning-30b-a3b",
    "solstice": "qwen3.8-27b-solstice-oq4e",
    "solstice-q6": "qwen3.8-27b-solstice-oq6e",
    "qwen3.8-27b-solstice-oq4e": "qwen3.8-27b-solstice-oq4e",
    "qwen3.8-27b-solstice-oq6e": "qwen3.8-27b-solstice-oq6e",
    "qwen36": "qwen3.6-35b-a3b-oq4e-mtp",
    "qwen3.6-35b-a3b": "qwen3.6-35b-a3b-oq4e-mtp",
    "qwen3.6-35b-a3b-oq4e-mtp": "qwen3.6-35b-a3b-oq4e-mtp",
    "occamy": "occamy-1.0-oq6e-mtp",
    "occamy-q6": "occamy-1.0-oq6e-mtp",
    "occamy-1.0-oq6e-mtp": "occamy-1.0-oq6e-mtp",
    "bonsai": "ternary-bonsai-2-27b",
    "ternary-bonsai-2-27b": "ternary-bonsai-2-27b",
    "thinklite": "thinklite-27b-mlx-mtp",
    "thinklite-mtp": "thinklite-27b-mlx-mtp",
    "thinklite-27b-mlx-mtp": "thinklite-27b-mlx-mtp",
}

ADVERTISED_MODELS = [
    {
        "id": "nemotron-3.5-bolt-74b-a9b",
        "label": "Nemotron 3.5 Bolt 74B",
        "owner": "nemotron-3.5-bolt-74b-a9b",
        "context": 262_144,
        "weight": "heavy",
    },
    {
        "id": "nemotron-3.5-lightning-30b-a3b-mtp",
        "label": "Nemotron 3.5 Lightning 30B",
        "owner": "nemotron-3.5-bolt-74b-a9b",
        "context": 1_048_576,
        "weight": "shared-oMLX",
    },
    {
        "id": "qwen3.8-27b-solstice-oq4e",
        "label": "Qwen3.8 Solstice 27B Q4",
        "owner": "nemotron-3.5-bolt-74b-a9b",
        "context": 1_048_576,
        "weight": "shared-oMLX",
    },
    {
        "id": "qwen3.8-27b-solstice-oq6e",
        "label": "Qwen3.8 Solstice 27B Q6",
        "owner": "nemotron-3.5-bolt-74b-a9b",
        "context": 1_048_576,
        "weight": "shared-oMLX",
    },
    {
        "id": "qwen3.6-35b-a3b-oq4e-mtp",
        "label": "Qwen3.6 35B A3B oQ4e MTP",
        "owner": "nemotron-3.5-bolt-74b-a9b",
        "context": 262_144,
        "weight": "shared-oMLX",
    },
    {
        "id": "occamy-1.0-oq6e-mtp",
        "label": "Occamy 1.0 35B A3B oQ6e MTP",
        "owner": "nemotron-3.5-bolt-74b-a9b",
        "context": 262_144,
        "weight": "shared-oMLX",
    },
    {
        "id": "ternary-bonsai-2-27b",
        "label": "Ternary Bonsai 2 27B",
        "owner": "ternary-bonsai-2-27b",
        "context": 262_144,
        "weight": "light",
    },
    {
        "id": "thinklite-27b-mlx-mtp",
        "label": "Thinklite 27B MLX 4-bit + MTP",
        "owner": "thinklite-27b-mlx-mtp",
        "context": 65_536,
        "weight": "dedicated-MLX",
    },
]


class SupervisorError(RuntimeError):
    """A bounded, user-visible local-model runtime failure."""


def _home_dir() -> Path:
    configured = os.environ.get("KIROCREW_HOME", "").strip()
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".kiro" / "crew"


RUNTIME_DIR = _home_dir() / "apps" / "local-models" / "data" / "runtime"
LOG_PATH = RUNTIME_DIR / "supervisor.log"
LAUNCH_AGENT = Path.home() / "Library" / "LaunchAgents" / f"{SERVICE_LABEL}.plist"
START_LOCK = threading.Lock()


def canonical_model(value: object, *, allow_all: bool = False) -> str:
    model = str(value or "").strip()
    if allow_all and model == "all":
        return model
    canonical = MODEL_ALIASES.get(model)
    if not canonical:
        raise SupervisorError(f"unknown local model: {model or '(empty)'}")
    return canonical


def _runtime_files() -> list[Path]:
    launchers = sorted((BUNDLED_RUNTIME / "launchers").glob("*.sh"))
    return [
        BUNDLED_RUNTIME / "qwen_supervisor.py",
        BUNDLED_RUNTIME / "qwenctl",
        BUNDLED_RUNTIME / "stack-doctor.sh",
        BUNDLED_RUNTIME / "omlx-dflash-patch.py",
        BUNDLED_RUNTIME / "lilicorr-drafter-patch.py",
        *launchers,
    ]


def sync_runtime() -> None:
    """Copy the declared runtime surface into writable app data."""
    (RUNTIME_DIR / "launchers").mkdir(parents=True, exist_ok=True)
    for source in _runtime_files():
        if not source.is_file():
            raise SupervisorError(f"bundled runtime file is missing: {source.name}")
        target = RUNTIME_DIR / source.relative_to(BUNDLED_RUNTIME)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or target.read_bytes() != source.read_bytes():
            shutil.copy2(source, target)
        if source.suffix in {".sh", ".py"} or source.name == "qwenctl":
            target.chmod(target.stat().st_mode | 0o111)


def supervisor_url(path: str) -> str:
    port = os.environ.get("QWEN_SUPERVISOR_PORT", "8199").strip()
    return f"http://{LOOPBACK}:{port}{path}"


def _request_json(path: str, *, method: str = "GET", body: dict[str, Any] | None = None,
                  timeout: float = STATUS_TIMEOUT) -> dict[str, Any]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(supervisor_url(path), data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read(256 * 1024))
    except urllib.error.HTTPError as exc:
        try:
            payload = json.loads(exc.read(64 * 1024))
        except (ValueError, OSError):
            payload = {"error": f"supervisor HTTP {exc.code}"}
        error = payload.get("error") or payload.get("code") or f"HTTP {exc.code}"
        detail = payload.get("detail")
        message = f"{error}: {detail}" if detail and detail != error else str(error)
        raise SupervisorError(message) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise SupervisorError("local-model supervisor is not reachable") from exc
    except (ValueError, UnicodeError) as exc:
        raise SupervisorError("local-model supervisor returned invalid JSON") from exc
    if not isinstance(payload, dict):
        raise SupervisorError("local-model supervisor returned an invalid response")
    return payload


def _supervisor_env() -> dict[str, str]:
    """Build a credential-free environment for the child supervisor."""
    return {
        "HOME": str(Path.home()),
        "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
        "QWEN_WORKSPACE": str(RUNTIME_DIR),
        "QWEN_SUPERVISOR_LOG": str(LOG_PATH),
        "QWEN_IDLE_TTL_OMLX_SECONDS": os.environ.get("QWEN_IDLE_TTL_OMLX_SECONDS", "3600"),
        "PYTHONUNBUFFERED": "1",
    }


def is_healthy() -> bool:
    try:
        payload = _request_json("/healthz", timeout=1.5)
    except SupervisorError:
        return False
    return payload.get("ok") is True


def ensure_supervisor() -> None:
    """Start the loopback supervisor once when no service owns it."""
    if is_healthy():
        return
    with START_LOCK:
        if is_healthy():
            return
        if LAUNCH_AGENT.is_file():
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                if is_healthy():
                    return
                time.sleep(0.2)
            raise SupervisorError(f"{SERVICE_LABEL} is installed but not healthy")
        sync_runtime()
        out = (RUNTIME_DIR / "supervisor.out.log").open("ab")
        err = (RUNTIME_DIR / "supervisor.err.log").open("ab")
        try:
            subprocess.Popen(
                ["/usr/bin/python3", str(RUNTIME_DIR / "qwen_supervisor.py")],
                cwd=RUNTIME_DIR,
                env=_supervisor_env(),
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=err,
                start_new_session=True,
                close_fds=True,
            )
        finally:
            out.close()
            err.close()
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if is_healthy():
                return
            time.sleep(0.2)
    raise SupervisorError("local-model supervisor did not become healthy")


def status() -> dict[str, Any]:
    ensure_supervisor()
    payload = _request_json("/status")
    payload["advertised"] = ADVERTISED_MODELS
    payload["runtime"] = {
        "workspace": str(RUNTIME_DIR),
        "service": SERVICE_LABEL,
        "proxy": supervisor_url("/v1"),
    }
    return payload


def ensure_model(model: object, wait: object = 20) -> dict[str, Any]:
    canonical = canonical_model(model)
    try:
        seconds = max(1, min(MAX_WAIT_SECONDS, int(wait)))
    except (TypeError, ValueError):
        seconds = 10
    ensure_supervisor()
    return _request_json(
        "/ensure",
        method="POST",
        body={"model": canonical, "wait": seconds},
        timeout=seconds + 4,
    )


def stop_model(model: object) -> dict[str, Any]:
    target = canonical_model(model, allow_all=True)
    ensure_supervisor()
    return _request_json(
        "/stop",
        method="POST",
        body={"model": target},
        timeout=ACTION_TIMEOUT,
    )


def unload_model(model: object) -> dict[str, Any]:
    """Free one route while leaving the shared oMLX server available."""
    target = canonical_model(model)
    ensure_supervisor()
    return _request_json(
        "/unload",
        method="POST",
        body={"model": target},
        timeout=ACTION_TIMEOUT,
    )


def set_idle_ttl(owner: object, seconds: object) -> dict[str, Any]:
    """Persist an owner's idle-unload interval in the supervisor runtime."""
    canonical = canonical_model(owner)
    try:
        ttl = float(seconds)
    except (TypeError, ValueError) as exc:
        raise SupervisorError("idle TTL must be a number") from exc
    ensure_supervisor()
    return _request_json(
        "/config/idle-ttl",
        method="POST",
        body={"owner": canonical, "seconds": ttl},
        timeout=STATUS_TIMEOUT,
    )


def doctor() -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    supervisor_status: dict[str, Any] | None = None

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "ok": ok, "detail": detail})

    add("supervisor", is_healthy(), "127.0.0.1:8199" if is_healthy() else "not reachable")
    add("runtime", (RUNTIME_DIR / "qwen_supervisor.py").is_file(), str(RUNTIME_DIR))
    add("model store", (Path.home() / "models").is_dir(), str(Path.home() / "models"))
    add("oMLX", Path("/opt/homebrew/opt/omlx/bin/omlx").is_file(), "Homebrew oMLX")
    if is_healthy():
        try:
            supervisor_status = _request_json("/status")
            add(
                "status",
                supervisor_status.get("ok") is True,
                f"{len(supervisor_status.get('models') or {})} owners",
            )
            catalog = _request_json("/v1/models")
            catalog_ids = {
                str(item.get("id"))
                for item in catalog.get("data") or []
                if isinstance(item, dict) and item.get("id")
            }
            advertised_ids = {model["id"] for model in ADVERTISED_MODELS}
            missing = sorted(advertised_ids - catalog_ids)
            add(
                "route catalog",
                not missing,
                f"{len(advertised_ids)} advertised routes"
                if not missing
                else f"missing: {', '.join(missing)}",
            )
            status_routes = supervisor_status.get("routes") or {}
            missing_routes = sorted(
                model["id"]
                for model in ADVERTISED_MODELS
                if model["id"] not in status_routes
            )
            add(
                "route inventory",
                not missing_routes,
                "all advertised routes have status"
                if not missing_routes
                else f"missing status: {', '.join(missing_routes)}",
            )
            capacity = supervisor_status.get("capacity")
            capacity_ok = (
                isinstance(capacity, dict)
                and isinstance(capacity.get("max_resident_routes"), int)
                and isinstance(capacity.get("resident_route_count"), int)
                and isinstance(capacity.get("queued_admissions"), int)
            )
            add(
                "capacity ledger",
                capacity_ok,
                (
                    f"{capacity.get('resident_route_count')} resident, "
                    f"{capacity.get('queued_admissions')} queued, "
                    f"{capacity.get('remaining_route_slots')} slot(s) free"
                    if capacity_ok
                    else "supervisor did not return authoritative capacity"
                ),
            )
        except SupervisorError as exc:
            add("status", False, str(exc))
    return {"ok": all(item["ok"] for item in checks), "checks": checks}


def logs(limit: object = 80) -> dict[str, Any]:
    try:
        count = max(1, min(300, int(limit)))
    except (TypeError, ValueError):
        count = 80
    if not LOG_PATH.is_file():
        return {"path": str(LOG_PATH), "lines": []}
    raw = LOG_PATH.read_bytes()
    text = raw[-128 * 1024:].decode("utf-8", "replace")
    lines = text.splitlines()[-count:]
    return {"path": str(LOG_PATH), "lines": lines}
