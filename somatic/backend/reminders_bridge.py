"""Safe macOS Apple Reminders bridge + deterministic Hydration Pacing & eTRE Countdown hooks."""

from __future__ import annotations

import platform
import subprocess
from datetime import date, datetime
from typing import Any

from db import MADRID_TZ

VALID_HOOK_MODES = ("all", "hydration", "etre")
ALLOWED_HOOK_KEYS = {"hook", "now_hhmm", "date", "target_ml", "dry_run", "mutation_id"}


def _normalize_reminder_key(text: str) -> str:
    """Normalize reminder title by stripping the quantity/cost suffix after ' — ' (variant names like '(Cooked)' are kept)."""
    head = text.split(" — ", 1)[0]
    return " ".join(head.strip().lower().split())


def filter_duplicate_reminders(existing_titles: list[str], candidate_lines: list[str]) -> tuple[list[str], list[str]]:
    """Return (to_create, skipped) by comparing normalized food-item prefixes."""
    existing_keys = {_normalize_reminder_key(t) for t in existing_titles if t.strip()}
    to_create: list[str] = []
    skipped: list[str] = []
    for line in candidate_lines:
        clean = line.strip()
        if not clean:
            continue
        key = _normalize_reminder_key(clean)
        if key in existing_keys:
            skipped.append(clean)
        else:
            existing_keys.add(key)
            to_create.append(clean)
    return to_create, skipped


def list_reminder_lists() -> dict:
    """List available Apple Reminders lists on macOS."""
    if platform.system() != "Darwin":
        return {"available": False, "lists": [], "default_list": "Family Shopping", "reason": "non_macos"}
    list_script = """
tell application "Reminders"
    set AppleScript's text item delimiters to linefeed
    return (name of every list) as text
end tell
"""
    try:
        proc = subprocess.run(
            ["/usr/bin/osascript", "-e", list_script],
            capture_output=True,
            text=True,
            timeout=10,
            shell=False,
            check=False,
        )
        if proc.returncode != 0:
            return {
                "available": False,
                "lists": [],
                "default_list": "Family Shopping",
                "reason": proc.stderr.strip() or f"osascript_exit_{proc.returncode}",
            }
        raw = proc.stdout.strip()
        lists = [item.strip() for item in raw.splitlines() if item.strip()] if raw else []
        default_list = "Family Shopping" if "Family Shopping" in lists else (lists[0] if lists else "Family Shopping")
        return {"available": True, "lists": lists, "default_list": default_list}
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "lists": [], "default_list": "Family Shopping", "reason": str(exc)}


def export_shopping_to_reminders(list_name: str, candidate_lines: list[str]) -> dict:
    """Create non-duplicate reminders in the specified Apple Reminders list."""
    target_list = (list_name or "Family Shopping").strip() or "Family Shopping"
    fallback_text = "\n".join(candidate_lines)
    if platform.system() != "Darwin":
        return {
            "exported": False,
            "list_name": target_list,
            "error": "Apple Reminders is only available on macOS.",
            "fallback_text": fallback_text,
        }

    fetch_script = """
on run argv
    set targetList to item 1 of argv
    tell application "Reminders"
        if not (exists list targetList) then
            error "LIST_NOT_FOUND:" & targetList
        end if
        set outLines to {}
        repeat with r in (reminders of list targetList whose completed is false)
            set end of outLines to (name of r)
        end repeat
        set AppleScript's text item delimiters to linefeed
        return outLines as text
    end tell
end run
"""
    try:
        fetch_proc = subprocess.run(
            ["/usr/bin/osascript", "-e", fetch_script, target_list],
            capture_output=True,
            text=True,
            timeout=15,
            shell=False,
            check=False,
        )
        if fetch_proc.returncode != 0:
            err_msg = fetch_proc.stderr.strip()
            if "-1743" in err_msg:
                err_msg = "macOS Automation permission denied (-1743). Allow Terminal/Python to control Reminders in System Settings -> Privacy & Security -> Automation."
            return {
                "exported": False,
                "list_name": target_list,
                "error": err_msg or "Failed to read Reminders list",
                "fallback_text": fallback_text,
            }

        existing = [ln for ln in fetch_proc.stdout.splitlines() if ln.strip()]
        to_create, skipped = filter_duplicate_reminders(existing, candidate_lines)
        if not to_create:
            return {
                "exported": True,
                "list_name": target_list,
                "created_count": 0,
                "skipped_count": len(skipped),
                "created_items": [],
            }

        add_script = """
on run argv
    set targetList to item 1 of argv
    set addedCount to 0
    tell application "Reminders"
        repeat with i from 2 to count of argv
            set itemText to item i of argv
            make new reminder at end of reminders of list targetList with properties {name:itemText}
            set addedCount to addedCount + 1
        end repeat
    end tell
    return addedCount as text
end run
"""
        add_proc = subprocess.run(
            ["/usr/bin/osascript", "-e", add_script, target_list, *to_create],
            capture_output=True,
            text=True,
            timeout=20,
            shell=False,
            check=False,
        )
        if add_proc.returncode != 0:
            return {
                "exported": False,
                "list_name": target_list,
                "error": add_proc.stderr.strip() or "Failed to write reminders",
                "fallback_text": fallback_text,
            }
        return {
            "exported": True,
            "list_name": target_list,
            "created_count": len(to_create),
            "skipped_count": len(skipped),
            "created_items": to_create,
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "exported": False,
            "list_name": target_list,
            "error": str(exc),
            "fallback_text": fallback_text,
        }


class ReminderHookValidationError(ValueError):
    """Raised when reminder or cron hook request parameters fail validation."""

    def __init__(self, code: str, message: str, *, field: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.field = field
        self.message = message

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"error": self.code, "message": self.message}
        if self.field:
            payload["field"] = self.field
        return payload


def _parse_hhmm_minutes(raw: str, field: str = "now_hhmm") -> tuple[str, int]:
    text = str(raw or "").strip()
    if ":" not in text:
        raise ReminderHookValidationError(f"invalid_{field}", f"Field '{field}' must be formatted as HH:MM.", field=field)
    hh_s, mm_s = text.split(":", 1)
    if not (hh_s.isdigit() and mm_s.isdigit() and len(hh_s) <= 2 and len(mm_s) == 2):
        raise ReminderHookValidationError(f"invalid_{field}", f"Field '{field}' must be formatted as HH:MM.", field=field)
    hh, mm = int(hh_s), int(mm_s)
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        raise ReminderHookValidationError(f"out_of_range_{field}", f"Field '{field}' hours/minutes out of range.", field=field)
    return f"{hh:02d}:{mm:02d}", hh * 60 + mm


def _resolve_now_hhmm(now_hhmm: str | None) -> tuple[str, int]:
    if now_hhmm is None or not str(now_hhmm).strip():
        now_local = datetime.now(MADRID_TZ)
        return f"{now_local.hour:02d}:{now_local.minute:02d}", now_local.hour * 60 + now_local.minute
    return _parse_hhmm_minutes(now_hhmm, "now_hhmm")


def evaluate_hydration_pacing(
    water_today: list[dict[str, Any]],
    *,
    target_ml: int = 3750,
    now_hhmm: str | None = None,
) -> dict[str, Any]:
    """Compute front-loaded hydration pacing status and reminder trigger for the day."""
    resolved_hhmm, now_min = _resolve_now_hhmm(now_hhmm)
    safe_target = max(1000, min(8000, int(target_ml)))
    consumed_ml = sum(int(w.get("amount_ml", 0) or 0) for w in water_today)
    remaining_ml = max(0, safe_target - consumed_ml)
    pct = round(min(100.0, (consumed_ml / safe_target) * 100.0), 1)

    # Front-loaded pacing window: 07:00 (420 min) to 21:30 (1290 min; 90 min pre-sleep taper)
    start_min = 7 * 60
    taper_min = 21 * 60 + 30
    span = float(taper_min - start_min)
    if now_min <= start_min:
        elapsed_frac = 0.0
    elif now_min >= taper_min:
        elapsed_frac = 1.0
    else:
        elapsed_frac = (now_min - start_min) / span

    # Front-load bias: target 60% by mid-day (nonlinear concave pacing curve)
    expected_frac = min(1.0, elapsed_frac ** 0.85)
    expected_by_now_ml = round(safe_target * expected_frac)
    deficit_ml = max(0, expected_by_now_ml - consumed_ml)

    evening_ml = 0
    for w in water_today:
        ts = str(w.get("timestamp") or "")
        hr: int | None = None
        if "T" in ts:
            try:
                dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                hr = dt.astimezone(MADRID_TZ).hour if dt.tzinfo is not None else dt.hour
            except ValueError:
                hr = None
        if hr is not None and hr >= 18:
            evening_ml += int(w.get("amount_ml", 0) or 0)

    evening_skew_risk = (
        (now_min >= 18 * 60 and consumed_ml < safe_target * 0.65)
        or (now_min >= start_min and consumed_ml > 0 and (evening_ml / consumed_ml) > 0.45)
    )

    if consumed_ml >= safe_target:
        pacing_status = "complete"
        due = False
        next_reminder_ml = 0
        message = f"Hydration target reached ({consumed_ml} / {safe_target} ml)."
    elif now_min >= taper_min:
        pacing_status = "taper_window"
        due = False
        next_reminder_ml = min(200, remaining_ml)
        message = (
            f"Pre-sleep taper active after 21:30 ({consumed_ml} / {safe_target} ml logged) — "
            "sip sparingly to protect sleep continuity."
        )
    elif now_min < start_min:
        pacing_status = "on_track"
        due = False
        next_reminder_ml = min(500, remaining_ml)
        message = f"Quiet window ({resolved_hhmm}). Front-load hydration from 07:00."
    elif deficit_ml >= 250 or (now_min <= 9 * 60 and consumed_ml < 500):
        pacing_status = "behind"
        due = True
        next_reminder_ml = 500 if (now_min < 12 * 60 or deficit_ml >= 500) else min(350, max(250, deficit_ml))
        message = (
            f"Hydration behind pace at {resolved_hhmm} ({consumed_ml} / {expected_by_now_ml} ml expected). "
            f"Drink {next_reminder_ml} ml now to avoid evening skew."
        )
    elif consumed_ml >= expected_by_now_ml + 250:
        pacing_status = "ahead"
        due = False
        next_reminder_ml = min(250, remaining_ml)
        message = f"Ahead of hydration pace ({consumed_ml} / {safe_target} ml, {pct:.0f}%)."
    else:
        pacing_status = "on_track"
        due = False
        next_reminder_ml = min(350, remaining_ml)
        message = f"Hydration on track at {resolved_hhmm} ({consumed_ml} / {safe_target} ml, {pct:.0f}%)."

    return {
        "now_hhmm": resolved_hhmm,
        "consumed_ml": consumed_ml,
        "target_ml": safe_target,
        "remaining_ml": remaining_ml,
        "pct": pct,
        "expected_by_now_ml": expected_by_now_ml,
        "deficit_ml": deficit_ml,
        "pacing_status": pacing_status,
        "evening_skew_risk": evening_skew_risk,
        "due": due,
        "next_reminder_ml": next_reminder_ml,
        "message": message,
    }


def evaluate_etre_countdown(
    *,
    eating_start: str = "11:30",
    eating_end: str = "19:30",
    caffeine_cutoff: str = "14:00",
    screens_off: str = "21:30",
    now_hhmm: str | None = None,
) -> dict[str, Any]:
    """Compute 16:8 eTRE eating window, caffeine cutoff, and 19:30 kitchen-closure countdown."""
    resolved_hhmm, now_min = _resolve_now_hhmm(now_hhmm)
    start_hhmm, start_min = _parse_hhmm_minutes(eating_start, "eating_window_start")
    end_hhmm, end_min = _parse_hhmm_minutes(eating_end, "eating_window_end")
    caf_hhmm, caf_min = _parse_hhmm_minutes(caffeine_cutoff, "caffeine_cutoff")
    scr_hhmm, scr_min = _parse_hhmm_minutes(screens_off, "screens_off")

    if now_min < start_min:
        window_status = "pre_window"
        minutes_until_open = start_min - now_min
        minutes_until_close = end_min - now_min
    elif now_min < end_min:
        minutes_until_open = 0
        minutes_until_close = end_min - now_min
        window_status = "closing_soon" if minutes_until_close <= 30 else "open"
    else:
        window_status = "closed"
        minutes_until_open = (24 * 60 - now_min) + start_min
        minutes_until_close = 0

    caffeine_allowed = now_min <= caf_min
    minutes_until_caffeine_cutoff = max(0, caf_min - now_min)
    minutes_until_screens_off = max(0, scr_min - now_min)
    kitchen_warning_30m = window_status == "closing_soon"

    notifications: list[dict[str, Any]] = []
    if window_status == "closing_soon":
        notifications.append({
            "type": "etre_closing_30m",
            "priority": "high",
            "title": f"Kitchen Closing in {minutes_until_close} min ({end_hhmm})",
            "message": f"Wrap final meal before {end_hhmm} to preserve 16:8 circadian insulin sensitivity.",
        })
    elif window_status == "pre_window" and minutes_until_open <= 30:
        notifications.append({
            "type": "etre_opening_soon",
            "priority": "normal",
            "title": f"Eating Window Opens in {minutes_until_open} min ({start_hhmm})",
            "message": "Break fast with protein-first blueprint meal.",
        })
    if caffeine_allowed and minutes_until_caffeine_cutoff <= 30:
        notifications.append({
            "type": "caffeine_cutoff_30m",
            "priority": "normal",
            "title": f"Caffeine Cutoff in {minutes_until_caffeine_cutoff} min ({caf_hhmm})",
            "message": f"Last coffee/green tea before {caf_hhmm} sleep guardrail.",
        })
    if 0 < minutes_until_screens_off <= 30:
        notifications.append({
            "type": "screens_off_30m",
            "priority": "normal",
            "title": f"Screens Off in {minutes_until_screens_off} min ({scr_hhmm})",
            "message": "Dim screens & wind down toward 23:00 sleep anchor.",
        })

    return {
        "now_hhmm": resolved_hhmm,
        "eating_window_start": start_hhmm,
        "eating_window_end": end_hhmm,
        "caffeine_cutoff": caf_hhmm,
        "screens_off": scr_hhmm,
        "window_status": window_status,
        "minutes_until_open": minutes_until_open,
        "minutes_until_close": minutes_until_close,
        "minutes_until_caffeine_cutoff": minutes_until_caffeine_cutoff,
        "minutes_until_screens_off": minutes_until_screens_off,
        "caffeine_allowed": caffeine_allowed,
        "kitchen_warning_30m": kitchen_warning_30m,
        "notifications": notifications,
    }


def validate_hydration_target(raw: object) -> int:
    if raw is None:
        return 3750
    try:
        if isinstance(raw, bool) or not isinstance(raw, (int, str)):
            raise TypeError
        target_ml = int(raw)
    except (TypeError, ValueError) as exc:
        raise ReminderHookValidationError("invalid_target_ml", "Field 'target_ml' must be an integer.", field="target_ml") from exc
    if not (1000 <= target_ml <= 8000):
        raise ReminderHookValidationError("out_of_range_target_ml", "Field 'target_ml' must be between 1000 and 8000.", field="target_ml")
    return target_ml


def validate_reminder_hook_payload(data: object) -> dict[str, Any]:
    """Validate optional POST body for /reminders/hooks and /reminders/cron."""
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ReminderHookValidationError("invalid_json_object", "Request body must be a JSON object.")

    unknown_keys = sorted(set(data.keys()) - ALLOWED_HOOK_KEYS)
    if unknown_keys:
        raise ReminderHookValidationError(
            "unexpected_field",
            f"Unsupported field(s): {', '.join(unknown_keys)}",
            field=unknown_keys[0],
        )

    hook = data.get("hook", "all")
    if not isinstance(hook, str) or hook not in VALID_HOOK_MODES:
        raise ReminderHookValidationError(
            "invalid_hook",
            f"Field 'hook' must be one of: {', '.join(VALID_HOOK_MODES)}.",
            field="hook",
        )

    now_hhmm_raw = data.get("now_hhmm")
    now_hhmm: str | None = None
    if now_hhmm_raw is not None:
        if not isinstance(now_hhmm_raw, str):
            raise ReminderHookValidationError("invalid_now_hhmm", "Field 'now_hhmm' must be an HH:MM string.", field="now_hhmm")
        now_hhmm, _ = _parse_hhmm_minutes(now_hhmm_raw, "now_hhmm")

    date_raw = data.get("date")
    validated_date: str | None = None
    if date_raw is not None:
        if not isinstance(date_raw, str):
            raise ReminderHookValidationError("invalid_date", "Field 'date' must be a YYYY-MM-DD string.", field="date")
        try:
            validated_date = date.fromisoformat(date_raw.strip()).isoformat()
        except ValueError as exc:
            raise ReminderHookValidationError("invalid_date", "Field 'date' must be a YYYY-MM-DD string.", field="date") from exc

    target_ml = validate_hydration_target(data.get("target_ml"))

    dry_run = bool(data.get("dry_run", False))
    return {
        "hook": hook,
        "now_hhmm": now_hhmm,
        "date": validated_date,
        "target_ml": target_ml,
        "dry_run": dry_run,
    }


def evaluate_cron_hooks(
    state: dict[str, Any],
    *,
    hook: str = "all",
    now_hhmm: str | None = None,
    target_ml: int = 3750,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Evaluate hydration pacing and eTRE countdown hooks against current Somatic state."""
    if hook not in VALID_HOOK_MODES:
        raise ReminderHookValidationError(
            "invalid_hook",
            f"Hook mode must be one of: {', '.join(VALID_HOOK_MODES)}.",
            field="hook",
        )
    profile = state.get("profile") or {}
    resolved_hhmm, _ = _resolve_now_hhmm(now_hhmm)
    water_today = list(state.get("water_today") or [])

    hydration: dict[str, Any] | None = None
    etre: dict[str, Any] | None = None
    triggered_hooks: list[dict[str, Any]] = []

    if hook in ("all", "hydration"):
        hydration = evaluate_hydration_pacing(water_today, target_ml=target_ml, now_hhmm=resolved_hhmm)
        if hydration["due"] or hydration["evening_skew_risk"]:
            triggered_hooks.append({
                "hook": "hydration_pacing",
                "status": hydration["pacing_status"],
                "title": f"Hydration Pacing ({hydration['pct']:.0f}%)",
                "message": hydration["message"],
                "recommended_ml": hydration["next_reminder_ml"],
            })

    if hook in ("all", "etre"):
        etre = evaluate_etre_countdown(
            eating_start=str(profile.get("eating_window_start") or "11:30"),
            eating_end=str(profile.get("eating_window_end") or "19:30"),
            caffeine_cutoff=str(profile.get("caffeine_cutoff") or "14:00"),
            screens_off=str(profile.get("screen_off_time") or "21:30"),
            now_hhmm=resolved_hhmm,
        )
        for note in etre["notifications"]:
            triggered_hooks.append({
                "hook": "etre_countdown",
                "status": etre["window_status"],
                "title": note["title"],
                "message": note["message"],
                "notification_type": note["type"],
            })

    return {
        "ok": True,
        "date": state.get("today"),
        "now_hhmm": resolved_hhmm,
        "hook": hook,
        "dry_run": dry_run,
        "triggered_count": len(triggered_hooks),
        "triggered_hooks": triggered_hooks,
        "hydration": hydration,
        "etre": etre,
    }
