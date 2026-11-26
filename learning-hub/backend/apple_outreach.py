"""Safe, opt-in macOS Apple Reminders & single-handle iMessage study outreach.

All toggles default to OFF (`outreach-settings.json`). Tutors and Study Coach
NEVER receive outreach MCP tools: outreach runs exclusively from this deterministic
module via (a) explicit learner click inside a Preview dialog backed by a single-use
5-minute preview_token bound to sha256(canonical_payload), or (b) deterministic
scheduled digest templates populated strictly from numeric SQLite/practice KPIs.
"""
from __future__ import annotations

try:
    import fcntl
except ImportError:  # Windows: check_support() fails closed
    fcntl = None
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import coaching_engine
import metrics_store
import plan
import practice
from course_catalog import COURSE_TITLES, COURSES

SCHEMA = "learning-hub.outreach-settings/v1"
DEFAULTS = {
    "reminders_enabled": False,
    "imessage_enabled": False,
    "reminders_list": "Learning Hub",
    "daily_digest_enabled": False,
    "digest_hour": 19,
    "digest_minute": 0,
}
LIST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,79}$")
MAX_SETTINGS_BYTES = 16 * 1024
PREVIEW_TTL_SECONDS = 300
MAX_REMINDERS_COMMIT = 10
MAX_REMINDERS_24H = 30
MAX_IMESSAGE_24H = 3
DIGEST_COOLDOWN_HOURS = 20.0
QUIET_HOURS_START = 22
QUIET_HOURS_END = 8

_TOKEN_LOCK = threading.Lock()
_PREVIEW_TOKENS: dict[str, dict[str, Any]] = {}


class OutreachBlocked(ValueError):
    """Raised when outreach is blocked by platform, opt-in settings, caps, or config."""

    def __init__(self, message: str, *, fix_hint: str | None = None):
        super().__init__(message)
        self.fix_hint = fix_hint

    def as_response(self) -> dict[str, Any]:
        response = {"status": "blocked", "error": str(self)}
        if self.fix_hint:
            response["fix_hint"] = self.fix_hint
        return response


def _check_automation_permission(*messages, returncode=None) -> None:
    output = "\n".join(str(message or "") for message in messages).lower()
    if returncode == -1743 or any(marker in output for marker in (
        "-1743", "not authorized to send apple events", "not authorised to send apple events",
        "not permitted to send apple events",
    )):
        raise OutreachBlocked(
            "macOS denied Automation access for the outreach action.",
            fix_hint="Allow the controlling app under System Settings → Privacy & Security → Automation, "
                     "then create a fresh preview. See docs/OUTREACH_SETUP.md.",
        )


def settings_path() -> Path:
    return practice.tutor_root() / "outreach-settings.json"


def _bridge_script_path() -> Path:
    raw = os.environ.get("KIRO_APPLESCRIPT_BRIDGE_SCRIPT", "").strip()
    if raw:
        return Path(raw)
    return Path.home() / ".kiro" / "crew" / "workspace" / "notes-bridge" / "current.applescript"


def _bridge_shortcut_name() -> str:
    return os.environ.get("KIRO_APPLESCRIPT_BRIDGE_SHORTCUT", "").strip() or "AppleScript Bridge"


def _kirocrew_config_candidates() -> list[Path]:
    env = os.environ.get("KIRO_CREW_CONFIG", "").strip()
    out = [Path(env)] if env else []
    out.append(Path.home() / ".kiro" / "crew" / "config.json")
    out.append(Path.home() / ".kiro" / "settings" / "config.json")
    return out


def _read_kirocrew_single_handle(config_path: Path | None = None) -> str:
    """Read owner handle from KiroCrew config; require imessage.enabled and len(allowed_handles) == 1."""
    candidates = [config_path] if config_path is not None else _kirocrew_config_candidates()
    cfg = None
    for cand in candidates:
        if cand is not None and cand.is_file():
            try:
                cfg = json.loads(cand.read_text(encoding="utf-8"))
                break
            except (OSError, ValueError):
                continue
    if not isinstance(cfg, dict):
        raise OutreachBlocked("KiroCrew config unavailable for iMessage delivery.")
    imsg = cfg.get("imessage")
    if not isinstance(imsg, dict) or imsg.get("enabled") is not True:
        raise OutreachBlocked("iMessage integration is disabled in KiroCrew config.")
    raw_handles = imsg.get("allowed_handles") or []
    handles = [str(v).strip() for v in raw_handles if isinstance(v, str) and str(v).strip()]
    if len(handles) != 1:
        raise OutreachBlocked("KiroCrew imessage.allowed_handles must contain exactly 1 owner handle.")
    return handles[0]


def check_support(*, config_path: Path | None = None) -> dict[str, Any]:
    """Fail-closed platform and bridge capability probe."""
    if sys.platform != "darwin" or fcntl is None:
        return {
            "supported": False,
            "reminders_supported": False,
            "imessage_supported": False,
            "reason": "macOS only",
        }
    shortcuts_bin = shutil.which("shortcuts") or ("/usr/bin/shortcuts" if Path("/usr/bin/shortcuts").is_file() else "")
    bridge_ready = bool(shortcuts_bin)
    handle_ok = False
    handle_reason = "ok"
    try:
        _read_kirocrew_single_handle(config_path=config_path)
        handle_ok = True
    except OutreachBlocked as exc:
        handle_reason = str(exc)
    return {
        "supported": bridge_ready,
        "reminders_supported": bridge_ready,
        "imessage_supported": handle_ok and bridge_ready,
        "imessage_reason": handle_reason,
        "shortcuts_path": shortcuts_bin or "",
        "reason": "ok" if bridge_ready else "macOS Shortcuts CLI unavailable",
    }


def load_settings() -> dict[str, Any]:
    with practice.STORE_LOCK:
        try:
            raw = practice.read_json(settings_path(), MAX_SETTINGS_BYTES)
        except (ValueError, OSError, UnicodeError):
            raw = None
        vals = raw.get("settings") if isinstance(raw, dict) and isinstance(raw.get("settings"), dict) else {}
        out = dict(DEFAULTS)
        for key in ("reminders_enabled", "imessage_enabled", "daily_digest_enabled"):
            if type(vals.get(key)) is bool:
                out[key] = vals[key]
        if isinstance(vals.get("reminders_list"), str) and LIST_RE.fullmatch(vals["reminders_list"].strip()):
            out["reminders_list"] = vals["reminders_list"].strip()
        if type(vals.get("digest_hour")) is int and QUIET_HOURS_END <= vals["digest_hour"] < QUIET_HOURS_START:
            out["digest_hour"] = vals["digest_hour"]
        if type(vals.get("digest_minute")) is int and 0 <= vals["digest_minute"] <= 59:
            out["digest_minute"] = vals["digest_minute"]
        return out


def save_settings(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")
    extra = set(payload) - set(DEFAULTS)
    if extra:
        raise ValueError(f"Unsupported outreach setting: {sorted(extra)[0]}")
    with practice.STORE_LOCK:
        cur = load_settings()
        nxt = dict(cur)
        for key in ("reminders_enabled", "imessage_enabled", "daily_digest_enabled"):
            if key in payload:
                if type(payload[key]) is not bool:
                    raise ValueError(f"{key} must be true or false")
                nxt[key] = payload[key]
        if "reminders_list" in payload:
            val = str(payload["reminders_list"] or "").strip()
            if not LIST_RE.fullmatch(val):
                raise ValueError("reminders_list must be 1-80 alphanumeric/space/._- characters")
            nxt["reminders_list"] = val
        if "digest_hour" in payload:
            h = payload["digest_hour"]
            if type(h) is not int or not (QUIET_HOURS_END <= h < QUIET_HOURS_START):
                raise ValueError(f"digest_hour must be between {QUIET_HOURS_END} and {QUIET_HOURS_START - 1}")
            nxt["digest_hour"] = h
        if "digest_minute" in payload:
            m = payload["digest_minute"]
            if type(m) is not int or not (0 <= m <= 59):
                raise ValueError("digest_minute must be 0..59")
            nxt["digest_minute"] = m
        practice.atomic_write_json(settings_path(), {"schema": SCHEMA, "settings": nxt})
        return nxt


def _issue_preview_token(kind: str, payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    token = "prev-" + secrets.token_urlsafe(18)
    now = time.time()
    with _TOKEN_LOCK:
        expired = [k for k, v in _PREVIEW_TOKENS.items() if now - v["issued_at"] > PREVIEW_TTL_SECONDS]
        for k in expired:
            _PREVIEW_TOKENS.pop(k, None)
        _PREVIEW_TOKENS[token] = {
            "kind": kind,
            "sha256": digest,
            "payload": payload,
            "issued_at": now,
        }
    return token


def _consume_preview_token(kind: str, token: str | None) -> dict[str, Any]:
    if not isinstance(token, str) or not token.strip():
        raise OutreachBlocked("preview_token is required.")
    with _TOKEN_LOCK:
        entry = _PREVIEW_TOKENS.pop(token.strip(), None)
    if entry is None or entry["kind"] != kind:
        raise OutreachBlocked("Preview token is invalid or already used.")
    if time.time() - entry["issued_at"] > PREVIEW_TTL_SECONDS:
        raise OutreachBlocked("Preview token has expired; generate a fresh preview.")
    canonical = json.dumps(entry["payload"], sort_keys=True, ensure_ascii=False)
    if hashlib.sha256(canonical.encode("utf-8")).hexdigest() != entry["sha256"]:
        raise OutreachBlocked("Preview payload integrity mismatch.")
    return entry["payload"]


def _as_literal(text: str) -> str:
    lines = str(text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    parts = []
    for line in lines:
        safe = line.replace("\\", "\\\\").replace('"', '\\"')
        parts.append(f'"{safe}"')
    return " & linefeed & ".join(parts) if parts else '""'


def _run_shortcuts_bridge(script: str, *, timeout: int = 15, runner=None) -> str:
    """Execute one AppleEvents script strictly through /usr/bin/shortcuts with shell=False."""
    if sys.platform != "darwin" or fcntl is None:
        raise OutreachBlocked("macOS Shortcuts requires Darwin.")
    shortcuts_bin = shutil.which("shortcuts") or ("/usr/bin/shortcuts" if Path("/usr/bin/shortcuts").is_file() else "")
    if not shortcuts_bin:
        raise OutreachBlocked("macOS shortcuts CLI not found.")
    bridge_script = _bridge_script_path()
    bridge_script.parent.mkdir(parents=True, exist_ok=True)
    lock_path = bridge_script.with_suffix(".lock")
    lock_fh = None
    out_file = Path(tempfile.gettempdir()) / f"lh-bridge-{os.getpid()}-{secrets.token_hex(4)}.txt"
    try:
        lock_fh = open(lock_path, "w", encoding="utf-8")
        fcntl.flock(lock_fh, fcntl.LOCK_EX)
        bridge_script.write_text(script + "\n", encoding="utf-8")
        out_file.unlink(missing_ok=True)
        run_fn = runner or subprocess.run
        proc = run_fn(
            [shortcuts_bin, "run", _bridge_shortcut_name(), "-o", str(out_file)],
            shell=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = out_file.read_text(encoding="utf-8", errors="replace") if out_file.is_file() else ""
        returncode = getattr(proc, "returncode", 1)
        if returncode != 0:
            _check_automation_permission(output, getattr(proc, "stderr", None), getattr(proc, "stdout", None),
                                         returncode=returncode)
            raise OutreachBlocked(f"Shortcuts bridge failed with code {returncode}.")
        return output.strip()
    except subprocess.CalledProcessError as exc:
        if exc.returncode != 0:
            _check_automation_permission(exc.output, exc.stderr, returncode=exc.returncode)
        raise OutreachBlocked(f"Shortcuts bridge failed with code {exc.returncode}.") from exc
    except subprocess.TimeoutExpired:
        raise OutreachBlocked("Shortcuts bridge timed out.") from None
    finally:
        out_file.unlink(missing_ok=True)
        if lock_fh is not None:
            try:
                fcntl.flock(lock_fh, fcntl.LOCK_UN)
            finally:
                lock_fh.close()


def create_reminders_preview(
    course_id: str,
    *,
    plan_id: str | None = None,
    list_name: str | None = None,
    hub=None,
) -> dict[str, Any]:
    if course_id not in COURSES:
        raise ValueError("Unknown course")
    settings = load_settings()
    target_list = (list_name or settings["reminders_list"]).strip()
    if not LIST_RE.fullmatch(target_list):
        raise ValueError("Invalid reminders list name")

    steps: list[dict[str, Any]] = []
    if plan_id:
        saved = metrics_store.get_study_plan(plan_id)
        if saved and saved.get("course_id") == course_id:
            steps = (saved.get("plan") or {}).get("steps") or []
    if not steps:
        brief = coaching_engine.build_course_brief(hub, course_id)
        steps = brief.get("timed_steps") or []

    items = []
    course_label = COURSE_TITLES.get(course_id, course_id)
    for st in steps[:MAX_REMINDERS_COMMIT]:
        if not isinstance(st, dict):
            continue
        title = str(st.get("title") or "").strip()[:140]
        if not title:
            continue
        mins = int(st.get("duration_minutes") or 15)
        reason = str(st.get("reason") or "").strip()[:220]
        items.append({
            "title": f"[{course_label} · {mins}m] {title}",
            "notes": f"Reason: {reason}" if reason else f"Course: {course_label}",
            "duration_minutes": mins,
        })
    if not items:
        raise ValueError("No study steps available to add to Reminders.")

    payload = {
        "course_id": course_id,
        "list_name": target_list,
        "items": items,
    }
    token = _issue_preview_token("reminders", payload)
    metrics_store.log_outreach(
        "reminders",
        course_id=course_id,
        dedup_key=f"preview:{token[:16]}",
        title_or_preview=f"Preview {len(items)} reminder(s) -> {target_list}",
        status="previewed",
    )
    return {**payload, "preview_token": token, "reminders_enabled": settings["reminders_enabled"]}


def _build_reminders_script(list_name: str, items: list[dict[str, Any]]) -> str:
    list_lit = _as_literal(list_name)
    lines = [
        'set res to ""',
        'try',
        '\ttell application "Reminders"',
        f'\t\tif not (exists list {list_lit}) then make new list with properties {{name:{list_lit}}}',
        f'\t\tset targetList to first list whose name is {list_lit}',
    ]
    for it in items[:MAX_REMINDERS_COMMIT]:
        t_lit = _as_literal(it["title"])
        n_lit = _as_literal(it.get("notes") or "")
        lines.append(f'\t\tmake new reminder at end of targetList with properties {{name:{t_lit}, body:{n_lit}}}')
    lines += [
        '\tend tell',
        '\tset res to "REMINDERS_OK"',
        'on error errMsg number errNum',
        '\tset res to "REMINDERS_ERR " & errNum',
        'end try',
        'return res',
    ]
    return "\n".join(lines)


def commit_reminders(
    preview_token: str,
    *,
    runner=None,
    now: datetime | None = None,
) -> dict[str, Any]:
    sup = check_support()
    if not sup.get("reminders_supported"):
        raise OutreachBlocked(sup.get("reason") or "macOS Reminders unavailable.")
    settings = load_settings()
    if not settings.get("reminders_enabled"):
        raise OutreachBlocked("Enable Apple Reminders sync in Tutor outreach settings first.")
    payload = _consume_preview_token("reminders", preview_token)
    course_id = payload["course_id"]
    items = payload["items"][:MAX_REMINDERS_COMMIT]
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:24]
    day_bucket = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%d")
    dedup_key = f"rem:{course_id}:{day_bucket}:{digest}"

    allowed, reason = metrics_store.check_outreach_allowed(
        "reminders", dedup_key=dedup_key, cooldown_hours=0.0, max_24h=MAX_REMINDERS_24H, now=now
    )
    if not allowed:
        metrics_store.log_outreach(
            "reminders", course_id=course_id, dedup_key=dedup_key,
            title_or_preview=f"Blocked ({reason})", status="blocked", now=now,
        )
        raise OutreachBlocked(f"Reminders outreach blocked: {reason}")

    script = _build_reminders_script(payload["list_name"], items)
    res_text = _run_shortcuts_bridge(script, runner=runner)
    if "REMINDERS_OK" not in res_text:
        _check_automation_permission(res_text)
        metrics_store.log_outreach(
            "reminders", course_id=course_id, dedup_key=dedup_key,
            title_or_preview=res_text[:200] or "Reminders error", status="failed", now=now,
        )
        raise OutreachBlocked(f"Reminders write did not confirm: {res_text[:120]}")

    metrics_store.log_outreach(
        "reminders",
        course_id=course_id,
        dedup_key=dedup_key,
        title_or_preview=f"Added {len(items)} reminder(s) to {payload['list_name']}",
        status="sent",
        receipt={"list_name": payload["list_name"], "count": len(items)},
        now=now,
    )
    return {"status": "sent", "list_name": payload["list_name"], "added": len(items)}


def format_digest_text(hub=None, course_id: str | None = None) -> tuple[str, dict[str, Any]]:
    """Deterministic Python KPI-only message template (zero raw LLM prose)."""
    if course_id is not None:
        if course_id not in COURSES:
            raise ValueError("Unknown course")
        brief = coaching_engine.build_course_brief(hub, course_id)
        m = brief["metrics"]
        due = int(brief.get("due_flashcards") or 0)
        steps = brief.get("timed_steps") or []
        top_step = f"{steps[0]['title']} ({steps[0]['duration_minutes']}m)" if steps else "Review today's section (20m)"
        text = (
            f"Learning Hub ({brief['course_title']}): "
            f"{m.get('focus_minutes_7d', 0)} min studied in 7d, "
            f"{due} due flashcard(s). Next step: {top_step}."
        )
        return text[:320], {"course_id": course_id, "due_flashcards": due}

    cross = coaching_engine.build_cross_course_brief(hub)
    top_courses = cross.get("priority_courses") or []
    top = top_courses[0] if top_courses else None
    focus_line = (
        f"Top priority: {top['title']} ({top['due_flashcards']} due cards, {top['open_voice_doubts']} open voice doubts)."
        if top else "All courses clear."
    )
    text = (
        f"Learning Hub daily check-in: {cross.get('total_focus_minutes_7d', 0)} min across all courses (7d), "
        f"{cross.get('total_check_attempts', 0)} checks. {focus_line}"
    )
    return text[:320], {"total_focus_minutes_7d": cross.get("total_focus_minutes_7d", 0)}


def create_imessage_preview(hub=None, *, course_id: str | None = None, config_path: Path | None = None) -> dict[str, Any]:
    handle = _read_kirocrew_single_handle(config_path=config_path)
    text, kpis = format_digest_text(hub=hub, course_id=course_id)
    payload = {"course_id": course_id, "message": text, "kpis": kpis}
    token = _issue_preview_token("imessage", payload)
    metrics_store.log_outreach(
        "imessage",
        course_id=course_id,
        dedup_key=f"preview:{token[:16]}",
        title_or_preview=text,
        status="previewed",
    )
    return {
        **payload,
        "handle_masked": (handle[:2] + "***") if len(handle) > 4 else "***",
        "preview_token": token,
        "imessage_enabled": load_settings()["imessage_enabled"],
    }


def _build_imessage_script(handle: str, body: str) -> str:
    handle = str(handle or "").replace("\r", "").replace("\n", "")
    h_lit = handle.replace("\\", "\\\\").replace('"', '\\"')
    b_lit = _as_literal(body)
    return "\n".join([
        'set res to ""',
        'try',
        '\ttell application "Messages"',
        '\t\tset s to 1st account whose service type = iMessage',
        f'\t\tset b to participant "{h_lit}" of s',
        f'\t\tsend ({b_lit}) to b',
        '\tend tell',
        '\tset res to "TEXT_OK"',
        'on error errMsg number errNum',
        '\tset res to "TEXT_ERR " & errNum',
        'end try',
        'return res',
    ])


def send_imessage(
    *,
    preview_token: str | None = None,
    scheduled_digest: bool = False,
    course_id: str | None = None,
    hub=None,
    config_path: Path | None = None,
    notifier=None,
    runner=None,
    now: datetime | None = None,
) -> dict[str, Any]:
    sup = check_support(config_path=config_path)
    if not sup.get("supported"):
        raise OutreachBlocked(sup.get("reason") or "macOS unavailable.")
    settings = load_settings()
    if not settings.get("imessage_enabled"):
        raise OutreachBlocked("Enable iMessage notifications in Tutor outreach settings first.")
    handle = _read_kirocrew_single_handle(config_path=config_path)

    moment = now or datetime.now().astimezone()
    if scheduled_digest:
        if not settings.get("daily_digest_enabled"):
            raise OutreachBlocked("Daily digest is disabled.")
        hr = moment.hour
        if hr >= QUIET_HOURS_START or hr < QUIET_HOURS_END:
            raise OutreachBlocked("Quiet hours active (22:00-08:00 local time).")
        message_text, kpis = format_digest_text(hub=hub, course_id=course_id)
        cid = course_id
        dedup_key = f"digest:{cid or 'all'}:{moment.strftime('%Y-%m-%d')}"
        cooldown = DIGEST_COOLDOWN_HOURS
    else:
        payload = _consume_preview_token("imessage", preview_token)
        message_text = payload["message"]
        cid = payload.get("course_id")
        kpis = payload.get("kpis") or {}
        digest = hashlib.sha256(message_text.encode("utf-8")).hexdigest()[:16]
        dedup_key = f"imsg:{cid or 'all'}:{moment.strftime('%Y-%m-%d')}:{digest}"
        cooldown = 0.0

    allowed, reason = metrics_store.check_outreach_allowed(
        "imessage", dedup_key=dedup_key, cooldown_hours=cooldown, max_24h=MAX_IMESSAGE_24H, now=now
    )
    if not allowed:
        metrics_store.log_outreach(
            "imessage", course_id=cid, dedup_key=dedup_key,
            title_or_preview=f"Blocked ({reason})", status="blocked", now=now,
        )
        raise OutreachBlocked(f"iMessage blocked: {reason}")

    delivered_via = ""
    if callable(notifier):
        try:
            res = notifier(message_text, session="imessage")
        except subprocess.CalledProcessError as exc:
            _check_automation_permission(exc.output, exc.stderr, returncode=exc.returncode)
            raise OutreachBlocked("The host notifier failed to send the iMessage.") from exc
        if isinstance(res, dict):
            _check_automation_permission(res.get("error"), res.get("stderr"))
            if res.get("error"):
                raise OutreachBlocked("The host notifier failed to send the iMessage.")
        dest = res.get("delivered_to") if isinstance(res, dict) else ""
        if not dest or dest == "imessage":
            delivered_via = "kirocrew-notify"
    if not delivered_via:
        script = _build_imessage_script(handle, message_text)
        res_text = _run_shortcuts_bridge(script, runner=runner)
        if "TEXT_OK" not in res_text:
            _check_automation_permission(res_text)
            metrics_store.log_outreach(
                "imessage", course_id=cid, dedup_key=dedup_key,
                title_or_preview=res_text[:200] or "Messages error", status="failed", now=now,
            )
            raise OutreachBlocked(f"iMessage delivery failed: {res_text[:120]}")
        delivered_via = "shortcuts-bridge"

    metrics_store.log_outreach(
        "imessage",
        course_id=cid,
        dedup_key=dedup_key,
        title_or_preview=message_text,
        status="sent",
        receipt={"via": delivered_via, "kpis": kpis},
        now=now,
    )
    return {"status": "sent", "via": delivered_via, "preview": message_text}
