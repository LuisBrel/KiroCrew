"""Kirocrew // SOMATIC Python HTTP + SQLite backend."""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import sys
import threading
import uuid
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

BACKEND_DIR = Path(__file__).resolve().parent
APP_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from db import (
    APP_LAUNCH_DATE,
    compute_navy_bf_pct,
    ensure_habit_row,
    fetch_history_summary,
    fetch_state,
    get_connection,
    init_db,
    is_mutation_applied,
    record_mutation,
    utc_now_iso,
)
from nutrition import EXERCISE_MUSCLES
from plan_engine import (
    batch_restock_pantry,
    compute_daily_intake_and_audit,
    compute_week_plan_and_shopping,
    deduct_pantry_for_items,
    enrich_food_payload_from_catalog,
    log_planned_meal,
    restore_pantry_for_ref,
    update_meal_plan_entry,
)
from proxy_auth import verify_proxy_request
from reminders_bridge import export_shopping_to_reminders, list_reminder_lists
from rules import BMR_HARD_FLOOR_KCAL, evaluate_diagnostics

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


def _json_response(handler: BaseHTTPRequestHandler, status: int, payload: dict) -> None:
    raw = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(raw)))
    handler.end_headers()
    handler.wfile.write(raw)


def _file_response(handler: BaseHTTPRequestHandler, path: Path) -> None:
    if not path.is_file():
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
    today_iso = date.today().isoformat()
    if req_date < APP_LAUNCH_DATE:
        return APP_LAUNCH_DATE
    if req_date > today_iso:
        return today_iso
    return req_date


def _delete_workout_or_strength(conn, row_id: str) -> None:
    """Delete either a whole workout_sessions row (wrk_*) or a single strength_set_logs row (str_*)."""
    if row_id.startswith("str_"):
        s_row = conn.execute(
            "SELECT workout_id, exercise_id FROM strength_set_logs WHERE id = ?",
            (row_id,),
        ).fetchone()
        conn.execute("DELETE FROM strength_set_logs WHERE id = ?", (row_id,))
        if s_row and s_row["workout_id"]:
            parent = conn.execute(
                "SELECT id, exercises_json, met_value FROM workout_sessions WHERE id = ?",
                (s_row["workout_id"],),
            ).fetchone()
            if parent:
                prev_exs = json.loads(parent["exercises_json"] or "[]")
                sibling = conn.execute(
                    """
                    SELECT exercise_id, exercise_name, sets_completed, reps, weight_kg, rpe
                    FROM strength_set_logs
                    WHERE workout_id = ? AND exercise_id = ?
                    ORDER BY created_at DESC LIMIT 1
                    """,
                    (parent["id"], s_row["exercise_id"]),
                ).fetchone()
                if sibling:
                    remaining_exs = []
                    for e in prev_exs:
                        if isinstance(e, dict) and e.get("id") == s_row["exercise_id"]:
                            remaining_exs.append({
                                **e,
                                "name": sibling["exercise_name"],
                                "sets": sibling["sets_completed"],
                                "reps": sibling["reps"],
                                "weight_kg": sibling["weight_kg"],
                                "rpe": sibling["rpe"],
                            })
                        else:
                            remaining_exs.append(e)
                else:
                    remaining_exs = [
                        e for e in prev_exs
                        if not (isinstance(e, dict) and e.get("id") == s_row["exercise_id"])
                    ]
                if not remaining_exs:
                    conn.execute("DELETE FROM workout_sessions WHERE id = ?", (parent["id"],))
                else:
                    new_dur = sum(int(e.get("duration_min") or 0) for e in remaining_exs)
                    new_met = round(sum(float(e.get("met_minutes") or 0.0) for e in remaining_exs), 1)
                    merged_muscles = list(
                        dict.fromkeys(m for e in remaining_exs for m in EXERCISE_MUSCLES.get(str(e.get("id") or ""), ()))
                    )
                    first_ex_id = str(remaining_exs[0].get("id") or "")
                    conn.execute(
                        """
                        UPDATE workout_sessions
                        SET exercise_id = ?, target_muscles_json = ?, duration_min = ?, met_minutes = ?, exercises_json = ?
                        WHERE id = ?
                        """,
                        (first_ex_id or None, json.dumps(merged_muscles), new_dur, new_met, json.dumps(remaining_exs), parent["id"]),
                    )
        return
    conn.execute("DELETE FROM strength_set_logs WHERE workout_id = ?", (row_id,))
    conn.execute("DELETE FROM workout_sessions WHERE id = ?", (row_id,))


def create_handler(conn):
    """Build a request handler bound to the given SQLite connection."""
    db_lock = threading.RLock()

    class SomaticHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A002
            pass

        def _authorize(self, method: str, target: str, body: bytes) -> bool:
            secret = os.environ.get("KIROCREW_PROXY_SECRET", "")
            if not secret:
                return True
            sig = self.headers.get("X-KiroCrew-Proxy", "") or self.headers.get("X-KiroCrew-Proxy-Signature", "")
            return verify_proxy_request(sig, method=method, target=target, body=body, secret=secret)

        def _read_json(self) -> tuple[dict, bytes] | tuple[None, bytes]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length > 20 * 1024 * 1024:
                return None, b""
            body = self.rfile.read(length) if length > 0 else b""
            if not body:
                return {}, body
            try:
                return json.loads(body.decode("utf-8")), body
            except json.JSONDecodeError:
                return None, body

        def _state_payload(self, target_date: str | None = None) -> dict:
            state = fetch_state(conn, target_date)
            state["diagnostics"] = evaluate_diagnostics(state)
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
                "reminders": list_reminder_lists(),
            }

        def _route_leaf(self, raw_path: str) -> str:
            for prefix in ("/apps/somatic/api", "/api/apps/somatic", "/api"):
                if raw_path.startswith(prefix):
                    return raw_path[len(prefix):] or "/"
            return raw_path

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/health":
                _json_response(self, 200, {"status": "ok", "app": "somatic"})
                return
            if not self._authorize("GET", self.path, b""):
                _json_response(self, 401, {"error": "unauthorized_proxy_signature"})
                return

            leaf = self._route_leaf(parsed.path)
            qs = parse_qs(parsed.query)
            if leaf == "/state":
                req_date = _clamp_req_date((qs.get("date") or [None])[0])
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
                req_date = _clamp_req_date((qs.get("date") or [None])[0])
                req_week_raw = (qs.get("week") or [None])[0]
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
                _json_response(self, 200, list_reminder_lists())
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
                _file_response(self, target)
                return
            if leaf.startswith("/assets/"):
                safe_name = Path(leaf[len("/assets/"):]).name
                _file_response(self, ASSETS_DIR / safe_name)
                return
            if leaf.startswith("/uploads/"):
                safe_name = Path(leaf[len("/uploads/"):]).name
                _file_response(self, UPLOADS_DIR / safe_name)
                return
            if leaf.startswith("/voice/"):
                safe_name = Path(leaf[len("/voice/"):]).name
                _file_response(self, VOICE_UPLOADS_DIR / safe_name)
                return
            _json_response(self, 404, {"error": "not_found"})

        def do_POST(self) -> None:  # noqa: N802
            with db_lock:
                try:
                    self._do_post_inner()
                except Exception:
                    conn.rollback()
                    raise

        def _do_post_inner(self) -> None:
            parsed = urlparse(self.path)
            data, body = self._read_json()
            if not self._authorize("POST", self.path, body):
                _json_response(self, 401, {"error": "unauthorized_proxy_signature"})
                return
            if data is None:
                _json_response(self, 400, {"error": "invalid_json_or_too_large"})
                return

            today = data.get("date") or date.today().isoformat()
            mutation_id = data.get("mutation_id")
            now = utc_now_iso()
            leaf = self._route_leaf(parsed.path)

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
                        int(data.get("amount_ml", 250)),
                        data.get("beverage_type", "water"),
                        data.get("source", "quick_preset"),
                        data.get("photo_uri"),
                        data.get("vision_confidence"),
                        now,
                    ),
                )
            elif leaf == "/food":
                items = data.get("items", [])
                micros = data.get("micronutrients") or {}
                if not micros and items:
                    from nutrition import MICRONUTRIENT_KEYS
                    micros = {
                        k: round(sum(float(it.get(k, 0) or 0) for it in items if isinstance(it, dict)), 2)
                        for k in MICRONUTRIENT_KEYS
                    }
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
                        json.dumps(items),
                        float(data.get("total_kcal", 0)),
                        float(data.get("total_protein_g", 0)),
                        float(data.get("total_carbs_g", 0)),
                        float(data.get("total_fat_g", 0)),
                        float(data.get("total_sfa_g", 0)),
                        float(data.get("total_fiber_g", 0)),
                        float(data.get("total_soluble_fiber_g", 0)),
                        float(data.get("total_epa_dha_mg", 0)),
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
                deduct_pantry_for_items(conn, items, ref_id=food_id, idempotency_prefix=mutation_id)
            elif leaf == "/labels/upload":
                food_name = str(data.get("food_name") or "Custom Label").strip() or "Custom Label"
                grams = data.get("grams")
                mime_type = str(data.get("mime_type") or "image/jpeg")
                ext = ".png" if "png" in mime_type else ".webp" if "webp" in mime_type else ".jpg"
                raw_b64 = str(data.get("image_base64") or "")
                if "," in raw_b64:
                    raw_b64 = raw_b64.split(",", 1)[1]
                UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
                lbl_id = f"lbl_{uuid.uuid4().hex[:10]}"
                filename = f"{lbl_id}{ext}"
                if raw_b64:
                    decoded = base64.b64decode(raw_b64)
                    if len(decoded) > 8 * 1024 * 1024:
                        _json_response(self, 400, {"error": "image_exceeds_8mb"})
                        return
                    (UPLOADS_DIR / filename).write_bytes(decoded)
                conn.execute(
                    """
                    INSERT INTO pending_label_photos (
                        id, date, food_name, grams, filename, mime_type, status, notes, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        lbl_id,
                        today,
                        food_name,
                        float(grams) if grams is not None else None,
                        filename if raw_b64 else "",
                        mime_type,
                        "pending_review",
                        data.get("notes"),
                        now,
                    ),
                )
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
                            json.dumps([{"name": food_name, "grams": float(grams or 0), "kcal": float(data.get("kcal") or 0)}]),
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
                            f"/apps/somatic/api/uploads/{filename}" if raw_b64 else None,
                            1,
                            now,
                        ),
                    )
            elif leaf in ("/workout", "/strength/log"):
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
                    sets_completed = max(1, int(data.get("sets_completed") or len(set_details) or 3))
                    reps = max(1, int(data.get("reps") or 8))
                    weight_kg = max(0.0, float(data.get("weight_kg") or 0.0))
                    rpe = max(1.0, min(10.0, float(data.get("rpe") or 7.5)))
                    dur = max(1, int(data.get("duration_min") or 6))
                    met = max(1.0, float(data.get("met_value") or 5.2))
                    met_min = round(dur * met, 1)
                    muscles = list(data.get("target_muscles") or EXERCISE_MUSCLES.get(exercise_id, ()))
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
                        SELECT id, target_muscles_json, duration_min, met_minutes, exercises_json
                        FROM workout_sessions
                        WHERE date = ? AND modality = ? AND exercise_id IS NOT NULL
                        ORDER BY created_at DESC LIMIT 1
                        """,
                        (today, workout_day),
                    ).fetchone()
                    if existing_parent is not None:
                        wrk_id = existing_parent["id"]
                        prev_muscles = json.loads(existing_parent["target_muscles_json"] or "[]")
                        merged_muscles = list(dict.fromkeys([*prev_muscles, *muscles]))
                        prev_exs = json.loads(existing_parent["exercises_json"] or "[]")
                        merged_exs = [e for e in prev_exs if not (isinstance(e, dict) and e.get("id") == exercise_id)]
                        merged_exs.append(ex_entry)
                        new_dur = sum(int(e.get("duration_min") or 0) for e in merged_exs) or dur
                        new_met_min = round(sum(float(e.get("met_minutes") or 0.0) for e in merged_exs) or met_min, 1)
                        conn.execute(
                            """
                            UPDATE workout_sessions
                            SET target_muscles_json = ?, duration_min = ?, met_minutes = ?,
                                exercises_json = ?, rpe = ?
                            WHERE id = ?
                            """,
                            (
                                json.dumps(merged_muscles),
                                new_dur,
                                new_met_min,
                                json.dumps(merged_exs),
                                int(round(rpe)),
                                wrk_id,
                            ),
                        )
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
                                int(round(rpe)),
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
                            f"str_{uuid.uuid4().hex[:10]}" ,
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
                else:
                    dur = int(data.get("duration_min", 45))
                    met = float(data.get("met_value", 5.0))
                    met_min = float(data.get("met_minutes", round(dur * met, 1)))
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
                            data.get("steps"),
                            json.dumps(data.get("exercises", [])),
                            data.get("tva_sets_completed"),
                            data.get("tva_hold_seconds"),
                            data.get("rpe"),
                            1 if data.get("completed", True) else 0,
                            now,
                        ),
                    )
            elif leaf == "/habits":
                cur = ensure_habit_row(conn, today)
                prev_work = bool(cur["commute_to_work"])
                prev_home = bool(cur["commute_to_home"])

                for key in (
                    "day_mode", "sleep_hours", "steps_count", "tva_vacuums_done",
                    "etre_168_adhered", "caffeine_before_1400", "kitchen_closed_1930",
                    "screens_off_2130", "epa_dha_2000mg", "morning_stretch_done",
                    "commute_to_work", "commute_to_home",
                ):
                    if key in data:
                        val = data[key]
                        if key in (
                            "tva_vacuums_done", "etre_168_adhered", "caffeine_before_1400",
                            "kitchen_closed_1930", "screens_off_2130", "epa_dha_2000mg",
                            "morning_stretch_done", "commute_to_work", "commute_to_home",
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
                        stretch_steps_json, commute_to_work, commute_to_home, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                        now,
                    ),
                )
            elif leaf == "/measurements":
                try:
                    profile = dict(conn.execute("SELECT height_cm FROM user_profile LIMIT 1").fetchone())
                    height_cm = float(profile["height_cm"])
                    waist_cm = float(data["waist_cm"])
                    weight_kg = float(data["weight_kg"])
                    neck_cm = float(data.get("neck_cm") or 41.0)
                except (KeyError, TypeError, ValueError):
                    _json_response(self, 400, {"error": "invalid_measurement_payload"})
                    return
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
                        data.get("chest_cm"),
                        data.get("hip_cm"),
                        navy,
                        data.get("peritoneal_tension_score"),
                        data.get("belt_notch"),
                        1 if data.get("is_fasted", True) else 0,
                        now,
                    ),
                )
            elif leaf == "/mood":
                voice_filename = ""
                raw_voice = str(data.get("voice_base64") or "")
                if raw_voice:
                    if "," in raw_voice:
                        raw_voice = raw_voice.split(",", 1)[1]
                    decoded_voice = base64.b64decode(raw_voice)
                    if len(decoded_voice) > 12 * 1024 * 1024:
                        _json_response(self, 400, {"error": "audio_exceeds_12mb"})
                        return
                    v_mime = str(data.get("voice_mime_type") or "audio/webm").lower()
                    v_ext = ".mp4" if ("mp4" in v_mime or "m4a" in v_mime) else ".ogg" if "ogg" in v_mime else ".wav" if "wav" in v_mime else ".webm"
                    VOICE_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
                    voice_filename = f"voice_{uuid.uuid4().hex[:10]}{v_ext}"
                    (VOICE_UPLOADS_DIR / voice_filename).write_bytes(decoded_voice)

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
                        data.get("mood", "neutral"),
                        json.dumps(data.get("context_tags", [])),
                        data.get("note"),
                        data.get("guided_prompt"),
                        voice_filename or None,
                        float(data["voice_duration_sec"]) if data.get("voice_duration_sec") is not None else None,
                        data.get("transcript"),
                        now,
                    ),
                )
            elif leaf == "/food/delete":
                row_id = str(data.get("id") or "")
                restore_pantry_for_ref(conn, row_id)
                conn.execute("DELETE FROM food_logs WHERE id = ?", (row_id,))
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
            elif leaf == "/shopping/export-reminders":
                wk = int(data.get("week_number") or 1)
                list_name = str(data.get("list_name") or "Family Shopping")
                plan_data = self._plan_payload(wk, today)
                lines = data.get("lines") or [it["reminder_text"] for it in plan_data["shopping_list"]["items"]]
                res = export_shopping_to_reminders(list_name, lines)
                _json_response(self, 200, res)
                return
            elif leaf == "/water/delete":
                row_id = str(data.get("id") or "")
                conn.execute("DELETE FROM water_logs WHERE id = ?", (row_id,))
            elif leaf == "/workout/delete":
                row_id = str(data.get("id") or "")
                with db_lock:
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
                g = data.get("fasting_glucose_mg_dl")
                ins = data.get("fasting_insulin_uiu_ml")
                homa = round((float(g) * float(ins)) / 405.0, 2) if (g is not None and ins is not None) else data.get("homa_ir")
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
                        data.get("alt_u_l"),
                        data.get("fasting_triglycerides_mg_dl"),
                        g,
                        ins,
                        homa,
                        data.get("hba1c_pct"),
                        now,
                    ),
                )
            elif leaf == "/profile":
                if "bmr_floor_kcal" in data and int(data["bmr_floor_kcal"]) < BMR_HARD_FLOOR_KCAL:
                    _json_response(self, 400, {"error": "bmr_floor_violation", "min_kcal": BMR_HARD_FLOOR_KCAL})
                    return
                if "protocol_week" in data:
                    conn.execute(
                        "UPDATE user_profile SET protocol_week = ?, updated_at = ? WHERE id = 'primary'",
                        (max(1, min(24, int(data["protocol_week"]))), utc_now_iso()),
                    )
            else:
                _json_response(self, 404, {"error": "not_found"})
                return

            record_mutation(conn, mutation_id)
            conn.commit()
            _json_response(self, 200, self._state_payload(today))

        def do_PATCH(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            data, body = self._read_json()
            if not self._authorize("PATCH", self.path, body):
                _json_response(self, 401, {"error": "unauthorized_proxy_signature"})
                return
            if data is None:
                _json_response(self, 400, {"error": "invalid_json"})
                return
            if self._route_leaf(parsed.path) == "/profile":
                if "bmr_floor_kcal" in data and int(data["bmr_floor_kcal"]) < BMR_HARD_FLOOR_KCAL:
                    _json_response(self, 400, {"error": "bmr_floor_violation", "min_kcal": BMR_HARD_FLOOR_KCAL})
                    return
                with db_lock:
                    if "protocol_week" in data:
                        conn.execute(
                            "UPDATE user_profile SET protocol_week = ?, updated_at = ? WHERE id = 'primary'",
                            (max(1, min(24, int(data["protocol_week"]))), utc_now_iso()),
                        )
                        conn.commit()
                    payload = self._state_payload()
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
