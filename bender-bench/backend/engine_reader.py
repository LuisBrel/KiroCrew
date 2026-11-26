"""Pure Python 3.12 stdlib file-backed readers for Bender-Bench engine artifacts.

Never imports ``mlx`` or fabricates unavailable runtime telemetry: missing files
or metrics are reported explicitly as ``unknown`` or ``None``.
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import time
from pathlib import Path
from typing import Any, Optional

from runtime_config import RuntimeConfig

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


def _active_project_file(cfg: RuntimeConfig) -> Path:
    return cfg.data_dir / "active_project.json"


def get_active_project(cfg: RuntimeConfig) -> str:
    pf = _active_project_file(cfg)
    if pf.is_file():
        data = _read_json(pf)
        if isinstance(data, dict) and isinstance(data.get("active_project"), str) and data["active_project"].strip():
            return data["active_project"].strip()
    return "proto"


def set_active_project(cfg: RuntimeConfig, project_id: str) -> str:
    projects = list_projects(cfg)
    ids = [p["id"] for p in projects]
    chosen = project_id.strip() or "proto"
    if ids and chosen not in ids:
        match = next((i for i in ids if chosen.lower() in i.lower()), None)
        chosen = match or ids[0]
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    _active_project_file(cfg).write_text(json.dumps({"active_project": chosen}), encoding="utf-8")
    return chosen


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
        if not (p.is_dir() or p.is_symlink()):
            continue
        real = p.resolve()
        if not real.is_dir() or (p.is_symlink() and real in seen_real):
            continue
        seen_real.add(real)
        meta = _read_json(p / "PROJECT_METADATA.json") or {}
        evals_dir = p / "02_findings_and_evaluations"
        scorecard_count = len(list(evals_dir.glob("*.json"))) if evals_dir.is_dir() else 0
        is_nemotron = "proto" in p.name.lower() or "nemotron" in p.name.lower()
        default_name = (
            "Proto: Zero-Regression Nemotron 3.5 Lightning"
            if "proto" in p.name.lower()
            else ("Nemotron 3.5 Lightning RSI" if is_nemotron else "Jimmy-4B Zero-Regression")
        )
        default_arch = (
            "Hybrid Mamba-2 SSM + Sparse MoE (128 routed + 1 shared)"
            if is_nemotron
            else "Google Gemma-4 Dense Transformer"
        )
        items.append({
            "id": p.name,
            "name": meta.get("display_name") or default_name,
            "base_architecture": meta.get("architecture") or default_arch,
            "parameters": meta.get("parameters") or "unknown",
            "scorecards_count": scorecard_count,
        })
    return items


def _resolve_project_dir(cfg: RuntimeConfig, pid: str) -> Optional[Path]:
    outputs = cfg.engine_root / "outputs"
    if not outputs.is_dir():
        return None
    direct = outputs / pid
    if direct.exists():
        return direct
    if pid in ("jimmy", "jimmy_4b"):
        for cand in ("jimmy_4b_zero_regression", "jimmy"):
            if (outputs / cand).exists():
                return outputs / cand
    if pid in ("proto", "nemotron", "nemotron_rsi"):
        for cand in ("proto", "nemotron_3.5_lightning_rsi"):
            if (outputs / cand).exists():
                return outputs / cand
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
            "winning_candidate": sc.get("winning_candidate") or sc.get("champion_name") or "Baseline Retained",
            "winning_cohort": sc.get("winning_cohort") or sc.get("cohort") or "unknown",
            "baseline_score": base_val,
            "champion_score": champ_val,
            "promoted": bool(sc.get("promoted", False)),
        })
    return rows


def read_overview(cfg: RuntimeConfig, worker_state: dict[str, Any], project: Optional[str] = None) -> dict[str, Any]:
    active_id = (project or get_active_project(cfg)).strip()
    projects = list_projects(cfg)
    proj_meta = next((p for p in projects if p["id"] == active_id), None) or (projects[0] if projects else {})
    proj_dir = _resolve_project_dir(cfg, active_id)
    evals_dir = (proj_dir / "02_findings_and_evaluations") if proj_dir else None
    generations = _parse_generations(evals_dir)

    ledger_dir = cfg.engine_root / "ledger"
    live_status: dict[str, Any] = {}
    for name in (f"{active_id}_status.json", "rsi_status.json", "jimmy_status.json"):
        cand = ledger_dir / name
        if cand.is_file():
            loaded = _read_json(cand)
            if isinstance(loaded, dict):
                live_status = loaded
                break

    pid_file = ledger_dir / "jimmy_process.pid"
    proc_alive = False
    if pid_file.is_file():
        try:
            os.kill(int(pid_file.read_text().strip()), 0)
            proc_alive = True
        except (ValueError, OSError):
            proc_alive = False

    runs = read_runs(cfg, limit=25)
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
            "is_running": proc_alive or bool(live_status.get("is_running", False)),
            "status": "RUNNING" if proc_alive else (live_status.get("status") or "unknown"),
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


def read_runs(cfg: RuntimeConfig, limit: int = 50) -> dict[str, Any]:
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
                "FROM experiments ORDER BY started_at DESC LIMIT ?",
                (limit,),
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
    for entry in items + db_runs:
        rid = str(entry.get("run_id") or "")
        if rid and rid not in seen:
            seen.add(rid)
            merged.append(entry)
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
    baseline = _read_json(evals_dir / "BASELINE_SCORECARD.json") if evals_dir else None
    h2h = _read_json(evals_dir / "HEAD_TO_HEAD_SCORECARD.json") if evals_dir else None

    rows: list[dict[str, Any]] = []
    if isinstance(h2h, dict) and isinstance(h2h.get("benchmark_breakdown"), dict):
        for name, v in h2h["benchmark_breakdown"].items():
            if not isinstance(v, dict):
                continue
            rows.append({
                "suite": name,
                "category": v.get("category") or "benchmark",
                "base": v.get("base", v.get("base_accuracy")),
                "champion": v.get("champion", v.get("champion_accuracy")),
                "delta": v.get("delta"),
            })
    elif isinstance(baseline, dict) and isinstance(baseline.get("benchmark_breakdown"), dict):
        for name, v in baseline["benchmark_breakdown"].items():
            acc = v.get("accuracy") if isinstance(v, dict) else v
            rows.append({
                "suite": name,
                "category": v.get("category", "baseline") if isinstance(v, dict) else "baseline",
                "base": acc,
                "champion": None,
                "delta": None,
            })

    return {
        "project": active_id,
        "has_baseline": isinstance(baseline, dict),
        "has_head_to_head": isinstance(h2h, dict),
        "n_per_suite": (h2h or baseline or {}).get("samples_per_suite"),
        "rows": rows,
        "generations": _parse_generations(evals_dir),
    }


def read_benchmark_traces(cfg: RuntimeConfig, suite: str = "", limit: int = 40) -> dict[str, Any]:
    traces: list[dict[str, Any]] = []
    trace_dirs = [
        cfg.engine_root / "outputs" / "proto" / "02_findings_and_evaluations" / "traces",
        cfg.engine_root / "outputs" / "nemotron_3.5_lightning_rsi" / "02_findings_and_evaluations" / "traces",
        cfg.engine_root / "ledger" / "traces",
    ]
    for td in trace_dirs:
        if not td.is_dir():
            continue
        for jf in sorted(td.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                for line in reversed(jf.read_text(encoding="utf-8", errors="replace").splitlines()):
                    if not line.strip():
                        continue
                    item = json.loads(line)
                    item.setdefault("suite", jf.stem.split("_")[0])
                    if suite and suite.lower() not in str(item.get("suite", "")).lower():
                        continue
                    traces.append(item)
                    if len(traces) >= limit:
                        return {"total": len(traces), "traces": traces}
            except (OSError, ValueError):
                continue
    return {"total": len(traces), "traces": traces}


def read_models(cfg: RuntimeConfig) -> dict[str, Any]:
    models_dir = cfg.engine_root / "models"
    local_models: list[dict[str, Any]] = []
    seen_paths: set[Path] = set()

    def inspect_model_dir(name: str, path: Path, source: str) -> dict[str, Any]:
        resolved = path.resolve()
        has_weights = any(resolved.glob("*.safetensors")) if resolved.is_dir() else False
        size_bytes = _dir_bytes(resolved) if resolved.is_dir() else 0
        cfg_json = _read_json(resolved / "config.json") if resolved.is_dir() else None
        text_cfg = (cfg_json or {}).get("text_config") if isinstance((cfg_json or {}).get("text_config"), dict) else {}
        return {
            "id": name,
            "path": str(path),
            "resolved_path": str(resolved),
            "source": source,
            "is_symlink": path.is_symlink(),
            "weights_status": "weights_ready" if has_weights else "config_only",
            "size_bytes": size_bytes,
            "model_type": (cfg_json or {}).get("model_type") or "unknown",
            "num_hidden_layers": (cfg_json or {}).get("num_hidden_layers") or text_cfg.get("num_hidden_layers"),
            "hidden_size": (cfg_json or {}).get("hidden_size") or text_cfg.get("hidden_size"),
        }

    if models_dir.is_dir():
        for entry in sorted(models_dir.iterdir()):
            if entry.name.startswith("."):
                continue
            if entry.is_dir() or entry.is_symlink():
                seen_paths.add(entry.resolve())
                local_models.append(inspect_model_dir(entry.name, entry, "engine/models"))

    if cfg.base_model_path and cfg.base_model_path.exists() and cfg.base_model_path.resolve() not in seen_paths:
        local_models.append(inspect_model_dir(cfg.base_model_path.name, cfg.base_model_path, "configured_base_model"))

    return {"total": len(local_models), "models": local_models}


def _safe_under(base: Path, target: Path) -> bool:
    try:
        return target.resolve().is_relative_to(base.resolve())
    except OSError:
        return False


def read_library(cfg: RuntimeConfig) -> dict[str, Any]:
    items: list[dict[str, Any]] = []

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
            if f.is_file() and not f.name.startswith(".") and f.suffix in (".md", ".json", ".pdf")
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


def read_report_content(cfg: RuntimeConfig, rel_path: str) -> tuple[int, dict[str, Any]]:
    clean = rel_path.lstrip("/")
    if not clean or ".." in Path(clean).parts:
        return 403, {"error": "invalid path"}

    target = (cfg.engine_root / clean).resolve()
    allowed_roots = [
        (cfg.engine_root / "reports").resolve(),
        (cfg.engine_root / "outputs").resolve(),
        (cfg.engine_root / "docs").resolve(),
    ]
    if not any(_safe_under(root, target) for root in allowed_roots):
        # Also allow looking up by bare filename inside reports/ or outputs/
        cand = next((p for root in allowed_roots if root.is_dir() for p in root.rglob(Path(clean).name) if p.is_file()), None)
        if cand is None:
            return 403, {"error": "path outside allowed library directories"}
        target = cand.resolve()

    if not target.is_file():
        return 404, {"error": "artifact not found"}

    if target.suffix.lower() == ".pdf":
        return 200, {
            "rel_path": target.relative_to(cfg.engine_root).as_posix(),
            "type": "PDF",
            "size_bytes": target.stat().st_size,
            "content": None,
            "note": "Binary PDF file; inspect metadata or open locally.",
        }

    text = target.read_text(encoding="utf-8", errors="replace")
    truncated = len(text) > 120_000
    return 200, {
        "rel_path": target.relative_to(cfg.engine_root).as_posix(),
        "type": target.suffix.lstrip(".").upper(),
        "size_bytes": target.stat().st_size,
        "truncated": truncated,
        "content": text[:120_000],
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
                candidates.extend(p for p in outputs_dir.glob("tmp*") if p.exists())

    planned: list[dict[str, Any]] = []
    reclaimable = 0
    for item in candidates:
        if not _safe_under(cfg.engine_root, item):
            continue
        sz = _dir_bytes(item) if item.is_dir() else (item.stat().st_size if item.is_file() else 0)
        reclaimable += sz
        planned.append({"path": item.relative_to(cfg.engine_root).as_posix(), "bytes": sz})
        if not dry_run:
            if item.is_dir():
                shutil.rmtree(item, ignore_errors=True)
            elif item.is_file():
                item.unlink(missing_ok=True)

    return {
        "dry_run": dry_run,
        "count": len(planned),
        "reclaimable_bytes": reclaimable,
        "items": planned[:100],
    }


def read_logs(cfg: RuntimeConfig, project: Optional[str] = None, limit: int = 80) -> dict[str, Any]:
    active_id = (project or get_active_project(cfg)).strip()
    ledger_dir = cfg.engine_root / "ledger"
    candidates = [
        ledger_dir / f"{active_id}_live.log",
        ledger_dir / "jimmy_live.log",
        cfg.data_dir / "worker.log",
    ]
    for lf in candidates:
        if lf.is_file():
            lines = lf.read_text(encoding="utf-8", errors="replace").splitlines()
            return {"source": lf.name, "lines": lines[-limit:]}
    return {"source": "none", "lines": []}
