"""Kirocrew // SOMATIC Python HTTP + SQLite backend."""

from __future__ import annotations

import base64
import binascii
import json
import math
import mimetypes
import os
import sys
import threading
import time
import uuid
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, cast
from urllib.parse import parse_qs, unquote, urlparse

BACKEND_DIR = Path(__file__).resolve().parent
APP_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from db import (
    APP_LAUNCH_DATE,
    VALID_MOODS,
    compute_navy_bf_pct,
    ensure_habit_row,
    fetch_history_summary,
    fetch_state,
    get_connection,
    init_db,
    is_mutation_applied,
    madrid_today_iso,
    record_mutation,
    utc_now_iso,
)
from nutrition import EXERCISE_MUSCLES, MICRONUTRIENT_KEYS
from plan_engine import (
    DietaryViolation,
    batch_restock_pantry,
    compute_daily_intake_and_audit,
    compute_exposure_and_frequency,
    compute_week_plan_and_shopping,
    deduct_pantry_for_items,
    enrich_food_payload_from_catalog,
    label_food_payload,
    log_planned_meal,
    resolve_catalog_plate,
    restore_pantry_for_ref,
    save_label_catalog,
    update_meal_plan_entry,
    validate_food_allowed,
    validate_label,
)
from proxy_auth import verify_proxy_request
from reminders_bridge import (
    ReminderHookValidationError,
    evaluate_cron_hooks,
    evaluate_etre_countdown,
    evaluate_hydration_pacing,
    export_shopping_to_reminders,
    list_reminder_lists,
    validate_hydration_target,
    validate_reminder_hook_payload,
)
from rules import BMR_HARD_FLOOR_KCAL, evaluate_diagnostics
from vision import (
    MAX_IMAGE_BYTES,
    VALID_MEAL_SLOTS,
    VisionValidationError,
    analyze_vision_payload,
    looks_like_photo,
    validate_vision_request,
)

# Two 8 MiB photos use about 21.34 MiB in base64, plus JSON and label fields.
MAX_BODY_BYTES = 23 * 1024 * 1024
LABEL_PHOTO_FIELDS = ("image_base64", "mime_type", "ingredients_image_base64", "ingredients_mime_type")
LABEL_PHOTO_EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/heic": ".heic"}

ASSETS_DIR = APP_ROOT / "assets"
UPLOADS_DIR = APP_ROOT / "data" / "uploads" / "labels"
VOICE_UPLOADS_DIR = APP_ROOT / "data" / "uploads" / "voice"

MIME_OVERRIDES = {
    ".webm": "audio/webm",
    ".mp4": "audio/mp4",
    ".m4a": "audio/mp4",
    ".ogg": "audio/ogg",
    ".wav": "audio/wav",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


def _assert_food_allowed(name: object, ingredients: object = "") -> None:
    ok, reason = validate_food_allowed(str(name or ""), str(ingredients or ""))
    if not ok:
        raise DietaryViolation(reason or "excluded_food")


def _assert_no_hiit(data: dict) -> None:
    for key in ("modality", "exercise_id", "workout_day"):
        if "hiit" in str(data.get(key) or "").lower():
            raise DietaryViolation("hiit_disallowed")


def _opt_float(value: object, field: str, lo: float = 0.0, hi: float = 1e6) -> float | None:
    """Parse an optional numeric payload field; empty string / None -> None; bad type or range -> ValueError."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    try:
        if isinstance(value, bool):
            raise TypeError
        num = float(cast(Any, value))
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"invalid_{field}") from exc
    if not math.isfinite(num) or not (lo <= num <= hi):
        raise ValueError(f"out_of_range_{field}")
    return num


def _opt_int(value: object, field: str, lo: int = 0, hi: int = 1000000) -> int | None:
    """Parse an optional integer payload field; rejects non-integral floats/booleans."""
    num = _opt_float(value, field, float(lo), float(hi))
    if num is None:
        return None
    if not num.is_integer():
        raise ValueError(f"invalid_{field}")
    return int(num)


def _number(value: object, field: str, lo: float = 0.0, hi: float = 1e6) -> float:
    num = _opt_float(value, field, lo, hi)
    if num is None:
        raise ValueError(f"invalid_{field}")
    return num


_REMINDER_CACHE: dict = {
    "ts": 0.0,
    "data": {"available": False, "lists": [], "default_list": "Family Shopping", "reason": "loading"},
    "refreshing": False,
}
_REMINDER_CACHE_LOCK = threading.Lock()


def _refresh_reminder_cache() -> None:
    try:
        data = list_reminder_lists()
    except Exception as exc:  # noqa: BLE001
        data = {"available": False, "lists": [], "default_list": "Family Shopping", "reason": str(exc)}
    with _REMINDER_CACHE_LOCK:
        _REMINDER_CACHE["data"] = data
        _REMINDER_CACHE["ts"] = time.monotonic()
        _REMINDER_CACHE["refreshing"] = False


def _cached_reminder_lists(ttl_sec: float = 60.0) -> dict:
    """Return cached Apple Reminders lists; refresh osascript in a background thread (never blocks db_lock)."""
    with _REMINDER_CACHE_LOCK:
        stale = (time.monotonic() - float(_REMINDER_CACHE["ts"])) >= ttl_sec
        if stale and not _REMINDER_CACHE["refreshing"]:
            _REMINDER_CACHE["refreshing"] = True
            threading.Thread(target=_refresh_reminder_cache, daemon=True).start()
        return dict(_REMINDER_CACHE["data"])


def _json_response(handler: BaseHTTPRequestHandler, status: int, payload: dict) -> None:
    raw = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(raw)))
    handler.end_headers()
    handler.wfile.write(raw)


def _file_response(handler: BaseHTTPRequestHandler, path: Path, base: Path | None = None) -> None:
    if not path.is_file():
        _json_response(handler, 404, {"error": "file_not_found"})
        return
    if base is not None:
        try:
            if not path.resolve().is_relative_to(base.resolve()):
                _json_response(handler, 404, {"error": "file_not_found"})
                return
        except (OSError, ValueError):
            _json_response(handler, 404, {"error": "file_not_found"})
            return
    data = path.read_bytes()
    total = len(data)
    mime = MIME_OVERRIDES.get(path.suffix.lower()) or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    range_header = handler.headers.get("Range", "")
    if range_header.startswith("bytes="):
        spec = range_header[len("bytes="):].split(",", 1)[0].strip()
        start_s, _, end_s = spec.partition("-")
        try:
            start = int(start_s) if start_s else 0
            end = int(end_s) if end_s else total - 1
            start = max(0, min(start, total - 1))
            end = max(start, min(end, total - 1))
            chunk = data[start : end + 1]
            handler.send_response(206)
            handler.send_header("Content-Type", mime)
            handler.send_header("Accept-Ranges", "bytes")
            handler.send_header("Content-Range", f"bytes {start}-{end}/{total}")
            handler.send_header("Content-Length", str(len(chunk)))
            handler.end_headers()
            handler.wfile.write(chunk)
            return
        except ValueError:
            pass

    handler.send_response(200)
    handler.send_header("Content-Type", mime)
    handler.send_header("Accept-Ranges", "bytes")
    handler.send_header("Content-Length", str(total))
    handler.send_header("Cache-Control", "public, max-age=3600")
    handler.end_headers()
    handler.wfile.write(data)


def _clamp_req_date(req_date: str | None) -> str | None:
    if not req_date:
        return None
    try:
        req_date = date.fromisoformat(req_date).isoformat()
    except ValueError:
        return None
    today_iso = madrid_today_iso()
    if req_date < APP_LAUNCH_DATE:
        return APP_LAUNCH_DATE
    if req_date > today_iso:
        return today_iso
    return req_date


def _apply_profile_update(conn, data: dict) -> tuple[int, dict] | None:
    """Apply allowed profile fields. Returns (status, error_payload) on rejection, else None."""
    if "bmr_floor_kcal" in data:
        try:
            floor = int(data["bmr_floor_kcal"])
        except (TypeError, ValueError):
            return 400, {"error": "invalid_bmr_floor_kcal"}
        if floor < BMR_HARD_FLOOR_KCAL:
            return 400, {"error": "bmr_floor_violation", "min_kcal": BMR_HARD_FLOOR_KCAL}
        conn.execute(
            "UPDATE user_profile SET bmr_floor_kcal = ?, updated_at = ? WHERE id = 'primary'",
            (floor, utc_now_iso()),
        )
    for key in ("eating_window_start", "eating_window_end"):
        if key in data:
            raw = str(data[key] or "")
            try:
                hh, mm = raw.split(":", 1)
                if not (0 <= int(hh) <= 23 and 0 <= int(mm) <= 59):
                    raise ValueError
            except ValueError:
                return 400, {"error": f"invalid_{key}"}
            conn.execute(
                f"UPDATE user_profile SET {key} = ?, updated_at = ? WHERE id = 'primary'",
                (f"{int(hh):02d}:{int(mm):02d}", utc_now_iso()),
            )
    if "protocol_week" in data:
        try:
            wk = max(1, min(24, int(data["protocol_week"])))
        except (TypeError, ValueError):
            return 400, {"error": "invalid_protocol_week"}
        conn.execute(
            "UPDATE user_profile SET protocol_week = ?, updated_at = ? WHERE id = 'primary'",
            (wk, utc_now_iso()),
        )
    return None


def _recompute_workout_session(
    conn,
    wrk_id: str,
    duration_by_ex: dict[str, tuple[int, float]] | None = None,
) -> None:
    """Keep a parent workout_sessions row in sync with its strength_set_logs children."""
    parent = conn.execute(
        "SELECT id, target_muscles_json, exercises_json, met_value FROM workout_sessions WHERE id = ?",
        (wrk_id,),
    ).fetchone()
    if not parent:
        return
    rows = conn.execute(
        """
        SELECT exercise_id, exercise_name, sets_completed, reps, weight_kg, rpe
        FROM strength_set_logs
        WHERE workout_id = ?
        ORDER BY created_at ASC, rowid ASC
        """,
        (wrk_id,),
    ).fetchall()
    if not rows:
        conn.execute("DELETE FROM workout_sessions WHERE id = ?", (wrk_id,))
        return

    prev_exs = json.loads(parent["exercises_json"] or "[]")
    dur_meta: dict[str, tuple[int, float]] = {}
    for e in prev_exs:
        if isinstance(e, dict) and e.get("id"):
            ex_key = str(e["id"])
            dur_meta[ex_key] = (int(e.get("duration_min") or 6), float(e.get("met_minutes") or 0.0))
    if duration_by_ex:
        for ex_key, pair in duration_by_ex.items():
            dur_meta.setdefault(ex_key, pair)

    grouped: dict[str, dict[str, Any]] = {}
    for r in rows:
        ex_id = str(r["exercise_id"])
        dur_val, met_val = dur_meta.get(ex_id, (6, round(6 * float(parent["met_value"] or 5.2), 1)))
        cur = grouped.get(ex_id)
        if cur is None:
            grouped[ex_id] = {
                "id": ex_id,
                "name": r["exercise_name"],
                "sets": int(r["sets_completed"]),
                "reps": int(r["reps"]),
                "weight_kg": float(r["weight_kg"]),
                "rpe": float(r["rpe"]),
                "duration_min": dur_val,
                "met_minutes": met_val,
            }
        else:
            cur["name"] = r["exercise_name"]
            cur["sets"] = int(cur["sets"]) + int(r["sets_completed"])
            cur["reps"] = int(r["reps"])
            cur["weight_kg"] = max(float(cur["weight_kg"]), float(r["weight_kg"]))
            cur["rpe"] = float(r["rpe"])

    merged_exs = list(grouped.values())
    new_dur = sum(int(e["duration_min"]) for e in merged_exs)
    new_met = round(sum(float(e["met_minutes"]) for e in merged_exs), 1)
    prev_muscles = json.loads(parent["target_muscles_json"] or "[]")
    merged_muscles = list(
        dict.fromkeys([
            *prev_muscles,
            *(m for e in merged_exs for m in EXERCISE_MUSCLES.get(str(e["id"]), ())),
        ])
    )
    first_ex_id = str(merged_exs[0]["id"])
    latest_rpe = round(float(rows[-1]["rpe"]))
    conn.execute(
        """
        UPDATE workout_sessions
        SET exercise_id = ?, target_muscles_json = ?, duration_min = ?, met_minutes = ?,
            exercises_json = ?, rpe = ?
        WHERE id = ?
        """,
        (
            first_ex_id or None,
            json.dumps(merged_muscles),
            new_dur,
            new_met,
            json.dumps(merged_exs),
            latest_rpe,
            wrk_id,
        ),
    )


def _delete_workout_or_strength(conn, row_id: str) -> None:
    """Delete either a whole workout_sessions row (wrk_*) or a single strength_set_logs row (str_*)."""
    if row_id.startswith("str_"):
        s_row = conn.execute(
            "SELECT workout_id FROM strength_set_logs WHERE id = ?",
            (row_id,),
        ).fetchone()
        conn.execute("DELETE FROM strength_set_logs WHERE id = ?", (row_id,))
        if s_row and s_row["workout_id"]:
            _recompute_workout_session(conn, s_row["workout_id"])
        return
    conn.execute("DELETE FROM strength_set_logs WHERE workout_id = ?", (row_id,))
    conn.execute("DELETE FROM workout_sessions WHERE id = ?", (row_id,))


def create_handler(conn):
    """Build a request handler bound to the given SQLite connection."""
    db_lock = threading.RLock()

    class SomaticHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:
            pass

        def _authorize(self, method: str, target: str, body: bytes) -> bool:
            secret = os.environ.get("KIROCREW_PROXY_SECRET", "")
            if not secret:
                return True
            sig = self.headers.get("X-KiroCrew-Proxy", "") or self.headers.get("X-KiroCrew-Proxy-Signature", "")
            return verify_proxy_request(sig, method=method, target=target, body=body, secret=secret)

        def _read_json(self) -> tuple[dict, bytes] | tuple[None, bytes]:
            try:
                length = int(self.headers.get("Content-Length", "0") or "0")
            except ValueError:
                return None, b""
            if length < 0 or length > MAX_BODY_BYTES:
                return None, b""
            body = self.rfile.read(length) if length > 0 else b""
            if not body:
                return {}, body
            try:
                parsed_json = json.loads(body.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                return None, body
            if not isinstance(parsed_json, dict):
                return None, body
            return parsed_json, body

        def _state_payload(self, target_date: str | None = None) -> dict:
            state = fetch_state(conn, target_date)
            state["diagnostics"] = evaluate_diagnostics(state)
            state["exposure"] = compute_exposure_and_frequency(conn, state["today"])
            return state

        def _plan_payload(self, week_number: int | None = None, target_date: str | None = None) -> dict:
            state = self._state_payload(target_date)
            wk = max(1, min(24, int(week_number or state["profile"].get("protocol_week") or 1)))
            intake_audit = compute_daily_intake_and_audit(conn, state["today"], state["diagnostics"]["targets"])
            week_shop = compute_week_plan_and_shopping(conn, wk, state["today"])
            return {
                "week_number": wk,
                "date": state["today"],
                "intake_bars": intake_audit["intake_bars"],
                "audit": intake_audit["audit"],
                "days": week_shop["days"],
                "pantry": week_shop["pantry"],
                "shopping_list": week_shop["shopping_list"],
                "reminders": _cached_reminder_lists(),
            }

        def _route_leaf(self, raw_path: str) -> str:
            for prefix in ("/apps/somatic/api", "/api/apps/somatic", "/api"):
                if raw_path.startswith(prefix):
                    return raw_path[len(prefix):] or "/"
            return raw_path

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/health":
                _json_response(self, 200, {"status": "ok", "app": "somatic"})
                return
            if not self._authorize("GET", self.path, b""):
                _json_response(self, 401, {"error": "unauthorized_proxy_signature"})
                return

            leaf = self._route_leaf(parsed.path)
            qs = parse_qs(parsed.query, keep_blank_values=True)
            if leaf == "/state":
                req_date = _clamp_req_date(next(iter(qs.get("date", [])), None))
                with db_lock:
                    payload = self._state_payload(req_date)
                _json_response(self, 200, payload)
                return
            if leaf == "/history":
                try:
                    days = int((qs.get("days") or ["90"])[0])
                except (ValueError, TypeError):
                    _json_response(self, 400, {"error": "invalid_days"})
                    return
                with db_lock:
                    payload = fetch_history_summary(conn, days=max(1, min(365, days)))
                _json_response(self, 200, payload)
                return
            if leaf == "/plan":
                req_date = _clamp_req_date(next(iter(qs.get("date", [])), None))
                req_week_raw = next(iter(qs.get("week", [])), None)
                try:
                    req_week = int(req_week_raw) if req_week_raw else None
                except (ValueError, TypeError):
                    _json_response(self, 400, {"error": "invalid_week"})
                    return
                with db_lock:
                    payload = self._plan_payload(req_week, req_date)
                _json_response(self, 200, payload)
                return
            if leaf == "/reminders/lists":
                _json_response(self, 200, _cached_reminder_lists())
                return
            if leaf in ("/reminders/hydration", "/reminders/etre", "/reminders/hooks"):
                req_date = _clamp_req_date(next(iter(qs.get("date", [])), None))
                now_hhmm = next(iter(qs.get("now", [])), None)
                target_ml_raw = next(iter(qs.get("target_ml", [])), None)
                with db_lock:
                    state_payload = self._state_payload(req_date)
                try:
                    target_ml = validate_hydration_target(target_ml_raw)
                    if leaf == "/reminders/hydration":
                        payload = evaluate_hydration_pacing(
                            state_payload.get("water_today") or [],
                            target_ml=target_ml,
                            now_hhmm=now_hhmm,
                        )
                    elif leaf == "/reminders/etre":
                        prof = state_payload.get("profile") or {}
                        payload = evaluate_etre_countdown(
                            eating_start=str(prof.get("eating_window_start") or "11:30"),
                            eating_end=str(prof.get("eating_window_end") or "19:30"),
                            caffeine_cutoff=str(prof.get("caffeine_cutoff") or "14:00"),
                            screens_off=str(prof.get("screen_off_time") or "21:30"),
                            now_hhmm=now_hhmm,
                        )
                    else:
                        hook_name = str((qs.get("hook") or ["all"])[0] or "all")
                        payload = evaluate_cron_hooks(
                            state_payload,
                            hook=hook_name,
                            now_hhmm=now_hhmm,
                            target_ml=target_ml,
                            dry_run=True,
                        )
                except ReminderHookValidationError as exc:
                    _json_response(self, 422, exc.to_dict())
                    return
                _json_response(self, 200, payload)
                return
            if leaf.startswith("/assets/exercises/"):
                raw_name = Path(leaf[len("/assets/exercises/"):]).name
                ex_dir = ASSETS_DIR / "exercises"
                target = ex_dir / raw_name
                if not target.is_file():
                    stem = Path(raw_name).stem
                    for ext in (".png", ".jpg", ".jpeg", ".webp"):
                        cand = ex_dir / f"{stem}{ext}"
                        if cand.is_file():
                            target = cand
                            break
                _file_response(self, target, ASSETS_DIR)
                return
            if leaf.startswith("/assets/"):
                safe_name = Path(leaf[len("/assets/"):]).name
                _file_response(self, ASSETS_DIR / safe_name, ASSETS_DIR)
                return
            if leaf.startswith("/uploads/meals/"):
                with db_lock:
                    photo = conn.execute(
                        "SELECT mime_type, image FROM meal_photos WHERE food_id = ?",
                        (leaf.removeprefix("/uploads/meals/"),),
                    ).fetchone()
                if photo is None:
                    _json_response(self, 404, {"error": "photo_not_found"})
                    return
                self.send_response(200)
                self.send_header("Content-Type", photo["mime_type"])
                self.send_header("Content-Length", str(len(photo["image"])))
                self.send_header("Cache-Control", "private, no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(photo["image"])
                return
            if leaf.startswith("/uploads/"):
                safe_name = Path(unquote(leaf[len("/uploads/"):])).name
                _file_response(self, UPLOADS_DIR / safe_name, UPLOADS_DIR)
                return
            if leaf.startswith("/voice/"):
                safe_name = Path(leaf[len("/voice/"):]).name
                _file_response(self, VOICE_UPLOADS_DIR / safe_name, VOICE_UPLOADS_DIR)
                return
            _json_response(self, 404, {"error": "not_found"})

        def _resolve_today(self, data: dict) -> str:
            raw = data.get("date")
            if not raw:
                return madrid_today_iso()
            iso = date.fromisoformat(str(raw)).isoformat()
            clamped = _clamp_req_date(iso)
            return clamped or madrid_today_iso()

        def _handle_export_reminders(self, data: dict) -> None:
            """Apple Reminders export runs strictly OUTSIDE db_lock (osascript can take up to 35s)."""
            try:
                today = self._resolve_today(data)
                wk = int(data.get("week_number") or 1)
            except (TypeError, ValueError):
                _json_response(self, 400, {"error": "invalid_request"})
                return
            list_name = str(data.get("list_name") or "Family Shopping")
            lines = data.get("lines")
            if not lines:
                with db_lock:
                    plan_data = self._plan_payload(wk, today)
                lines = [it["reminder_text"] for it in plan_data["shopping_list"]["items"]]
            res = export_shopping_to_reminders(list_name, [str(x) for x in lines])
            _json_response(self, 200, res)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            data, body = self._read_json()  # network I/O strictly outside db_lock
            if not self._authorize("POST", self.path, body):
                _json_response(self, 401, {"error": "unauthorized_proxy_signature"})
                return
            if data is None:
                _json_response(self, 400, {"error": "invalid_json_or_too_large"})
                return
            if self._route_leaf(parsed.path) == "/shopping/export-reminders":
                self._handle_export_reminders(data)
                return
            if self._route_leaf(parsed.path) == "/vision/analyze":
                try:
                    res = analyze_vision_payload(data)
                except VisionValidationError as exc:
                    _json_response(self, 422, exc.to_dict())
                    return
                _json_response(self, 200, res)
                return
            self._written_files: list[Path] = []
            with db_lock:
                try:
                    self._do_post_inner(parsed, data)
                except (VisionValidationError, ReminderHookValidationError) as exc:
                    conn.rollback()
                    self._cleanup_written_files()
                    _json_response(self, 422, exc.to_dict())
                except DietaryViolation as exc:
                    conn.rollback()
                    self._cleanup_written_files()
                    _json_response(self, 422, {"error": str(exc)})
                except (ValueError, TypeError, KeyError, binascii.Error) as exc:
                    conn.rollback()
                    self._cleanup_written_files()
                    _json_response(self, 400, {"error": "invalid_request", "detail": str(exc)})
                except Exception:  # noqa: BLE001
                    conn.rollback()
                    self._cleanup_written_files()
                    _json_response(self, 500, {"error": "internal_error"})

        def _cleanup_written_files(self) -> None:
            for fp in getattr(self, "_written_files", []):
                try:
                    fp.unlink(missing_ok=True)
                except OSError:
                    pass
            self._written_files = []

        def _store_label_photo(
            self, photo: bytes, mime: str, food_name: str, grams: float | None,
            day: str, now: str, status: str, notes: str | None = None,
        ) -> str | None:
            photo_id = f"lbl_{uuid.uuid4().hex}"
            filename = ""
            if photo:
                filename = f"{photo_id}{LABEL_PHOTO_EXTENSIONS.get(mime, '.jpg')}"
                UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
                path = UPLOADS_DIR / filename
                self._written_files.append(path)
                path.write_bytes(photo)
            conn.execute(
                "INSERT INTO pending_label_photos "
                "(id, date, food_name, grams, filename, mime_type, status, notes, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (photo_id, day, food_name, grams, filename, mime, status, notes, now),
            )
            return f"/apps/somatic/api/uploads/{filename}" if filename else None

        def _do_post_inner(self, parsed, data: dict) -> None:
            today = self._resolve_today(data)
            mutation_id = data.get("mutation_id")
            now = utc_now_iso()
            leaf = self._route_leaf(parsed.path)

            if leaf in ("/reminders/hooks", "/reminders/cron"):
                validated = validate_reminder_hook_payload(data)
                hook_date = validated["date"] or today
                hook_state = self._state_payload(hook_date)
                hook_res = evaluate_cron_hooks(
                    hook_state,
                    hook=validated["hook"],
                    now_hhmm=validated["now_hhmm"],
                    target_ml=validated["target_ml"],
                    dry_run=validated["dry_run"],
                )
                _json_response(self, 200, hook_res)
                return

            if is_mutation_applied(conn, mutation_id):
                if leaf in ("/plan/log-meal", "/plan/update-meal", "/pantry/restock"):
                    wk = int(data.get("week_number") or 1)
                    _json_response(
                        self,
                        200,
                        {"deduplicated": True, "state": self._state_payload(today), "plan": self._plan_payload(wk, today)},
                    )
                else:
                    _json_response(self, 200, {"deduplicated": True, **self._state_payload(today)})
                return

            if leaf == "/water":
                amount_ml = int(data.get("amount_ml", 250))
                if not (1 <= amount_ml <= 5000):
                    raise ValueError("amount_ml_out_of_range")
                conn.execute(
                    """
                    INSERT INTO water_logs (
                        id, timestamp, date, amount_ml, beverage_type, source, photo_uri, vision_confidence, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"wat_{uuid.uuid4().hex[:10]}",
                        data.get("timestamp") or now,
                        today,
                        amount_ml,
                        data.get("beverage_type", "water"),
                        data.get("source", "quick_preset"),
                        data.get("photo_uri"),
                        data.get("vision_confidence"),
                        now,
                    ),
                )
            elif leaf in ("/food", "/labels/save"):
                if leaf == "/labels/save":
                    label = validate_label(data)
                    save_to_catalog = data.get("save_to_catalog", True)
                    log_meal = data.get("log_meal", "grams" in data)
                    if type(save_to_catalog) is not bool or type(log_meal) is not bool:
                        raise ValueError("invalid_label_action")
                    if not (save_to_catalog or log_meal):
                        raise ValueError("missing_label_action")
                    grams = _number(data.get("grams", label["default_pack_grams"]), "grams", 0.1, 5000)
                    meal_slot = data.get("meal_slot", "meal_2")
                    if meal_slot not in VALID_MEAL_SLOTS:
                        raise ValueError("invalid_meal_slot")
                    image = None
                    if "image_base64" in data or "ingredients_image_base64" in data:
                        image = validate_vision_request({
                            "mode": "label",
                            **{key: data[key] for key in LABEL_PHOTO_FIELDS if key in data},
                        })
                    source = data.get("source", "label_scan" if image else "custom")
                    if source not in ("label_scan", "custom"):
                        raise ValueError("invalid_label_source")
                    catalog_id = save_label_catalog(conn, label, source, data.get("food_id")) if save_to_catalog else None
                    photo_uri = None
                    if image and save_to_catalog:
                        for photo, mime in image["images"]:
                            uri = self._store_label_photo(photo, mime, label["name"], grams, today, now, "verified")
                            photo_uri = photo_uri or uri
                    if not log_meal:
                        record_mutation(conn, mutation_id)
                        conn.commit()
                        _json_response(self, 200, self._state_payload(today))
                        return
                    data = {
                        **label_food_payload(label, grams, source, catalog_id),
                        "meal_slot": meal_slot, "photo_uri": photo_uri,
                    }
                if "catalog_portions" in data:
                    if data.get("meal_slot", "meal_2") not in VALID_MEAL_SLOTS:
                        raise ValueError("invalid_meal_slot")
                    data.update(resolve_catalog_plate(conn, data["catalog_portions"]))
                items = data.get("items", [])
                if not isinstance(items, list):
                    raise ValueError("items_must_be_list")
                for it in items:
                    if not isinstance(it, dict):
                        raise TypeError("invalid_food_item")
                    _assert_food_allowed(it.get("name"), it.get("ingredients_text"))
                    if it.get("food_id"):
                        _assert_food_allowed(str(it["food_id"]).replace("_", " "))
                    for field in ("grams", "kcal", "sugar_g", "added_sugar_g", "sodium_mg", *MICRONUTRIENT_KEYS):
                        _opt_float(it.get(field), field)
                    nova_item = _opt_int(it.get("nova_group"), "nova_group", 1, 4)
                    if nova_item is not None:
                        it["nova_group"] = nova_item
                micros = data.get("micronutrients") or {}
                if not isinstance(micros, dict):
                    raise ValueError("micronutrients_must_be_object")
                if micros:
                    micros = {key: _number(value, key) for key, value in micros.items()}
                elif items:
                    micros = {key: round(sum(float(it.get(key) or 0) for it in items), 2) for key in MICRONUTRIENT_KEYS}
                for key in ("total_sugar_g", "total_added_sugar_g", "total_sodium_mg"):
                    _opt_float(data.get(key), key)
                nova_top = _opt_int(data.get("nova_group"), "nova_group", 1, 4)
                if nova_top is not None:
                    data["nova_group"] = nova_top
                enriched = enrich_food_payload_from_catalog(conn, data)
                food_id = f"food_{uuid.uuid4().hex[:10]}"
                conn.execute(
                    """
                    INSERT INTO food_logs (
                        id, timestamp, date, meal_slot, items_json,
                        total_kcal, total_protein_g, total_carbs_g, total_fat_g,
                        total_sfa_g, total_fiber_g, total_soluble_fiber_g, total_epa_dha_mg,
                        total_sugar_g, total_added_sugar_g, total_sodium_mg, nova_group, additives_json,
                        micronutrients_json, source, photo_uri, confirmed_by_user, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        food_id,
                        data.get("timestamp") or now,
                        today,
                        data.get("meal_slot", "meal_1"),
                        enriched["items_json"],
                        _number(data.get("total_kcal", 0), "total_kcal"),
                        _number(data.get("total_protein_g", 0), "total_protein_g"),
                        _number(data.get("total_carbs_g", 0), "total_carbs_g"),
                        _number(data.get("total_fat_g", 0), "total_fat_g"),
                        _number(data.get("total_sfa_g", 0), "total_sfa_g"),
                        _number(data.get("total_fiber_g", 0), "total_fiber_g"),
                        _number(data.get("total_soluble_fiber_g", 0), "total_soluble_fiber_g"),
                        _number(data.get("total_epa_dha_mg", 0), "total_epa_dha_mg"),
                        enriched["total_sugar_g"],
                        enriched["total_added_sugar_g"],
                        enriched["total_sodium_mg"],
                        enriched["nova_group"],
                        enriched["additives_json"],
                        json.dumps(micros),
                        data.get("source", "manual"),
                        data.get("photo_uri"),
                        1,
                        now,
                    ),
                )
                if "meal_photo" in data:
                    raw_photo = data["meal_photo"]
                    if not isinstance(raw_photo, dict):
                        raise TypeError("invalid_meal_photo")
                    photo, mime = validate_vision_request({"mode": "meal", **raw_photo})["images"][0]
                    if not looks_like_photo(photo, mime):
                        raise ValueError("Invalid meal photo")
                    conn.execute("INSERT INTO meal_photos VALUES (?, ?, ?)", (food_id, mime, photo))
                    conn.execute("UPDATE food_logs SET photo_uri = ? WHERE id = ?",
                                 (f"/apps/somatic/api/uploads/meals/{food_id}", food_id))
                deduct_pantry_for_items(conn, items, ref_id=food_id, idempotency_prefix=mutation_id)
            elif leaf == "/labels/upload":
                food_name = str(data.get("food_name") or "Custom Label").strip() or "Custom Label"
                _assert_food_allowed(food_name)
                upload_grams = float(data["grams"]) if data.get("grams") is not None else None
                if "ingredients_image_base64" in data or "ingredients_mime_type" in data:
                    images = validate_vision_request({
                        "mode": "label",
                        **{key: data[key] for key in LABEL_PHOTO_FIELDS if key in data},
                    })["images"]
                else:
                    mime_type = str(data.get("mime_type") or "image/jpeg")
                    raw_b64 = str(data.get("image_base64") or "").split(",", 1)[-1]
                    decoded = base64.b64decode(raw_b64, validate=True)
                    if len(decoded) > MAX_IMAGE_BYTES:
                        _json_response(self, 400, {"error": "image_exceeds_8mb"})
                        return
                    images = [(decoded, mime_type)]
                photo_uri = None
                for index, (photo, mime) in enumerate(images):
                    notes = "Ingredients photo" if index else data.get("notes")
                    uri = self._store_label_photo(photo, mime, food_name, upload_grams, today, now, "pending_review", notes)
                    photo_uri = photo_uri or uri
                if data.get("log_meal"):
                    conn.execute(
                        """
                        INSERT INTO food_logs (
                            id, timestamp, date, meal_slot, items_json,
                            total_kcal, total_protein_g, total_carbs_g, total_fat_g,
                            total_sfa_g, total_fiber_g, total_soluble_fiber_g, total_epa_dha_mg,
                            micronutrients_json, source, photo_uri, confirmed_by_user, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            f"food_{uuid.uuid4().hex[:10]}",
                            now,
                            today,
                            data.get("meal_slot", "snack"),
                            json.dumps([{"name": food_name, "grams": float(upload_grams or 0), "kcal": float(data.get("kcal") or 0)}]),
                            float(data.get("kcal") or 0),
                            float(data.get("protein_g") or 0),
                            float(data.get("carbs_g") or 0),
                            float(data.get("fat_g") or 0),
                            float(data.get("sfa_g") or 0),
                            0.0,
                            0.0,
                            0.0,
                            "{}",
                            "label_photo",
                            photo_uri,
                            1,
                            now,
                        ),
                    )
            elif leaf in ("/workout", "/strength/log"):
                _assert_no_hiit(data)
                if data.get("action") == "delete":
                    row_id = str(data.get("id") or "")
                    with db_lock:
                        _delete_workout_or_strength(conn, row_id)
                elif leaf == "/strength/log" or data.get("is_strength_log") or data.get("workout_day") or data.get("weight_kg") is not None:
                    workout_day = str(data.get("workout_day") or data.get("modality") or "day_1")
                    exercise_id = str(data.get("exercise_id") or "").strip()
                    if not exercise_id:
                        _json_response(self, 400, {"error": "exercise_id_required"})
                        return
                    exercise_name = str(data.get("exercise_name") or exercise_id)
                    set_details = data.get("set_details") or []
                    if not isinstance(set_details, list):
                        raise ValueError("set_details_must_be_list")
                    for detail in set_details:
                        if not isinstance(detail, dict):
                            raise TypeError("invalid_set_detail")
                        _opt_float(detail.get("reps"), "reps", 1, 1000)
                        _opt_float(detail.get("weight_kg"), "weight_kg", 0, 1000)
                        _opt_float(detail.get("rpe"), "rpe", 1, 10)
                    sets_completed = int(_number(data.get("sets_completed", len(set_details) or 3), "sets_completed", 1, 1000))
                    reps = int(_number(data.get("reps", 8), "reps", 1, 1000))
                    weight_kg = _number(data.get("weight_kg", 0), "weight_kg", 0, 1000)
                    rpe = _number(data.get("rpe", 7.5), "rpe", 1, 10)
                    dur = int(_number(data.get("duration_min", 6), "duration_min", 1, 1440))
                    met = _number(data.get("met_value", 5.2), "met_value", 1, 100)
                    _opt_float(data.get("met_minutes"), "met_minutes", 0, 144000)
                    met_min = round(dur * met, 1)
                    muscles = list(data.get("target_muscles") or EXERCISE_MUSCLES.get(exercise_id, ()))
                    entry_id = str(data.get("entry_id") or "").strip()
                    if entry_id:
                        existing_log = conn.execute(
                            "SELECT id, workout_id, exercise_id FROM strength_set_logs WHERE id = ?",
                            (entry_id,),
                        ).fetchone()
                        if existing_log is None:
                            _json_response(self, 404, {"error": "strength_log_not_found"})
                            return
                        if str(existing_log["exercise_id"]) != exercise_id:
                            _json_response(self, 400, {"error": "exercise_id_mismatch"})
                            return
                        conn.execute(
                            """
                            UPDATE strength_set_logs
                            SET exercise_name = ?, sets_completed = ?, reps = ?, weight_kg = ?,
                                rpe = ?, set_details_json = ?, notes = ?
                            WHERE id = ?
                            """,
                            (
                                exercise_name,
                                sets_completed,
                                reps,
                                weight_kg,
                                rpe,
                                json.dumps(set_details),
                                data.get("notes"),
                                entry_id,
                            ),
                        )
                        if existing_log["workout_id"]:
                            _recompute_workout_session(
                                conn,
                                existing_log["workout_id"],
                                {str(existing_log["exercise_id"]): (dur, met_min)},
                            )
                    else:
                        ex_entry = {
                            "id": exercise_id,
                            "name": exercise_name,
                            "sets": sets_completed,
                            "reps": reps,
                            "weight_kg": weight_kg,
                            "rpe": rpe,
                            "duration_min": dur,
                            "met_minutes": met_min,
                        }
                        existing_parent = conn.execute(
                            """
                            SELECT id
                            FROM workout_sessions
                            WHERE date = ? AND modality = ? AND exercise_id IS NOT NULL
                            ORDER BY created_at DESC LIMIT 1
                            """,
                            (today, workout_day),
                        ).fetchone()
                        if existing_parent is not None:
                            wrk_id = existing_parent["id"]
                        else:
                            wrk_id = f"wrk_{uuid.uuid4().hex[:10]}"
                            conn.execute(
                                """
                                INSERT INTO workout_sessions (
                                    id, date, modality, exercise_id, target_muscles_json,
                                    duration_min, met_value, met_minutes,
                                    steps, exercises_json, rpe, completed, created_at
                                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                """,
                                (
                                    wrk_id,
                                    today,
                                    workout_day,
                                    exercise_id,
                                    json.dumps(muscles),
                                    dur,
                                    met,
                                    met_min,
                                    None,
                                    json.dumps([ex_entry]),
                                    round(rpe),
                                    1,
                                    now,
                                ),
                            )
                        conn.execute(
                            """
                            INSERT INTO strength_set_logs (
                                id, workout_id, date, workout_day, exercise_id, exercise_name,
                                sets_completed, reps, weight_kg, rpe, set_details_json, notes, created_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                f"str_{uuid.uuid4().hex[:10]}",
                                wrk_id,
                                today,
                                workout_day,
                                exercise_id,
                                exercise_name,
                                sets_completed,
                                reps,
                                weight_kg,
                                rpe,
                                json.dumps(set_details),
                                data.get("notes"),
                                now,
                            ),
                        )
                        _recompute_workout_session(conn, wrk_id, {exercise_id: (dur, met_min)})
                else:
                    dur = int(_number(data.get("duration_min", 45), "duration_min", 1, 1440))
                    met = _number(data.get("met_value", 5.0), "met_value", 0.1, 100)
                    met_min = _number(data.get("met_minutes", round(dur * met, 1)), "met_minutes", 0, 144000)
                    conn.execute(
                        """
                        INSERT INTO workout_sessions (
                            id, date, modality, exercise_id, target_muscles_json,
                            duration_min, met_value, met_minutes,
                            steps, exercises_json, tva_sets_completed, tva_hold_seconds, rpe, completed, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            f"wrk_{uuid.uuid4().hex[:10]}",
                            today,
                            data.get("modality", "rt_a"),
                            data.get("exercise_id"),
                            json.dumps(data.get("target_muscles", [])),
                            dur,
                            met,
                            met_min,
                            _opt_float(data.get("steps"), "steps", 0, 1000000),
                            json.dumps(data.get("exercises", [])),
                            _opt_float(data.get("tva_sets_completed"), "tva_sets_completed", 0, 1000),
                            _opt_float(data.get("tva_hold_seconds"), "tva_hold_seconds", 0, 86400),
                            _opt_float(data.get("rpe"), "rpe", 1, 10),
                            1 if data.get("completed", True) else 0,
                            now,
                        ),
                    )
            elif leaf == "/habits":
                if "sleep_hours" in data and not (0.0 <= float(data["sleep_hours"]) <= 24.0):
                    raise ValueError("sleep_hours_out_of_range")
                if "steps_count" in data and int(data["steps_count"]) < 0:
                    raise ValueError("steps_count_out_of_range")
                cur = ensure_habit_row(conn, today)
                prev_work = bool(cur["commute_to_work"])
                prev_home = bool(cur["commute_to_home"])

                for key in (
                    "day_mode", "sleep_hours", "steps_count", "tva_vacuums_done",
                    "etre_168_adhered", "caffeine_before_1400", "kitchen_closed_1930",
                    "screens_off_2130", "epa_dha_2000mg", "morning_stretch_done",
                    "commute_to_work", "commute_to_home", "reading_20_pages",
                ):
                    if key in data:
                        val = data[key]
                        if key in (
                            "tva_vacuums_done", "etre_168_adhered", "caffeine_before_1400",
                            "kitchen_closed_1930", "screens_off_2130", "epa_dha_2000mg",
                            "morning_stretch_done", "commute_to_work", "commute_to_home",
                            "reading_20_pages",
                        ):
                            val = 1 if val else 0
                        cur[key] = val

                # Auto-adjust steps (+4,000 per 3.1km commute leg) if steps_count wasn't explicitly specified
                if "steps_count" not in data:
                    delta_legs = (int(cur["commute_to_work"]) - int(prev_work)) + (int(cur["commute_to_home"]) - int(prev_home))
                    if delta_legs != 0:
                        cur["steps_count"] = max(0, int(cur["steps_count"]) + delta_legs * 4000)

                if "stretch_steps" in data:
                    cur["stretch_steps"] = list(data["stretch_steps"])

                conn.execute(
                    """
                    INSERT INTO habit_logs (
                        date, day_mode, sleep_hours, steps_count, tva_vacuums_done,
                        etre_168_adhered, caffeine_before_1400, kitchen_closed_1930,
                        screens_off_2130, epa_dha_2000mg, morning_stretch_done,
                        stretch_steps_json, commute_to_work, commute_to_home,
                        reading_20_pages, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(date) DO UPDATE SET
                        day_mode=excluded.day_mode,
                        sleep_hours=excluded.sleep_hours,
                        steps_count=excluded.steps_count,
                        tva_vacuums_done=excluded.tva_vacuums_done,
                        etre_168_adhered=excluded.etre_168_adhered,
                        caffeine_before_1400=excluded.caffeine_before_1400,
                        kitchen_closed_1930=excluded.kitchen_closed_1930,
                        screens_off_2130=excluded.screens_off_2130,
                        epa_dha_2000mg=excluded.epa_dha_2000mg,
                        morning_stretch_done=excluded.morning_stretch_done,
                        stretch_steps_json=excluded.stretch_steps_json,
                        commute_to_work=excluded.commute_to_work,
                        commute_to_home=excluded.commute_to_home,
                        reading_20_pages=excluded.reading_20_pages,
                        updated_at=excluded.updated_at
                    """,
                    (
                        today,
                        cur["day_mode"],
                        float(cur["sleep_hours"]),
                        int(cur["steps_count"]),
                        int(cur["tva_vacuums_done"]),
                        int(cur["etre_168_adhered"]),
                        int(cur["caffeine_before_1400"]),
                        int(cur["kitchen_closed_1930"]),
                        int(cur["screens_off_2130"]),
                        int(cur["epa_dha_2000mg"]),
                        int(cur["morning_stretch_done"]),
                        json.dumps(cur.get("stretch_steps", [])),
                        int(cur["commute_to_work"]),
                        int(cur["commute_to_home"]),
                        int(cur.get("reading_20_pages", 0)),
                        now,
                    ),
                )
            elif leaf == "/measurements":
                profile = dict(conn.execute("SELECT height_cm FROM user_profile LIMIT 1").fetchone())
                height_cm = float(profile["height_cm"])
                waist_cm = _number(data.get("waist_cm"), "waist_cm", 1, 500)
                weight_kg = _number(data.get("weight_kg"), "weight_kg", 1, 1000)
                neck_cm = _opt_float(data.get("neck_cm"), "neck_cm", 1, 500) or 41.0
                if neck_cm >= waist_cm:
                    raise ValueError("invalid_measurement_range")
                navy = compute_navy_bf_pct(waist_cm, neck_cm, height_cm)
                conn.execute(
                    """
                    INSERT INTO body_measurements (
                        id, date, weight_kg, waist_cm, whtr, neck_cm, chest_cm, hip_cm,
                        navy_bf_pct, peritoneal_tension_score, belt_notch, is_fasted, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"meas_{uuid.uuid4().hex[:10]}",
                        today,
                        weight_kg,
                        waist_cm,
                        round(waist_cm / height_cm, 3),
                        neck_cm,
                        _opt_float(data.get("chest_cm"), "chest_cm", 1, 500),
                        _opt_float(data.get("hip_cm"), "hip_cm", 1, 500),
                        navy,
                        _opt_float(data.get("peritoneal_tension_score"), "peritoneal_tension_score", 1, 5),
                        _opt_float(data.get("belt_notch"), "belt_notch", 0, 100),
                        1 if data.get("is_fasted", True) else 0,
                        now,
                    ),
                )
            elif leaf == "/mood":
                mood = data.get("mood", "neutral")
                if not isinstance(mood, str) or mood not in VALID_MOODS:
                    raise ValueError("invalid_mood")
                tags = data.get("context_tags", [])
                if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
                    raise ValueError("invalid_context_tags")
                voice_filename = ""
                raw_voice = str(data.get("voice_base64") or "")
                if raw_voice:
                    if "," in raw_voice:
                        raw_voice = raw_voice.split(",", 1)[1]
                    decoded_voice = base64.b64decode(raw_voice, validate=True)
                    if len(decoded_voice) > 12 * 1024 * 1024:
                        _json_response(self, 400, {"error": "audio_exceeds_12mb"})
                        return
                    v_mime = str(data.get("voice_mime_type") or "audio/webm").lower()
                    v_ext = ".mp4" if ("mp4" in v_mime or "m4a" in v_mime) else ".ogg" if "ogg" in v_mime else ".wav" if "wav" in v_mime else ".webm"
                    VOICE_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
                    voice_filename = f"voice_{uuid.uuid4().hex[:10]}{v_ext}"
                    (VOICE_UPLOADS_DIR / voice_filename).write_bytes(decoded_voice)
                    self._written_files.append(VOICE_UPLOADS_DIR / voice_filename)

                conn.execute(
                    """
                    INSERT INTO mood_checkins (
                        id, timestamp, date, period, mood, context_tags_json,
                        note, guided_prompt, voice_filename, voice_duration_sec, transcript, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"mood_{uuid.uuid4().hex[:10]}",
                        data.get("timestamp") or now,
                        today,
                        data.get("period", "ad_hoc"),
                        mood,
                        json.dumps(tags),
                        data.get("note"),
                        data.get("guided_prompt"),
                        voice_filename or None,
                        _opt_float(data.get("voice_duration_sec"), "voice_duration_sec", 0, 86400),
                        data.get("transcript"),
                        now,
                    ),
                )
            elif leaf == "/food/delete":
                row_id = str(data.get("id") or "")
                if conn.execute("DELETE FROM food_logs WHERE id = ?", (row_id,)).rowcount:
                    restore_pantry_for_ref(conn, row_id)
            elif leaf == "/plan/log-meal":
                try:
                    res = log_planned_meal(conn, int(data["meal_entry_id"]), today, idempotency_key=mutation_id)
                    record_mutation(conn, mutation_id)
                    conn.commit()
                    wk = int(data.get("week_number") or 1)
                    _json_response(self, 200, {"state": self._state_payload(today), "plan": self._plan_payload(wk, today), **res})
                except (ValueError, KeyError, TypeError) as exc:
                    conn.rollback()
                    _json_response(self, 400, {"error": str(exc)})
                return
            elif leaf == "/plan/update-meal":
                try:
                    res = update_meal_plan_entry(
                        conn,
                        int(data["meal_entry_id"]),
                        data.get("items") or [],
                        title=data.get("title"),
                        apply_to_future_weeks=bool(data.get("apply_to_future_weeks", False)),
                    )
                    record_mutation(conn, mutation_id)
                    conn.commit()
                    wk = int(data.get("week_number") or 1)
                    _json_response(self, 200, {"state": self._state_payload(today), "plan": self._plan_payload(wk, today), **res})
                except (ValueError, KeyError, TypeError) as exc:
                    conn.rollback()
                    _json_response(self, 422, {"error": str(exc)})
                return
            elif leaf == "/pantry/restock":
                try:
                    res = batch_restock_pantry(
                        conn,
                        data.get("items") or [],
                        mode=str(data.get("mode") or "add"),
                        idempotency_key=mutation_id,
                    )
                    record_mutation(conn, mutation_id)
                    conn.commit()
                    wk = int(data.get("week_number") or 1)
                    _json_response(self, 200, {"state": self._state_payload(today), "plan": self._plan_payload(wk, today), **res})
                except (ValueError, KeyError, TypeError) as exc:
                    conn.rollback()
                    _json_response(self, 422, {"error": str(exc)})
                return
            elif leaf == "/water/delete":
                row_id = str(data.get("id") or "")
                conn.execute("DELETE FROM water_logs WHERE id = ?", (row_id,))
            elif leaf == "/workout/delete":
                row_id = str(data.get("id") or "")
                _delete_workout_or_strength(conn, row_id)
            elif leaf == "/mood/delete":
                row_id = str(data.get("id") or "")
                row = conn.execute("SELECT voice_filename FROM mood_checkins WHERE id = ?", (row_id,)).fetchone()
                if row and row["voice_filename"]:
                    v_path = VOICE_UPLOADS_DIR / Path(row["voice_filename"]).name
                    if v_path.is_file():
                        v_path.unlink(missing_ok=True)
                conn.execute("DELETE FROM mood_checkins WHERE id = ?", (row_id,))
            elif leaf == "/labs":
                alt_val = _opt_float(data.get("alt_u_l"), "alt_u_l", 0.0, 5000.0)
                tg_val = _opt_float(data.get("fasting_triglycerides_mg_dl"), "triglycerides", 0.0, 5000.0)
                g = _opt_float(data.get("fasting_glucose_mg_dl"), "glucose", 0.0, 1000.0)
                ins = _opt_float(data.get("fasting_insulin_uiu_ml"), "insulin", 0.0, 1000.0)
                hba1c_val = _opt_float(data.get("hba1c_pct"), "hba1c", 0.0, 25.0)
                homa: float | None
                if g is not None and ins is not None:
                    homa = round((g * ins) / 405.0, 2)
                else:
                    homa = _opt_float(data.get("homa_ir"), "homa_ir", 0.0, 500.0)
                conn.execute(
                    """
                    INSERT INTO clinical_labs (
                        id, date, phase, alt_u_l, fasting_triglycerides_mg_dl,
                        fasting_glucose_mg_dl, fasting_insulin_uiu_ml, homa_ir, hba1c_pct, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"lab_{uuid.uuid4().hex[:10]}",
                        today,
                        data.get("phase", "baseline"),
                        alt_val,
                        tg_val,
                        g,
                        ins,
                        homa,
                        hba1c_val,
                        now,
                    ),
                )
            elif leaf == "/profile":
                rejection = _apply_profile_update(conn, data)
                if rejection is not None:
                    conn.rollback()
                    _json_response(self, rejection[0], rejection[1])
                    return
            else:
                _json_response(self, 404, {"error": "not_found"})
                return

            record_mutation(conn, mutation_id)
            conn.commit()
            _json_response(self, 200, self._state_payload(today))

        def do_PATCH(self) -> None:
            parsed = urlparse(self.path)
            data, body = self._read_json()
            if not self._authorize("PATCH", self.path, body):
                _json_response(self, 401, {"error": "unauthorized_proxy_signature"})
                return
            if data is None:
                _json_response(self, 400, {"error": "invalid_json"})
                return
            if self._route_leaf(parsed.path) == "/profile":
                with db_lock:
                    try:
                        rejection = _apply_profile_update(conn, data)
                        if rejection is not None:
                            conn.rollback()
                            _json_response(self, rejection[0], rejection[1])
                            return
                        conn.commit()
                        payload = self._state_payload()
                    except Exception:  # noqa: BLE001
                        conn.rollback()
                        _json_response(self, 400, {"error": "invalid_request"})
                        return
                _json_response(self, 200, payload)
                return
            _json_response(self, 404, {"error": "not_found"})

    return SomaticHandler


def main() -> None:
    port = int(os.environ.get("PORT", "8791"))
    db_path = os.environ.get("SOMATIC_DB_PATH")
    conn = get_connection(db_path)
    init_db(conn)
    server = ThreadingHTTPServer(("127.0.0.1", port), create_handler(conn))
    print(f"SOMATIC backend listening on http://127.0.0.1:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
