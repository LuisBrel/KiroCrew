"""End-to-end research, Harkness CLI, NotebookLM, Drive offload & export pipeline (stdlib only)."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from runtime_config import RuntimeConfig

_INTERNAL_TERMS_RE = re.compile(r"\b(jimmy|pelican|bender[\s_-]?bench)\b", re.IGNORECASE)
_ABS_HOME_RE = re.compile(r"(/Users/[^\s`'\"]+|/home/[^\s`'\"]+)")
_IP_RE = re.compile(r"\b(?:100\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3})\b")


def _redact_public(text: str) -> tuple[str, list[str]]:
    hits: list[str] = []
    for m in _INTERNAL_TERMS_RE.findall(text):
        if m.lower() not in hits:
            hits.append(m.lower())
    cleaned = _INTERNAL_TERMS_RE.sub("target-campaign", text)
    cleaned = _ABS_HOME_RE.sub("~/<workspace>", cleaned)
    cleaned = _IP_RE.sub("[REDACTED_HOST]", cleaned)
    return cleaned, hits


def _repo_cwd(cfg: RuntimeConfig) -> Path:
    if cfg.engine_root.parent.is_dir():
        return cfg.engine_root.parent
    if cfg.engine_root.is_dir():
        return cfg.engine_root
    return cfg.app_root


_SESSION_ID_RE = re.compile(r"^[a-zA-Z0-9_.-]{1,128}$")


def _read_harkness_token(cfg: RuntimeConfig) -> str | None:
    tok_path = cfg.harness_dir / "web_token"
    if not tok_path.is_file():
        return None
    val = tok_path.read_text(encoding="utf-8").strip()
    return val or None


def fetch_harkness_studio_state(cfg: RuntimeConfig) -> tuple[int, dict[str, Any]]:
    """Fetch Harkness Studio (:8420) & live oMLX (:8199) models server-side without exposing tokens."""
    models = _list_omlx_models()
    default_model = _pick_omlx_model()
    token = _read_harkness_token(cfg)
    if not token:
        return 200, {
            "ok": False, "studio_online": False, "omlx_online": bool(models),
            "models": models, "default_model": default_model,
            "error": "web_token not found on host", "sessions": [],
        }
    headers = {"Authorization": f"Bearer {token}"}
    try:
        req = urllib.request.Request("http://127.0.0.1:8420/v1/sessions", headers=headers)
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            sessions = data.get("sessions", []) if isinstance(data, dict) else []
            return 200, {
                "ok": True,
                "studio_online": True,
                "omlx_online": bool(models),
                "models": models,
                "default_model": default_model,
                "active_session_id": data.get("active_session_id") if isinstance(data, dict) else None,
                "sessions": sessions[:25],
            }
    except (urllib.error.URLError, OSError, TimeoutError, ValueError) as exc:
        return 200, {
            "ok": False, "studio_online": False, "omlx_online": bool(models),
            "models": models, "default_model": default_model,
            "error": str(exc), "sessions": [],
        }


def create_harkness_session(cfg: RuntimeConfig) -> tuple[int, dict[str, Any]]:
    token = _read_harkness_token(cfg)
    if not token:
        return 503, {"ok": False, "error": "web_token not found on host"}
    try:
        req = urllib.request.Request(
            "http://127.0.0.1:8420/v1/sessions",
            data=b"{}",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            return 200, json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, TimeoutError, ValueError) as exc:
        return 502, {"ok": False, "error": str(exc)}


def get_harkness_session(cfg: RuntimeConfig, session_id: str) -> tuple[int, dict[str, Any]]:
    if not _SESSION_ID_RE.fullmatch(session_id or ""):
        return 400, {"ok": False, "error": "invalid session_id"}
    token = _read_harkness_token(cfg)
    if not token:
        return 503, {"ok": False, "error": "web_token not found on host"}
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:8420/v1/sessions/{session_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            return 200, json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, TimeoutError, ValueError) as exc:
        return 502, {"ok": False, "error": str(exc)}


def _harkness_bin(cfg: RuntimeConfig) -> list[str] | None:
    venv_bin = cfg.harkness_root / ".venv" / "bin" / "harkness"
    if venv_bin.is_file():
        return [str(venv_bin)]
    found = shutil.which("harkness")
    if found:
        return [found]
    cli_py = cfg.harkness_root / "packages" / "harness_cli" / "cli.py"
    if cli_py.is_file():
        return [sys.executable, str(cli_py)]
    return None


_ALLOWED_SINGLE_VERBS = {"doctor", "briefs", "sync-check", "--help", "-h"}
_ALLOWED_MLX_SUBS = {"list", "slots", "memory"}


def build_harkness_argv(mode: str | None, command: str | None, prompt: str | None) -> tuple[list[str], str]:
    text = (prompt or command or "").strip()
    if not text:
        raise ValueError("Empty command or prompt")

    # Normalize Harkness slash commands (/help, /doctor, /mlx ..., /briefs, /sync-check, /plan, /act, /ask)
    if text.startswith("/"):
        try:
            stoks = shlex.split(text)
        except ValueError:
            stoks = text.split()
        cmd = stoks[0].lower()
        rest = " ".join(stoks[1:]).strip()
        if cmd == "/help":
            return (["__help__"], "slash_help")
        if cmd in ("/doctor", "/briefs", "/sync-check"):
            return ([cmd[1:]], "cli")
        if cmd == "/mlx":
            sub = stoks[1].lower() if len(stoks) > 1 else "list"
            if sub in _ALLOWED_MLX_SUBS:
                return (["mlx", sub], "cli")
            raise ValueError("Unsupported /mlx subcommand. Allowed: /mlx list | /mlx slots | /mlx memory")
        if cmd == "/plan":
            return (["-p", f"[PLAN MODE — read-only architectural plan]\n{rest or 'Summarize current architecture and next steps.'}"], "slash_plan")
        if cmd == "/act":
            return (["-p", f"[ACT MODE — concrete actionable steps]\n{rest or 'List concrete next actions.'}"], "slash_act")
        if cmd == "/ask":
            return (["-p", rest or "Summarize active campaign status."], "chat_prompt")

    if mode == "chat" or (prompt and not command):
        return (["-p", text], "chat_prompt")
    try:
        tokens = shlex.split(text)
    except ValueError:
        return (["-p", text], "chat_prompt")
    if not tokens:
        raise ValueError("Empty command or prompt")
    verb = tokens[0]
    if verb in _ALLOWED_SINGLE_VERBS and len(tokens) == 1:
        return ([verb], "cli")
    if verb == "mlx":
        if len(tokens) == 2 and tokens[1] in _ALLOWED_MLX_SUBS:
            return (["mlx", tokens[1]], "cli")
        raise ValueError("Unsupported mlx subcommand. Allowed: mlx list | mlx slots | mlx memory")
    if verb in ("-p", "--prompt") and len(tokens) >= 2:
        return (["-p", " ".join(tokens[1:])], "chat_prompt")
    return (["-p", text], "chat_prompt")


_VALID_EFFORTS = {"low": 600, "medium": 1400, "high": 2800}
_AGENT_MODE_PROMPTS = {
    "ask": "Mode: ASK (concise, direct technical Q&A; do not propose unrequested edits).",
    "plan": "Mode: PLAN (read-only architectural plan, trade-offs, and file checklist; no destructive commands).",
    "act": "Mode: ACT (concrete implementation steps, exact patches, and verification commands).",
    "auto": "Mode: AUTO (adapt between diagnosis, plan, and concrete patch as needed).",
}


def _omlx_chat(
    prompt_text: str,
    *,
    model: str | None = None,
    effort: str = "medium",
    agent_mode: str = "ask",
    experiment_id: str | None = None,
) -> dict[str, Any]:
    import time
    t0 = time.monotonic()
    eff = effort if effort in _VALID_EFFORTS else "medium"
    am = agent_mode if agent_mode in _AGENT_MODE_PROMPTS else "ask"
    model_id = model or _pick_omlx_model()
    sys_msg = (
        f"You are Harkness, an AI research & coding assistant on Apple Silicon MLX. "
        f"{_AGENT_MODE_PROMPTS[am]} "
        f"{f'Active campaign: {experiment_id}.' if experiment_id else ''} "
        f"Format responses cleanly in Markdown."
    )
    req = urllib.request.Request(
        "http://127.0.0.1:8199/v1/chat/completions",
        data=json.dumps({
            "model": model_id,
            "messages": [
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": prompt_text},
            ],
            "max_tokens": _VALID_EFFORTS[eff],
            "temperature": 0.4,
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30.0) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    choice_msg = (data.get("choices") or [{}])[0].get("message") or {}
    return {
        "ok": True,
        "routed_as": "omlx_chat",
        "model": model_id,
        "effort": eff,
        "agent_mode": am,
        "usage": data.get("usage") or {},
        "reasoning": choice_msg.get("reasoning_content"),
        "tool_calls": choice_msg.get("tool_calls") or [],
        "duration_ms": int((time.monotonic() - t0) * 1000),
        "returncode": 0,
        "output": choice_msg.get("content") or "",
    }


def run_harkness_cli(
    cfg: RuntimeConfig,
    command: str = "",
    experiment_id: str | None = None,
    *,
    mode: str | None = None,
    prompt: str | None = None,
    model: str | None = None,
    effort: str | None = None,
    agent_mode: str | None = None,
    session_id: str | None = None,
) -> tuple[int, dict[str, Any]]:
    import time
    t0 = time.monotonic()
    raw = (prompt or command or "").strip()
    if not raw or len(raw) > 4000:
        return 400, {"ok": False, "error": "Non-empty prompt or command (<= 4000 chars) required"}

    try:
        parts, routed_as = build_harkness_argv(mode, command, prompt)
    except ValueError as exc:
        return 400, {"ok": False, "error": str(exc)}

    eff = (effort or "medium").lower()
    if eff not in _VALID_EFFORTS:
        eff = "medium"
    am = (agent_mode or ("plan" if routed_as == "slash_plan" else "act" if routed_as == "slash_act" else "ask")).lower()
    if am not in _AGENT_MODE_PROMPTS:
        am = "ask"

    if routed_as == "slash_help":
        return 200, {
            "ok": True,
            "routed_as": "slash_help",
            "returncode": 0,
            "duration_ms": int((time.monotonic() - t0) * 1000),
            "output": (
                "**Harkness Slash Commands:**\n"
                "- `/help` — Show this command reference\n"
                "- `/doctor` — Run host RAM, SSD, model & endpoint diagnostics\n"
                "- `/mlx [list|memory|slots]` — Inspect MLX models, memory, and KV slots\n"
                "- `/briefs` — Regenerate auto-research briefs from receipts\n"
                "- `/sync-check` — Dry-run check of Google Drive & NotebookLM sync\n"
                "- `/plan <task>` — Read-only architectural plan\n"
                "- `/act <task>` — Concrete implementation steps\n"
                "- `/ask <question>` — Direct natural-language query"
            ),
        }

    if routed_as in ("chat_prompt", "slash_plan", "slash_act"):
        prompt_text = parts[1] if len(parts) > 1 else raw
        try:
            res = _omlx_chat(prompt_text, model=model, effort=eff, agent_mode=am, experiment_id=experiment_id)
            res["session_id"] = session_id
            return 200, res
        except (urllib.error.URLError, OSError, TimeoutError, KeyError, IndexError, ValueError) as exc:
            return 503, {"ok": False, "routed_as": routed_as, "returncode": 1, "error": f"Local inference (:8199) unavailable: {exc}"}

    head = parts[0].lower()
    cwd = str(_repo_cwd(cfg))
    if routed_as == "cli" and head == "briefs":
        code, res = generate_briefs(cfg)
        dur = int((time.monotonic() - t0) * 1000)
        return code, {
            **res,
            "routed_as": routed_as,
            "duration_ms": dur,
            "tool_calls": [{"id": "cli-0", "name": "harkness briefs", "status": "ok" if code == 200 else "error", "returncode": res.get("returncode", 0), "duration_ms": dur, "output": res.get("output") or res.get("message")}],
        }
    if routed_as == "cli" and head == "sync-check":
        script = cfg.engine_root / "scripts" / "sync_notebook_drive.py"
        if not script.is_file():
            return 404, {"ok": False, "error": "sync_notebook_drive.py not found"}
        try:
            proc = subprocess.run([sys.executable, str(script), "--dry-run", "--json"], capture_output=True, text=True, timeout=30, cwd=cwd, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return 504, {"ok": False, "returncode": 124, "output": "sync-check timed out after 30s."}
        dur = int((time.monotonic() - t0) * 1000)
        out = (proc.stdout or proc.stderr).strip()
        return 200, {
            "ok": proc.returncode == 0,
            "routed_as": routed_as,
            "duration_ms": dur,
            "returncode": proc.returncode,
            "output": out,
            "tool_calls": [{"id": "cli-0", "name": "harkness sync-check", "status": "ok" if proc.returncode == 0 else "error", "returncode": proc.returncode, "duration_ms": dur, "output": out[:1200]}],
        }

    cmd_prefix = _harkness_bin(cfg)
    if cmd_prefix is None:
        return 503, {"ok": False, "error": "harkness CLI executable not found on host"}

    env = dict(os.environ)
    env["PYTHONWARNINGS"] = "ignore::SyntaxWarning"
    if experiment_id:
        env["ARB_EXPERIMENT_ID"] = str(experiment_id)
    try:
        proc = subprocess.run([*cmd_prefix, *parts], capture_output=True, text=True, timeout=25, env=env, cwd=cwd, stdin=subprocess.DEVNULL)
        dur = int((time.monotonic() - t0) * 1000)
        out = "\n".join(x for x in (proc.stdout.strip(), proc.stderr.strip()) if x)
        if proc.returncode != 0 and "Traceback (most recent call last)" in out:
            last_line = next((ln.strip() for ln in reversed(out.splitlines()) if ln.strip()), "Command failed")
            out = f"{last_line}\n(Note: port 8000 may be occupied by another local service; check Services status.)"
        cmd_name = " ".join(["harkness", *parts])
        return 200, {
            "ok": proc.returncode == 0,
            "routed_as": routed_as,
            "argv": ["harkness", *parts],
            "returncode": proc.returncode,
            "duration_ms": dur,
            "output": out or "(no output)",
            "tool_calls": [{"id": "cli-0", "name": cmd_name, "status": "ok" if proc.returncode == 0 else "error", "returncode": proc.returncode, "duration_ms": dur, "output": (out or "(no output)")[:1500]}],
        }
    except subprocess.TimeoutExpired:
        return 504, {"ok": False, "routed_as": routed_as, "returncode": 124, "output": "Command timed out after 25s."}


def generate_briefs(cfg: RuntimeConfig) -> tuple[int, dict[str, Any]]:
    script = next(
        (
            p
            for p in (
                cfg.engine_root / "scripts" / "generate_research_briefs.py",
                cfg.engine_root.parent / "scripts" / "generate_research_briefs.py",
                cfg.harkness_root / "scripts" / "generate_research_briefs.py",
            )
            if p.is_file()
        ),
        None,
    )
    if script is None:
        return 404, {"ok": False, "error": "generate_research_briefs.py not found"}
    try:
        proc = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=30, cwd=str(_repo_cwd(cfg)), stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return 504, {"ok": False, "returncode": 124, "error": "generate_research_briefs.py timed out after 30s"}
    out = (proc.stdout or proc.stderr or "").strip()
    return 200 if proc.returncode == 0 else 500, {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "output": out,
        "message": out.splitlines()[-1] if out else "Research briefs regenerated.",
    }


def sync_notebook(cfg: RuntimeConfig) -> tuple[int, dict[str, Any]]:
    script = cfg.engine_root / "scripts" / "sync_notebook_drive.py"
    if not script.is_file():
        return 404, {"ok": False, "error": "sync_notebook_drive.py not found"}
    try:
        proc = subprocess.run([sys.executable, str(script), "--push", "--json"], capture_output=True, text=True, timeout=90, cwd=str(_repo_cwd(cfg)), stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return 504, {"ok": False, "returncode": 124, "error": "sync_notebook_drive.py timed out after 90s"}
    raw = (proc.stdout or proc.stderr or "").strip()
    return 200 if proc.returncode == 0 else 500, {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "output": raw,
        "message": "Synced primary Drive & NotebookLM AI Research Hub." if proc.returncode == 0 else raw[:240],
    }


def _collect_grounded_snippets(cfg: RuntimeConfig, question: str) -> list[tuple[str, str]]:
    terms = [t.lower() for t in re.findall(r"[a-zA-Z0-9_.-]{3,}", question)]
    candidates: list[Path] = []
    p_status = cfg.engine_root / "STATUS.md"
    if p_status.is_file():
        candidates.append(p_status)
    atlas = cfg.engine_root.parent / "PLATFORM_ATLAS.md"
    if atlas.is_file():
        candidates.append(atlas)
    notes_dir = cfg.engine_root / "docs" / "research_notes"
    if notes_dir.is_dir():
        candidates.extend(sorted(notes_dir.glob("*.md"), reverse=True)[:12])
    briefs_dir = cfg.engine_root / "docs"
    if briefs_dir.is_dir():
        candidates.extend(sorted(briefs_dir.glob("BRIEF_*.md"), reverse=True)[:6])

    scored: list[tuple[int, str, str]] = []
    for path in candidates:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        low = text.lower()
        hits = sum(low.count(t) for t in terms) if terms else 1
        if hits > 0:
            pos = min((low.find(t) for t in terms if t in low), default=0)
            start = max(0, pos - 200)
            snippet = text[start : start + 1400].strip()
            scored.append((hits, path.name, snippet))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [(name, snip) for _, name, snip in scored[:4]]


def _list_omlx_models() -> list[str]:
    try:
        with urllib.request.urlopen("http://127.0.0.1:8199/v1/models", timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return [m.get("id") for m in (data.get("data") or []) if isinstance(m, dict) and m.get("id")]
    except (urllib.error.URLError, OSError, TimeoutError, ValueError):
        return []


def _pick_omlx_model() -> str:
    models = _list_omlx_models()
    for preferred in ("occamy", "tiel", "inkling", "solstice"):
        hit = next((m for m in models if preferred in m.lower()), None)
        if hit:
            return hit
    return models[0] if models else "occamy-1.0-oq6e-mtp"


def ask_notebook(cfg: RuntimeConfig, question: str, experiment_id: str | None = None) -> tuple[int, dict[str, Any]]:
    q = (question or "").strip()
    if not q:
        return 400, {"ok": False, "error": "question required"}

    snippets = _collect_grounded_snippets(cfg, q)
    citations = [name for name, _ in snippets]
    context_block = "\n\n---\n\n".join(f"[{name}]\n{snip}" for name, snip in snippets)

    payload = {
        "model": _pick_omlx_model(),
        "messages": [
            {
                "role": "system",
                "content": (
                    "Answer strictly from the provided local AI Research Hub sources. "
                    "Cite filenames in brackets [file]. Never invent numbers not present in the sources."
                ),
            },
            {
                "role": "user",
                "content": f"Experiment: {experiment_id or 'all'}\nQuestion: {q}\n\nSources:\n{context_block or '(no matching files)'}",
            },
        ],
        "max_tokens": 500,
        "temperature": 0.2,
    }
    try:
        req = urllib.request.Request(
            "http://127.0.0.1:8199/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            ans = data["choices"][0]["message"]["content"]
            return 200, {"ok": True, "mode": "grounded-local-hub", "answer": ans, "citations": citations}
    except (urllib.error.URLError, OSError, TimeoutError, KeyError, IndexError, ValueError):
        pass

    fallback = (
        f"Grounded sources matching '{q}':\n\n" + "\n\n".join(f"• {name}: {snip[:400]}…" for name, snip in snippets)
        if snippets
        else f"No local sources matched '{q}'."
    )
    return 200, {"ok": True, "mode": "extractive-index", "answer": fallback, "citations": citations}


def _gdrive_bin() -> Path | None:
    cand = Path.home() / ".gemini" / "config" / "plugins" / "gdrive" / "skills" / "gdrive" / "scripts" / "gdrive"
    return cand if cand.is_file() else None


def scan_or_offload_heavy(cfg: RuntimeConfig, *, dry_run: bool = True, min_mb: int = 50) -> tuple[int, dict[str, Any]]:
    import hashlib
    threshold = min_mb * 1024 * 1024
    roots = [cfg.engine_root / "outputs", cfg.harness_dir / "loras" / "_quarantine"]
    exts = {".safetensors", ".npz", ".gguf", ".bin", ".mp4"}
    heavy: list[dict[str, Any]] = []
    offloaded: list[dict[str, Any]] = []
    for root in roots:
        if not root.is_dir():
            continue
        for p in root.rglob("*"):
            if p.is_file() and p.suffix.lower() in exts:
                try:
                    sz = p.stat().st_size
                except OSError:
                    continue
                if sz >= threshold:
                    entry = {"path": str(p), "name": p.name, "size_mb": round(sz / (1024 * 1024), 1), "dir": p.parent.name}
                    heavy.append(entry)
                    if not dry_run:
                        gd = _gdrive_bin()
                        if gd is not None:
                            sha = hashlib.sha256(p.read_bytes()).hexdigest()
                            proc = subprocess.run([str(gd), "upload", str(p)], capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL)
                            if proc.returncode == 0:
                                tomb = p.with_suffix(p.suffix + ".gdrive.json")
                                tomb.write_text(json.dumps({
                                    "schema_version": "gdrive_tombstone_v1",
                                    "filename": p.name,
                                    "sha256": sha,
                                    "size_bytes": sz,
                                    "uploaded_at": datetime.now(timezone.utc).isoformat(),
                                    "upload_output": proc.stdout.strip()[:300],
                                }, indent=2), encoding="utf-8")
                                p.unlink(missing_ok=True)
                                offloaded.append({"name": p.name, "tombstone": str(tomb), "sha256": sha})
    total_gb = round(sum(x["size_mb"] for x in heavy) / 1024, 2)
    return 200, {
        "ok": True,
        "dry_run": dry_run,
        "count": len(heavy),
        "total_gb": total_gb,
        "offloaded": offloaded,
        "candidates": [{k: v for k, v in h.items() if k != "path"} for h in heavy[:20]],
        "message": (
            f"Offloaded {len(offloaded)} heavy file(s) to Google Drive with .gdrive.json tombstones."
            if not dry_run
            else f"Found {len(heavy)} heavy artifact(s) >= {min_mb} MB ({total_gb} GB total) eligible for GDrive offload."
        ),
    }


def hydrate_heavy(cfg: RuntimeConfig, tombstone_path: str) -> tuple[int, dict[str, Any]]:
    raw = Path(tombstone_path).expanduser().resolve()
    allowed_roots = [(cfg.engine_root / "outputs").resolve(), (cfg.harness_dir / "loras").resolve()]
    if not any(raw.is_relative_to(r) for r in allowed_roots) or not raw.is_file() or not raw.name.endswith(".gdrive.json"):
        return 400, {"ok": False, "error": "Invalid or out-of-scope .gdrive.json tombstone path"}
    meta = json.loads(raw.read_text(encoding="utf-8"))
    target = raw.with_name(raw.name[: -len(".gdrive.json")])
    return 200, {"ok": True, "target": str(target), "metadata": meta, "message": f"Ready to hydrate {target.name} from Drive tombstone."}


def build_gemini_audit_pack(cfg: RuntimeConfig, experiment_id: str | None = None) -> tuple[int, dict[str, Any]]:
    staged_dir = cfg.data_dir / "staged_exports"
    staged_dir.mkdir(parents=True, exist_ok=True)
    status_path = cfg.engine_root / "STATUS.md"
    status_text = status_path.read_text(encoding="utf-8", errors="replace")[:8000] if status_path.is_file() else "STATUS.md unavailable."
    redacted, hits = _redact_public(status_text)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_file = staged_dir / f"gemini_review_pack_{stamp}.md"
    out_file.write_text(
        f"# Gemini Neon High Review Pack ({experiment_id or 'active'})\n\n"
        f"Generated: {datetime.now(timezone.utc).isoformat()}\n\n"
        f"## Status Digest (Redacted)\n\n{redacted}\n",
        encoding="utf-8",
    )
    return 200, {
        "ok": True,
        "staged_path": str(out_file),
        "redacted_terms": hits,
        "message": f"Built Gemini Neon High review pack ({out_file.name}, {len(hits)} internal term(s) scrubbed).",
    }


def stage_export(
    cfg: RuntimeConfig,
    *,
    target: str,
    experiment_id: str | None = None,
    rel_path: str | None = None,
    source: str | None = None,
) -> tuple[int, dict[str, Any]]:
    if target not in ("hf", "paper", "linkedin"):
        return 400, {"ok": False, "error": "target must be one of hf, paper, linkedin"}

    safe_exp = re.sub(r"[^a-zA-Z0-9_.-]+", "_", str(experiment_id or "campaign")).strip("_") or "campaign"
    staged_dir = cfg.data_dir / "staged_exports" / target
    staged_dir.mkdir(parents=True, exist_ok=True)

    source_text = ""
    if rel_path:
        roots = [cfg.engine_root.resolve(), cfg.engine_root.parent.resolve()]
        for base in roots:
            cand = (base / rel_path).resolve()
            if cand.is_relative_to(base) and cand.is_file():
                source_text = cand.read_text(encoding="utf-8", errors="replace")[:6000]
                break
    if not source_text:
        st = cfg.engine_root / "STATUS.md"
        if st.is_file():
            source_text = st.read_text(encoding="utf-8", errors="replace")[:4000]

    safe_text, hits = _redact_public(source_text)
    ext = "tex" if target == "paper" else "md"
    out_file = staged_dir / f"{safe_exp}_{target}_staged.{ext}"
    if target == "hf":
        body = f"---\nlicense: apache-2.0\ntags:\n- mlx\n- weight-surgery\n---\n\n# Model Card ({safe_exp})\n\n{safe_text}\n"
    elif target == "paper":
        body = f"\\section{{Empirical Summary ({safe_exp})}}\n% Public-safe scrubbed draft\n{safe_text[:2500]}\n"
    else:
        body = f"# LinkedIn Editorial Draft ({safe_exp})\n\n{safe_text[:1800]}\n"
    out_file.write_text(body, encoding="utf-8")
    return 200, {
        "ok": True,
        "target": target,
        "staged_path": str(out_file),
        "redacted_terms": hits,
        "message": f"Staged {target.upper()} draft at {out_file.name} (scrubbed {len(hits)} internal term(s); review before publish).",
    }
