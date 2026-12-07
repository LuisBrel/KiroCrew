"""Runtime configuration resolver for the AI Research Bench KiroCrew backend (Python 3.12 stdlib)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

_DEFAULT_MODEL_ROOTS = ("~/Models/llm", "~/Models", "~/.cache/huggingface/hub")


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
    harkness_root: Optional[Path] = None
    model_search_roots: tuple[Path, ...] = field(
        default_factory=lambda: tuple(Path(path).expanduser() for path in _DEFAULT_MODEL_ROOTS)
    )
    runtime_dir: Path = field(default_factory=lambda: Path.home() / ".kirocrew" / "runtime")
    harness_dir: Path = field(default_factory=lambda: Path.home() / ".harness")
    harkness_workbench_enabled: bool = True


def _expand_path(raw: str, base: Path) -> Path:
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = (base / p).resolve()
    return p


def load_config(app_root: Path | None = None) -> RuntimeConfig:
    root = (app_root or Path(__file__).resolve().parents[1]).resolve()
    data_dir = Path(
        os.environ.get("AI_RESEARCH_BENCH_DATA_DIR")
        or os.environ.get("BENDER_BENCH_DATA_DIR")
        or (root / "data")
    ).expanduser().resolve()

    cfg: dict = {}
    config_source = "defaults"
    for candidate in (
        data_dir / "config.json",
        Path.home() / ".config" / "ai-research-bench" / "config.json",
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

    env_engine = (os.environ.get("AI_RESEARCH_BENCH_ROOT") or os.environ.get("BENDER_BENCH_ROOT") or "").strip()
    raw_engine = env_engine or str(cfg.get("engine_root") or "").strip()
    if raw_engine:
        engine_root = _expand_path(raw_engine, root)
    else:
        engine_root = (root / "engine").resolve()

    env_harkness = (os.environ.get("HARKNESS_ROOT") or "").strip()
    raw_harkness = env_harkness or str(cfg.get("harkness_root") or "").strip()
    harkness_root: Optional[Path] = _expand_path(raw_harkness, root) if raw_harkness else None

    env_py = (os.environ.get("AI_RESEARCH_BENCH_MLX_PYTHON") or os.environ.get("BENDER_MLX_PYTHON") or "").strip()
    raw_py = env_py or str(cfg.get("mlx_python") or "").strip()
    mlx_python: Optional[Path] = _expand_path(raw_py, root) if raw_py else None
    if mlx_python is None:
        default_venv = Path.home() / "runtime" / "mtplx" / ".venv" / "bin" / "python"
        if default_venv.is_file():
            mlx_python = default_venv

    env_base = (os.environ.get("AI_RESEARCH_BENCH_BASE_MODEL_PATH") or os.environ.get("BENDER_BASE_MODEL_PATH") or "").strip()
    raw_base = env_base or str(cfg.get("base_model_path") or "").strip()
    base_model_path: Optional[Path] = _expand_path(raw_base, root) if raw_base else None

    env_model_roots = os.environ.get("AI_RESEARCH_BENCH_MODEL_ROOTS", "")
    model_roots = [path.strip() for path in env_model_roots.split(os.pathsep) if path.strip()]
    if not model_roots:
        configured_roots = cfg.get("model_search_roots")
        model_roots = configured_roots if isinstance(configured_roots, list) else _DEFAULT_MODEL_ROOTS
    model_search_roots = tuple(dict.fromkeys(
        _expand_path(path.strip(), root) for path in model_roots if isinstance(path, str) and path.strip()
    ))
    runtime_dir = _expand_path(os.environ.get("KIROCREW_RUNTIME_DIR") or "~/.kirocrew/runtime", root)
    harness_dir = _expand_path(os.environ.get("HARKNESS_HOME") or "~/.harness", root)

    worker_host = (
        os.environ.get("AI_RESEARCH_BENCH_WORKER_HOST")
        or os.environ.get("BENDER_WORKER_HOST")
        or str(cfg.get("worker_host") or "127.0.0.1")
    ).strip() or "127.0.0.1"
    raw_port = (
        os.environ.get("AI_RESEARCH_BENCH_WORKER_PORT")
        or os.environ.get("BENDER_WORKER_PORT")
        or str(cfg.get("worker_port") or "8437")
    ).strip()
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
        harkness_root=harkness_root,
        harkness_workbench_enabled=cfg.get("harkness_workbench_enabled") is not False,
        model_search_roots=model_search_roots,
        runtime_dir=runtime_dir,
        harness_dir=harness_dir,
    )
