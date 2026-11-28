"""Read-only Studio Visual Board scanner and media confinement for Pipeline Studio."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

ALLOWED_BOARD_EXTS = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".webm": "video/webm",
    ".ass": "text/plain; charset=utf-8",
    ".json": "application/json",
}

_STYLE_LABELS = {
    "stop_motion": "Clay Stop-Motion (Laika / Aardman)",
    "realistic": "35mm Documentary Realism",
    "anime": "Theatrical Cel Anime (Shinkai / Ghibli)",
    "adventure_time": "Expressive 2D Cartoon (Adventure Time)",
}


def resolve_board_roots(data_dir: Path, environ: dict[str, str] | None = None) -> dict[str, Path]:
    """Return {alias: resolved_dir} for allowlisted Studio Visual Board media roots."""
    env = os.environ if environ is None else environ
    roots: dict[str, Path] = {}

    mlx_home = Path(env.get("MLX_STUDIO_DIR") or (Path.home() / "mlx-studio")).expanduser()
    mlx_runs = mlx_home / "runs"
    if mlx_runs.is_dir():
        roots["mlx_runs"] = mlx_runs.resolve()

    studio_runs = data_dir / "runs"
    if studio_runs.is_dir():
        roots["studio_runs"] = studio_runs.resolve()

    cfg_path = data_dir / "config.json"
    if cfg_path.is_file():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            extra = cfg.get("board_roots") if isinstance(cfg, dict) else None
            if isinstance(extra, dict):
                for alias, raw_path in extra.items():
                    if isinstance(alias, str) and isinstance(raw_path, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,40}", alias):
                        p = Path(raw_path).expanduser()
                        if p.is_dir():
                            roots[alias] = p.resolve()
        except (OSError, ValueError):
            pass

    env_roots = (env.get("PIPELINE_STUDIO_BOARD_ROOTS") or "").strip()
    if env_roots:
        for item in env_roots.split(os.pathsep):
            if "=" in item:
                alias, raw_path = item.split("=", 1)
                if re.fullmatch(r"[A-Za-z0-9_-]{1,40}", alias.strip()):
                    p = Path(raw_path.strip()).expanduser()
                    if p.is_dir():
                        roots[alias.strip()] = p.resolve()

    return roots


def resolve_board_media(roots: dict[str, Path], alias: str, rel: str) -> tuple[Path | None, int]:
    """Confine a media request to an allowlisted root, rejecting symlinks and traversal."""
    base = roots.get(alias)
    if base is None:
        return None, 404
    if (
        not rel
        or "\x00" in rel
        or "\\" in rel
        or rel.startswith("/")
        or PureWindowsPath(rel).drive
        or ".." in PurePosixPath(rel).parts
    ):
        return None, 400

    candidate = base / rel
    # Reject symlinks anywhere along the path from base to candidate
    cur = candidate
    base_resolved = base.resolve()
    while True:
        if cur.is_symlink():
            return None, 403
        if cur == base or cur == cur.parent:
            break
        cur = cur.parent

    try:
        resolved = candidate.resolve()
    except OSError:
        return None, 400

    if not resolved.is_relative_to(base_resolved):
        return None, 403
    if resolved.suffix.lower() not in ALLOWED_BOARD_EXTS:
        return None, 415
    if not resolved.is_file():
        return None, 404
    return resolved, 200


def _read_json_safe(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _card_from_meta(root_alias: str, rel_prefix: str, rel_file: str, meta: dict[str, Any] | None, kind: str) -> dict[str, Any]:
    rel_path = f"{rel_prefix}/{rel_file}".strip("/") if rel_prefix else rel_file
    m = meta if isinstance(meta, dict) else {}
    return {
        "kind": kind,
        "root": root_alias,
        "rel": rel_path,
        "name": Path(rel_file).name,
        "model_key": m.get("model_key"),
        "hf_repo": m.get("hf_repo"),
        "role": m.get("role"),
        "format_preset": m.get("format_preset"),
        "elapsed_sec": m.get("elapsed_sec"),
        "returncode": m.get("returncode"),
        "ffprobe": m.get("ffprobe"),
        "gate_report": m.get("gate_report"),
        "cmd": m.get("cmd"),
        "subtitle_file": m.get("subtitle_file"),
    }


def _scan_run_manifest(root_alias: str, run_dir: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    run_id = str(manifest.get("run_id") or run_dir.name)
    lanes = []
    for lane in manifest.get("lanes") or []:
        if not isinstance(lane, dict):
            continue
        raw_bible = lane.get("bible") or {}
        bible: dict[str, Any] = {}
        for bslot in ("character_sheet", "environment_plate"):
            bentry = raw_bible.get(bslot)
            if isinstance(bentry, dict) and isinstance(bentry.get("rel"), str):
                bible[bslot] = _card_from_meta(root_alias, run_dir.name, bentry["rel"], bentry.get("meta"), "image")
        raw_cards = lane.get("cards") or {}
        cards: dict[str, Any] = {}
        for slot in ("keyframe", "end_keyframe", "motion", "transition", "subtitle"):
            entry = raw_cards.get(slot)
            if not isinstance(entry, dict):
                continue
            rel = entry.get("final_rel") if slot == "subtitle" and entry.get("final_rel") else entry.get("rel")
            if not isinstance(rel, str):
                continue
            ext = Path(rel).suffix.lower()
            kind = "video" if ext in (".mp4", ".mov", ".webm") else "image" if ext in (".png", ".jpg", ".jpeg", ".webp") else "subtitle"
            cards[slot] = _card_from_meta(root_alias, run_dir.name, rel, entry.get("meta"), kind)
            if slot == "subtitle" and isinstance(entry.get("rel"), str):
                cards[slot]["ass_rel"] = f"{run_dir.name}/{entry['rel']}"
        lanes.append({
            "id": lane.get("id") or lane.get("style"),
            "style": lane.get("style"),
            "style_label": lane.get("style_label") or _STYLE_LABELS.get(str(lane.get("style")), str(lane.get("style"))),
            "format_preset": lane.get("format_preset") or "16:9",
            "seed": lane.get("seed"),
            "physics_notes": lane.get("physics_notes") or [],
            "subtitle_cues": lane.get("subtitle_cues") or [],
            "bible": bible,
            "cards": cards,
        })
    return {
        "id": f"{root_alias}:{run_id}",
        "run_id": run_id,
        "root": root_alias,
        "kind": "production_suite",
        "created_at": manifest.get("created_at"),
        "lanes": lanes,
    }


def _scan_legacy_matrix(root_alias: str, root_dir: Path) -> dict[str, Any] | None:
    """Group <model_key>/<style_key>.(png|mp4) + .json into Studio Board lanes."""
    by_style: dict[str, dict[str, Any]] = {}
    for model_dir in sorted(root_dir.iterdir()):
        if not model_dir.is_dir() or model_dir.name == "comfyui_workflows":
            continue
        for media_path in sorted(model_dir.iterdir()):
            if not media_path.is_file():
                continue
            ext = media_path.suffix.lower()
            if ext not in (".png", ".mp4", ".mov", ".webm"):
                continue
            style_key = media_path.stem
            lane = by_style.setdefault(style_key, {
                "id": style_key,
                "style": style_key,
                "style_label": _STYLE_LABELS.get(style_key, style_key.replace("_", " ").title()),
                "format_preset": "1:1" if ext == ".png" else "16:9",
                "seed": None,
                "physics_notes": [],
                "subtitle_cues": [],
                "cards": {},
            })
            meta = _read_json_safe(media_path.with_suffix(".json"))
            rel = f"{model_dir.name}/{media_path.name}"
            if ext == ".png":
                lane["cards"]["keyframe"] = _card_from_meta(root_alias, "", rel, meta, "image")
            elif "ltx" in model_dir.name:
                lane["cards"]["motion"] = _card_from_meta(root_alias, "", rel, meta, "video")
            else:
                lane["cards"]["wan_motion"] = _card_from_meta(root_alias, "", rel, meta, "video")
    if not by_style:
        return None
    return {
        "id": f"{root_alias}:benchmark_matrix",
        "run_id": "benchmark_matrix",
        "root": root_alias,
        "kind": "benchmark_matrix",
        "created_at": None,
        "lanes": list(by_style.values()),
    }


def _workflow_audit(repo: Path, environ: dict[str, str] | None = None) -> dict[str, Any]:
    env = os.environ if environ is None else environ
    mlx_home = Path(env.get("MLX_STUDIO_DIR") or (Path.home() / "mlx-studio")).expanduser()
    manifest = _read_json_safe(mlx_home / "models_manifest.json") or {}
    blocked_re = re.compile(manifest.get("blocked_regex") or r"(?i)(\b5b\b|gguf|nvfp4|int8_convrot)")

    catalog_path = repo / "content_pipelines" / "_shared" / "workflows" / "catalog.json"
    catalog = _read_json_safe(catalog_path) or {}
    entries = catalog.get("workflows") if isinstance(catalog, dict) else []
    archived_comfyui = 0
    blocked_models = 0
    for wf in entries or []:
        if not isinstance(wf, dict):
            continue
        archived_comfyui += 1
        models = wf.get("required_models") or []
        if any(blocked_re.search(str(m)) for m in models):
            blocked_models += 1

    mlx_models = []
    for key, spec in (manifest.get("models") or {}).items():
        if isinstance(spec, dict):
            local_dir = Path(str(spec.get("local_dir") or ""))
            mlx_models.append({
                "model_key": key,
                "modality": spec.get("modality"),
                "capabilities": spec.get("capabilities") or [],
                "hf_repo": spec.get("hf_repo"),
                "installed": local_dir.is_dir(),
            })

    return {
        "mlx_models": mlx_models,
        "comfyui_catalog_total": archived_comfyui,
        "comfyui_blocked_count": blocked_models,
        "comfyui_status": "archived_offline",
    }


def build_board_payload(
    repo: Path,
    data_dir: Path,
    source_filter: str = "all",
    environ: dict[str, str] | None = None,
) -> dict[str, Any]:
    roots = resolve_board_roots(data_dir, environ)
    runs: list[dict[str, Any]] = []
    for alias, root_dir in roots.items():
        if source_filter not in ("all", alias):
            continue
        if alias in ("mlx_runs", "studio_runs"):
            for sub in sorted(root_dir.iterdir(), reverse=True):
                if not sub.is_dir():
                    continue
                m_path = sub / "run_manifest.json"
                if m_path.is_file():
                    manifest = _read_json_safe(m_path)
                    if isinstance(manifest, dict):
                        runs.append(_scan_run_manifest(alias, sub, manifest))
        else:
            legacy = _scan_legacy_matrix(alias, root_dir)
            if legacy:
                runs.append(legacy)

    return {
        "sources": sorted(roots.keys()),
        "runs": runs,
        "audit": _workflow_audit(repo, environ),
    }


def load_board_presets(repo: Path, environ: dict[str, str] | None = None) -> dict[str, Any]:
    env = os.environ if environ is None else environ
    mlx_home = Path(env.get("MLX_STUDIO_DIR") or (Path.home() / "mlx-studio")).expanduser()
    mlx_presets = _read_json_safe(mlx_home / "presets.json") or {}
    style_lib = _read_json_safe(repo / "configs" / "style-presets" / "library-v1.json") or {}
    return {
        "formats": mlx_presets.get("formats") or {},
        "styles": mlx_presets.get("styles") or {},
        "engine_style_count": len(style_lib.get("presets") or {}),
    }
