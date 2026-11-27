"""Runtime configuration resolver for the Bender-Bench KiroCrew backend (Python 3.12 stdlib)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class RuntimeConfig:
    app_root: Path
    data_dir: Path
    engine_root: Path
    mlx_python: Optional[Path]
    base_model_path: Optional[Path]
    worker_host: str
    worker_port: int
    config_source: str


def _expand_path(raw: str, base: Path) -> Path:
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = (base / p).resolve()
    return p


def load_config(app_root: Path | None = None) -> RuntimeConfig:
    root = (app_root or Path(__file__).resolve().parents[1]).resolve()
    data_dir = Path(os.environ.get("BENDER_BENCH_DATA_DIR") or (root / "data")).expanduser().resolve()

    cfg: dict = {}
    config_source = "defaults"
    for candidate in (
        data_dir / "config.json",
        Path.home() / ".config" / "bender-bench" / "config.json",
    ):
        if candidate.is_file():
            try:
                parsed = json.loads(candidate.read_text(encoding="utf-8"))
                if isinstance(parsed, dict):
                    cfg = parsed
                    config_source = str(candidate)
                    break
            except (OSError, ValueError):
                continue

    env_engine = (os.environ.get("BENDER_BENCH_ROOT") or "").strip()
    raw_engine = env_engine or str(cfg.get("engine_root") or "").strip()
    if raw_engine:
        engine_root = _expand_path(raw_engine, root)
    else:
        engine_root = (root / "engine").resolve()

    env_py = (os.environ.get("BENDER_MLX_PYTHON") or "").strip()
    raw_py = env_py or str(cfg.get("mlx_python") or "").strip()
    mlx_python: Optional[Path] = _expand_path(raw_py, root) if raw_py else None
    if mlx_python is None:
        default_venv = Path.home() / "runtime" / "mtplx" / ".venv" / "bin" / "python"
        if default_venv.is_file():
            mlx_python = default_venv

    env_base = (os.environ.get("BENDER_BASE_MODEL_PATH") or "").strip()
    raw_base = env_base or str(cfg.get("base_model_path") or "").strip()
    base_model_path: Optional[Path] = _expand_path(raw_base, root) if raw_base else None

    worker_host = (os.environ.get("BENDER_WORKER_HOST") or str(cfg.get("worker_host") or "127.0.0.1")).strip() or "127.0.0.1"
    raw_port = (os.environ.get("BENDER_WORKER_PORT") or str(cfg.get("worker_port") or "8437")).strip()
    try:
        worker_port = int(raw_port)
    except ValueError:
        worker_port = 8437

    return RuntimeConfig(
        app_root=root,
        data_dir=data_dir,
        engine_root=engine_root,
        mlx_python=mlx_python,
        base_model_path=base_model_path,
        worker_host=worker_host,
        worker_port=worker_port,
        config_source=config_source,
    )
