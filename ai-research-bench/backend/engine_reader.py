"""Python 3.12 stdlib readers for AI Research Bench and shared runtime artifacts.

Never imports ``mlx`` or fabricates unavailable runtime telemetry: missing files
or metrics are reported explicitly as ``unknown`` or ``None``.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import shutil
import socket
import sqlite3
import stat
import tempfile
import time
import urllib.error
import urllib.request
from collections import deque
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from typing import Any, BinaryIO, Optional

from runtime_config import RuntimeConfig

_LOCAL_MODELS_URL = "http://127.0.0.1:8199"
# Use only direct HTTP so proxy settings and redirects cannot leave loopback.
_LOCAL_MODELS_HTTP = urllib.request.OpenerDirector()
_LOCAL_MODELS_HTTP.add_handler(urllib.request.HTTPHandler())
_LOCAL_MODELS_HTTP.add_handler(urllib.request.HTTPDefaultErrorHandler())
_LOCAL_MODELS_HTTP.add_handler(urllib.request.HTTPErrorProcessor())

_STORAGE_DIRS = (
    "models",
    "outputs",
    "papers",
    "reports",
    "export",
    "experiments",
    "patches",
    "cartridges",
    "ledger",
    "checkpoints",
)

_BENCHMARK_SUITES = [
    {"id": "gsm8k", "name": "GSM8K", "category": "Mathematical Reasoning", "metric": "accuracy", "default_samples": 50},
    {"id": "math500", "name": "MATH-500", "category": "Competition Math", "metric": "accuracy", "default_samples": 50},
    {"id": "aime2024", "name": "AIME 2024", "category": "Olympiad Math", "metric": "accuracy", "default_samples": 30},
    {"id": "arc_challenge", "name": "ARC-Challenge", "category": "Scientific Deduction", "metric": "accuracy", "default_samples": 50},
    {"id": "ifeval", "name": "IFEval", "category": "Strict Instruction Following", "metric": "accuracy", "default_samples": 50},
    {"id": "humaneval", "name": "HumanEval", "category": "Code Synthesis", "metric": "pass@1", "default_samples": 50},
    {"id": "humaneval_plus", "name": "HumanEval+", "category": "Code Synthesis (Hard)", "metric": "pass@1", "default_samples": 50},
    {"id": "livecodebench", "name": "LiveCodeBench", "category": "Competitive Algorithms", "metric": "pass@1", "default_samples": 50},
    {"id": "gsm_symbolic", "name": "GSM-Symbolic", "category": "Symbolic Invariance", "metric": "accuracy", "default_samples": 50},
    {"id": "gpqa", "name": "GPQA Diamond", "category": "PhD Science", "metric": "accuracy", "default_samples": 50},
    {"id": "bbh", "name": "BIG-Bench Hard", "category": "Algorithmic Deduction", "metric": "accuracy", "default_samples": 50},
    {"id": "simpleqa", "name": "SimpleQA", "category": "Factual Calibration", "metric": "accuracy", "default_samples": 50},
    {"id": "mmlu_pro", "name": "MMLU-Pro", "category": "10-Choice STEM", "metric": "accuracy", "default_samples": 50},
    {"id": "agentic_tool_calling", "name": "Agentic Tool-Calling", "category": "JSON Schema & Tools", "metric": "accuracy", "default_samples": 50},
    {"id": "gui_grounding", "name": "GUI Grounding", "category": "Spatial Coordinates", "metric": "accuracy", "default_samples": 50},
]


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _dir_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    total = 0
    for root, _, files in os.walk(path, followlinks=False):
        for fname in files:
            fp = Path(root) / fname
            try:
                if not fp.is_symlink():
                    total += fp.stat().st_size
            except OSError:
                continue
    return total


def _open_regular(path: Path, *, dir_fd: int | None = None) -> BinaryIO:
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dir_fd)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError("expected a regular file")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def _loopback_status(port: int) -> str:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.4):
            return "online"
    except (ConnectionRefusedError, TimeoutError):
        return "offline"
    except OSError:
        return "unknown"


def _decode_metal_lease(file: BinaryIO) -> dict[str, Any] | None:
    max_bytes = 64 * 1024
    raw = file.read(max_bytes + 1)
    if len(raw) > max_bytes:
        return None
    lease = json.loads(raw)
    return lease if isinstance(lease, dict) and lease else None


class LocalModelsUnavailable(RuntimeError):
    """The Local Models status endpoint could not provide a route snapshot."""


def _local_models_snapshot(timeout: float) -> tuple[list[dict[str, Any]], Any]:
    request = urllib.request.Request(f"{_LOCAL_MODELS_URL}/status", method="GET")
    with _LOCAL_MODELS_HTTP.open(request, timeout=timeout) as response:
        payload = json.load(response)

    routes = payload.get("routes") if isinstance(payload, dict) else None
    if isinstance(routes, dict) and all(isinstance(route, dict) for route in routes.values()):
        routes = [{**route, "id": route_id} for route_id, route in routes.items()]
    if not isinstance(routes, list) or not all(isinstance(route, dict) for route in routes):
        raise ValueError("invalid Local Models routes")
    return [route for route in routes if route.get("loaded") is True], payload.get("capacity")


def read_local_models_status(timeout: float = 0.6) -> dict[str, Any]:
    try:
        routes, capacity = _local_models_snapshot(timeout)
    except (OSError, HTTPException, ValueError, RecursionError) as exc:
        reason = exc.reason if isinstance(exc, urllib.error.URLError) else exc
        return {
            "status": "offline" if isinstance(reason, (ConnectionRefusedError, TimeoutError)) else "unknown",
            "resident_routes": [],
            "total_resident_bytes": 0,
            "total_resident_gb": None,
            "capacity": None,
        }

    resident_routes = []
    total_bytes = 0
    for route in routes:
        size_bytes = route.get("actual_size_bytes") or route.get("estimated_size_bytes")
        size_gb = None
        if type(size_bytes) is int and size_bytes >= 0:
            total_bytes += size_bytes
            size_gb = round(size_bytes / 1_000_000_000, 2)
        else:
            size_bytes = None
        resident_routes.append({
            **{key: route.get(key) for key in ("id", "owner", "port", "state", "active_requests", "ttl")},
            "size_bytes": size_bytes,
            "size_gb": size_gb,
        })
    return {
        "status": "online",
        "resident_routes": resident_routes,
        "total_resident_bytes": total_bytes,
        "total_resident_gb": round(total_bytes / 1_000_000_000, 2),
        "capacity": capacity,
    }


def unload_idle_omlx_routes(confirm_idle: bool = False, timeout: float = 5.0) -> dict[str, Any]:
    if confirm_idle is not True:
        raise ValueError("confirm_idle must be True")
    try:
        routes, _ = _local_models_snapshot(timeout)
    except (OSError, HTTPException, ValueError, RecursionError) as exc:
        raise LocalModelsUnavailable("Local Models status unavailable") from exc

    unloaded = []
    skipped_busy = []
    errors = []
    for route in routes:
        route_id = route.get("id")
        active_requests = route.get("active_requests")
        if not isinstance(route_id, str) or not route_id.strip():
            errors.append({"id": None, "error": "invalid route id"})
        elif type(active_requests) is not int or active_requests < 0:
            errors.append({"id": route_id, "error": "invalid active_requests"})
        elif active_requests > 0:
            skipped_busy.append(route_id)
        else:
            request = urllib.request.Request(
                f"{_LOCAL_MODELS_URL}/unload",
                data=json.dumps({"model": route_id}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with _LOCAL_MODELS_HTTP.open(request, timeout=timeout):
                    unloaded.append(route_id)
            except (OSError, HTTPException) as exc:
                errors.append({"id": route_id, "error": str(exc)})
    return {"ok": True, "unloaded": unloaded, "skipped_busy": skipped_busy, "errors": errors}


def read_fusion_status(cfg: RuntimeConfig) -> dict[str, Any]:
    try:
        with _open_regular(cfg.runtime_dir / "metal_lease.json") as file:
            lease = _decode_metal_lease(file)
    except (OSError, ValueError, RecursionError):
        lease = None

    ports = {"harkness_studio": 8420, "mlx_daemon": 8000, "omlx": 8199}
    services: dict[str, dict[str, Any]] = {}
    for name, port in ports.items():
        st = _loopback_status(port)
        if name == "mlx_daemon" and st == "online":
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=0.4) as resp:
                    if resp.status != 200:
                        st = "port_conflict"
            except (urllib.error.URLError, OSError, TimeoutError):
                st = "port_conflict"
        services[name] = {"status": st, "host": "127.0.0.1", "port": port}
    return {
        "metal_lease": lease,
        "lease_status": "available" if lease is not None else "unknown",
        "services": services,
        "local_models": read_local_models_status(),
    }


def _lease_pid_status(pid: Any) -> str:
    if type(pid) is not int or pid <= 0:
        return "unknown"
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return "dead"
    except PermissionError:
        return "live"
    except (OSError, OverflowError):
        return "unknown"
    return "live"


def _lease_expired(lease: dict[str, Any]) -> bool:
    acquired_at, ttl = lease.get("acquired_at"), lease.get("ttl_sec")
    if not isinstance(acquired_at, str) or type(ttl) is not int or ttl <= 0:
        return False
    try:
        acquired = datetime.fromisoformat(acquired_at)
        return acquired.tzinfo is not None and (datetime.now(timezone.utc) - acquired).total_seconds() >= ttl
    except (ValueError, OverflowError):
        return False


def _file_version(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def release_fusion_lease(cfg: RuntimeConfig, confirm_stale: Any) -> tuple[int, dict[str, Any]]:
    if confirm_stale is not True:
        return 400, {"error": "confirm_stale must be true"}

    path = cfg.runtime_dir / "metal_lease.json"
    try:
        with _open_regular(path) as file:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            original = _file_version(os.fstat(file.fileno()))
            lease = _decode_metal_lease(file)
            if lease is None:
                return 409, {"error": "lease_unverifiable"}
            pid_status = _lease_pid_status(lease.get("pid"))
            if pid_status == "live":
                return 409, {"error": "lease_holder_live"}
            if pid_status != "dead" and not _lease_expired(lease):
                return 409, {"error": "lease_staleness_unverified"}
            # Recheck the named file in case a producer replaced or updated it.
            if _file_version(path.lstat()) != original:
                return 409, {"error": "lease_changed"}
            path.unlink()
    except FileNotFoundError:
        return 200, {"ok": True, "released": False, "status": "no_lease"}
    except BlockingIOError:
        return 409, {"error": "lease_busy"}
    except (OSError, ValueError, RecursionError):
        return 409, {"error": "lease_unverifiable"}
    return 200, {"ok": True, "released": True, "status": "released"}


def read_fusion_receipts(
    cfg: RuntimeConfig, track: str | None = None, limit: int = 50, offset: int = 0, *, latest: bool = False,
    project: str | None = None,
) -> dict[str, Any]:
    """Page matching JSON objects in ledger order, skipping unreadable records."""
    if limit < 0 or offset < 0:
        raise ValueError("limit and offset must be non-negative integers")
    if latest and limit + offset > 1000:
        raise ValueError("latest receipt window is limited to 1,000")

    receipts: list[dict[str, Any]] = []
    recent: deque[dict[str, Any]] = deque(maxlen=limit + offset if latest else 0)
    profile = project_summary(cfg, project) if project is not None else None
    total = 0
    status = "available"
    try:
        with _open_regular(cfg.runtime_dir / "eval_receipt_v1.jsonl") as file:
            for line in file:
                try:
                    receipt = json.loads(line)
                except (ValueError, RecursionError):
                    continue
                if not isinstance(receipt, dict) or (track is not None and receipt.get("track") != track):
                    continue
                if project is not None:
                    match = _campaign_match(cfg, profile, receipt)
                    if match is None:
                        continue
                    receipt = {**receipt, "campaign_match": match}
                if latest:
                    recent.append(receipt)
                elif total >= offset and len(receipts) < limit:
                    receipts.append(receipt)
                total += 1
    except OSError:
        status = "unknown"
    if latest:
        receipts = list(reversed(recent))[offset:offset + limit]
    result = {"status": status, "total": total, "limit": limit, "offset": offset, "track": track, "receipts": receipts}
    if project is not None:
        result["project"] = project
    return result


def read_fusion_adapters(cfg: RuntimeConfig, project: str | None = None) -> dict[str, Any]:
    root = cfg.harness_dir / "loras"
    active: Any = None
    pointer = root / "ACTIVE"
    try:
        if pointer.is_symlink():
            active = os.readlink(pointer)
        else:
            with _open_regular(pointer) as file:
                raw = file.read().decode("utf-8").strip()
            if raw:
                try:
                    active = json.loads(raw)
                except ValueError:
                    active = raw
    except (OSError, ValueError):
        pass

    manifest = None
    try:
        with _open_regular(root / "adapter_manifest.json") as file:
            manifest = json.load(file)
    except (OSError, ValueError):
        pass

    try:
        with _open_regular(cfg.runtime_dir / "serving_candidate_v1.json") as file:
            serving_candidate = json.load(file)
        if not isinstance(serving_candidate, dict):
            serving_candidate = None
    except (OSError, ValueError, RecursionError):
        serving_candidate = None

    profile = project_summary(cfg, project) if project is not None else None
    if project is not None:
        active = active if isinstance(active, dict) and _campaign_match(cfg, profile, active) else None
        serving_candidate = serving_candidate if serving_candidate and _campaign_match(cfg, profile, serving_candidate) else None
        manifest = None  # Legacy manifests are platform-wide; project authority comes from the matched artifact records.
    result: dict[str, Any] = {
        "active": active,
        "manifest": manifest,
        "serving_candidate": serving_candidate,
    }
    for name in ("staging", "quarantine"):
        directory = root / f"_{name}"
        try:
            if directory.is_symlink():
                result[name] = None
            else:
                result[name] = sorted(entry.name for entry in directory.iterdir()
                                      if project is None or (entry.is_dir() and not entry.is_symlink()
                                          and _campaign_match(cfg, profile, _object(entry / "fusion_artifact_v1.json"))))
        except FileNotFoundError:
            result[name] = []
        except OSError:
            result[name] = None
    if project is not None:
        result["project"] = project
    return result


def _storage_usage(path: Path) -> tuple[int, int]:
    info = path.lstat()
    if stat.S_ISREG(info.st_mode):
        return 1, info.st_size
    if not stat.S_ISDIR(info.st_mode):
        raise OSError("expected a regular file or directory")

    def fail(error: OSError) -> None:
        raise error

    count = size = 0
    for directory, dirs, files in path.walk(on_error=fail, follow_symlinks=False):
        if directory == path:
            count = len(dirs) + len(files)
        for name in files:
            entry = (directory / name).lstat()
            if stat.S_ISREG(entry.st_mode):
                size += entry.st_size
    return count, size


def read_harness_storage(cfg: RuntimeConfig) -> dict[str, Any]:
    """Count direct entries and measure recursive logical file sizes in decimal MB."""
    entries = []
    for name in ("kv_cache", "snapshots", "loras", "traces", "sessions", "telemetry.db"):
        path = cfg.harness_dir / name
        try:
            count, size = _storage_usage(path)
            status = "available"
        except FileNotFoundError:
            count = size = None
            status = "unknown" if path.exists() else "missing"
        except OSError:
            count = size = None
            status = "unknown"
        entries.append({
            "name": name, "status": status, "entry_count": count, "size_bytes": size,
            "size_mb": size / 1_000_000 if size is not None else None,
        })
    return {"entries": entries}


def _active_project_file(cfg: RuntimeConfig) -> Path:
    return cfg.data_dir / "active_project.json"


_CAMPAIGN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}\Z")
CAMPAIGN_LIFECYCLE_STATUSES = ("active", "deprecated", "archive_requested")


def _campaign_lifecycle_file(cfg: RuntimeConfig, path: Path) -> Path:
    # Aliases must not bypass the lifecycle of the canonical campaign.
    relative = path.resolve().relative_to((cfg.engine_root / "outputs").resolve())
    return cfg.data_dir / "campaign_lifecycle" / relative.parent / f"{relative.name}.json"


def _campaign_lifecycle(cfg: RuntimeConfig, path: Path) -> dict[str, str | None]:
    saved = _object(_campaign_lifecycle_file(cfg, path))
    status = saved.get("lifecycle_status")
    return {
        "lifecycle_status": status if status in CAMPAIGN_LIFECYCLE_STATUSES else "active",
        "status_updated_at": saved.get("status_updated_at") if status in CAMPAIGN_LIFECYCLE_STATUSES else None,
    }


def set_campaign_lifecycle(cfg: RuntimeConfig, project: str, status: str) -> dict[str, Any]:
    path = _resolve_project_dir(cfg, project)
    if path is None:
        raise ValueError("Unknown campaign")
    if status not in CAMPAIGN_LIFECYCLE_STATUSES:
        raise ValueError("Unknown campaign status")
    target = _campaign_lifecycle_file(cfg, path)
    target.parent.mkdir(parents=True, exist_ok=True)
    entry = {"lifecycle_status": status, "status_updated_at": datetime.now(timezone.utc).isoformat()}
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(entry, file)
            file.flush()
            os.fsync(file.fileno())
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
    return {"ok": True, "project": project, **entry}


def get_active_project(cfg: RuntimeConfig) -> str:
    data = _read_json(_active_project_file(cfg))
    saved = data.get("active_project") if isinstance(data, dict) else None
    if isinstance(saved, str) and _resolve_project_dir(cfg, saved) is not None:
        return saved
    projects = list_projects(cfg)
    return next((project["id"] for project in projects if project["lifecycle_status"] == "active"),
                projects[0]["id"] if projects else "proto")


def set_active_project(cfg: RuntimeConfig, project_id: str) -> str:
    chosen = project_id.strip()
    if _resolve_project_dir(cfg, chosen) is None:
        raise ValueError("Unknown campaign")
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=cfg.data_dir, delete=False) as file:
        file_path = Path(file.name)
        try:
            json.dump({"active_project": chosen}, file)
            file.flush()
            os.replace(file_path, _active_project_file(cfg))
        finally:
            file_path.unlink(missing_ok=True)
    return chosen


def _object(path: Path) -> dict[str, Any]:
    data = _read_json(path)
    return data if isinstance(data, dict) else {}


def _model_key(model: Any) -> str:
    return Path(model.strip()).name.casefold().replace("_", "-") if isinstance(model, str) else ""


def _campaign_profile(cfg: RuntimeConfig, path: Path) -> dict[str, Any]:
    meta = _object(path / "PROJECT_METADATA.json")
    evals = path / "02_findings_and_evaluations"
    baseline = _object(evals / "BASELINE_SCORECARD.json")
    comparison = _object(evals / "HEAD_TO_HEAD_SCORECARD.json")
    paired = _object(evals / "PAIRED_BEHAVIOR.json")
    archival = path / "04_cloud_archives_and_weights"
    serving = _object(archival / "isolated-serving-verification.json")
    model_ids = list(meta["model_ids"]) if isinstance(meta.get("model_ids"), list) else []
    model_ids.extend((
        meta.get("model_id"), meta.get("base_model"), meta.get("base_model_path"), baseline.get("model_id"),
        baseline.get("checkpoint_path"), baseline.get("source_checkpoint"), comparison.get("base_model"),
        paired.get("model_id"), serving.get("server_model"),
    ))
    model_ids = list(dict.fromkeys(Path(value.strip()).name for value in model_ids if isinstance(value, str) and value.strip()))

    checkpoint = None
    for value in (meta.get("base_model_path"), baseline.get("checkpoint_path"), baseline.get("source_checkpoint")):
        if not isinstance(value, str) or not value.strip():
            continue
        candidate = Path(value).expanduser()
        candidate = candidate if candidate.is_absolute() else cfg.engine_root / candidate
        try:
            local_model = _inspect_model(candidate.name, candidate, candidate.resolve(), "campaign_checkpoint")
        except (OSError, RuntimeError):
            continue
        if local_model is not None and local_model["weights_status"] == "weights_ready":
            checkpoint = str(candidate.resolve())
            break
    paired_complete = paired.get("status") == "complete" and isinstance(paired.get("scores"), dict)
    return {
        "id": path.name,
        **_campaign_lifecycle(cfg, path),
        "name": meta.get("display_name") or path.name.replace("_", " ").replace("-", " ").title(),
        "base_architecture": meta.get("architecture") or baseline.get("architecture") or "",
        "parameters": meta.get("parameters") or baseline.get("parameters") or "",
        "scorecards_count": sum(file.is_file() for file in evals.glob("*.json")),
        "generation_count": sum(file.is_file() for file in evals.glob("generation_*_scorecard.json")),
        "has_head_to_head": bool(comparison),
        "has_paired_evaluation": paired_complete,
        "model_ids": model_ids,
        "checkpoint_path": checkpoint,
        "swarm_supported": checkpoint is not None and bool(meta.get("base_model_path") or baseline.get("checkpoint_path")),
    }


def list_projects(cfg: RuntimeConfig) -> list[dict[str, Any]]:
    outputs = cfg.engine_root / "outputs"
    if not outputs.is_dir():
        return []
    seen_real: set[Path] = set()
    items: list[dict[str, Any]] = []
    candidates = sorted(
        outputs.iterdir(),
        key=lambda p: (0 if "proto" in p.name else (1 if "nemotron" in p.name else 2), p.name),
    )
    for p in candidates:
        if _resolve_project_dir(cfg, p.name) is None:
            continue
        real = p.resolve()
        if real in seen_real or (p.is_symlink() and real.parent == outputs.resolve()):
            continue
        seen_real.add(real)
        items.append(_campaign_profile(cfg, p))
    return items


def _resolve_project_dir(cfg: RuntimeConfig, pid: str) -> Optional[Path]:
    outputs = cfg.engine_root / "outputs"
    if not _CAMPAIGN_ID.fullmatch(pid):
        return None
    direct = outputs / pid
    try:
        if direct.is_dir() and direct.resolve().is_relative_to(outputs.resolve()):
            return direct
    except (OSError, RuntimeError):
        pass
    return None


def project_summary(cfg: RuntimeConfig, project: str) -> dict[str, Any] | None:
    path = _resolve_project_dir(cfg, project)
    return _campaign_profile(cfg, path) if path is not None else None


def _campaign_match(cfg: RuntimeConfig, profile: dict[str, Any] | None, record: dict[str, Any]) -> str | None:
    if profile is None:
        return None
    requested = profile["id"]
    run_id = record.get("run_id")
    if isinstance(run_id, str) and run_id.startswith("campaign:"):
        return "campaign" if run_id.split(":", 2)[1] == requested else None
    for key in ("project_id", "project_slug", "project", "active_project", "experiment_id"):
        recorded = record.get(key)
        if isinstance(recorded, str) and recorded:
            if key == "experiment_id" and _resolve_project_dir(cfg, recorded) is None:
                continue
            return "campaign" if recorded == requested else None
    for key in ("evidence_path", "dossier_path", "report_path", "rel_path"):
        value = record.get(key)
        if not isinstance(value, str) or not value:
            continue
        path = Path(value)
        if path.is_absolute():
            if not path.is_relative_to(cfg.engine_root):
                continue
            path = path.relative_to(cfg.engine_root)
        if not path.parts:
            continue
        if path.parts[0] == "outputs" and len(path.parts) > 2:
            return "campaign" if path.parts[1] == requested else None
        if len(path.parts) > 1 and _resolve_project_dir(cfg, path.parts[0]) is not None:
            return "campaign" if path.parts[0] == requested else None
    scoped_models = {_model_key(model) for model in profile["model_ids"]}
    for key in ("model_id", "base_model", "server_model"):
        value = record.get(key)
        if isinstance(value, str) and any(_model_key(part) in scoped_models for part in value.split(";")):
            return "model"
    return None


def _parse_generations(evals_dir: Optional[Path]) -> list[dict[str, Any]]:
    if not evals_dir or not evals_dir.is_dir():
        return []
    rows: list[dict[str, Any]] = []
    for sf in sorted(evals_dir.glob("generation_*_scorecard.json")):
        sc = _read_json(sf)
        if not isinstance(sc, dict):
            continue
        base_val = sc.get("base_accuracy", sc.get("baseline_score"))
        champ_val = sc.get("champion_accuracy", sc.get("champion_score"))
        if isinstance(base_val, (int, float)) and base_val > 1.0:
            base_val /= 100.0
        if isinstance(champ_val, (int, float)) and champ_val > 1.0:
            champ_val /= 100.0
        rows.append({
            "generation": sc.get("generation_num") or sc.get("generation") or sf.stem,
            "target_suite": sc.get("target_suite") or sc.get("suite") or "unknown",
            "winning_candidate": sc.get("winning_candidate") or sc.get("winning_candidate_id") or sc.get("champion_name") or "Baseline Retained",
            "winning_cohort": sc.get("winning_cohort") or sc.get("cohort") or "unknown",
            "baseline_score": base_val,
            "champion_score": champ_val,
            "promoted": bool(sc.get("promoted", False)),
            "verdict": sc.get("verdict"),
        })
    return sorted(rows, key=lambda row: (0, row["generation"]) if isinstance(row["generation"], int) else (1, str(row["generation"])))


def read_overview(cfg: RuntimeConfig, worker_state: dict[str, Any], project: Optional[str] = None) -> dict[str, Any]:
    active_id = (project or get_active_project(cfg)).strip()
    projects = list_projects(cfg)
    proj_meta = next((p for p in projects if p["id"] == active_id), None) or project_summary(cfg, active_id)
    proj_dir = _resolve_project_dir(cfg, active_id)
    evals_dir = (proj_dir / "02_findings_and_evaluations") if proj_dir else None
    generations = _parse_generations(evals_dir)

    ledger_dir = cfg.engine_root / "ledger"
    live_status: dict[str, Any] = {}
    for name in (f"{active_id}_status.json", "rsi_status.json", "jimmy_status.json"):
        cand = ledger_dir / name
        loaded = _object(cand) if proj_dir is not None else {}
        if not loaded:
            continue
        owner = loaded.get("project_slug") or loaded.get("project_id") or loaded.get("active_project")
        if owner == active_id or (not owner and name == f"{active_id}_status.json"):
            live_status = loaded
            break

    pid_file = ledger_dir / "jimmy_process.pid"
    proc_alive = False
    control = _object(ledger_dir / "swarm_process.json")
    controlled = control.get("project_id") == active_id and type(control.get("pid")) is int
    claimed_pid = control.get("pid") if controlled else live_status.get("pid")
    if type(claimed_pid) is int and claimed_pid > 1 and pid_file.is_file():
        try:
            if int(pid_file.read_text().strip()) == claimed_pid:
                os.kill(claimed_pid, 0)
                proc_alive = True
        except (ValueError, OSError):
            proc_alive = False
    process_status = live_status.get("status") or "unknown"
    if proc_alive:
        process_status = "STOPPING" if controlled and control.get("stopping") is True else "RUNNING"
    elif claimed_pid and live_status.get("is_running") is True:
        process_status = "unknown"

    runs = read_runs(cfg, limit=25, project=active_id, profile=proj_meta)
    logs = read_logs(cfg, active_id, limit=60)
    engine_exists = cfg.engine_root.is_dir()

    return {
        "ok": True,
        "engine_exists": engine_exists,
        "engine_root": str(cfg.engine_root),
        "config_source": cfg.config_source,
        "active_project": active_id,
        "projects": projects,
        "project": proj_meta,
        "generations": generations,
        "runs_count": runs["total"],
        "recent_runs": runs["runs"][:8],
        "worker": worker_state,
        "live_swarm": {
            "telemetry_available": bool(live_status),
            "is_running": proc_alive or (not claimed_pid and live_status.get("is_running") is True),
            "managed": proc_alive and controlled,
            "status": process_status,
            "observed_at": live_status.get("timestamp"),
            "current_generation": live_status.get("current_generation"),
            "total_generations": live_status.get("total_generations"),
            "active_suite": live_status.get("active_suite"),
            "current_step_name": live_status.get("current_step_name"),
            "progress_percent": live_status.get("progress_percent"),
            "current_sample_idx": live_status.get("current_sample_idx"),
            "total_samples_in_batch": live_status.get("total_samples_in_batch"),
            "tokens_processed": live_status.get("tokens_processed"),
            "tokens_per_second": live_status.get("tokens_per_second"),
            "current_elo": live_status.get("current_elo"),
            "champions_crowned_count": live_status.get("champions_crowned_count"),
            "m4_max_watts": live_status.get("m4_max_watts"),
            "peak_memory_mb": live_status.get("peak_memory_mb"),
            "formatted_eta": live_status.get("formatted_eta"),
        },
        "logs": logs["lines"],
    }


def read_runs(cfg: RuntimeConfig, limit: int = 50, project: str | None = None, *, profile: dict[str, Any] | None = None) -> dict[str, Any]:
    ledger_dir = cfg.engine_root / "ledger"
    runs_json = _read_json(ledger_dir / "jimmy_runs.json")
    items: list[dict[str, Any]] = runs_json if isinstance(runs_json, list) else []

    db_path = ledger_dir / "flight_recorder.db"
    db_runs: list[dict[str, Any]] = []
    if db_path.is_file():
        try:
            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT exp_id, model_id, goal, started_at, ended_at, status, best_patch_id "
                "FROM experiments ORDER BY started_at DESC" + (" LIMIT ?" if project is None else ""),
                (limit,) if project is None else (),
            ).fetchall()
            for r in rows:
                db_runs.append({
                    "run_id": r["exp_id"],
                    "name": r["goal"] or r["exp_id"],
                    "type": "BENCHMARK_FLIGHT",
                    "base_model": r["model_id"],
                    "status": r["status"] or "unknown",
                    "created_at": r["started_at"],
                    "ended_at": r["ended_at"],
                    "patch_id": r["best_patch_id"],
                })
            conn.close()
        except sqlite3.Error:
            pass

    seen: set[str] = set()
    merged: list[dict[str, Any]] = []
    if project is not None and profile is None:
        profile = project_summary(cfg, project)
    for entry in items + db_runs:
        if not isinstance(entry, dict):
            continue
        if project is not None:
            match = _campaign_match(cfg, profile, entry)
            if match is None:
                continue
            entry = {**entry, "campaign_match": match}
        rid = str(entry.get("run_id") or "")
        if rid and rid not in seen:
            seen.add(rid)
            merged.append(entry)
    if project is not None:
        merged.sort(key=lambda entry: str(entry.get("created_at") or ""), reverse=True)
    return {"total": len(merged), "runs": merged[:limit]}


def read_run_detail(cfg: RuntimeConfig, run_id: str) -> Optional[dict[str, Any]]:
    all_runs = read_runs(cfg, limit=200)["runs"]
    found = next((r for r in all_runs if r.get("run_id") == run_id), None)
    if not found:
        return None
    db_path = cfg.engine_root / "ledger" / "flight_recorder.db"
    samples: list[dict[str, Any]] = []
    if db_path.is_file():
        try:
            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT sample_index, suite_name, model_name, prompt, reference, generated, passed "
                "FROM long_run_samples WHERE run_id = ? ORDER BY sample_index ASC LIMIT 50",
                (run_id,),
            ).fetchall()
            samples = [dict(r) for r in rows]
            conn.close()
        except sqlite3.Error:
            pass
    return {**found, "samples": samples}


def read_benchmarks_15() -> dict[str, Any]:
    return {"total": len(_BENCHMARK_SUITES), "suites": _BENCHMARK_SUITES}


def read_benchmarks_comparison(cfg: RuntimeConfig, project: Optional[str] = None) -> dict[str, Any]:
    active_id = (project or get_active_project(cfg)).strip()
    proj_dir = _resolve_project_dir(cfg, active_id)
    evals_dir = (proj_dir / "02_findings_and_evaluations") if proj_dir else None
    baseline = _object(evals_dir / "BASELINE_SCORECARD.json") if evals_dir else {}
    h2h = _object(evals_dir / "HEAD_TO_HEAD_SCORECARD.json") if evals_dir else {}
    paired = _object(evals_dir / "PAIRED_BEHAVIOR.json") if evals_dir else {}

    rows: list[dict[str, Any]] = []
    h2h_suites = h2h.get("benchmark_breakdown") or h2h.get("suites")
    if isinstance(h2h_suites, dict):
        for name, v in h2h_suites.items():
            if not isinstance(v, dict):
                continue
            rows.append({
                "suite": v.get("suite_name") or name,
                "category": v.get("category") or v.get("domain") or "benchmark",
                "base": v.get("base", v.get("base_accuracy")),
                "champion": v.get("champion", v.get("champion_accuracy")),
                "delta": v.get("delta"),
                "samples": v.get("samples", v.get("total_samples")),
            })
    elif paired.get("status") == "complete" and isinstance(paired.get("scores"), dict):
        baseline_scores = paired["scores"].get("base_w0") or {}
        candidate_scores = next((report for name, report in paired["scores"].items() if name != "base_w0"), {})
        baseline_suites = baseline_scores.get("suites") if isinstance(baseline_scores, dict) else None
        candidate_suites = candidate_scores.get("suites") if isinstance(candidate_scores, dict) else None
        for name, v in (baseline_suites.items() if isinstance(baseline_suites, dict) else ()):
            if not isinstance(v, dict):
                continue
            candidate_suite = candidate_suites.get(name) if isinstance(candidate_suites, dict) else None
            base_accuracy = v.get("accuracy")
            candidate_accuracy = candidate_suite.get("accuracy") if isinstance(candidate_suite, dict) else None
            rows.append({
                "suite": name.replace("_", " ").capitalize(),
                "category": "Paired behavior",
                "base": base_accuracy * 100 if isinstance(base_accuracy, (int, float)) else None,
                "champion": candidate_accuracy * 100 if isinstance(candidate_accuracy, (int, float)) else None,
                "delta": (candidate_accuracy - base_accuracy) * 100 if isinstance(base_accuracy, (int, float)) and isinstance(candidate_accuracy, (int, float)) else None,
                "samples": v.get("n_samples"),
            })
    elif isinstance(baseline.get("benchmark_breakdown"), dict):
        for name, v in baseline["benchmark_breakdown"].items():
            acc = v.get("accuracy") if isinstance(v, dict) else v
            rows.append({
                "suite": name,
                "category": v.get("category", "baseline") if isinstance(v, dict) else "baseline",
                "base": acc,
                "champion": None,
                "delta": None,
                "samples": v.get("total_samples") if isinstance(v, dict) else None,
            })

    if isinstance(h2h_suites, dict) or not paired.get("scores"):
        # These archived scorecard formats lack strict IFEval grader provenance.
        for row in rows:
            if "ifeval" in str(row["suite"]).casefold():
                row.update(base=None, champion=None, delta=None,
                           grade_note="Legacy grade withdrawn pending strict regrade.")

    return {
        "project": active_id,
        "has_baseline": bool(baseline or paired),
        "has_head_to_head": isinstance(h2h_suites, dict) or bool(paired.get("scores")),
        "n_per_suite": (h2h or baseline).get("samples_per_suite", (h2h or baseline).get("sample_count_per_suite")),
        "rows": rows,
        "source": "HEAD_TO_HEAD_SCORECARD.json" if isinstance(h2h_suites, dict) else "PAIRED_BEHAVIOR.json" if paired.get("scores") else "BASELINE_SCORECARD.json" if baseline else None,
        "generations": _parse_generations(evals_dir),
    }


def read_benchmark_traces(cfg: RuntimeConfig, suite: str = "", limit: int = 40, project: str | None = None) -> dict[str, Any]:
    traces: list[dict[str, Any]] = []
    if limit <= 0:
        return {"total": 0, "traces": traces}
    trace_dirs = [
        cfg.engine_root / "outputs" / "proto" / "02_findings_and_evaluations" / "traces",
        cfg.engine_root / "outputs" / "nemotron_3.5_lightning_rsi" / "02_findings_and_evaluations" / "traces",
        cfg.engine_root / "ledger" / "traces",
    ]
    if project is not None:
        project_dir = _resolve_project_dir(cfg, project)
        studies = project_dir / "02_findings_and_evaluations" if project_dir else None
        trace_dirs = [studies / "traces", studies / "raw_eval_logs"] if studies else []
    for td in trace_dirs:
        if not td.is_dir():
            continue
        for jf in sorted(td.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                for line in reversed(jf.read_text(encoding="utf-8", errors="replace").splitlines()):
                    if not line.strip():
                        continue
                    item = json.loads(line)
                    if not isinstance(item, dict):
                        continue
                    item.setdefault("suite", jf.stem.split("_")[0])
                    if suite and suite.lower() not in str(item.get("suite", "")).lower():
                        continue
                    traces.append(item)
                    if len(traces) >= limit:
                        return {"total": len(traces), "traces": traces}
            except (OSError, ValueError):
                continue
    return {"total": len(traces), "traces": traces}


_WEIGHT_SHARD = re.compile(r"(.+)-(\d{5})-of-(\d{5})\.safetensors")
_EXPERT_COUNTS = ("num_experts", "num_local_experts", "n_routed_experts", "moe_num_experts", "num_experts_per_tok")


def _model_children(path: Path) -> list[Path]:
    try:
        return sorted(entry for entry in path.iterdir() if not entry.name.startswith(".") and entry.is_dir())
    except OSError:
        return []


def _safetensors_size(path: Path) -> int | None:
    try:
        info = path.stat()  # Hugging Face snapshots link each shard into the repo's blobs directory.
        return info.st_size if stat.S_ISREG(info.st_mode) and info.st_size > 0 else None
    except OSError:
        return None


def _model_weights(index_path: Path | None, weights: dict[str, int]) -> tuple[bool, int | None]:
    if index_path is not None:
        index = _read_json(index_path)
        if not isinstance(index, dict):
            return False, None
        weight_map = index.get("weight_map")
        metadata = index.get("metadata")
        total_size = metadata.get("total_size") if isinstance(metadata, dict) else None
        if isinstance(weight_map, dict) and weight_map and all(isinstance(name, str) for name in weight_map.values()):
            required = set(weight_map.values())
            if required <= weights.keys():
                return True, sum(weights[name] for name in required)
        return False, total_size if type(total_size) is int and total_size > 0 else None

    shard_groups: dict[tuple[str, str], set[int]] = {}
    for name in weights:
        match = _WEIGHT_SHARD.fullmatch(name)
        if match:
            prefix, number, count = match.groups()
            shard_groups.setdefault((prefix, count), set()).add(int(number))
    if any(len(numbers) != int(count) or min(numbers) != 1 or max(numbers) != int(count)
           for (_, count), numbers in shard_groups.items()):
        return False, None
    return bool(weights), sum(weights.values()) or None


def _inspect_model(name: str, path: Path, resolved: Path, source: str) -> dict[str, Any] | None:
    config_path = resolved / "config.json"
    has_config = config_path.is_file()
    config = _read_json(config_path) if has_config else None
    index_paths = sorted(resolved.glob("*.safetensors.index.json"))
    main_index = resolved / "model.safetensors.index.json"
    weight_paths = list(resolved.glob("*.safetensors"))
    if source in {"model_search_root", "huggingface_hub"} and not (has_config or index_paths):
        if not any(file.name == "model.safetensors" or _WEIGHT_SHARD.fullmatch(file.name) for file in weight_paths):
            return None

    weights = {file.name: size for file in weight_paths if (size := _safetensors_size(file)) is not None}
    index_path = main_index if main_index in index_paths else next(iter(index_paths), None)
    ready, estimate_bytes = _model_weights(index_path, weights)
    config = config if isinstance(config, dict) else {}
    text_config = config.get("text_config")
    text_config = text_config if isinstance(text_config, dict) else {}
    metadata = config | text_config
    architecture_names = f"{metadata.get('model_type', '')} {metadata.get('architectures', '')}".strip().lower()
    moe = any(tag in architecture_names for tag in ("moe", "mixtral", "switchtransformers", "dbrx")) or any(
        type(metadata.get(key)) is int and metadata[key] > 1 for key in _EXPERT_COUNTS
    )
    quantized = any(c.get(key) for c in (config, text_config) for key in ("quantization", "quantization_config"))
    return {
        "id": name,
        "path": str(path),
        "resolved_path": str(resolved),
        "source": source,
        "is_symlink": path.is_symlink(),
        "weights_status": "weights_ready" if ready else "config_only",
        "size_bytes": _dir_bytes(resolved) + sum(weights.get(file.name, 0) for file in weight_paths if file.is_symlink()),
        "model_type": config.get("model_type") or text_config.get("model_type") or "unknown",
        "architecture": "moe" if moe else "dense" if architecture_names else "unknown",
        "quantized": bool(quantized) if config else None,
        "num_hidden_layers": config.get("num_hidden_layers") or text_config.get("num_hidden_layers"),
        "hidden_size": config.get("hidden_size") or text_config.get("hidden_size"),
        # The serialized weight footprint is a baseline for Metal memory, excluding runtime overhead.
        "estimated_metal_gb": estimate_bytes / 1_000_000_000 if estimate_bytes is not None else None,
    }


def read_models(cfg: RuntimeConfig, project: str | None = None) -> dict[str, Any]:
    models: list[dict[str, Any]] = []
    seen: set[Path] = set()

    def add(path: Path, source: str, name: str | None = None) -> None:
        try:
            resolved = path.resolve()
            if resolved in seen:
                return
            model = _inspect_model(name or path.name, path, resolved, source)
        except (OSError, RuntimeError):
            return
        if model is not None:
            seen.add(resolved)
            models.append(model)

    models_dir = cfg.engine_root / "models"
    for entry in _model_children(models_dir):
        add(entry, "engine/models")
    if cfg.base_model_path and cfg.base_model_path.exists():
        add(cfg.base_model_path, "configured_base_model")
    for root in cfg.model_search_roots:
        for entry in (root, *_model_children(root)):
            if entry.name.startswith("models--"):
                repo = entry.name.removeprefix("models--").replace("--", "/")
                for snapshot in _model_children(entry / "snapshots"):
                    add(snapshot, "huggingface_hub", f"{repo}@{snapshot.name}")
            else:
                add(entry, "model_search_root")

    if project is not None:
        profile = project_summary(cfg, project)
        if profile is None:
            return {"project": project, "total": 0, "models": []}
        if profile["checkpoint_path"]:
            add(Path(profile["checkpoint_path"]), "campaign_checkpoint")
        model_keys = {_model_key(model) for model in profile["model_ids"]}
        models = [model for model in models if _model_key(model["id"].split("@", 1)[0]) in model_keys]
        models.sort(key=lambda model: model["resolved_path"] != profile["checkpoint_path"])
        return {"project": project, "total": len(models), "models": models}

    return {"total": len(models), "models": models}


def _safe_under(base: Path, target: Path) -> bool:
    try:
        return target.resolve().is_relative_to(base.resolve())
    except OSError:
        return False


_VAULT_EXTENSIONS = frozenset({".md", ".txt", ".json", ".jsonl", ".pdf", ".tex", ".bib"})
_LIBRARY_EXTENSIONS = frozenset({".md", ".json", ".jsonl", ".pdf"})
_NOTEBOOK_NUMBER = re.compile(r"(?:0[0-9]|1[0-6])(?:[a-z])?(?:[_ .-]|$)")
_VAULT_READ_LIMIT = 120_000
_QUOTED_HOME_PATH = re.compile(
    r"""(?P<quote>[`"'])/Users/(?=\S)(?:\\[^\r\n]|(?!(?P=quote))[^\\\r\n])*"""
    r"""|(?P<angle><)/Users/[^>\r\n]+"""
)
_HOME_PATH = re.compile(r"""/Users/(?:\\[^\r\n]|[^\s\\`"'<>\[\](){},;:])+(?<![.!?])""")
_OCTET = r"(?:25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])"
_PRIVATE_IP = re.compile(rf"(?<![\w.])(?:(?:10|100)\.{_OCTET}|192\.168)\.{_OCTET}\.{_OCTET}\b(?!\.\d)")
_BEARER_TOKEN = re.compile(r"""(?i)(\bbearer[ \t]+["'`]?)[a-z0-9._~+/=\-]+""")
_API_ASSIGNMENT = re.compile(
    r"""(?ix)
    ((?<![a-z0-9])(?:api[-_\x20]*(?:key|token|secret)|(?:access|auth|bearer)[-_\x20]*token)
     |\b(?:github|hf|huggingface)[-_]token)
    (["'`*]*[ \t]*[:=][ \t*]*)
    (?:(?P<quote>["'`])(?:\\[^\r\n]|(?!(?P=quote))[^\\\r\n])*|[^\s"'`<>\[\](){},;|&*]+)
    """
)
_API_TOKEN = re.compile(r"(?<![\w-])(?:sk-|[sr]k_(?:live|test)_|hf_|gh[pousr]_|github_pat_|xox[baprs]-|AIza)[a-zA-Z0-9_-]+")


def redact_public_markdown(text: str) -> str:
    """Replace local home paths, private IPv4 addresses, and common credential forms."""
    text = _QUOTED_HOME_PATH.sub(r"\g<quote>\g<angle>[REDACTED]", text)
    text = _HOME_PATH.sub("[REDACTED]", text)
    text = _BEARER_TOKEN.sub(r"\1[REDACTED]", text)
    text = _API_ASSIGNMENT.sub(r"\1\2\g<quote>[REDACTED]", text)
    text = _API_TOKEN.sub("[REDACTED]", text)
    return _PRIVATE_IP.sub("[REDACTED]", text)


def _vault_sources(cfg: RuntimeConfig) -> dict[str, tuple[Path, Path]]:
    repo_root = cfg.engine_root.parent
    atlas_root = repo_root if (repo_root / "PLATFORM_ATLAS.md").is_file() else cfg.app_root
    briefs_root = cfg.engine_root if (cfg.engine_root / "briefs").is_dir() else repo_root
    notebook = (
        (cfg.harkness_root, Path("docs/notebook")) if cfg.harkness_root is not None
        else (repo_root, Path("harkness-rsi/docs/notebook"))
    )
    return {
        "platform_atlas": (atlas_root, Path("PLATFORM_ATLAS.md")),
        "harkness_notebook": notebook,
        "research_notes": (cfg.engine_root, Path("docs/research_notes")),
        "briefs": (briefs_root, Path("briefs")),
        "papers": (cfg.engine_root, Path("papers")),
    }


def _vault_relative(source: str, prefix: Path, rel_path: str) -> Path | None:
    path = Path(rel_path)
    if not path.parts or path.is_absolute() or "\\" in rel_path or "\x00" in rel_path:
        return None
    if any(part.startswith(".") for part in path.parts) or path.suffix.lower() not in _VAULT_EXTENSIONS:
        return None
    if source == "platform_atlas":
        return path if path == prefix else None
    if source == "harkness_notebook" and (len(path.parts) != 1 or not _NOTEBOOK_NUMBER.match(path.stem)):
        return None
    if source == "scorecards":
        in_notes = path.is_relative_to("docs/research_notes") and path.suffix == ".md"
        in_reports = path.parts[0] in {"reports", "outputs"} and path.suffix.lower() in _LIBRARY_EXTENSIONS
        if "scorecard" not in rel_path.lower() or not (in_notes or in_reports):
            return None
    return prefix / path


def _open_vault_doc(root: Path, relative: Path) -> BinaryIO:
    # Open each component relative to its parent so a symlink swap cannot escape the root.
    flags = os.O_RDONLY | os.O_DIRECTORY
    parent_fd = os.open(root, flags)
    try:
        for part in relative.parts[:-1]:
            child_fd = os.open(part, flags | os.O_NOFOLLOW, dir_fd=parent_fd)
            os.close(parent_fd)
            parent_fd = child_fd
        return _open_regular(Path(relative.name), dir_fd=parent_fd)
    finally:
        os.close(parent_fd)


def _indexed_public_papers(root: Path) -> set[str]:
    try:
        with _open_vault_doc(root, Path("papers/INDEX.json")) as file:
            index = json.load(file)
    except (OSError, ValueError):
        return set()
    if not isinstance(index, dict):
        return set()
    return {
        paper["pdf_filename"] for paper in index.values()
        if isinstance(paper, dict) and isinstance(paper.get("pdf_filename"), str)
        and paper["pdf_filename"].lower().endswith(".pdf")
        and (paper.get("arxiv_id") or str(paper.get("url", "")).startswith("https://"))
    }


def _vault_metadata(source: str, path: Path, size: int, public_papers: set[str]) -> dict[str, Any]:
    rel_path = path.as_posix()
    return {
        "id": f"{source}:{rel_path}",
        "source": source,
        "source_group": source,
        "rel_path": rel_path,
        "title": path.stem.replace("_", " "),
        "type": path.suffix[1:].upper(),
        "visibility": "Public-Safe" if source == "papers" and rel_path in public_papers else "Internal Only",
        "size_bytes": size,
    }


def read_fusion_vault(cfg: RuntimeConfig) -> dict[str, Any]:
    items = []
    public_papers = _indexed_public_papers(cfg.engine_root)
    for source, (root, prefix) in _vault_sources(cfg).items():
        base = root / prefix
        try:
            if base.resolve() != root.resolve() / prefix:
                continue
            if source == "platform_atlas":
                files = [base]
            else:
                files = sorted(
                    directory / name
                    for directory, _, names in base.walk(follow_symlinks=False)
                    for name in names
                )
        except (OSError, RuntimeError):
            continue
        for file in files:
            rel = Path(file.name) if source == "platform_atlas" else file.relative_to(base)
            if _vault_relative(source, prefix, rel.as_posix()) is None:
                continue
            try:
                info = file.lstat()
            except OSError:
                continue
            if stat.S_ISREG(info.st_mode):
                items.append(_vault_metadata(source, rel, info.st_size, public_papers))
    return {"total": len(items), "items": items}


def read_fusion_doc(
    cfg: RuntimeConfig, source: str, rel_path: str, *, redacted: bool = False,
) -> tuple[int, dict[str, Any]]:
    # Scorecards are listed by the legacy Library endpoint using engine-relative paths.
    scope = (cfg.engine_root, Path()) if source == "scorecards" else _vault_sources(cfg).get(source)
    if scope is None:
        return 403, {"error": "unknown vault source"}
    root, prefix = scope
    relative = _vault_relative(source, prefix, rel_path)
    if relative is None:
        return 403, {"error": "path outside allowed vault documents"}

    is_pdf = relative.suffix.lower() == ".pdf"
    try:
        with _open_vault_doc(root, relative) as file:
            size = os.fstat(file.fileno()).st_size
            raw = None if is_pdf else file.read(_VAULT_READ_LIMIT + 1)
    except FileNotFoundError:
        return 404, {"error": "vault document not found"}
    except OSError:
        return 403, {"error": "vault document cannot be opened"}
    truncated = raw is not None and len(raw) > _VAULT_READ_LIMIT
    content = None
    if raw is not None:
        content = raw[:_VAULT_READ_LIMIT].decode("utf-8", errors="replace")
        if redacted:
            if truncated and not raw[-1:].isspace():
                # Drop a partial final token before matching addresses and credentials.
                content = re.sub(r"(?:^|(?<=\s))\S+\Z", "", content)
            content = redact_public_markdown(content)
    public_papers = _indexed_public_papers(root) if source == "papers" else set()
    return 200, {
        **_vault_metadata(source, Path(rel_path), size, public_papers),
        "content": content,
        "truncated": truncated,
        **({"redacted": True, "redacted_preview": True} if redacted else {}),
    }


def read_library(cfg: RuntimeConfig, project: str | None = None) -> dict[str, Any]:
    items: list[dict[str, Any]] = []

    if project is not None:
        project_dir = _resolve_project_dir(cfg, project)
        if project_dir is None:
            return {"project": project, "items": [], "papers": []}
        files = sorted(
            (f for f in project_dir.rglob("*") if f.is_file() and _safe_under(project_dir, f)
             and not f.name.startswith(".") and f.suffix.lower() in _LIBRARY_EXTENSIONS),
            key=lambda f: (f.parent.name != "02_findings_and_evaluations", f.name.casefold()),
        )
        for file in files[:150]:
            rel_path = file.resolve().relative_to(cfg.engine_root.resolve()).as_posix()
            items.append({"id": rel_path, "title": file.name, "kind": "campaign_file", "type": file.suffix[1:].upper(),
                          "category": file.parent.name, "rel_path": rel_path, "size_bytes": file.stat().st_size})
        return {"project": project, "items": items, "papers": []}

    # 1. Consolidated research notes (docs/research_notes/*.md)
    notes_dir = cfg.engine_root / "docs" / "research_notes"
    if notes_dir.is_dir():
        for f in sorted(notes_dir.glob("*.md")):
            rel = f.relative_to(cfg.engine_root).as_posix()
            items.append({
                "id": rel,
                "title": f.stem.replace("_", " "),
                "kind": "research_note",
                "type": "MD",
                "category": "docs/research_notes",
                "rel_path": rel,
                "size_bytes": f.stat().st_size,
            })

    # 2. Reports & active project findings
    for root_dir, kind in ((cfg.engine_root / "reports", "report"), (cfg.engine_root / "outputs", "output")):
        if not root_dir.is_dir():
            continue
        files = [
            f for f in root_dir.rglob("*")
            if f.is_file() and not f.name.startswith(".") and f.suffix.lower() in _LIBRARY_EXTENSIONS
        ]
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        for f in files[:120]:
            rel = f.relative_to(cfg.engine_root).as_posix()
            items.append({
                "id": rel,
                "title": f.name,
                "kind": kind,
                "type": f.suffix.lstrip(".").upper(),
                "category": f.parent.relative_to(cfg.engine_root).as_posix(),
                "rel_path": rel,
                "size_bytes": f.stat().st_size,
            })

    # 3. Landmark papers (papers/INDEX.json + papers/*.pdf)
    papers_index = _read_json(cfg.engine_root / "papers" / "INDEX.json")
    papers: list[dict[str, Any]] = []
    if isinstance(papers_index, dict):
        for pid, meta in papers_index.items():
            if not isinstance(meta, dict):
                continue
            pdf_name = str(meta.get("pdf_filename") or "")
            pdf_path = cfg.engine_root / "papers" / pdf_name if pdf_name else None
            on_disk = bool(pdf_path and pdf_path.is_file())
            papers.append({
                "id": pid,
                "title": meta.get("title") or pid,
                "authors": meta.get("authors") or "unknown",
                "year": meta.get("year"),
                "family": meta.get("architecture_family") or "unknown",
                "arxiv_id": meta.get("arxiv_id"),
                "pdf_filename": pdf_name,
                "on_disk": on_disk,
                "size_bytes": pdf_path.stat().st_size if on_disk and pdf_path else 0,
            })

    return {"items": items, "papers": papers}


def read_report_content(cfg: RuntimeConfig, rel_path: str, *, project: str | None = None, redacted: bool = False) -> tuple[int, dict[str, Any]]:
    clean = rel_path.lstrip("/")
    if not clean or "\x00" in clean or "\\" in clean or ".." in Path(clean).parts:
        return 403, {"error": "invalid path"}

    engine = cfg.engine_root.resolve()
    target = (engine / clean).resolve()
    allowed_roots = [
        (cfg.engine_root / "reports").resolve(),
        (cfg.engine_root / "outputs").resolve(),
        (cfg.engine_root / "docs").resolve(),
    ]
    if project is not None:
        campaign_dir = _resolve_project_dir(cfg, project)
        if campaign_dir is None or not _safe_under(campaign_dir, target):
            return 403, {"error": "document is outside this campaign"}
    elif not any(_safe_under(root, target) for root in allowed_roots):
        if Path(clean).name != clean:
            return 403, {"error": "path outside allowed library directories"}
        cand = next((p for root in allowed_roots if root.is_dir() for p in root.rglob(clean)
                     if p.is_file() and _safe_under(root, p)), None)
        if cand is None:
            return 403, {"error": "path outside allowed library directories"}
        target = cand.resolve()

    if target.suffix.lower() not in _VAULT_EXTENSIONS:
        return 403, {"error": "unsupported library document type"}
    is_pdf = target.suffix.lower() == ".pdf"
    try:
        relative = target.relative_to(engine)
        with _open_vault_doc(engine, relative) as file:
            size = os.fstat(file.fileno()).st_size
            raw = None if is_pdf else file.read(_VAULT_READ_LIMIT + 1)
    except FileNotFoundError:
        return 404, {"error": "artifact not found"}
    except (OSError, ValueError):
        return 403, {"error": "library document cannot be opened"}

    truncated = raw is not None and len(raw) > _VAULT_READ_LIMIT
    text = raw[:_VAULT_READ_LIMIT].decode("utf-8", errors="replace") if raw is not None else None
    if redacted and text is not None:
        if truncated and not raw[-1:].isspace():
            text = re.sub(r"(?:^|(?<=\s))\S+\Z", "", text)
        text = redact_public_markdown(text)
    return 200, {
        "rel_path": relative.as_posix(),
        "type": target.suffix.lstrip(".").upper(),
        "size_bytes": size,
        "truncated": truncated,
        "content": text,
        **({"note": "Binary PDF file; inspect metadata or open locally."} if is_pdf else {}),
        **({"redacted": True, "redacted_preview": True} if redacted else {}),
    }


def read_pelican(cfg: RuntimeConfig) -> dict[str, Any]:
    pelican_dir = cfg.engine_root / "reports" / "pelican_benchmark_showcase"
    if not pelican_dir.is_dir():
        return {"status": "not_run", "models": []}
    models: list[Any] = []
    for jf in sorted(pelican_dir.glob("*.json")):
        data = _read_json(jf)
        if data is not None:
            models.append(data)
    return {"status": "available", "models": models}


def read_showcase(cfg: RuntimeConfig) -> dict[str, Any]:
    summary = _read_json(cfg.engine_root / "showcase" / "showcase_results.json")
    if isinstance(summary, dict):
        return summary
    return {"status": "no_showcase_runs", "tasks": []}


def read_storage_breakdown(cfg: RuntimeConfig) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    total_bytes = 0
    for name in _STORAGE_DIRS:
        p = cfg.engine_root / name
        size_b = _dir_bytes(p)
        total_bytes += size_b
        entries.append({
            "name": name,
            "exists": p.exists(),
            "is_symlink": p.is_symlink(),
            "size_bytes": size_b,
        })
    entries.sort(key=lambda x: x["size_bytes"], reverse=True)
    return {
        "engine_root": str(cfg.engine_root),
        "total_bytes": total_bytes,
        "directories": entries,
    }


ALLOWED_PRUNE_TARGETS = frozenset({"caches", "patches", "tmp"})


def prune_storage(cfg: RuntimeConfig, targets: list[str], dry_run: bool = True) -> dict[str, Any]:
    """Allowlisted safe pruning for caches/patches only; never deletes models, papers, ledger, or docs."""
    invalid = [t for t in targets if t not in ALLOWED_PRUNE_TARGETS]
    if invalid:
        raise ValueError(f"unsupported prune targets: {invalid}")
    candidates: list[Path] = []
    protected: list[str] = []
    artifact_suffixes = {".safetensors", ".npz", ".gguf", ".bin", ".mp4"}
    for t in targets:
        if t == "caches":
            for pat in ("__pycache__", ".pytest_cache"):
                candidates.extend(p for p in cfg.engine_root.rglob(pat) if p.is_dir())
        elif t == "patches":
            patches_dir = cfg.engine_root / "patches"
            if patches_dir.is_dir():
                candidates.extend(p for p in patches_dir.rglob("*.wsp") if p.is_file())
        elif t == "tmp":
            outputs_dir = cfg.engine_root / "outputs"
            if outputs_dir.is_dir():
                for item in outputs_dir.glob("tmp*"):
                    if item.is_symlink() or not item.exists() or not _safe_under(cfg.engine_root, item):
                        continue
                    entries = item.rglob("*") if item.is_dir() else (item,)
                    has_artifact = any(p.name.endswith(".gdrive.json") or p.suffix.lower() in artifact_suffixes for p in entries)
                    if has_artifact:
                        protected.append(item.relative_to(cfg.engine_root).as_posix())
                    else:
                        candidates.append(item)

    planned: list[dict[str, Any]] = []
    errors: list[str] = []
    removed = 0
    reclaimable = 0
    for item in candidates:
        if not _safe_under(cfg.engine_root, item):
            continue
        sz = _dir_bytes(item) if item.is_dir() else (item.stat().st_size if item.is_file() else 0)
        reclaimable += sz
        planned.append({"path": item.relative_to(cfg.engine_root).as_posix(), "bytes": sz})
        if not dry_run:
            try:
                if item.is_dir():
                    shutil.rmtree(item)
                else:
                    item.unlink()
                removed += 1
            except OSError:
                errors.append(item.relative_to(cfg.engine_root).as_posix())

    return {
        "dry_run": dry_run,
        "count": len(planned),
        "reclaimable_bytes": reclaimable,
        "items": planned[:100],
        "protected": protected[:100],
        "removed_count": removed,
        "errors": errors[:100],
    }


def read_logs(cfg: RuntimeConfig, project: Optional[str] = None, limit: int = 80) -> dict[str, Any]:
    active_id = (project or get_active_project(cfg)).strip()
    ledger_dir = cfg.engine_root / "ledger"
    if _resolve_project_dir(cfg, active_id) is None:
        return {"source": "none", "lines": []}
    candidates = [ledger_dir / f"{active_id}_live.log"]
    if active_id == "jimmy":
        pointer = _object(ledger_dir / "jimmy_status.json")
        if (pointer.get("project_slug") or pointer.get("active_project") or "jimmy") != "jimmy":
            candidates = []
    if active_id == "proto" and _object(ledger_dir / "rsi_status.json").get("project_slug") == "proto":
        candidates.append(ledger_dir / "rsi_live.log")
    for lf in candidates:
        if lf.is_file():
            with lf.open(encoding="utf-8", errors="replace") as file:
                lines = deque(file, maxlen=max(0, min(500, limit)))
            return {"source": lf.name, "lines": [line.rstrip("\r\n") for line in lines]}
    return {"source": "none", "lines": []}
