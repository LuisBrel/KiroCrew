"""Read-only status views: overview, source health, Discover, LinkedIn, Mail & Browser.

Everything here is a file read or a PATH/module lookup. No network, no
subprocess, no Keychain access: what cannot be checked that way is reported as
NOT CHECKED rather than guessed.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

from .skills_fs import CONDUCTOR_SKILL, ROOTS, cap_for, front_matter
from .params import switch_state

REGISTRY = "skills/briefing/config/source-registry.yaml"
BRIEFS_DIRS = ("data/briefs", "skills/briefing/data/briefs")
HEALTH = "data/briefing/source-health.json"
DRAFTS = "data/linkedin/drafts"
AUDIT = "data/ego-browser/autopost-audit.jsonl"
EGO_BUNDLES = ("/Applications/ego lite.app", "~/Applications/ego lite.app")
BRIEFING_DEPS = "data/.deps/briefing/current"
BRIEFING_LOCK = "scripts/requirements-briefing.lock"
GOOGLE_VENV = "~/.local/share/kiro-google-auth/.venv/bin/python"
_BRIEF_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-(morning|afternoon|night)\.json$")


def _load_yaml(p: Path):
    try:
        return yaml.safe_load(p.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None


def registry(root: Path) -> dict:
    reg = _load_yaml(root / REGISTRY)
    if not isinstance(reg, dict):
        raise FileNotFoundError(REGISTRY)
    keep = ("id", "name", "category", "fetch", "url", "cadence", "status", "handle", "why", "verified")
    sources = [{k: s[k] for k in keep if k in s} for s in reg.get("sources") or [] if isinstance(s, dict)]
    counts: dict[str, int] = {}
    for s in sources:
        counts[str(s.get("status"))] = counts.get(str(s.get("status")), 0) + 1
    return {"categories": reg.get("categories") or {}, "sources": sources, "counts": counts, "path": REGISTRY}


def last_brief(root: Path) -> dict | None:
    best = None
    for rel in BRIEFS_DIRS:
        d = root / rel
        if not d.is_dir():
            continue
        for f in d.iterdir():
            m = _BRIEF_RE.match(f.name)
            if m and f.is_file():
                key = (m.group(1), ("morning", "afternoon", "night").index(m.group(2)))
                if best is None or key > best[0]:
                    best = (key, f, m.group(2), rel)
    if not best:
        return None
    f = best[1]
    return {"slot": best[2], "file": best[3] + "/" + f.name, "path": f,
            "at": datetime.fromtimestamp(f.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}


def _has(mod: str) -> bool:
    try:
        return importlib.util.find_spec(mod) is not None
    except (ImportError, ValueError):
        return False


def _managed_has(root: Path, mod: str) -> bool:
    return (root / BRIEFING_DEPS / mod).is_dir()


def managed_profile_matches_lock(root: Path) -> bool:
    runtime = root / BRIEFING_DEPS
    lock = root / BRIEFING_LOCK
    try:
        digest = hashlib.sha256(lock.read_bytes()).hexdigest()
        metadata = json.loads((runtime / ".runtime.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return (
        metadata.get("requirements_sha256") == digest
        and all(_managed_has(root, module) for module in ("feedparser", "httpx", "yaml", "pydantic_settings"))
    )


def google_launcher_ready() -> bool:
    python = Path(GOOGLE_VENV).expanduser()
    return bool(shutil.which("gapi")) and python.is_file() and os.access(python, os.X_OK)


def ego_installed() -> bool | None:
    if sys.platform != "darwin":
        return None
    return any(Path(p).expanduser().exists() for p in EGO_BUNDLES) or shutil.which("ego-browser") is not None


def warnings(root: Path) -> list[dict]:
    out = []
    vb = root / "skills" / "voice-brief" / "scripts" / "voice_brief.py"
    out.append({"status": "ok" if vb.is_file() else "bad", "what": "voice_brief.py " + ("present" if vb.is_file() else "missing"),
                "effect": "The voice brief works." if vb.is_file() else "The voice brief stops with a message.",
                "fix": "—" if vb.is_file() else "Copy skills/voice-brief/scripts/voice_brief.py in from the host."})
    yt = shutil.which("yt-dlp")
    out.append({"status": "ok" if yt else "warn", "what": "yt-dlp " + ("on PATH" if yt else "not on PATH"),
                "effect": "Transcript takeaways work." if yt else "YouTube videos are listed without transcript takeaways.",
                "fix": "—" if yt else "Install yt-dlp (needs your yes)."})
    modules = ("feedparser", "httpx", "yaml", "pydantic_settings")
    missing = [m for m in modules if not _has(m) and not _managed_has(root, m)]
    managed = managed_profile_matches_lock(root)
    managed_present = all(_managed_has(root, m) for m in modules)
    gateway_ready = all(_has(m) for m in modules)
    if managed:
        what = "Briefing runtime metadata matches the briefing lock"
        effect = "This panel checked the marker hash and expected top-level paths; the launcher performs the full isolated distribution and import checks before use."
        fix = "—"
    elif managed_present:
        what = "Briefing app-managed runtime is stale or incomplete"
        effect = "The briefing launcher refuses a runtime that does not match the lock."
        fix = "Run scripts/bootstrap_runtime.py install with the KiroCrew Python, then re-check."
    elif gateway_ready:
        what = "Briefing app-managed runtime is not installed"
        effect = "The gateway has standalone imports, but the briefing launcher requires its pinned app-managed profile."
        fix = "Run scripts/bootstrap_runtime.py install with the KiroCrew Python, then re-check."
    else:
        what = "Briefing modules: " + ", ".join(missing) + " missing"
        effect = "RSS, verification or configuration features may fail in the briefing interpreter."
        fix = "Run scripts/bootstrap_runtime.py install with the KiroCrew Python, then re-check."
    out.append({
        "status": "ok" if managed else "warn",
        "what": what,
        "effect": effect,
        "fix": fix,
    })
    google = google_launcher_ready()
    out.append({
        "status": "ok" if google else "warn",
        "what": "Google gapi fallback " + ("launcher and venv found" if google else "launcher or venv missing"),
        "effect": "The fallback can run; authentication is still checked separately by gapi status." if google else "Browser-first Google remains available through Ego Lite.",
        "fix": "—" if google else "Run the skill's google-connect.sh setup on the Mac.",
    })
    ego = ego_installed()
    out.append({"status": "unknown" if ego is None else "ok" if ego else "warn",
                "what": "Ego Lite " + ("(macOS only, not checked here)" if ego is None else "found" if ego else "not found"),
                "effect": "Browser actions need it; LinkedIn drafting works without it.",
                "fix": "Run vendor-skills/ego-browser/tools/preflight_ego_browser.py on the Mac; install Ego Lite only with your yes." if not ego else "—"})
    out.append({"status": "unknown", "what": "Keychain entries (iCloud, Google OAuth)", "effect": "Not checked from the panel: it never reads the Keychain.",
                "fix": "See each skill's setup section."})
    return out


def skill_cards(root: Path) -> list[dict]:
    cards = []
    for top, kind in ROOTS.items():
        base = root / top
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir(), key=lambda p: p.name.lower()):
            if not d.is_dir() or d.is_symlink() or d.name.startswith((".", "_")):
                continue
            rel = f"{top}/{d.name}"
            sk = d / "SKILL.md"
            status, note, size = "ok", "", None
            if not sk.is_file():
                status, note = "bad", "SKILL.md is missing."
            else:
                size = sk.stat().st_size
                fm = front_matter(sk.read_text(encoding="utf-8", errors="replace"))
                cap = cap_for(rel + "/SKILL.md")
                if not isinstance(fm, dict):
                    status, note = "bad", "SKILL.md front matter is missing or invalid."
                elif fm.get("name") != d.name:
                    status, note = "warn", f"Front matter name is '{fm.get('name')}', folder is '{d.name}'."
                elif size > cap:
                    status, note = "warn", f"SKILL.md is {size} B, over its {cap} B cap."
                else:
                    desc = str(fm.get("description") or "").strip().replace("\n", " ")
                    note = (desc[:140] + "…") if len(desc) > 140 else desc
            if d.name == "voice-brief" and not (d / "scripts" / "voice_brief.py").is_file():
                status, note = "bad", "scripts/voice_brief.py is not shipped; copy it in from the host."
            cards.append({"key": rel, "label": d.name, "root": rel, "kind": kind, "status": status, "note": note,
                          "skill_md_size": size, "skill_md_cap": cap_for(rel + "/SKILL.md"),
                          "editable": kind == "own" and d.name != CONDUCTOR_SKILL})
    return cards


def overview(root: Path, version: str, pending: int) -> dict:
    lb = last_brief(root)
    return {"app": {"name": "personal-crew", "version": version}, "warnings": warnings(root), "skills": skill_cards(root),
            "last_brief": {k: lb[k] for k in ("slot", "at", "file")} if lb else None, "pending_edits": pending,
            "paths": [{"label": "App data (kept across updates)", "path": "data/"},
                      {"label": "YouTube channel list", "path": "data/briefing/youtube-channels.json"},
                      {"label": "Brief output", "path": "data/briefs/"},
                      {"label": "LinkedIn desk", "path": "data/linkedin/"},
                      {"label": "Posting switch and audit", "path": "data/ego-browser/"},
                      {"label": "Your edits and backups", "path": "data/edits/"}]}


def health(root: Path) -> dict:
    out = {"warnings": [], "failing": [], "unavailable": [], "last_brief": None, "health_file": None}
    try:
        reg = registry(root)
        out["unavailable"] = [s for s in reg["sources"] if s.get("status") == "unavailable"]
    except FileNotFoundError:
        pass
    lb = last_brief(root)
    if lb:
        out["last_brief"] = {k: lb[k] for k in ("slot", "at", "file")}
        try:
            data = json.loads(lb["path"].read_text(encoding="utf-8"))
            # run_brief.py writes them under "brief"; older files had them at the top level
            inner = data.get("brief") if isinstance(data, dict) else None
            ws = (inner.get("warnings") if isinstance(inner, dict) else None) or (data.get("warnings") if isinstance(data, dict) else None)
            out["warnings"] = [{"text": str(w)[:300], "file": lb["file"]} for w in (ws or [])][:100]
        except (OSError, ValueError):
            out["warnings"] = [{"text": "the brief file is not valid JSON", "file": lb["file"]}]
    hp = root / HEALTH
    if hp.is_file():
        out["health_file"] = HEALTH
        try:
            data = json.loads(hp.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        table = data.get("sources", data) if isinstance(data, dict) else {}
        for sid, v in (table.items() if isinstance(table, dict) else []):
            if not isinstance(v, dict):
                continue
            n = v.get("consecutive_failures", v.get("failures", 0))
            if isinstance(n, int) and n > 0:
                out["failing"].append({"id": str(sid), "failures": n, "last_error": str(v.get("last_error") or "")[:200]})
        out["failing"].sort(key=lambda x: -x["failures"])
    return out


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def linkedin(root: Path, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    drafts = []
    d = root / DRAFTS
    if d.is_dir() and not d.is_symlink():
        files = [f for f in d.iterdir() if f.is_file() and not f.is_symlink() and f.suffix in (".txt", ".md")]
        files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
        for f in files[:50]:
            b = f.read_bytes()[:200_000]
            drafts.append({"name": f.name, "size": f.stat().st_size, "sha": _sha(f.read_bytes()),
                           "modified": datetime.fromtimestamp(f.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                           "text": b.decode("utf-8", "replace")[:20_000]})
    audit, posted = [], 0
    ap = root / AUDIT
    if ap.is_file():
        lines = ap.read_text(encoding="utf-8", errors="replace").splitlines()[-500:]
        for line in reversed(lines):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if not isinstance(r, dict):
                continue
            action = r.get("action") or (str(r.get("site")) + "." + str(r.get("name", "")) if r.get("site") and r.get("name") else None)
            detail = {k: v for k, v in r.items() if k not in ("time", "event", "action", "approval_quote")}
            audit.append({"time": r.get("time"), "event": str(r.get("event")), "action": action,
                          "detail": ", ".join(f"{k}={v}" for k, v in list(detail.items())[:5])[:240]})
            try:
                t = datetime.fromisoformat(str(r.get("time")).replace("Z", "+00:00"))
            except ValueError:
                continue
            if t.tzinfo is None:   # autopost writes UTC "Z" times; a hand-edited naive time is listed, not counted
                continue
            # the cap shown beside it is linkedin.post's, so count posts, not comments or replies
            if r.get("event") == "finish" and action == "linkedin.post" and now - t <= timedelta(hours=24):
                posted += 1
        audit = audit[:100]
    return {"switch": switch_state(root, now), "drafts": drafts, "drafts_dir": DRAFTS if d.is_dir() else None,
            "audit": audit, "posted_24h": posted, "post_cap": 1}


def mail_browser(root: Path) -> dict:
    items = []
    gw_state = root / "skills" / "google-workspace" / "state"
    triage = sorted([f for f in gw_state.glob("*triage*") if f.is_file()], key=lambda f: f.stat().st_mtime, reverse=True) if gw_state.is_dir() else []
    if triage:
        f = triage[0]
        items.append({"title": "Mail triage", "status": "ok", "status_label": "ON FILE",
                      "text": "The last triage the google-workspace skill saved.",
                      "facts": [["File", f.relative_to(root).as_posix()], ["Saved", datetime.fromtimestamp(f.stat().st_mtime, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")]]})
    else:
        items.append({"title": "Mail triage", "status": "off", "status_label": "NOT AVAILABLE",
                      "text": "No triage result is stored on disk, so there is nothing to show.",
                      "how": "Ask in chat: “triage my mail” (sops/mail-triage.md). Sending a draft always needs your yes there."})
    ego = ego_installed()
    data = root / "data" / "ego-browser"
    previews = len(list((data / "previews").glob("*"))) if (data / "previews").is_dir() else 0
    items.append({"title": "Browser (Ego Lite)", "status": "unknown" if ego is None else "ok" if ego else "warn",
                  "status_label": "NOT CHECKED" if ego is None else "FOUND" if ego else "NOT FOUND",
                  "text": "Whether the Ego Lite app is installed. The panel never opens or drives it.",
                  "facts": [["Previews on file", str(previews)], ["Switch", "ON" if switch_state(root, datetime.now(timezone.utc))["on"] else "OFF"]],
                  "how": "Check the connection with vendor-skills/ego-browser/tools/preflight_ego_browser.py on the Mac."})
    return {"items": items}
