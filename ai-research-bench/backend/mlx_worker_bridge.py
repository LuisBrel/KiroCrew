"""Manages the on-demand Plane 2 MLX worker (bender_bench.web.server on 127.0.0.1:8437)."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from runtime_config import RuntimeConfig

_KERNEL_LOCK = threading.Lock()
_LOCK_META_LOCK = threading.Lock()
_LOCK_STATE: dict[str, Any] = {"busy": False, "op": None, "started_at": None}


def kernel_lock_status() -> dict[str, Any]:
    with _LOCK_META_LOCK:
        started = _LOCK_STATE.get("started_at")
        elapsed = round(max(0.0, time.monotonic() - started), 2) if started is not None else 0.0
        return {
            "busy": bool(_LOCK_STATE.get("busy")),
            "op": _LOCK_STATE.get("op"),
            "elapsed_s": elapsed,
        }


def _worker_url(cfg: RuntimeConfig, path_and_query: str) -> str:
    return f"http://{cfg.worker_host}:{cfg.worker_port}{path_and_query}"


def _pid_file(cfg: RuntimeConfig) -> Path:
    return cfg.data_dir / "worker.pid"


def _log_file(cfg: RuntimeConfig) -> Path:
    return cfg.data_dir / "worker.log"


def worker_status(cfg: RuntimeConfig, timeout: float = 1.5) -> dict[str, Any]:
    url = _worker_url(cfg, "/health")
    req = urllib.request.Request(
        url,
        headers={"Host": f"{cfg.worker_host}:{cfg.worker_port}", "Accept": "application/json"},
        method="GET",
    )
    pid: int | None = None
    if _pid_file(cfg).is_file():
        try:
            meta = json.loads(_pid_file(cfg).read_text(encoding="utf-8"))
            pid = int(meta.get("pid")) if isinstance(meta, dict) and meta.get("pid") else None
        except (OSError, ValueError, TypeError):
            pid = None

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
            return {
                "state": "online",
                "port": cfg.worker_port,
                "host": cfg.worker_host,
                "pid": payload.get("pid") or pid,
                "mlx_python": str(cfg.mlx_python) if cfg.mlx_python else None,
                "mlx_python_exists": bool(cfg.mlx_python and cfg.mlx_python.is_file()),
                "kernel_lock": kernel_lock_status(),
                "detail": payload,
            }
    except Exception:
        return {
            "state": "offline",
            "port": cfg.worker_port,
            "host": cfg.worker_host,
            "pid": pid,
            "mlx_python": str(cfg.mlx_python) if cfg.mlx_python else None,
            "mlx_python_exists": bool(cfg.mlx_python and cfg.mlx_python.is_file()),
            "kernel_lock": kernel_lock_status(),
        }


def start_worker(cfg: RuntimeConfig) -> dict[str, Any]:
    current = worker_status(cfg, timeout=1.0)
    if current["state"] == "online":
        return {"ok": True, "status": "already_running", "worker": current}
    if not cfg.mlx_python or not cfg.mlx_python.is_file():
        return {
            "ok": False,
            "status": "mlx_python_missing",
            "error": "Configured MLX Python interpreter not found; set mlx_python in data/config.json.",
        }
    if not (cfg.engine_root / "src").is_dir():
        return {
            "ok": False,
            "status": "engine_missing",
            "error": f"Engine source directory missing at {cfg.engine_root / 'src'}",
        }

    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PYTHONPATH"] = str(cfg.engine_root / "src")
    env["AI_RESEARCH_BENCH_ROOT"] = str(cfg.engine_root)
    env["BENDER_BENCH_ROOT"] = str(cfg.engine_root)
    if cfg.base_model_path:
        env["AI_RESEARCH_BENCH_BASE_MODEL_PATH"] = str(cfg.base_model_path)
        env["BENDER_BASE_MODEL_PATH"] = str(cfg.base_model_path)

    log_fp = open(_log_file(cfg), "a", encoding="utf-8")
    proc = subprocess.Popen(
        [
            str(cfg.mlx_python),
            "-m",
            "ai_research_bench.web.server",
            "--host",
            cfg.worker_host,
            "--port",
            str(cfg.worker_port),
        ],
        cwd=str(cfg.engine_root),
        env=env,
        stdout=log_fp,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    _pid_file(cfg).write_text(
        json.dumps({"pid": proc.pid, "port": cfg.worker_port, "started_at": time.time()}),
        encoding="utf-8",
    )

    deadline = time.monotonic() + 12.0
    while time.monotonic() < deadline:
        st = worker_status(cfg, timeout=1.0)
        if st["state"] == "online":
            return {"ok": True, "status": "online", "worker": st}
        if proc.poll() is not None:
            return {
                "ok": False,
                "status": "exited",
                "error": f"MLX worker exited with code {proc.returncode}; inspect data/worker.log",
            }
        time.sleep(0.4)

    return {"ok": False, "status": "starting", "worker": worker_status(cfg, timeout=1.0)}


def stop_worker(cfg: RuntimeConfig) -> dict[str, Any]:
    pf = _pid_file(cfg)
    if not pf.is_file():
        return {"ok": True, "status": "not_running"}
    try:
        meta = json.loads(pf.read_text(encoding="utf-8"))
        pid = int(meta["pid"])
    except (OSError, ValueError, KeyError, TypeError):
        pf.unlink(missing_ok=True)
        return {"ok": True, "status": "not_running"}

    try:
        ps = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True, timeout=3)
        cmd = ps.stdout.strip()
        if "bender_bench.web.server" in cmd:
            os.kill(pid, signal.SIGTERM)
            deadline = time.monotonic() + 4.0
            while time.monotonic() < deadline:
                try:
                    os.kill(pid, 0)
                    time.sleep(0.15)
                except OSError:
                    break
            else:
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass
            pf.unlink(missing_ok=True)
            return {"ok": True, "status": "stopped", "pid": pid}
    except Exception:
        pass
    pf.unlink(missing_ok=True)
    return {"ok": True, "status": "stale_pid_cleared"}


def proxy_json(
    cfg: RuntimeConfig,
    method: str,
    path_and_query: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 30.0,
) -> tuple[int, dict[str, Any]]:
    url = _worker_url(cfg, path_and_query)
    raw = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Host": f"{cfg.worker_host}:{cfg.worker_port}",
        "Accept": "application/json",
        "X-KiroCrew-Proxy": "bender-bench",
    }
    if raw is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=raw, headers=headers, method=method)
    needs_lock = path_and_query.startswith("/api/action/") or path_and_query.startswith("/api/jimmy/")
    acquired = False
    if needs_lock:
        acquired = _KERNEL_LOCK.acquire(blocking=False)
        if not acquired:
            snap = kernel_lock_status()
            return 409, {
                "error": "kernel_busy",
                "op": snap.get("op"),
                "elapsed_s": snap.get("elapsed_s"),
                "detail": f"MLX kernel busy running {snap.get('op') or 'operation'} ({snap.get('elapsed_s', 0)}s).",
            }
        with _LOCK_META_LOCK:
            _LOCK_STATE["busy"] = True
            _LOCK_STATE["op"] = path_and_query
            _LOCK_STATE["started_at"] = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            return exc.code, json.loads(body)
        except ValueError:
            return exc.code, {"error": body}
    except Exception as exc:
        return 503, {
            "status": "worker_offline",
            "can_start": True,
            "error": f"MLX worker offline on {cfg.worker_host}:{cfg.worker_port}: {exc}",
        }
    finally:
        if acquired:
            with _LOCK_META_LOCK:
                _LOCK_STATE["busy"] = False
                _LOCK_STATE["op"] = None
                _LOCK_STATE["started_at"] = None
            _KERNEL_LOCK.release()
