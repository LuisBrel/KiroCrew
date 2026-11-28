#!/usr/bin/env python3
"""Pipeline Studio backend -- the video-pipeline repo, visualised and (2.0.0) operated.

The KiroCrew gateway proxies /apps/pipeline-studio/api/* to this process and
signs every forwarded request (``X-KiroCrew-Proxy``, see proxy_auth.py).
State is read live from the repository on every request, so the UI always
reflects the current ledger/workflow state without a cache layer.

The video-pipeline checkout: ``{"repo": "<path>"}`` in ``<app>/data/config.json`` wins
(``$PIPELINE_STUDIO_DATA_DIR`` moves that folder), else ``$PIPELINE_STUDIO_REPO``, else
(2.2.0) the engine bundled with the app at ``<app>/engine``. Without any of them, or when
a setting names a path that is not a directory, the backend exits 2 with one line saying
what to set, before it binds a port.

2.0.0: the same process also serves the studio API moved from Video Pipeline
Studio (backend/studio/, mounted by studio_bridge.py at /api/studio/) and
GET /api/capabilities, which says whether this host has the POSIX features
the run controls need. See docs/SECURITY-POSTURE.md.
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

from aiohttp import web

try:
    from . import board, proxy_auth, studio_bridge
except ImportError:  # script entry point: backend/ is not a package
    if str(Path(__file__).resolve().parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    import board
    import proxy_auth
    import studio_bridge

PORT = int(os.environ.get("PORT", 9171))
APP_NAME = os.environ.get("KIROCREW_APP_NAME", "pipeline-studio")

APP_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("PIPELINE_STUDIO_DATA_DIR") or APP_ROOT / "data")
CONFIG_PATH = DATA_DIR / "config.json"
REPO_ENV = "PIPELINE_STUDIO_REPO"
# 2.2.0: the video-pipeline engine ships inside the app, beside backend/. Found from this
# file's location, so a copied or installed app uses its own copy.
BUNDLED_ENGINE = APP_ROOT / "engine"


class ConfigError(RuntimeError):
    """The video-pipeline repository is not configured or not present."""


def _config_repo(config_path: Path) -> str:
    """The ``repo`` value of the app's config file, or "" when the file is absent."""
    if not config_path.is_file():
        return ""
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        value = data.get("repo") or ""
        if not isinstance(value, str):
            raise ValueError('"repo" must be a string')
    except (OSError, ValueError) as exc:
        raise ConfigError(f"cannot read {config_path}: {exc}") from exc
    return value.strip()


def resolve_repo(environ: dict[str, str] | None = None, config_path: Path | None = None,
                 bundled: Path | None = None) -> Path:
    """Return the video-pipeline checkout or raise ConfigError.

    The installed app's ``data/config.json`` is read first, then ``$PIPELINE_STUDIO_REPO``;
    with neither set, the engine bundled with the app (``<app>/engine``). A setting that
    names a missing folder, or an unreadable config file, is an error, never replaced by
    the bundle.
    """
    environ = os.environ if environ is None else environ
    config_path = CONFIG_PATH if config_path is None else config_path
    bundled = BUNDLED_ENGINE if bundled is None else bundled
    raw, source = _config_repo(config_path), str(config_path)
    if not raw:
        raw, source = (environ.get(REPO_ENV) or "").strip(), f"${REPO_ENV}"
    if not raw:
        if bundled.is_dir():
            return bundled
        raise ConfigError(
            f"video-pipeline repository not configured: the bundled engine {bundled} is missing; "
            f'write {{"repo": "<path to video-pipeline>"}} to {config_path} or set ${REPO_ENV}'
        )
    repo = Path(raw).expanduser()
    if not repo.is_dir():
        raise ConfigError(f"video-pipeline repository from {source} is not a directory: {repo}")
    return repo


# Set by configure() from create_app(); every handler reads them at call time.
REPO: Path
PROGRAM: Path
COMPLETION: Path
WORKFLOW_DIR: Path
SOURCE_WORK: Path
RUNTIME_CANARIES: Path


def configure(repo: Path) -> None:
    global REPO, PROGRAM, COMPLETION, WORKFLOW_DIR, SOURCE_WORK, RUNTIME_CANARIES
    REPO = repo
    PROGRAM = REPO / "configs/programs/youtube-studio-program-v1.json"
    COMPLETION = REPO / "configs/programs/youtube-studio-completion-v1.json"
    WORKFLOW_DIR = REPO / "pipeline/workflows"
    SOURCE_WORK = REPO / "production/mica-silent-beacon/assets/source_work"
    RUNTIME_CANARIES = REPO / "experiments/runtime-canaries-20260827"


_WORKFLOW_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,199}")
# A "<node>.<output>" link reference never contains whitespace, and its output is
# an index or an upper-case ComfyUI type (IMAGE, LATENT). Prose such as "1. Wide
# shot" and file names such as "1.png" that start with a node id are not links.
_LINK_RE = re.compile(r"([^\s.]+)\.(\d+|[A-Z][A-Z0-9_]*)")
_FILE_SUFFIX_RE = re.compile(r"\.(?:png|jpe?g|webp|gif|bmp|tiff?|exr|svg|mp4|webm|mov|mkv|avi|gif|wav|mp3|flac|ogg|"
                             r"safetensors|ckpt|pt|pth|bin|gguf|onnx|json|ya?ml|txt|csv)$", re.I)
_PREVIEW_TYPES = {
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
}


def _authorized(request: web.Request, body: bytes) -> bool:
    """Gateway-signed requests only; loopback callers only on a manual dev start.

    When the gateway injected a secret, a request must carry its signature: a
    loopback caller without one is any other local process and is refused.
    """
    if proxy_auth.proxy_secret():
        return proxy_auth.verify_proxy_request(
            request.headers.get(proxy_auth.HEADER, ""),
            method=request.method,
            target=request.raw_path,
            body=body,
        )
    peer = request.transport.get_extra_info("peername") if request.transport else None
    return bool(peer) and peer[0] in ("127.0.0.1", "::1")


def _json(data: Any, status: int = 200) -> web.Response:
    # ASCII-escaped: a lone surrogate (an undecodable file name, a "\ud800" in a
    # workflow) stays valid JSON instead of failing to encode and answering 500.
    return web.Response(
        text=json.dumps(data, sort_keys=True),
        content_type="application/json",
        status=status,
    )


def _finite_float(token: str) -> float | None:
    value = float(token)
    return value if math.isfinite(value) else None


def _read_json(path: Path) -> Any:
    # NaN, Infinity and overflowing floats such as 1e400 are read as null: echoed
    # back, they would make the response invalid JSON and blank the whole listing.
    raw_text = path.read_text(encoding="utf-8")
    try:
        return json.loads(raw_text, parse_constant=lambda _token: None,
                          parse_float=_finite_float)
    except json.JSONDecodeError:
        candidate_rel = raw_text.strip()
        if "\n" not in candidate_rel and candidate_rel.endswith(".json"):
            target = (path.parent / candidate_rel).resolve()
            if target.is_relative_to(REPO.resolve()) and target.is_file() and target != path.resolve():
                return json.loads(target.read_text(encoding="utf-8"),
                                  parse_constant=lambda _token: None,
                                  parse_float=_finite_float)
        raise


def _dicts(value: Any) -> list[dict[str, Any]]:
    """The dict items of a ledger list; anything else (null, a number, a string) is empty."""
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _completion_scope() -> str:
    """The optional completion file's scope, or "" when it is absent or malformed."""
    if not COMPLETION.is_file():
        return ""
    try:
        data = _read_json(COMPLETION)
    except (OSError, ValueError, RecursionError):
        return ""
    scope = data.get("scope") if isinstance(data, dict) else None
    return scope if isinstance(scope, str) else ""


async def health(_request: web.Request) -> web.Response:
    # Unauthenticated on purpose: the gateway's health probe is unsigned. No data.
    return _json({"ok": True, "app": APP_NAME, "ts": time.time()})


# --------------------------------------------------------------------------
# Program ledger
# --------------------------------------------------------------------------

def _program_state() -> dict[str, Any]:
    program = _read_json(PROGRAM)
    tranche = _dicts(program.get("immediate_tranche"))
    done = sum(1 for t in tranche if t.get("done"))
    milestones = [
        {"id": m.get("id"), "name": m.get("name"), "status": m.get("status")}
        for m in _dicts(program.get("milestones"))
    ]
    by_status: dict[str, int] = {}
    for t in tranche:
        key = "done" if t.get("done") else "open"
        by_status[key] = by_status.get(key, 0) + 1
    return {
        "production_ready": program.get("production_ready"),
        "status": program.get("status"),
        "tranche_total": len(tranche),
        "tranche_done": done,
        "by_status": by_status,
        "milestones": milestones,
        "workstreams": [
            {
                "id": w.get("id"),
                "name": w.get("name"),
                "status": w.get("status"),
                "first_missing_proof": w.get("first_missing_proof"),
            }
            for w in _dicts(program.get("workstreams"))
        ],
        "tasks": [
            {
                "id": t.get("id"),
                "milestone_id": t.get("milestone_id"),
                "workstream_id": t.get("workstream_id"),
                "task": t.get("task"),
                "done": bool(t.get("done")),
            }
            for t in tranche
        ],
        "completion": _completion_scope(),
    }


# --------------------------------------------------------------------------
# Workflows: parse ComfyUI-style graphs into nodes + edges
# --------------------------------------------------------------------------

# Standard ComfyUI input names for the timing figures the page shows.
_FRAME_INPUTS = ("num_frames", "length", "frames", "frame_count")
_RATE_INPUTS = ("frame_rate", "fps")


def _analysis(nodes: list[dict[str, Any]]) -> dict[str, Any]:
    """Numeric parameters plus frames, frame rate, duration and sampler steps.

    Derived only from the workflow's own numeric inputs: frames and rate from
    the standard input names above, steps from the ``steps`` input of sampler
    and scheduler nodes. A figure the workflow does not state stays None.
    """
    params: list[dict[str, Any]] = []
    frames: list[int] = []
    rates: list[float] = []
    steps = 0
    for node in nodes:
        sampler = re.search(r"sampler|scheduler", str(node.get("class", "")), re.I) is not None
        for name, value in (node.get("inputs") or {}).items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                continue
            params.append({"node": node["id"], "class": node["class"], "name": name, "value": value})
            if name in _FRAME_INPUTS and isinstance(value, int) and value > 0:
                frames.append(value)
            elif name in _RATE_INPUTS and value > 0:
                rates.append(float(value))
            elif name == "steps" and sampler and isinstance(value, int) and value > 0:
                steps += value
    num_frames = max(frames) if frames else None
    frame_rate = max(rates) if rates else None
    if frame_rate is not None and frame_rate.is_integer():
        frame_rate = int(frame_rate)
    try:
        duration = round(num_frames / frame_rate, 2) if num_frames and frame_rate else None
    except OverflowError:  # a frame count too large for a float says nothing about length
        duration = None
    return {
        "params": params,
        "num_frames": num_frames,
        "frame_rate": frame_rate,
        "duration_seconds": duration,
        "total_sampler_steps": steps or None,
    }


def _workflow_summary(path: Path) -> dict[str, Any]:
    try:
        raw = _read_json(path)
    except (OSError, ValueError, RecursionError) as exc:  # unreadable, not JSON, or nested too deep
        return {"id": path.stem, "name": path.stem, "error": str(exc)}
    if not isinstance(raw, dict):
        return {"id": path.stem, "name": path.stem, "error": "not a ComfyUI API-format graph (expected an object)"}
    nodes: list[dict[str, Any]] = []
    node_id_to_index: dict[str, int] = {}
    for key, value in raw.items():
        if key.startswith("_") or not isinstance(value, dict):
            continue
        class_type = value.get("class_type") or value.get("classType")
        if not class_type:
            continue
        meta = value.get("_meta") if isinstance(value.get("_meta"), dict) else {}
        inputs = value.get("inputs") if isinstance(value.get("inputs"), dict) else {}
        node_id_to_index[str(key)] = len(nodes)
        nodes.append(
            {
                "id": str(key),
                "class": class_type,
                "title": meta.get("title", class_type),
                "inputs": inputs,
            }
        )
    # Edges: an input value like "<node>.<output>" or ["<node>", <n>] references another node.
    edges: list[dict[str, Any]] = []
    for node in nodes:
        for name, value in node["inputs"].items():
            src = None
            link = _LINK_RE.fullmatch(value) if isinstance(value, str) and not _FILE_SUFFIX_RE.search(value) else None
            if link:
                candidate = link.group(1)
                if candidate in node_id_to_index and candidate != node["id"]:
                    src = candidate
            elif isinstance(value, list) and len(value) == 2 and isinstance(value[0], str):
                if value[0] in node_id_to_index and value[0] != node["id"]:
                    src = value[0]
            if src is not None:
                edges.append(
                    {
                        "from": src,
                        "to": node["id"],
                        "input": name,
                        "from_index": node_id_to_index[src],
                        "to_index": node_id_to_index[node["id"]],
                    }
                )
    perf = raw.get("_perf") if isinstance(raw.get("_perf"), dict) else None
    return {
        "id": path.stem,
        "name": path.stem.replace("workflow_", "").replace("_", " "),
        "file": path.relative_to(REPO).as_posix(),
        "nodes": nodes,
        "edges": edges,
        "node_count": len(nodes),
        "edge_count": len(edges),
        "analysis": _analysis(nodes),
        **({"perf": perf} if perf else {}),
    }


def _workflows() -> list[dict[str, Any]]:
    if not WORKFLOW_DIR.is_dir():
        return []
    out = []
    for path in sorted(WORKFLOW_DIR.glob("*.json")):
        if not path.is_file():
            continue  # a folder or a broken link named like a workflow is not one
        if workflow_path(path.stem) is None:
            # ?id= refuses this name, so the page could never open it: say why.
            named_ok = _WORKFLOW_ID_RE.fullmatch(path.stem) and ".." not in path.stem
            out.append({"id": path.stem, "name": path.stem, "file": path.relative_to(REPO).as_posix(),
                        "error": "the file is a link that leads outside the repository" if named_ok else
                                 "file name cannot be opened: use letters, digits, '.', '_' or '-' "
                                 "(starting with a letter or digit, no '..')"})
            continue
        summary = _workflow_summary(path)
        analysis = summary.get("analysis") or {}
        out.append(
            {
                "id": summary.get("id"),
                "name": summary.get("name"),
                "file": summary.get("file"),
                "node_count": summary.get("node_count"),
                "edge_count": summary.get("edge_count"),
                "num_frames": analysis.get("num_frames"),
                "frame_rate": analysis.get("frame_rate"),
                "duration_seconds": analysis.get("duration_seconds"),
                "total_sampler_steps": analysis.get("total_sampler_steps"),
                "error": summary.get("error"),
            }
        )
    return out


# --------------------------------------------------------------------------
# Source work (Mica) + runtime canaries (rendered outputs)
# --------------------------------------------------------------------------

def _source_work() -> list[dict[str, Any]]:
    out = []
    if not SOURCE_WORK.is_dir():
        return out
    for path in sorted(SOURCE_WORK.iterdir()):
        if not path.is_dir():
            continue
        status = None
        for name in ("DRAFT_STATUS.md", "ADVISORY_VISUAL_REVIEW.md"):
            candidate = path / name
            if candidate.is_file():
                try:
                    # Bounded read: only the excerpt is shown, whatever the file's size.
                    with candidate.open("rb") as fh:
                        status = fh.read(1600).decode("utf-8", errors="replace").replace("\r\n", "\n")[:400]
                except OSError:
                    status = None
                break
        pngs = [p.name for p in sorted(path.glob("*.png"))][:6]
        svgs = [p.name for p in sorted(path.glob("*.svg"))][:6]
        files = [p.name for p in sorted(path.iterdir()) if p.is_file() and _previewable(p)][:12]
        out.append(
            {
                "id": path.name,
                "status_excerpt": status,
                "pngs": pngs,
                "svgs": svgs,
                "files": files,
            }
        )
    return out


def _previewable(path: Path) -> bool:
    """A file /api/file would serve (by type)."""
    return path.suffix.lower() in _PREVIEW_TYPES


def _canaries() -> list[dict[str, Any]]:
    out = []
    if not RUNTIME_CANARIES.is_dir():
        return out
    for path in sorted(RUNTIME_CANARIES.iterdir()):
        if path.is_file() and (_previewable(path) or path.suffix.lower() == ".json"):
            out.append({"name": path.name, "size": path.stat().st_size})
        elif path.is_dir():
            # Filter before the cap, so logs sorted first cannot push a preview out.
            artifacts = [
                p.name for p in sorted(path.iterdir())
                if p.is_file() and (_previewable(p) or p.suffix.lower() == ".json")
            ][:12]
            out.append({"name": path.name, "artifacts": artifacts})
    return out


def _repo_rel(path: Path) -> str:
    return path.relative_to(REPO).as_posix()


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------

def _unavailable(exc: Exception) -> web.Response:
    """A repository file is missing or unreadable: say which, as JSON, not a 500."""
    return _json({"error": f"video-pipeline data unavailable: {exc}"}, 503)


async def status_handler(request: web.Request) -> web.Response:
    if not _authorized(request, b""):
        return web.Response(status=401, text="unauthorized")
    try:
        return _json(_program_state())
    except (OSError, ValueError, AttributeError) as exc:
        return _unavailable(exc)


def workflow_path(workflow_id: str) -> Path | None:
    """The workflow file for an id, or None when the id is not one plain file name."""
    if not _WORKFLOW_ID_RE.fullmatch(workflow_id or "") or ".." in workflow_id:
        return None
    path = WORKFLOW_DIR / f"{workflow_id}.json"
    if path.parent != WORKFLOW_DIR or not path.is_file():
        return None
    # Like preview_path: a link that leads out of the checkout is not followed.
    try:
        inside = path.resolve().is_relative_to(REPO.resolve())
    except (OSError, ValueError):
        return None
    return path if inside else None


async def workflows_handler(request: web.Request) -> web.Response:
    if not _authorized(request, b""):
        return web.Response(status=401, text="unauthorized")
    wf = request.query.get("id")
    try:
        if wf:
            path = workflow_path(wf)
            if path is None:
                return _json({"error": "workflow not found"}, 404)
            return _json(_workflow_summary(path))
        return _json({"workflows": _workflows()})
    except OSError as exc:
        return _unavailable(exc)


async def source_work_handler(request: web.Request) -> web.Response:
    if not _authorized(request, b""):
        return web.Response(status=401, text="unauthorized")
    try:
        return _json({"source_work": _source_work(), "root": _repo_rel(SOURCE_WORK)})
    except OSError as exc:
        return _unavailable(exc)


async def canaries_handler(request: web.Request) -> web.Response:
    if not _authorized(request, b""):
        return web.Response(status=401, text="unauthorized")
    try:
        return _json({"canaries": _canaries(), "root": _repo_rel(RUNTIME_CANARIES)})
    except OSError as exc:
        return _unavailable(exc)


def preview_path(rel: str) -> tuple[Path | None, int]:
    """Resolve a preview request to a file inside the repository, or an HTTP status.

    Only a relative POSIX path with no ``..`` part, no backslash and no drive is
    accepted, and the resolved file must still lie inside the repository, so a
    symlink cannot lead out of it (a sibling such as ``video-pipeline-old`` is
    outside even though its name starts the same way).
    """
    if (not rel or "\\" in rel or rel.startswith("/") or PureWindowsPath(rel).drive
            or ".." in PurePosixPath(rel).parts):
        return None, 400
    repo_root = REPO.resolve()
    path = (repo_root / rel).resolve()
    if not path.is_relative_to(repo_root):
        return None, 403
    if path.suffix.lower() not in _PREVIEW_TYPES:
        return None, 415
    if not path.is_file():
        return None, 404
    return path, 200


async def file_handler(request: web.Request) -> web.StreamResponse:
    """Serve a whitelisted artifact (png/svg/mp4/...) from the repo for preview."""
    if not _authorized(request, b""):
        return web.Response(status=401, text="unauthorized")
    rel = request.query.get("path", "")
    # A NUL byte is never a file name; refused before preview_path, which is unchanged.
    try:
        path, status = (None, 400) if "\x00" in rel else preview_path(rel)
    except (OSError, ValueError):
        path, status = None, 400
    if path is None:
        text = {400: "bad path", 403: "outside repo", 415: "unsupported type", 404: "not found"}[status]
        return web.Response(status=status, text=text)
    # FileResponse streams from disk and answers Range requests, so a video
    # preview can seek without the whole file being read into memory.
    headers = {"Content-Type": _PREVIEW_TYPES[path.suffix.lower()], "X-Content-Type-Options": "nosniff"}
    if path.suffix.lower() == ".svg":
        # An SVG opened as its own page (the "open in a new tab" link) would run
        # any script it carries on the dashboard origin; sandbox it. An <img> is
        # unaffected: a response CSP does not apply to a subresource.
        headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
    return web.FileResponse(path, headers=headers)


async def capabilities_handler(request: web.Request) -> web.Response:
    """Whether this host can run the studio's run controls (Mac/Linux POSIX features)."""
    if not _authorized(request, b""):
        return web.Response(status=401, text="unauthorized")
    return _json(studio_bridge.probe())


async def board_handler(request: web.Request) -> web.Response:
    """Read-only Studio Visual Board index across MLX runs and configured media roots."""
    if not _authorized(request, b""):
        return web.Response(status=401, text="unauthorized")
    source = request.query.get("source", "all")
    return web.Response(
        text=json.dumps(board.build_board_payload(REPO, DATA_DIR, source), sort_keys=True),
        content_type="application/json",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


async def board_presets_handler(request: web.Request) -> web.Response:
    """Read-only format, safe-zone, and style presets for the Studio Visual Board."""
    if not _authorized(request, b""):
        return web.Response(status=401, text="unauthorized")
    return web.Response(
        text=json.dumps(board.load_board_presets(REPO), sort_keys=True),
        content_type="application/json",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


async def board_media_handler(request: web.Request) -> web.StreamResponse:
    """Stream an allowlisted Studio Visual Board media file with Range support."""
    if not _authorized(request, b""):
        return web.Response(status=401, text="unauthorized")
    alias = request.query.get("root", "")
    rel = request.query.get("path", "")
    roots = board.resolve_board_roots(DATA_DIR)
    path, status = board.resolve_board_media(roots, alias, rel)
    if path is None:
        text = {400: "bad path", 403: "forbidden", 415: "unsupported type", 404: "not found"}[status]
        return web.Response(status=status, text=text)
    ctype = board.ALLOWED_BOARD_EXTS[path.suffix.lower()]
    return web.FileResponse(path, headers={"Content-Type": ctype, "X-Content-Type-Options": "nosniff"})


_BOARD_JOBS: dict[str, dict[str, Any]] = {}
_BOARD_GPU_LOCK = asyncio.Lock()


async def _run_mlx_job(job_id: str, cmd: list[str]) -> None:
    async with _BOARD_GPU_LOCK:
        _BOARD_JOBS[job_id]["status"] = "running"
        _BOARD_JOBS[job_id]["started_at"] = time.time()
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
            out_bytes, _ = await proc.communicate()
            _BOARD_JOBS[job_id]["returncode"] = proc.returncode
            _BOARD_JOBS[job_id]["status"] = "complete" if proc.returncode == 0 else "failed"
            _BOARD_JOBS[job_id]["log_tail"] = (out_bytes or b"").decode("utf-8", errors="replace")[-1500:]
        except OSError as exc:
            _BOARD_JOBS[job_id]["status"] = "failed"
            _BOARD_JOBS[job_id]["log_tail"] = str(exc)
        finally:
            _BOARD_JOBS[job_id]["finished_at"] = time.time()


async def board_jobs_handler(request: web.Request) -> web.Response:
    """List local MLX Visual Studio jobs."""
    if not _authorized(request, b""):
        return web.Response(status=401, text="unauthorized")
    jobs = sorted(_BOARD_JOBS.values(), key=lambda j: j.get("created_at", 0), reverse=True)[:20]
    return web.Response(
        text=json.dumps({"jobs": jobs}, sort_keys=True),
        content_type="application/json",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


async def board_launch_handler(request: web.Request) -> web.Response:
    """Launch an MLX Visual Studio run_suite.py job (Mac/Linux only, single-GPU mutex)."""
    body = await request.read()
    if not _authorized(request, body):
        return web.Response(status=401, text="unauthorized")
    caps = studio_bridge.probe()
    if not caps.get("available"):
        return _json({"error": "run_controls_unavailable", "message": "Mac/Linux only",
                      "detail": caps.get("detail") or "Run controls require Mac/Linux."}, 501)
    try:
        payload = json.loads(body.decode("utf-8") or "{}")
    except ValueError:
        return _json({"error": "invalid_json"}, 400)
    style = str(payload.get("style") or "stop_motion")
    fmt = str(payload.get("format") or "16:9")
    frames = int(payload.get("num_frames") or 49)
    if not re.fullmatch(r"[a-z0-9_]{1,40}", style) or fmt not in ("16:9", "9:16", "1:1") or frames not in (33, 49, 65, 97):
        return _json({"error": "invalid_parameters"}, 400)

    mlx_home = Path(os.environ.get("MLX_STUDIO_DIR") or (Path.home() / "mlx-studio")).expanduser()
    runner = mlx_home / "run_suite.py"
    py_bin = mlx_home / ".venv" / "bin" / "python"
    if not runner.is_file() or not py_bin.is_file():
        return _json({"error": "mlx_studio_not_found", "detail": "run_suite.py or .venv/bin/python missing"}, 404)

    job_id = uuid.uuid4().hex[:12]
    run_id = f"{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}_{style}_{fmt.replace(':', 'x')}"
    cmd = [str(py_bin), str(runner), "--styles", style, "--formats", fmt, "--num-frames", str(frames), "--run-id", run_id]
    _BOARD_JOBS[job_id] = {
        "job_id": job_id,
        "run_id": run_id,
        "style": style,
        "format": fmt,
        "num_frames": frames,
        "status": "queued",
        "created_at": time.time(),
    }
    asyncio.create_task(_run_mlx_job(job_id, cmd))
    return _json({"job": _BOARD_JOBS[job_id]}, 202)


def create_app() -> web.Application:
    """Resolve the repository (raises ConfigError) and build the routes."""
    configure(resolve_repo())
    app = web.Application(client_max_size=8 * 1024 * 1024)
    app.router.add_get("/health", health)
    app.router.add_get("/api/status", status_handler)
    app.router.add_get("/api/workflows", workflows_handler)
    app.router.add_get("/api/source-work", source_work_handler)
    app.router.add_get("/api/canaries", canaries_handler)
    app.router.add_get("/api/file", file_handler)
    app.router.add_get("/api/capabilities", capabilities_handler)
    app.router.add_get("/api/board", board_handler)
    app.router.add_get("/api/board/presets", board_presets_handler)
    app.router.add_get("/api/board/media", board_media_handler)
    app.router.add_get("/api/board/jobs", board_jobs_handler)
    app.router.add_post("/api/board/launch", board_launch_handler)
    # The moved studio API keeps its own signature check (secret required, POST one-shot).
    studio_bridge.mount(app, REPO)
    return app


def main() -> None:
    try:
        app = create_app()
    except ConfigError as exc:
        print(f"pipeline-studio: {exc}", file=sys.stderr)
        raise SystemExit(2) from None
    web.run_app(app, host="127.0.0.1", port=PORT, print=None)


if __name__ == "__main__":
    main()
