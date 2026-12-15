"""Exercise authenticated requests and durable API changes."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import sqlite3
import time
from pathlib import Path

import db
import pytest
from conftest import API_PREFIX, TEST_TODAY, SomaticClient
from vision import MAX_IMAGE_BYTES


def test_reading_habit_migration_and_toggle(api: SomaticClient, db_conn: sqlite3.Connection) -> None:
    db_conn.execute("ALTER TABLE habit_logs DROP COLUMN reading_20_pages")
    db.init_db(db_conn, today_str=TEST_TODAY)
    assert db_conn.execute("SELECT reading_20_pages FROM habit_logs WHERE date = ?", (TEST_TODAY,)).fetchone()[0] == 0
    for value in (True, False):
        response = api.request("POST", f"{API_PREFIX}/habits", {"reading_20_pages": value})
        assert response.status == 200
        assert response.json()["habits_14d"][0]["reading_20_pages"] == int(value)
        assert db_conn.execute("SELECT reading_20_pages FROM habit_logs WHERE date = ?", (TEST_TODAY,)).fetchone()[0] == int(value)


def signature(secret: str, method: str, target: str, payload: dict, timestamp: int) -> str:
    body_hash = hashlib.sha256(json.dumps(payload).encode()).hexdigest()
    digest = hmac.digest(secret.encode(), f"{timestamp}:{method}:{target}:{body_hash}".encode(), "sha256").hex()
    return f"{timestamp}:sha256={digest}"


def test_proxy_auth_rejects_missing_expired_and_tampered_requests(api: SomaticClient, monkeypatch: pytest.MonkeyPatch) -> None:
    secret = "test-only-proxy-key"
    monkeypatch.setenv("KIROCREW_PROXY_SECRET", secret)
    target = f"{API_PREFIX}/water"
    payload = {"amount_ml": 525}
    timestamp = int(time.time())
    valid = {"X-KiroCrew-Proxy": signature(secret, "POST", target, payload, timestamp)}
    expired = {"X-KiroCrew-Proxy": signature(secret, "POST", target, payload, timestamp - 120)}

    assert api.request("POST", target, payload).status == 401
    assert api.request("POST", target, payload, expired).status == 401
    assert api.request("POST", target, {"amount_ml": 600}, valid).status == 401
    response = api.request("POST", target, payload, valid)
    assert response.status == 200
    assert [row["amount_ml"] for row in response.json()["water_today"]] == [525]


@pytest.mark.parametrize(
    ("route", "patch", "field"),
    [
        ("food", {"total_kcal": float("nan")}, "total_kcal"),
        ("food", {"total_protein_g": -1}, "total_protein_g"),
        ("food", {"items": [{"name": "Quinoa", "grams": float("inf")}]}, "grams"),
        ("food", {"micronutrients": {"magnesium_mg": float("-inf")}}, "magnesium_mg"),
        ("food", {"total_sodium_mg": -50}, "total_sodium_mg"),
        ("workout", {"duration_min": -1}, "duration_min"),
        ("workout", {"duration_min": float("inf")}, "duration_min"),
        ("workout", {"met_value": float("nan")}, "met_value"),
        ("workout", {"met_minutes": -9}, "met_minutes"),
        ("workout", {"steps": -2}, "steps"),
        ("workout", {"workout_day": "day_1", "exercise_id": "bench_press", "weight_kg": -1}, "weight_kg"),
        ("strength/log", {"exercise_id": "bench_press", "set_details": [{"reps": float("nan")}]}, "reps"),
        ("measurements", {"weight_kg": float("inf")}, "weight_kg"),
        ("measurements", {"waist_cm": float("nan")}, "waist_cm"),
        ("measurements", {"neck_cm": 0}, "neck_cm"),
        ("measurements", {"peritoneal_tension_score": 6}, "peritoneal_tension_score"),
        ("mood", {"mood": "unknown"}, "mood"),
        ("mood", {"context_tags": "work"}, "context_tags"),
        ("mood", {"context_tags": [1]}, "context_tags"),
    ],
)
def test_invalid_values_are_rejected_without_consuming_mutation(
    api: SomaticClient, db_conn: sqlite3.Connection, route: str, patch: dict, field: str,
) -> None:
    payload = {"weight_kg": 100, "waist_cm": 96} if route == "measurements" else {}
    response = api.request("POST", f"{API_PREFIX}/{route}", {**payload, **patch, "mutation_id": "retry-invalid"})
    assert response.status == 400
    assert field in response.json()["detail"]
    assert db_conn.execute("SELECT COUNT(*) FROM sync_applied_mutations").fetchone()[0] == 0


def test_labs_persist_mg_dl_and_computed_homa(api: SomaticClient, db_conn: sqlite3.Connection) -> None:
    glucose = 5.5 * 18.0182
    response = api.request("POST", f"{API_PREFIX}/labs", {
        "phase": "week_24", "fasting_glucose_mg_dl": glucose, "fasting_insulin_uiu_ml": 10, "homa_ir": 99,
    })
    assert response.status == 200
    row = db_conn.execute("SELECT phase, fasting_glucose_mg_dl, fasting_insulin_uiu_ml, homa_ir FROM clinical_labs").fetchone()
    assert tuple(row) == ("week_24", glucose, 10, 2.45)
    assert response.json()["labs"][-1]["homa_ir"] == 2.45


@pytest.mark.parametrize("endpoint", ["hooks", "cron"])
def test_reminder_hooks_ignore_existing_mutation_id(api: SomaticClient, endpoint: str) -> None:
    payload = {"mutation_id": "shared", "amount_ml": 500}
    assert api.request("POST", f"{API_PREFIX}/water", payload).status == 200
    hook = api.request("POST", f"{API_PREFIX}/reminders/{endpoint}", {"mutation_id": "shared", "now_hhmm": "03:00"})
    assert hook.status == 200
    assert hook.json()["date"] == TEST_TODAY
    assert hook.json()["hydration"]["due"] is False
    assert "deduplicated" not in hook.json()


def test_voice_upload_rollback_and_playback_range(api: SomaticClient, tmp_path: Path) -> None:
    audio = b"1234567890"
    voice = {"mood": "neutral", "voice_base64": base64.b64encode(audio).decode(), "voice_mime_type": "audio/webm"}
    invalid = api.request("POST", f"{API_PREFIX}/mood", {**voice, "voice_duration_sec": -1})
    assert invalid.status == 400
    assert list((tmp_path / "voice").iterdir()) == []

    saved = api.request("POST", f"{API_PREFIX}/mood", {**voice, "voice_duration_sec": 3})
    assert saved.status == 200
    filename = saved.json()["moods_14d"][0]["voice_filename"]
    partial = api.request("GET", f"{API_PREFIX}/voice/{filename}", headers={"Range": "bytes=2-5"})
    assert partial.status == 206
    assert partial.headers["Content-Range"] == "bytes 2-5/10"
    assert partial.body == audio[2:6]


def test_zero_hiit_is_enforced_by_workout_api(api: SomaticClient) -> None:
    blocked = api.request("POST", f"{API_PREFIX}/workout", {"modality": "hiit", "duration_min": 20})
    assert blocked.status == 422
    assert blocked.json()["error"] == "hiit_disallowed"


LABEL = {
    "name": "Roasted Pepper Dip", "brand": "House", "default_store": "Market", "category": "legume",
    "default_pack_grams": 180, "grams": 50, "kcal_per_100g": 200, "protein_per_100g": 7,
    "carbs_per_100g": 13, "fat_per_100g": 11, "sfa_per_100g": 2, "fiber_per_100g": 4,
    "soluble_fiber_per_100g": 1, "total_sugar_per_100g": 3, "added_sugar_per_100g": 1,
    "sodium_mg_per_100g": 430, "micronutrients_per_100g": {"calcium_mg": 50},
    "ingredients_text": "Peppers, chickpeas, salt, sorbato potásico (E202)", "nova_group": 3,
}


def test_save_label_atomic_with_both_photos_and_idempotent_food_log(
    api: SomaticClient, db_conn: sqlite3.Connection, tmp_path: Path,
) -> None:
    nutrition_photo = b"nutrition".ljust(MAX_IMAGE_BYTES, b"\x00")
    ingredients_photo = b"ingredients".ljust(MAX_IMAGE_BYTES, b"\x00")
    image = base64.b64encode(nutrition_photo).decode()
    ingredients = base64.b64encode(ingredients_photo).decode()
    url = f"{API_PREFIX}/labels/save"
    payload = {**LABEL, "image_base64": image, "ingredients_image_base64": ingredients, "mutation_id": "verified-label"}
    response = api.request("POST", url, payload)
    assert response.status == 200
    state = response.json()
    catalog_item, = state["custom_foods"]
    assert catalog_item["source"] == "label_scan"
    assert catalog_item["default_pack_grams"] == 180
    assert catalog_item["micronutrients_per_100g"] == {"calcium_mg": 50}
    assert catalog_item["additives"][0]["code"] == "E202"
    meal, = state["food_today"]
    assert meal["items"][0]["food_id"] == catalog_item["id"]
    assert meal["items"][0]["grams"] == 50
    assert meal["total_kcal"] == 100
    assert meal["total_sugar_g"] == 1.5
    assert meal["total_added_sugar_g"] == 0.5
    assert meal["total_sodium_mg"] == 215
    assert meal["micronutrients"]["calcium_mg"] == 25
    assert [item["status"] for item in state["pending_labels"]] == ["verified", "verified"]
    assert sorted(path.read_bytes() for path in (tmp_path / "labels").iterdir()) == [ingredients_photo, nutrition_photo]
    retry = api.request("POST", url, payload)
    assert retry.json()["deduplicated"] is True
    assert len(retry.json()["food_today"]) == 1
    assert db_conn.execute("SELECT COUNT(*) FROM pending_label_photos").fetchone()[0] == 2
    assert api.request("GET", f"{API_PREFIX}/state").json()["custom_foods"] == [catalog_item]


def test_queue_both_label_photos_as_one_mutation(api: SomaticClient, tmp_path: Path) -> None:
    path = f"{API_PREFIX}/labels/upload"
    payload = {
        "image_base64": base64.b64encode(b"table").decode(), "mime_type": "image/jpeg",
        "ingredients_image_base64": base64.b64encode(b"ingredients").decode(), "ingredients_mime_type": "image/png",
        "log_meal": False, "mutation_id": "review-photos",
    }
    invalid = api.request("POST", path, {**payload, "ingredients_image_base64": "%%%"})
    assert invalid.status == 422
    assert not (tmp_path / "labels").exists()
    queued = api.request("POST", path, payload)
    assert queued.status == 200
    state = queued.json()
    assert state["food_today"] == []
    assert state["custom_foods"] == []
    assert [photo["status"] for photo in state["pending_labels"]] == ["pending_review", "pending_review"]
    assert {(path.suffix, path.read_bytes()) for path in (tmp_path / "labels").iterdir()} == {
        (".jpg", b"table"), (".png", b"ingredients"),
    }
    retry = api.request("POST", path, payload).json()
    assert retry["deduplicated"] is True
    assert len(retry["pending_labels"]) == 2


def test_log_once_and_update_catalog_keep_history_attributed(
    api: SomaticClient, db_conn: sqlite3.Connection,
) -> None:
    url = f"{API_PREFIX}/labels/save"
    one_off = api.request("POST", url, {**LABEL, "save_to_catalog": False}).json()
    assert one_off["custom_foods"] == []
    assert one_off["food_today"][0]["items"][0]["food_id"].startswith("once_")
    percent = one_off["exposure"]["chemical_exposure"]["nova_7d_kcal_pct"]
    assert percent["nova_3"] == 100

    saved = api.request("POST", url, {**LABEL, "nova_group": 4, "log_meal": False}).json()
    food_id = saved["custom_foods"][0]["id"]
    after_log = api.request("POST", f"{API_PREFIX}/food", {
        "items": [{"food_id": food_id, "name": LABEL["name"], "grams": 50}], "total_kcal": 100,
    }).json()
    assert len(after_log["food_today"]) == 2
    updated = api.request("POST", url, {
        **LABEL, "food_id": food_id, "ingredients_text": "Peppers and chickpeas", "nova_group": 1, "log_meal": False,
    }).json()
    assert len(updated["custom_foods"]) == 1
    assert updated["custom_foods"][0]["additives"] == []
    ledger, = updated["exposure"]["chemical_exposure"]["additives"]
    assert ledger["sources_7d"] == {LABEL["name"]: 2}
    assert updated["exposure"]["chemical_exposure"]["nova_7d_kcal_pct"]["nova_4"] == 50
    assert db_conn.execute("SELECT COUNT(*) FROM pending_label_photos").fetchone()[0] == 0


@pytest.mark.parametrize(("patch", "status"), [
    ({"ingredients_text": "Chickpeas and flaxseed"}, 422),
    ({"nova_group": 5}, 400),
    ({"sodium_mg_per_100g": float("inf")}, 400),
    ({"total_sugar_per_100g": -1}, 400),
    ({"grams": 5100}, 400),
    ({"category": "unknown"}, 400),
    ({"image_base64": "YWJj", "ingredients_image_base64": "%%%!"}, 422),
])
def test_label_validation_never_writes_catalog_or_receipt(
    api: SomaticClient, db_conn: sqlite3.Connection, patch: dict, status: int,
) -> None:
    result = api.request("POST", f"{API_PREFIX}/labels/save", {**LABEL, **patch, "mutation_id": "invalid-label"})
    assert result.status == status
    for table in ("food_logs", "pending_label_photos", "sync_applied_mutations"):
        assert db_conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
    assert api.request("GET", f"{API_PREFIX}/state").json()["custom_foods"] == []


def test_planned_log_undo_restores_pantry_only_once(api: SomaticClient, db_conn: sqlite3.Connection) -> None:
    meal = db_conn.execute("SELECT id FROM meal_plan_entries WHERE week_number = 1 AND meal_slot = 'lunch' LIMIT 1").fetchone()
    query = "SELECT stock_grams FROM pantry_inventory WHERE food_id = 'eggs_whole_cooked'"
    starting = db_conn.execute(query).fetchone()[0]
    path = f"{API_PREFIX}/plan/log-meal"
    first = api.request("POST", path, {"meal_entry_id": meal["id"], "mutation_id": "first"})
    assert first.status == 200
    assert db_conn.execute(query).fetchone()[0] < starting
    repeat = api.request("POST", path, {"meal_entry_id": meal["id"], "mutation_id": "second"}).json()
    assert repeat["already_logged"] is True
    assert repeat["food_log_id"] == first.json()["food_log_id"]
    for mutation in ("undo", "undo-retry"):
        assert api.request("POST", f"{API_PREFIX}/food/delete", {
            "id": repeat["food_log_id"], "mutation_id": mutation,
        }).status == 200
    assert db_conn.execute(query).fetchone()[0] == starting


def test_strength_log_prev_memory_aggregation_edit_and_delete(
    api: SomaticClient, db_conn: sqlite3.Connection,
) -> None:
    prior_day = "2026-11-27"
    today = "2026-11-29"

    prior_res = api.request("POST", f"{API_PREFIX}/strength/log", {
        "date": prior_day,
        "workout_day": "day_1",
        "exercise_id": "bench_press",
        "exercise_name": "Barbell Bench Press",
        "sets_completed": 4,
        "reps": 8,
        "weight_kg": 42,
        "rpe": 8,
        "set_details": [{"set": i + 1, "weight_kg": 42, "reps": 8, "done": True} for i in range(4)],
        "duration_min": 7,
        "met_value": 5.4,
        "mutation_id": "str-prior",
    })
    assert prior_res.status == 200

    first_today = api.request("POST", f"{API_PREFIX}/strength/log", {
        "date": today,
        "workout_day": "day_1",
        "exercise_id": "bench_press",
        "exercise_name": "Barbell Bench Press",
        "sets_completed": 2,
        "reps": 9,
        "weight_kg": 44,
        "rpe": 8,
        "set_details": [
            {"set": 1, "weight_kg": 44, "reps": 9, "done": True},
            {"set": 2, "weight_kg": 44, "reps": 9, "done": True},
        ],
        "duration_min": 7,
        "met_value": 5.4,
        "mutation_id": "str-today-1",
    })
    assert first_today.status == 200
    sp1 = first_today.json()["strength_progress"]
    assert sp1["prev_by_exercise"]["bench_press"]["weight_kg"] == 42.0
    assert sp1["prev_by_exercise"]["bench_press"]["date"] == prior_day
    assert len(sp1["today_logs"]) == 1
    entry_id = sp1["today_logs"][0]["id"]

    # Second batch on the same day sums sets in parent workout_sessions without double-counting duration
    second_today = api.request("POST", f"{API_PREFIX}/strength/log", {
        "date": today,
        "workout_day": "day_1",
        "exercise_id": "bench_press",
        "exercise_name": "Barbell Bench Press",
        "sets_completed": 2,
        "reps": 8,
        "weight_kg": 46,
        "rpe": 9,
        "set_details": [
            {"set": 1, "weight_kg": 46, "reps": 8, "done": True},
            {"set": 2, "weight_kg": 46, "reps": 8, "done": True},
        ],
        "duration_min": 7,
        "met_value": 5.4,
        "mutation_id": "str-today-2",
    })
    assert second_today.status == 200
    today_workouts = [w for w in second_today.json()["workouts_14d"] if w["date"] == today]
    assert len(today_workouts) == 1
    assert today_workouts[0]["duration_min"] == 7
    assert today_workouts[0]["exercises"][0]["sets"] == 4
    assert today_workouts[0]["exercises"][0]["weight_kg"] == 46.0

    # In-place update via entry_id updates row without creating a 3rd today log
    edit_res = api.request("POST", f"{API_PREFIX}/strength/log", {
        "date": today,
        "entry_id": entry_id,
        "workout_day": "day_1",
        "exercise_id": "bench_press",
        "exercise_name": "Barbell Bench Press",
        "sets_completed": 3,
        "reps": 10,
        "weight_kg": 48,
        "rpe": 8,
        "set_details": [
            {"set": 1, "weight_kg": 48, "reps": 10, "done": True},
            {"set": 2, "weight_kg": 48, "reps": 9, "done": True},
            {"set": 3, "weight_kg": 48, "reps": 8, "done": True},
        ],
        "duration_min": 7,
        "met_value": 5.4,
        "mutation_id": "str-today-edit",
    })
    assert edit_res.status == 200
    sp_edited = edit_res.json()["strength_progress"]
    assert len(sp_edited["today_logs"]) == 2
    edited_row = next(r for r in sp_edited["today_logs"] if r["id"] == entry_id)
    assert edited_row["sets_completed"] == 3
    assert edited_row["weight_kg"] == 48.0
    assert len(edited_row["set_details"]) == 3
    assert sp_edited["goals"]["bench_press"]["current_kg"] == 48.0

    # Non-existent entry_id returns 404 without consuming mutation_id
    missing_res = api.request("POST", f"{API_PREFIX}/strength/log", {
        "date": today,
        "entry_id": "str_does_not_exist",
        "workout_day": "day_1",
        "exercise_id": "bench_press",
        "exercise_name": "Barbell Bench Press",
        "sets_completed": 1,
        "reps": 8,
        "weight_kg": 42,
        "rpe": 8,
        "mutation_id": "str-missing",
    })
    assert missing_res.status == 404
    assert db_conn.execute(
        "SELECT COUNT(*) FROM sync_applied_mutations WHERE mutation_id = 'str-missing'",
    ).fetchone()[0] == 0

    # Deleting both str_* rows cleans up parent workout_sessions cleanly
    for idx, log_row in enumerate(sp_edited["today_logs"]):
        del_res = api.request("POST", f"{API_PREFIX}/workout/delete", {
            "date": today,
            "id": log_row["id"],
            "mutation_id": f"str-del-{idx}",
        })
        assert del_res.status == 200
    assert [w for w in del_res.json()["workouts_14d"] if w["date"] == today] == []

