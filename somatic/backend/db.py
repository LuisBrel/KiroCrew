"""SQLite persistence and baseline seeding for Kirocrew // SOMATIC."""

from __future__ import annotations

import json
import math
import sqlite3
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

APP_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
DEFAULT_DB_PATH = APP_ROOT / "data" / "somatic.db"
APP_LAUNCH_DATE = "2026-11-22"
MADRID_TZ = ZoneInfo("Europe/Madrid")


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def madrid_today_iso() -> str:
    """Return the current calendar date used by the app."""
    return datetime.now(MADRID_TZ).date().isoformat()


def compute_navy_bf_pct(waist_cm: float, neck_cm: float, height_cm: float) -> float:
    """Compute US Navy male body fat percentage."""
    diff = max(waist_cm - neck_cm, 1.0)
    denom = 1.0324 - 0.19077 * math.log10(diff) + 0.15456 * math.log10(height_cm)
    bf = (495.0 / denom) - 450.0
    return round(max(4.0, min(55.0, bf)), 1)


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Open SQLite connection with row_factory and initialize schema if needed."""
    path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db(conn: sqlite3.Connection, today_str: str | None = None) -> None:
    """Create tables, migrate missing columns safely, and seed baseline if empty."""
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    # Safe column migrations for existing databases
    food_cols = {r[1] for r in conn.execute("PRAGMA table_info(food_logs)").fetchall()}
    if "micronutrients_json" not in food_cols:
        conn.execute("ALTER TABLE food_logs ADD COLUMN micronutrients_json TEXT NOT NULL DEFAULT '{}'")
    if "total_sugar_g" not in food_cols:
        conn.execute("ALTER TABLE food_logs ADD COLUMN total_sugar_g REAL NOT NULL DEFAULT 0")
    if "total_added_sugar_g" not in food_cols:
        conn.execute("ALTER TABLE food_logs ADD COLUMN total_added_sugar_g REAL NOT NULL DEFAULT 0")
    if "total_sodium_mg" not in food_cols:
        conn.execute("ALTER TABLE food_logs ADD COLUMN total_sodium_mg REAL NOT NULL DEFAULT 0")
    if "nova_group" not in food_cols:
        conn.execute("ALTER TABLE food_logs ADD COLUMN nova_group INTEGER NOT NULL DEFAULT 1")
    if "additives_json" not in food_cols:
        conn.execute("ALTER TABLE food_logs ADD COLUMN additives_json TEXT NOT NULL DEFAULT '[]'")
    if "meal_entry_id" not in food_cols:
        conn.execute("ALTER TABLE food_logs ADD COLUMN meal_entry_id INTEGER")
    catalog_cols = {r[1] for r in conn.execute("PRAGMA table_info(food_catalog)")}
    if "source" not in catalog_cols:
        conn.execute("ALTER TABLE food_catalog ADD COLUMN source TEXT NOT NULL DEFAULT 'catalog'")
    if "nova_verified" not in catalog_cols:
        conn.execute("ALTER TABLE food_catalog ADD COLUMN nova_verified INTEGER NOT NULL DEFAULT 1")
    if "label_override" not in catalog_cols:
        conn.execute("ALTER TABLE food_catalog ADD COLUMN label_override INTEGER NOT NULL DEFAULT 0")
    wrk_cols = {r[1] for r in conn.execute("PRAGMA table_info(workout_sessions)").fetchall()}
    if "exercise_id" not in wrk_cols:
        conn.execute("ALTER TABLE workout_sessions ADD COLUMN exercise_id TEXT")
    if "target_muscles_json" not in wrk_cols:
        conn.execute("ALTER TABLE workout_sessions ADD COLUMN target_muscles_json TEXT")
    hab_cols = {r[1] for r in conn.execute("PRAGMA table_info(habit_logs)").fetchall()}
    if "morning_stretch_done" not in hab_cols:
        conn.execute("ALTER TABLE habit_logs ADD COLUMN morning_stretch_done INTEGER NOT NULL DEFAULT 0")
    if "stretch_steps_json" not in hab_cols:
        conn.execute("ALTER TABLE habit_logs ADD COLUMN stretch_steps_json TEXT NOT NULL DEFAULT '[]'")
    if "commute_to_work" not in hab_cols:
        conn.execute("ALTER TABLE habit_logs ADD COLUMN commute_to_work INTEGER NOT NULL DEFAULT 0")
    if "commute_to_home" not in hab_cols:
        conn.execute("ALTER TABLE habit_logs ADD COLUMN commute_to_home INTEGER NOT NULL DEFAULT 0")
    if "reading_20_pages" not in hab_cols:
        conn.execute("ALTER TABLE habit_logs ADD COLUMN reading_20_pages INTEGER NOT NULL DEFAULT 0")
    mood_cols = {r[1] for r in conn.execute("PRAGMA table_info(mood_checkins)").fetchall()}
    if "guided_prompt" not in mood_cols:
        conn.execute("ALTER TABLE mood_checkins ADD COLUMN guided_prompt TEXT")
    if "voice_filename" not in mood_cols:
        conn.execute("ALTER TABLE mood_checkins ADD COLUMN voice_filename TEXT")
    if "voice_duration_sec" not in mood_cols:
        conn.execute("ALTER TABLE mood_checkins ADD COLUMN voice_duration_sec REAL")
    if "transcript" not in mood_cols:
        conn.execute("ALTER TABLE mood_checkins ADD COLUMN transcript TEXT")

    now = utc_now_iso()
    today = today_str or madrid_today_iso()

    row = conn.execute("SELECT id FROM user_profile LIMIT 1").fetchone()
    if row is None:
        conn.execute(
            """
            INSERT INTO user_profile (
                id, age, sex, height_cm, baseline_weight_kg,
                target_weight_min_kg, target_weight_max_kg,
                baseline_waist_cm, clinical_waist_threshold_cm, goal_waist_cm,
                bmr_floor_kcal, eating_window_start, eating_window_end,
                caffeine_cutoff, screen_off_time, sleep_target_start,
                sleep_target_end, diet_start_date, protocol_week, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "primary",
                27,
                "male",
                192.0,
                104.0,
                88.0,
                92.0,
                101.0,
                96.0,
                88.0,
                2110,
                "11:30",
                "19:30",
                "14:00",
                "21:30",
                "23:00",
                "07:00",
                today,
                1,
                now,
            ),
        )

    meas = conn.execute("SELECT id FROM body_measurements LIMIT 1").fetchone()
    if meas is None:
        navy = compute_navy_bf_pct(101.0, 41.0, 192.0)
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
                104.0,
                101.0,
                round(101.0 / 192.0, 3),
                41.0,
                110.0,
                106.0,
                navy,
                4,
                3,
                1,
                now,
            ),
        )

    habit = conn.execute("SELECT date FROM habit_logs WHERE date = ?", (today,)).fetchone()
    if habit is None:
        weekday = date.fromisoformat(today).weekday()  # 0=Mon .. 6=Sun
        day_mode = "training" if weekday in (0, 2, 4) else "rest"
        conn.execute(
            """
            INSERT INTO habit_logs (
                date, day_mode, sleep_hours, steps_count, tva_vacuums_done,
                etre_168_adhered, caffeine_before_1400, kitchen_closed_1930,
                screens_off_2130, epa_dha_2000mg, morning_stretch_done,
                stretch_steps_json, commute_to_work, commute_to_home, reading_20_pages, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (today, day_mode, 7.5, 0, 0, 0, 1, 0, 0, 0, 0, "[]", 0, 0, 0, now),
        )
    conn.commit()
    from plan_engine import seed_plan_defaults

    seed_plan_defaults(conn)


def ensure_habit_row(conn: sqlite3.Connection, target_date: str) -> dict:
    """Return habit row for target_date, creating an empty row if absent."""
    row = conn.execute("SELECT * FROM habit_logs WHERE date = ?", (target_date,)).fetchone()
    if row is None:
        weekday = date.fromisoformat(target_date).weekday()
        day_mode = "training" if weekday in (0, 2, 4) else "rest"
        now = utc_now_iso()
        conn.execute(
            """
            INSERT INTO habit_logs (
                date, day_mode, sleep_hours, steps_count, tva_vacuums_done,
                etre_168_adhered, caffeine_before_1400, kitchen_closed_1930,
                screens_off_2130, epa_dha_2000mg, morning_stretch_done,
                stretch_steps_json, commute_to_work, commute_to_home, reading_20_pages, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (target_date, day_mode, 7.5, 0, 0, 0, 1, 0, 0, 0, 0, "[]", 0, 0, 0, now),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM habit_logs WHERE date = ?", (target_date,)).fetchone()
    res = dict(row)
    res["stretch_steps"] = json.loads(res.pop("stretch_steps_json", "[]") or "[]")
    return res


def is_mutation_applied(conn: sqlite3.Connection, mutation_id: str | None) -> bool:
    """Return True if mutation_id has already been committed."""
    if not mutation_id:
        return False
    existing = conn.execute(
        "SELECT mutation_id FROM sync_applied_mutations WHERE mutation_id = ?",
        (mutation_id,),
    ).fetchone()
    return existing is not None


def record_mutation(conn: sqlite3.Connection, mutation_id: str | None) -> None:
    """Record mutation_id immediately before commit."""
    if not mutation_id:
        return
    conn.execute(
        "INSERT OR IGNORE INTO sync_applied_mutations (mutation_id, applied_at) VALUES (?, ?)",
        (mutation_id, utc_now_iso()),
    )


def check_and_record_mutation(conn: sqlite3.Connection, mutation_id: str | None) -> bool:
    """Return True if mutation_id is new (and record it), False if already applied."""
    if not mutation_id:
        return True
    if is_mutation_applied(conn, mutation_id):
        return False
    record_mutation(conn, mutation_id)
    return True


def fetch_state(conn: sqlite3.Connection, target_date: str | None = None) -> dict:
    """Fetch complete dashboard state for any target_date + rolling 14-day history anchored on it."""
    real_today = madrid_today_iso()
    today = target_date or real_today
    if today == real_today:
        ensure_habit_row(conn, today)
    profile = dict(conn.execute("SELECT * FROM user_profile LIMIT 1").fetchone())

    measurements = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM body_measurements WHERE date <= ? ORDER BY date DESC, created_at DESC LIMIT 30",
            (today,),
        ).fetchall()
    ]
    water_today = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM water_logs WHERE date = ? ORDER BY timestamp DESC", (today,)
        ).fetchall()
    ]
    water_14d = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM water_logs WHERE date >= date(?, '-13 days') AND date <= ? ORDER BY timestamp DESC",
            (today, today),
        ).fetchall()
    ]
    food_today = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM food_logs WHERE date = ? ORDER BY timestamp DESC", (today,)
        ).fetchall()
    ]
    for f in food_today:
        f["items"] = json.loads(f.pop("items_json", "[]"))
        f["micronutrients"] = json.loads(f.pop("micronutrients_json", "{}") or "{}")

    food_14d = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM food_logs WHERE date >= date(?, '-13 days') AND date <= ? ORDER BY timestamp DESC",
            (today, today),
        ).fetchall()
    ]
    for f in food_14d:
        f["items"] = json.loads(f.pop("items_json", "[]"))
        f["micronutrients"] = json.loads(f.pop("micronutrients_json", "{}") or "{}")

    workouts_14d = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM workout_sessions WHERE date >= date(?, '-13 days') AND date <= ? ORDER BY date DESC, created_at DESC",
            (today, today),
        ).fetchall()
    ]
    for w in workouts_14d:
        w["exercises"] = json.loads(w.pop("exercises_json", "null") or "[]")
        w["target_muscles"] = json.loads(w.pop("target_muscles_json", "null") or "[]")

    habits_14d = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM habit_logs WHERE date >= date(?, '-13 days') AND date <= ? ORDER BY date DESC",
            (today, today),
        ).fetchall()
    ]
    for h in habits_14d:
        h["stretch_steps"] = json.loads(h.pop("stretch_steps_json", "[]") or "[]")

    moods_14d = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM mood_checkins WHERE date >= date(?, '-13 days') AND date <= ? ORDER BY timestamp DESC",
            (today, today),
        ).fetchall()
    ]
    for m in moods_14d:
        m["context_tags"] = json.loads(m.pop("context_tags_json", "[]"))

    moods_all = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM mood_checkins WHERE date >= ? AND date <= ? ORDER BY timestamp DESC LIMIT 40",
            (APP_LAUNCH_DATE, today),
        ).fetchall()
    ]
    for m in moods_all:
        m["context_tags"] = json.loads(m.pop("context_tags_json", "[]"))

    labs = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM clinical_labs WHERE date <= ? ORDER BY date ASC, created_at ASC", (today,)
        ).fetchall()
    ]
    pending_labels = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM pending_label_photos ORDER BY created_at DESC LIMIT 30"
        ).fetchall()
    ]

    from plan_engine import custom_catalog_entries, fetch_food_catalog

    catalog = fetch_food_catalog(conn)

    return {
        "today": today,
        "food_catalog": catalog,
        "custom_foods": custom_catalog_entries(catalog),
        "profile": profile,
        "measurements": measurements,
        "water_today": water_today,
        "water_14d": water_14d,
        "food_today": food_today,
        "food_14d": food_14d,
        "workouts_14d": workouts_14d,
        "habits_14d": habits_14d,
        "moods_14d": moods_14d,
        "moods_all": moods_all,
        "mood_analytics": compute_mood_analytics(conn, min_date=APP_LAUNCH_DATE, max_date=today),
        "strength_progress": fetch_strength_progress(conn, today),
        "labs": labs,
        "pending_labels": pending_labels,
    }


def fetch_strength_progress(conn: sqlite3.Connection, target_date: str) -> dict:
    """Summarize last logged session per exercise, PRs, and goal progress (100 kg Bench, 25 kg DB Curl)."""
    rows = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM strength_set_logs WHERE date <= ? ORDER BY date DESC, created_at DESC",
            (target_date,),
        ).fetchall()
    ]
    last_by_exercise: dict[str, dict] = {}
    prev_by_exercise: dict[str, dict] = {}
    pr_by_exercise: dict[str, dict] = {}
    today_logs: list[dict] = []
    today_logged_ids: set[str] = set()

    for r in rows:
        entry = {
            "id": r["id"],
            "workout_id": r["workout_id"],
            "date": r["date"],
            "created_at": r.get("created_at"),
            "workout_day": r["workout_day"],
            "exercise_id": r["exercise_id"],
            "exercise_name": r["exercise_name"],
            "sets_completed": int(r["sets_completed"]),
            "reps": int(r["reps"]),
            "weight_kg": float(r["weight_kg"]),
            "rpe": float(r["rpe"]),
            "set_details": json.loads(r.get("set_details_json") or "[]"),
            "notes": r.get("notes"),
        }
        ex_id = r["exercise_id"]
        if ex_id not in last_by_exercise:
            last_by_exercise[ex_id] = entry
        if r["date"] < target_date and ex_id not in prev_by_exercise:
            prev_by_exercise[ex_id] = entry

        w = float(r["weight_kg"])
        reps = int(r["reps"])
        est_1rm = round(w * (1.0 + reps / 30.0), 1)
        prev_pr = pr_by_exercise.get(ex_id)
        if prev_pr is None or w > prev_pr["max_weight_kg"] or (w == prev_pr["max_weight_kg"] and reps > prev_pr["best_reps_at_max"]):
            pr_by_exercise[ex_id] = {
                "max_weight_kg": w,
                "best_reps_at_max": reps,
                "est_1rm_kg": est_1rm,
                "date": r["date"],
            }
        elif est_1rm > prev_pr["est_1rm_kg"]:
            prev_pr["est_1rm_kg"] = est_1rm

        if r["date"] == target_date:
            today_logs.append(entry)
            today_logged_ids.add(ex_id)

    bench_curr = max(42.0, float(pr_by_exercise.get("bench_press", {}).get("max_weight_kg", 0.0)))
    curl_curr = max(10.0, float(pr_by_exercise.get("db_bicep_curl", {}).get("max_weight_kg", 0.0)))

    return {
        "last_by_exercise": last_by_exercise,
        "prev_by_exercise": prev_by_exercise,
        "pr_by_exercise": pr_by_exercise,
        "today_logs": today_logs,
        "today_logged_ids": sorted(today_logged_ids),
        "goals": {
            "bench_press": {
                "start_kg": 42.0,
                "home_cap_kg": 50.0,
                "target_kg": 100.0,
                "current_kg": round(bench_curr, 1),
                "pct": round(max(0.0, min(100.0, ((bench_curr - 42.0) / 58.0) * 100.0)), 1),
                "absolute_pct": round(min(100.0, (bench_curr / 100.0) * 100.0), 1),
                "home_cap_reached": bench_curr >= 50.0,
            },
            "db_bicep_curl": {
                "start_kg": 10.0,
                "target_kg": 25.0,
                "current_kg": round(curl_curr, 1),
                "pct": round(max(0.0, min(100.0, ((curl_curr - 10.0) / 15.0) * 100.0)), 1),
                "absolute_pct": round(min(100.0, (curl_curr / 25.0) * 100.0), 1),
            },
        },
    }


POSITIVE_MOODS = {"focused_energized", "locked_in", "happy_grateful", "good", "motivated"}
NEUTRAL_MOODS = {"neutral", "tired_drained", "restless"}
CHALLENGING_MOODS = {
    "stressed", "frustrated_angry", "low_self_esteem",
    "overwhelmed", "sad_hurt", "horrible", "depressed",
}

VALID_MOODS = POSITIVE_MOODS | NEUTRAL_MOODS | CHALLENGING_MOODS


def compute_mood_analytics(conn: sqlite3.Connection, min_date: str = APP_LAUNCH_DATE, max_date: str | None = None) -> dict:
    """Aggregate emotional valence, triggers, voice notes, and physiology correlations."""
    rows = conn.execute(
        """
        SELECT m.mood, m.context_tags_json, m.voice_filename, m.date,
               h.sleep_hours, h.steps_count,
               COALESCE((SELECT SUM(w.amount_ml) FROM water_logs w WHERE w.date = m.date), 0) AS water_ml,
               COALESCE((SELECT COUNT(*) FROM workout_sessions ws WHERE ws.date = m.date AND ws.completed = 1), 0) AS workouts_cnt
        FROM mood_checkins m
        LEFT JOIN habit_logs h ON h.date = m.date
        WHERE m.date >= ? AND m.date <= ?
        ORDER BY m.timestamp DESC
        """,
        (min_date, max_date or "9999-12-31"),
    ).fetchall()

    total = len(rows)
    if total == 0:
        return {
            "total_checkins": 0,
            "voice_notes_count": 0,
            "valence_summary": {"positive_pct": 0, "neutral_pct": 0, "challenging_pct": 0},
            "mood_distribution": [],
            "top_triggers": [],
            "physio_correlations": {
                "avg_sleep_positive": None,
                "avg_sleep_challenging": None,
                "avg_steps_positive": None,
                "avg_steps_challenging": None,
                "avg_water_positive_l": None,
                "avg_water_challenging_l": None,
                "workout_day_positive_pct": None,
                "workout_day_challenging_pct": None,
            },
        }

    pos = neu = chal = voice_count = 0
    mood_counts: dict[str, int] = {}
    tag_stats: dict[str, list[int]] = {}  # [total, challenging]
    pos_sleeps: list[float] = []
    chal_sleeps: list[float] = []
    pos_steps: list[int] = []
    chal_steps: list[int] = []
    pos_water_l: list[float] = []
    chal_water_l: list[float] = []
    pos_workout_days = 0
    chal_workout_days = 0

    for r in rows:
        mood = r["mood"]
        mood_counts[mood] = mood_counts.get(mood, 0) + 1
        if r["voice_filename"]:
            voice_count += 1
        is_pos = mood in POSITIVE_MOODS
        is_chal = mood in CHALLENGING_MOODS
        if is_pos:
            pos += 1
            if r["sleep_hours"] is not None:
                pos_sleeps.append(float(r["sleep_hours"]))
            if r["steps_count"] is not None and r["steps_count"] > 0:
                pos_steps.append(int(r["steps_count"]))
            if r["water_ml"]:
                pos_water_l.append(float(r["water_ml"]) / 1000.0)
            if int(r["workouts_cnt"] or 0) > 0:
                pos_workout_days += 1
        elif is_chal:
            chal += 1
            if r["sleep_hours"] is not None:
                chal_sleeps.append(float(r["sleep_hours"]))
            if r["steps_count"] is not None and r["steps_count"] > 0:
                chal_steps.append(int(r["steps_count"]))
            if r["water_ml"]:
                chal_water_l.append(float(r["water_ml"]) / 1000.0)
            if int(r["workouts_cnt"] or 0) > 0:
                chal_workout_days += 1
        else:
            neu += 1

        tags = json.loads(r["context_tags_json"] or "[]")
        for t in tags:
            if t not in tag_stats:
                tag_stats[t] = [0, 0]
            tag_stats[t][0] += 1
            if is_chal:
                tag_stats[t][1] += 1

    mood_distribution = [
        {"mood": m, "count": c, "pct": round(c * 100.0 / total)}
        for m, c in sorted(mood_counts.items(), key=lambda x: (-x[1], x[0]))
    ]
    top_triggers = [
        {"tag": t, "count": st[0], "challenging_pct": round(st[1] * 100.0 / st[0])}
        for t, st in sorted(tag_stats.items(), key=lambda x: (-x[1][0], x[0]))
    ][:8]

    return {
        "total_checkins": total,
        "voice_notes_count": voice_count,
        "valence_summary": {
            "positive_pct": round(pos * 100.0 / total),
            "neutral_pct": round(neu * 100.0 / total),
            "challenging_pct": round(chal * 100.0 / total),
        },
        "mood_distribution": mood_distribution,
        "top_triggers": top_triggers,
        "physio_correlations": {
            "avg_sleep_positive": round(sum(pos_sleeps) / len(pos_sleeps), 1) if pos_sleeps else None,
            "avg_sleep_challenging": round(sum(chal_sleeps) / len(chal_sleeps), 1) if chal_sleeps else None,
            "avg_steps_positive": round(sum(pos_steps) / len(pos_steps)) if pos_steps else None,
            "avg_steps_challenging": round(sum(chal_steps) / len(chal_steps)) if chal_steps else None,
            "avg_water_positive_l": round(sum(pos_water_l) / len(pos_water_l), 2) if pos_water_l else None,
            "avg_water_challenging_l": round(sum(chal_water_l) / len(chal_water_l), 2) if chal_water_l else None,
            "workout_day_positive_pct": round(pos_workout_days * 100.0 / pos) if pos else None,
            "workout_day_challenging_pct": round(chal_workout_days * 100.0 / chal) if chal else None,
        },
    }


def fetch_history_summary(
    conn: sqlite3.Connection,
    days: int = 90,
    min_date: str = APP_LAUNCH_DATE,
    max_date: str | None = None,
) -> dict:
    """Return chronological per-day historical ledger strictly within [min_date, max_date]."""
    ceil_date = max_date or madrid_today_iso()
    dates_set: set[str] = set()
    for tbl in ("water_logs", "food_logs", "workout_sessions", "habit_logs", "mood_checkins", "body_measurements"):
        for r in conn.execute(
            f"SELECT DISTINCT date FROM {tbl} WHERE date >= ? AND date <= ? ORDER BY date DESC LIMIT ?",
            (min_date, ceil_date, days),
        ).fetchall():
            dates_set.add(r[0])

    rows = []
    for d in sorted(dates_set, reverse=True)[:days]:
        food_agg = conn.execute(
            "SELECT COALESCE(SUM(total_kcal),0), COALESCE(SUM(total_protein_g),0) FROM food_logs WHERE date = ?",
            (d,),
        ).fetchone()
        water_agg = conn.execute(
            "SELECT COALESCE(SUM(amount_ml),0) FROM water_logs WHERE date = ?",
            (d,),
        ).fetchone()
        wrk_agg = conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(met_minutes),0) FROM workout_sessions WHERE date = ? AND completed = 1",
            (d,),
        ).fetchone()
        hab = conn.execute("SELECT * FROM habit_logs WHERE date = ?", (d,)).fetchone()
        mood = conn.execute(
            "SELECT mood FROM mood_checkins WHERE date = ? ORDER BY timestamp DESC LIMIT 1",
            (d,),
        ).fetchone()
        meas = conn.execute(
            "SELECT weight_kg, waist_cm FROM body_measurements WHERE date = ? ORDER BY created_at DESC LIMIT 1",
            (d,),
        ).fetchone()
        commute_km = 0.0
        if hab:
            commute_km = (3.1 if hab["commute_to_work"] else 0.0) + (3.1 if hab["commute_to_home"] else 0.0)
        kcal = round(float(food_agg[0]), 0)
        water_ml = int(water_agg[0])
        workouts_count = int(wrk_agg[0])
        steps = int(hab["steps_count"]) if hab else 0
        morning_stretch_done = bool(hab["morning_stretch_done"]) if hab else False
        tva_done = bool(hab["tva_vacuums_done"]) if hab else False
        mood_val = mood[0] if mood else None
        weight_kg = float(meas[0]) if meas else None

        has_activity = (
            kcal > 0
            or water_ml > 0
            or workouts_count > 0
            or steps > 0
            or commute_km > 0
            or morning_stretch_done
            or tva_done
            or mood_val is not None
            or weight_kg is not None
        )
        if d != ceil_date and not has_activity:
            continue

        rows.append({
            "date": d,
            "kcal": kcal,
            "protein_g": round(float(food_agg[1]), 1),
            "water_ml": water_ml,
            "workouts_count": workouts_count,
            "met_min": round(float(wrk_agg[1]), 1),
            "steps": steps,
            "commute_km": round(commute_km, 1),
            "morning_stretch_done": morning_stretch_done,
            "tva_done": tva_done,
            "mood": mood_val,
            "weight_kg": weight_kg,
            "waist_cm": float(meas[1]) if meas else None,
        })

    pending_labels = [
        dict(r)
        for r in conn.execute("SELECT * FROM pending_label_photos ORDER BY created_at DESC LIMIT 50").fetchall()
    ]
    return {"days": rows, "pending_labels": pending_labels}
