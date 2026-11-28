"""Unit tests for Kirocrew // SOMATIC rules, DB, and proxy auth."""

from __future__ import annotations

import hashlib
import hmac
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from db import (
    APP_LAUNCH_DATE,
    compute_mood_analytics,
    compute_navy_bf_pct,
    fetch_history_summary,
    fetch_state,
    get_connection,
    init_db,
)
from nutrition import DAILY_MICRONUTRIENT_TARGETS
from plan_engine import (
    batch_restock_pantry,
    compute_daily_intake_and_audit,
    compute_week_plan_and_shopping,
    log_planned_meal,
    restore_pantry_for_ref,
    seed_plan_defaults,
    validate_food_allowed,
)
from proxy_auth import verify_proxy_request
from reminders_bridge import filter_duplicate_reminders
from rules import BMR_HARD_FLOOR_KCAL, evaluate_diagnostics


def _make_db(tmp_path: Path, today: str = "2026-11-22"):
    conn = get_connection(tmp_path / "test_somatic.db")
    init_db(conn, today_str=today)
    return conn


def test_proxy_auth_fail_closed():
    secret = "test_secret_123"
    now = 1700000000.0
    body = b'{"amount_ml":500}'
    body_hash = hashlib.sha256(body).hexdigest()
    ts = str(int(now))
    sig = hmac.new(secret.encode(), f"{ts}:POST:/api/apps/somatic/water:{body_hash}".encode(), hashlib.sha256).hexdigest()

    assert verify_proxy_request(f"{ts}:sha256={sig}", method="POST", target="/api/apps/somatic/water", body=body, secret=secret, now=now)
    assert verify_proxy_request(f"{ts}:{sig}", method="POST", target="/api/apps/somatic/water", body=body, secret=secret, now=now)
    assert not verify_proxy_request("", method="POST", target="/api/apps/somatic/water", body=body, secret=secret, now=now)
    assert not verify_proxy_request(f"{int(now) - 120}:{sig}", method="POST", target="/api/apps/somatic/water", body=body, secret=secret, now=now)


def test_baseline_seeding_and_navy_bf(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    state = fetch_state(conn, "2026-11-22")
    assert state["profile"]["bmr_floor_kcal"] == BMR_HARD_FLOOR_KCAL == 2110
    assert state["measurements"][0]["whtr"] == round(101.0 / 192.0, 3)
    bf = compute_navy_bf_pct(101.0, 41.0, 192.0)
    assert 20.0 <= bf <= 30.0


def test_glycogen_plateau_false_alarm_filter(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    # Insert a measurement 12 days ago with higher waist and identical weight
    d_old = (date(2026, 11, 22) - timedelta(days=12)).isoformat()
    conn.execute(
        """
        INSERT INTO body_measurements (id, date, weight_kg, waist_cm, whtr, is_fasted, created_at)
        VALUES ('m_old', ?, 104.0, 102.5, 0.534, 1, '2026-11-10T07:00:00Z')
        """,
        (d_old,),
    )
    conn.commit()
    state = fetch_state(conn, "2026-11-22")
    diag = evaluate_diagnostics(state)
    cats = {i["category"] for i in diag["insights"]}
    assert "plateau_filter" in cats


def test_lipogain_sfa_and_iras_fiber_alerts(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    conn.execute(
        """
        INSERT INTO food_logs (
            id, timestamp, date, meal_slot, items_json,
            total_kcal, total_protein_g, total_carbs_g, total_fat_g,
            total_sfa_g, total_fiber_g, total_soluble_fiber_g, total_epa_dha_mg,
            source, confirmed_by_user, created_at
        ) VALUES ('f1', '2026-11-22T19:00:00Z', '2026-11-22', 'meal_3', '[]',
                  900, 50, 60, 48, 22.0, 14.0, 4.0, 0, 'manual', 1, '2026-11-22T19:00:00Z')
        """
    )
    conn.commit()
    diag = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    cats = {i["category"] for i in diag["insights"]}
    assert "lipogain_sfa" in cats
    assert "fiber" in cats


def test_short_sleep_defense_auto_trigger(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    conn.execute("UPDATE habit_logs SET sleep_hours = 5.2 WHERE date = '2026-11-22'")
    conn.commit()
    diag = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    assert diag["short_sleep_defense_active"] is True
    assert diag["targets"]["kcal"] >= BMR_HARD_FLOOR_KCAL
    assert any(i["category"] == "sleep_defense" for i in diag["insights"])


def test_low_mood_med_survival_and_3day_safety_boundary(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    for offset in range(3):
        d = (date(2026, 11, 22) - timedelta(days=offset)).isoformat()
        conn.execute(
            """
            INSERT INTO mood_checkins (id, timestamp, date, period, mood, context_tags_json, created_at)
            VALUES (?, ?, ?, 'evening', 'depressed', '["sleep"]', ?)
            """,
            (f"m_{offset}", f"{d}T20:00:00Z", d, f"{d}T20:00:00Z"),
        )
    conn.commit()
    diag = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    assert diag["med_survival_active"] is True
    assert diag["effective_day_mode"] == "med_survival"
    assert diag["consecutive_depressed_days"] == 3
    cats = {i["category"] for i in diag["insights"]}
    assert "mood_adaptive" in cats
    assert "mood_safety" in cats


def test_xu_met_min_overtraining_ceiling(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    # 2026-11-22 is Sunday; add workouts within this ISO week totaling 1500 MET-min
    for idx, d in enumerate(["2026-11-16", "2026-11-18", "2026-11-20"]):
        conn.execute(
            """
            INSERT INTO workout_sessions (id, date, modality, duration_min, met_value, met_minutes, completed, created_at)
            VALUES (?, ?, 'rt_a', 67, 7.5, 500.0, 1, ?)
            """,
            (f"w_{idx}", d, f"{d}T18:00:00Z"),
        )
    conn.commit()
    diag = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    assert diag["weekly_met_min"] == 1500.0
    assert any(i["category"] == "overtraining" and i["severity"] == "warning" for i in diag["insights"])


def test_micronutrient_gaps_and_brain_deficit_trigger(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    # Plate: 250g Oven Baby Potatoes + 120g Baby Tomatoes + 60g Hummus (low choline, zero B12, zero EPA/DHA)
    conn.execute(
        """
        INSERT INTO food_logs (
            id, timestamp, date, meal_slot, items_json,
            total_kcal, total_protein_g, total_carbs_g, total_fat_g,
            total_sfa_g, total_fiber_g, total_soluble_fiber_g, total_epa_dha_mg,
            micronutrients_json, source, confirmed_by_user, created_at
        ) VALUES (
            'f_plate', '2026-11-22T14:00:00Z', '2026-11-22', 'meal_2', '[]',
            401, 11.1, 62.0, 13.0, 1.88, 11.0, 4.5, 0,
            '{"magnesium_mg": 125.8, "potassium_mg": 1759, "iron_mg": 4.01, "zinc_mg": 2.16, "folate_mcg": 118, "vitamin_b12_mcg": 0, "choline_mg": 63.5, "vitamin_c_mg": 51.8, "vitamin_d_mcg": 0, "calcium_mg": 70, "selenium_mcg": 4.0}',
            'manual', 1, '2026-11-22T14:00:00Z'
        )
        """
    )
    conn.commit()
    diag = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    assert diag["micronutrients_today"]["potassium_mg"] == 1759.0
    assert diag["brain_deficit_active"] is True
    assert "Choline" in diag["missing_brain_nutrients"]
    assert "EPA/DHA Omega-3" in diag["missing_brain_nutrients"]
    assert diag["hydration_critical"] is True
    assert diag["sedentary_stagnation"] is True

    # Verify structured food alternatives are present on nutrient gaps
    choline_gap = next(g for g in diag["nutrient_gaps"] if g["key"] == "choline_mg")
    assert len(choline_gap["alternatives"]) >= 2
    assert choline_gap["alternatives"][0]["food_id"] == "eggs_whole_cooked"
    assert choline_gap["alternatives"][0]["grams"] == 120


def test_exercise_muscle_activation_map(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    conn.execute(
        """
        INSERT INTO workout_sessions (
            id, date, modality, exercise_id, target_muscles_json,
            duration_min, met_value, met_minutes, completed, created_at
        ) VALUES (
            'w_bench', '2026-11-22', 'rt_a', 'bench_press',
            '["chest", "front_delts", "triceps", "side_delts"]',
            25, 5.0, 125.0, 1, '2026-11-22T17:30:00Z'
        )
        """
    )
    conn.commit()
    diag = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    m_map = diag["muscle_activation_map"]
    assert m_map["chest"] == "worked_today"
    assert m_map["triceps"] == "worked_today"
    assert m_map["hamstrings"] == "unworked"
    assert m_map["calves"] == "unworked"
    assert diag["sedentary_stagnation"] is False


def test_morning_stretch_stiffness_warning(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    diag_skipped = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    assert diag_skipped["stiffness_warning_active"] is True
    assert any(i["category"] == "stiffness_warning" for i in diag_skipped["insights"])

    conn.execute("UPDATE habit_logs SET morning_stretch_done = 1 WHERE date = '2026-11-22'")
    conn.commit()
    diag_done = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    assert diag_done["stiffness_warning_active"] is False
    assert not any(i["category"] == "stiffness_warning" for i in diag_done["insights"])


def test_barcelona_commute_and_activity_tiers(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    diag0 = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    assert diag0["commute_km"] == 0.0
    assert diag0["activity_tier"] == "sedentary"
    assert diag0["sedentary_stagnation"] is True
    assert diag0["targets"]["kcal"] == 2300
    assert diag0["targets"]["kcal"] >= BMR_HARD_FLOOR_KCAL

    conn.execute("UPDATE habit_logs SET commute_to_work = 1, steps_count = 4000 WHERE date = '2026-11-22'")
    conn.commit()
    diag1 = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    assert diag1["commute_km"] == 3.1
    assert diag1["activity_tier"] == "light"
    assert diag1["sedentary_stagnation"] is False
    assert diag1["targets"]["kcal"] == 2400

    conn.execute("UPDATE habit_logs SET commute_to_home = 1, steps_count = 8000 WHERE date = '2026-11-22'")
    conn.commit()
    diag2 = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    assert diag2["commute_km"] == 6.2
    assert diag2["activity_tier"] == "active_commuter"
    assert diag2["targets"]["kcal"] >= 2450

    conn.execute("UPDATE habit_logs SET steps_count = 10500 WHERE date = '2026-11-22'")
    conn.commit()
    diag3 = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    assert diag3["activity_tier"] == "optimal"
    assert diag3["targets"]["kcal"] >= 2450


def test_historical_date_lookup_and_history_summary(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    # Pre-launch date (2026-11-21) must be excluded from history summary
    conn.execute(
        """
        INSERT INTO habit_logs (date, day_mode, sleep_hours, steps_count, morning_stretch_done, commute_to_work, updated_at)
        VALUES ('2026-11-21', 'training', 7.5, 5000, 1, 1, '2026-11-21T21:00:00Z')
        """
    )
    conn.execute(
        """
        INSERT INTO food_logs (
            id, timestamp, date, meal_slot, items_json,
            total_kcal, total_protein_g, total_carbs_g, total_fat_g,
            total_sfa_g, total_fiber_g, total_soluble_fiber_g, total_epa_dha_mg,
            source, confirmed_by_user, created_at
        ) VALUES ('f_prev', '2026-11-21T13:00:00Z', '2026-11-21', 'meal_2', '[]',
                  711, 27.0, 64.4, 38.0, 6.48, 10.9, 4.6, 44, 'blueprint_meal', 1, '2026-11-21T13:00:00Z')
        """
    )
    # Active launch-date logs on 2026-11-22
    conn.execute(
        """
        INSERT INTO water_logs (id, timestamp, date, amount_ml, beverage_type, source, created_at)
        VALUES ('w_launch', '2026-11-22T10:00:00Z', '2026-11-22', 750, 'water', 'quick_preset', '2026-11-22T10:00:00Z')
        """
    )
    # Empty phantom row on 2026-11-23 when max_date='2026-11-24' should be excluded
    conn.execute(
        """
        INSERT INTO habit_logs (date, day_mode, sleep_hours, steps_count, updated_at)
        VALUES ('2026-11-23', 'rest', 7.5, 0, '2026-11-23T08:00:00Z')
        """
    )
    conn.commit()

    assert APP_LAUNCH_DATE == "2026-11-22"
    curr_state = fetch_state(conn, "2026-11-22")
    assert curr_state["today"] == "2026-11-22"
    assert curr_state["water_today"][0]["amount_ml"] == 750

    history = fetch_history_summary(conn, days=90, min_date=APP_LAUNCH_DATE, max_date="2026-11-24")
    by_day = {row["date"]: row for row in history["days"]}
    assert "2026-11-21" not in by_day
    assert "2026-11-23" not in by_day
    assert "2026-11-22" in by_day
    assert by_day["2026-11-22"]["water_ml"] == 750


def test_mood_analytics_voice_diary_and_deletions(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    conn.execute("UPDATE habit_logs SET sleep_hours = 8.0, steps_count = 8500 WHERE date = '2026-11-22'")
    conn.execute(
        """
        INSERT INTO mood_checkins (
            id, timestamp, date, period, mood, context_tags_json, note,
            guided_prompt, voice_filename, voice_duration_sec, transcript, created_at
        ) VALUES (
            'm_pos', '2026-11-22T12:00:00Z', '2026-11-22', 'midday', 'focused_energized',
            '["wins_progress"]', 'Solid morning', 'What went well?', NULL, NULL, NULL, '2026-11-22T12:00:00Z'
        )
        """
    )
    conn.execute(
        """
        INSERT INTO mood_checkins (
            id, timestamp, date, period, mood, context_tags_json, note,
            guided_prompt, voice_filename, voice_duration_sec, transcript, created_at
        ) VALUES (
            'm_chal', '2026-11-22T15:00:00Z', '2026-11-22', 'ad_hoc', 'low_self_esteem',
            '["fight_with_gf", "low_self_esteem"]', 'Tough talk', 'What triggered the argument?',
            'voice_test123.webm', 18.0, 'Felt unheard after argument', '2026-11-22T15:00:00Z'
        )
        """
    )
    conn.commit()

    analytics = compute_mood_analytics(conn, min_date="2026-11-22")
    assert analytics["total_checkins"] == 2
    assert analytics["voice_notes_count"] == 1
    assert analytics["valence_summary"]["positive_pct"] == 50
    assert analytics["valence_summary"]["challenging_pct"] == 50
    trigger_map = {t["tag"]: t for t in analytics["top_triggers"]}
    assert trigger_map["fight_with_gf"]["challenging_pct"] == 100
    assert analytics["physio_correlations"]["avg_sleep_positive"] == 8.0

    # Verify deletion removes row cleanly
    conn.execute("DELETE FROM mood_checkins WHERE id = 'm_chal'")
    conn.commit()
    after = compute_mood_analytics(conn, min_date="2026-11-22")
    assert after["total_checkins"] == 1
    assert after["voice_notes_count"] == 0


def test_nutrient_alternatives_comparison_metadata():
    for key, spec in DAILY_MICRONUTRIENT_TARGETS.items():
        alts = spec.get("alternatives", [])
        assert len(alts) >= 5, f"Expected >=5 alternatives for {key}, got {len(alts)}"
        for alt in alts:
            assert alt["food_id"] != "sardines_canned_evoo", f"Sardines found in {key}"
            assert alt.get("prep_time")
            assert alt.get("cost_tier")
            assert "spain_price_eur" in alt and alt["spain_price_eur"].startswith("~€")
            assert "pct_target" in alt and alt["pct_target"] > 0
            assert alt.get("source_type")


def test_pending_label_photos_state(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    conn.execute(
        """
        INSERT INTO pending_label_photos (
            id, date, food_name, grams, filename, mime_type, status, notes, created_at
        ) VALUES (
            'lbl_1', '2026-11-22', 'Milbona Cottage Cheese', 200, 'lbl_1.jpg', 'image/jpeg', 'pending_review', 'Back label', '2026-11-22T14:00:00Z'
        )
        """
    )
    conn.commit()
    state = fetch_state(conn, "2026-11-22")
    assert len(state["pending_labels"]) == 1
    assert state["pending_labels"][0]["food_name"] == "Milbona Cottage Cheese"
    assert state["pending_labels"][0]["filename"] == "lbl_1.jpg"


def test_plan_seed_24_weeks_and_no_banned_foods(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    seed_plan_defaults(conn)  # Second call must remain idempotent
    wk_count = conn.execute("SELECT COUNT(DISTINCT week_number) FROM meal_plan_entries").fetchone()[0]
    assert wk_count == 24
    items = conn.execute(
        "SELECT fc.name, fc.ingredients_text FROM meal_plan_items mpi JOIN food_catalog fc ON fc.id = mpi.food_id"
    ).fetchall()
    assert len(items) > 100
    for row in items:
        ok, reason = validate_food_allowed(row["name"], row["ingredients_text"])
        assert ok, reason

    for bad in ("Sardines in Olive Oil", "Trucha al Horno", "Alubias Blancas", "Edamame", "Plátano", "Chia Seeds", "Turkey Breast"):
        ok, _ = validate_food_allowed(bad)
        assert not ok


def test_log_planned_meal_pantry_deduct_shortfall_and_unlog(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    # Set salmon stock to 50g (< 160g planned on Tuesday dinner)
    conn.execute("UPDATE pantry_inventory SET stock_grams = 50.0 WHERE food_id = 'salmon_wild_cooked'")
    conn.commit()
    tue_dinner = conn.execute(
        "SELECT id FROM meal_plan_entries WHERE week_number = 1 AND day_of_week = 2 AND meal_slot = 'dinner'"
    ).fetchone()
    res = log_planned_meal(conn, tue_dinner["id"], "2026-11-22", idempotency_key="idem_log_1")
    after_stock = conn.execute("SELECT stock_grams FROM pantry_inventory WHERE food_id = 'salmon_wild_cooked'").fetchone()[0]
    assert after_stock == 0.0
    assert any(sf["food_id"] == "salmon_wild_cooked" and sf["shortfall_grams"] == 110.0 for sf in res["shortfalls"])

    # Unlogging restores exact 50g deducted (NOT 160g)
    restore_pantry_for_ref(conn, res["food_log_id"])
    restored_stock = conn.execute("SELECT stock_grams FROM pantry_inventory WHERE food_id = 'salmon_wild_cooked'").fetchone()[0]
    assert restored_stock == 50.0


def test_batch_restock_pantry_idempotency_and_shopping_list(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    r1 = batch_restock_pantry(
        conn,
        [{"food_id": "salmon_wild_cooked", "grams": 350, "store": "Mercadona", "price_eur": 6.50}],
        mode="add",
        idempotency_key="restock_batch_1",
    )
    assert r1["deduplicated"] is False and r1["updated"] == 1
    r2 = batch_restock_pantry(
        conn,
        [{"food_id": "salmon_wild_cooked", "grams": 350, "store": "Mercadona", "price_eur": 6.50}],
        mode="add",
        idempotency_key="restock_batch_1",
    )
    assert r2["deduplicated"] is True
    stock = conn.execute("SELECT stock_grams FROM pantry_inventory WHERE food_id = 'salmon_wild_cooked'").fetchone()[0]
    assert stock == 350.0

    plan = compute_week_plan_and_shopping(conn, 1, "2026-11-22")
    assert plan["shopping_list"]["items_count"] >= 1
    assert plan["shopping_list"]["total_est_eur"] > 0


def test_daily_intake_bars_and_nova_additives_audit(tmp_path: Path):
    conn = _make_db(tmp_path, "2026-11-22")
    conn.execute(
        """
        INSERT INTO food_logs (
            id, timestamp, date, meal_slot, items_json,
            total_kcal, total_protein_g, total_carbs_g, total_fat_g,
            total_sfa_g, total_fiber_g, total_soluble_fiber_g, total_epa_dha_mg,
            source, confirmed_by_user, created_at
        ) VALUES (
            'f_audit', '2026-11-22T15:30:00Z', '2026-11-22', 'snack',
            '[{"food_id":"milbona_skyr_natural","grams":150},{"food_id":"wellmix_clear_whey_peach","grams":30}]',
            197, 40.8, 7.0, 0.3, 0.18, 0, 0, 0, 'manual', 1, '2026-11-22T15:30:00Z'
        )
        """
    )
    conn.commit()
    res = compute_daily_intake_and_audit(conn, "2026-11-22", {"kcal": 2400, "protein_g": 205, "sfa_cap_g": 15.0, "soluble_fiber_g": 12.0})
    bars = {b["key"]: b for b in res["intake_bars"]}
    assert bars["total_sugar_g"]["eaten"] == 6.5  # 6.0g Skyr lactose + 0.5g Whey
    assert bars["added_sugar_g"]["eaten"] == 0.0
    codes = {a["code"] for a in res["audit"]["additives_tally"]}
    assert "E955" in codes and "E950" in codes
    assert res["audit"]["nova_kcal_pct"]["1"] > 0 and res["audit"]["nova_kcal_pct"]["4"] > 0


def test_reminders_dedup_filter():
    existing = ["Chicken Breast — 1000g (1 pack · ~€7.50 · Mercadona)", "Baby Potatoes"]
    candidates = [
        "Chicken Breast — 500g (1 pack · ~€3.75 · Mercadona)",
        "Salmon Fillet (Oven Baked) — 320g (1 pack · ~€6.50 · Mercadona / Lidl)",
    ]
    to_create, skipped = filter_duplicate_reminders(existing, candidates)
    assert len(skipped) == 1
    assert len(to_create) == 1
    assert "Salmon Fillet" in to_create[0]


def test_strength_log_persistence_progress_and_muscle_activation(tmp_path: Path):
    import http.client
    import json
    import threading
    from http.server import ThreadingHTTPServer

    from server import create_handler

    conn = _make_db(tmp_path, "2026-11-23")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(conn))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        def _post(path: str, payload: dict) -> dict:
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            c.request("POST", path, body=json.dumps(payload), headers={"Content-Type": "application/json"})
            resp = c.getresponse()
            assert resp.status == 200
            return json.loads(resp.read().decode("utf-8"))

        st1 = _post("/api/apps/somatic/strength/log", {
            "date": "2026-11-23",
            "workout_day": "day_1",
            "exercise_id": "bench_press",
            "exercise_name": "Barbell Bench Press",
            "sets_completed": 4,
            "reps": 8,
            "weight_kg": 45.0,
            "rpe": 8,
            "set_details": [{"set": 1, "weight_kg": 45.0, "reps": 8, "done": True}],
            "duration_min": 8,
            "met_value": 5.4,
        })
        st2 = _post("/api/apps/somatic/strength/log", {
            "date": "2026-11-23",
            "workout_day": "day_1",
            "exercise_id": "db_bicep_curl",
            "exercise_name": "Strict Dumbbell Bicep Curl",
            "sets_completed": 3,
            "reps": 10,
            "weight_kg": 12.0,
            "rpe": 8,
            "duration_min": 5,
            "met_value": 4.5,
        })

        prog = st2["strength_progress"]
        assert prog["last_by_exercise"]["bench_press"]["weight_kg"] == 45.0
        assert prog["last_by_exercise"]["db_bicep_curl"]["weight_kg"] == 12.0
        assert prog["goals"]["bench_press"]["current_kg"] == 45.0
        assert prog["goals"]["bench_press"]["target_kg"] == 100.0
        assert prog["goals"]["db_bicep_curl"]["current_kg"] == 12.0
        assert prog["goals"]["db_bicep_curl"]["target_kg"] == 25.0
        assert "bench_press" in prog["today_logged_ids"]
        assert "db_bicep_curl" in prog["today_logged_ids"]

        m_map = st2["diagnostics"]["muscle_activation_map"]
        assert m_map["chest"] == "worked_today"
        assert m_map["biceps"] == "worked_today"

        # Delete first workout and verify linked strength_set_logs row is removed too
        wrk_id = prog["last_by_exercise"]["bench_press"]["workout_id"]
        st3 = _post("/api/apps/somatic/workout/delete", {"date": "2026-11-23", "id": wrk_id})
        assert "bench_press" not in st3["strength_progress"]["last_by_exercise"]
        assert st3["strength_progress"]["goals"]["bench_press"]["current_kg"] == 42.0
        assert len(st1["workouts_14d"]) >= 1
    finally:
        srv.shutdown()
        srv.server_close()


def test_no_hiit_in_backend_or_rules(tmp_path: Path):
    from nutrition import EXERCISE_MUSCLES, MODALITY_DEFAULT_MUSCLES

    assert all("hiit" not in k.lower() for k in MODALITY_DEFAULT_MUSCLES)
    assert all("hiit" not in k.lower() for k in EXERCISE_MUSCLES)
    conn = _make_db(tmp_path, "2026-11-22")
    conn.execute("UPDATE habit_logs SET day_mode = 'med_survival' WHERE date = '2026-11-22'")
    conn.commit()
    diag = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    for ins in diag["insights"]:
        assert "hiit" not in ins["message"].lower()


def test_dietary_exclusions_and_phase3_telemetry(tmp_path: Path):
    banned = (
        "turkey", "sardine", "trout", "trucha", "white_beans", "white bean",
        "edamame", "chia", "flax", "kiwi", "orange", "banana", "apple", "blueberr",
    )
    for key, spec in DAILY_MICRONUTRIENT_TARGETS.items():
        swap_l = spec["swap"].lower()
        for term in banned:
            assert term not in swap_l, f"{term} found in {key}.swap"
        for alt in spec.get("alternatives", []):
            blob = f"{alt['food_id']} {alt['label']}".lower()
            for term in banned:
                assert term not in blob, f"{term} found in {key}.alternatives ({alt['food_id']})"

    conn = _make_db(tmp_path, "2026-11-22")
    conn.execute(
        "INSERT INTO water_logs (id, timestamp, date, amount_ml, beverage_type, source, created_at) "
        "VALUES ('w1', '2026-11-22T20:00:00Z', '2026-11-22', 1000, 'water', 'quick_preset', '2026-11-22T20:00:00Z')"
    )
    conn.commit()
    diag = evaluate_diagnostics(fetch_state(conn, "2026-11-22"))
    assert diag["avg_water_7d_l"] == 1.0
    assert diag["late_water_pct"] == 100.0
    assert diag["days_until_leptin_refeed"] == 42


def test_word_boundary_ban_filter_and_logged_meal_shopping(tmp_path: Path):
    ok_molino, _ = validate_food_allowed("Pan Integral de Molino")
    ok_linoleic, _ = validate_food_allowed("Aceite Rico en Ácido Linoleico")
    bad_lino, _ = validate_food_allowed("Semillas de Lino Molidas")
    bad_blue, _ = validate_food_allowed("Wild Blueberries")
    bad_flax, _ = validate_food_allowed("Ground Flaxseed")
    assert ok_molino is True
    assert ok_linoleic is True
    assert bad_lino is False
    assert bad_blue is False
    assert bad_flax is False

    conn = _make_db(tmp_path, "2026-11-23")
    plan_before = compute_week_plan_and_shopping(conn, 1, "2026-11-23")
    mon_meal = plan_before["days"][0]["meals"][0]
    first_fid = mon_meal["items"][0]["food_id"]
    need_before = next(p["weekly_need_grams"] for p in plan_before["pantry"] if p["food_id"] == first_fid)

    log_planned_meal(conn, mon_meal["id"], "2026-11-23")
    conn.commit()
    plan_after = compute_week_plan_and_shopping(conn, 1, "2026-11-23")
    need_after = next(p["weekly_need_grams"] for p in plan_after["pantry"] if p["food_id"] == first_fid)
    assert need_after < need_before


def test_server_idempotency_retry_profile_clamp_and_strength_relog(tmp_path: Path):
    import json
    import threading
    import urllib.error
    import urllib.request
    from http.server import ThreadingHTTPServer

    from server import create_handler

    conn = _make_db(tmp_path, "2026-11-23")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(conn))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    def _req(path: str, payload: dict):
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    try:
        # 1. Failed 400 validation must NOT poison mutation_id for valid retry
        code1, _ = _req("/api/apps/somatic/strength/log", {"date": "2026-11-23", "mutation_id": "mut_retry_1"})
        assert code1 == 400
        code2, st2 = _req("/api/apps/somatic/strength/log", {
            "date": "2026-11-23", "mutation_id": "mut_retry_1",
            "workout_day": "day_1", "exercise_id": "bench_press", "exercise_name": "Bench Press",
            "sets_completed": 3, "reps": 8, "weight_kg": 45.0, "duration_min": 6, "met_value": 5.0,
        })
        assert code2 == 200
        assert st2.get("deduplicated") is not True

        # 2. Re-logging same exercise on same day must NOT double-count MET-min
        code3, st3 = _req("/api/apps/somatic/strength/log", {
            "date": "2026-11-23", "mutation_id": "mut_relog_2",
            "workout_day": "day_1", "exercise_id": "bench_press", "exercise_name": "Bench Press",
            "sets_completed": 3, "reps": 9, "weight_kg": 46.0, "duration_min": 6, "met_value": 5.0,
        })
        assert code3 == 200
        assert st3["diagnostics"]["weekly_met_min"] == 30.0

        # 3. POST /profile clamps protocol_week to 1..24
        code4, st4 = _req("/api/apps/somatic/profile", {"protocol_week": 99})
        assert code4 == 200
        assert st4["profile"]["protocol_week"] == 24
    finally:
        srv.shutdown()
        srv.server_close()


def test_vision_endpoint_schema_validation_and_modes(tmp_path: Path):
    import base64
    import json
    import threading
    import urllib.error
    import urllib.request
    from http.server import ThreadingHTTPServer

    from server import create_handler

    conn = _make_db(tmp_path, "2026-11-28")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(conn))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    tiny_jpeg_b64 = base64.b64encode(b"\xff\xd8\xff\xe0MOCK_JPEG_BYTES").decode("ascii")

    def _post(payload: dict):
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/apps/somatic/vision/analyze",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    try:
        # 1. Valid modes: meal, water, label, scale
        code_meal, res_meal = _post({
            "mode": "meal",
            "image_base64": tiny_jpeg_b64,
            "mime_type": "image/jpeg",
            "hint": "grilled chicken and quinoa bowl",
            "grams_override": 220,
            "date": "2026-11-28",
        })
        assert code_meal == 200
        assert res_meal["is_placeholder"] is True
        assert res_meal["schema_version"] == "1.0"
        assert res_meal["mode"] == "meal"
        assert len(res_meal["detected_items"]) == 3
        assert res_meal["detected_items"][0]["portion_label"]
        assert res_meal["requires_cooked_dry_confirmation"] is True
        assert res_meal["totals"]["kcal"] > 0

        code_water, res_water = _post({
            "mode": "water",
            "image_base64": tiny_jpeg_b64,
            "hint": "1.5L bottle half full",
        })
        assert code_water == 200
        assert res_water["water_estimate"]["amount_ml"] == 750

        code_label, res_label = _post({
            "mode": "label",
            "image_base64": tiny_jpeg_b64,
            "hint": "Skyr natural protein yogurt",
        })
        assert code_label == 200
        assert res_label["label_nutrition"]["protein_per_100g"] > 0

        code_scale, res_scale = _post({
            "mode": "scale",
            "image_base64": tiny_jpeg_b64,
        })
        assert code_scale == 200
        assert res_scale["scale_reading"]["weight_kg"] == 101.4
        assert res_scale["scale_reading"]["unit"] == "kg"

        # 2. Schema validation rejections (422)
        c_missing, err_missing = _post({"mode": "meal"})
        assert c_missing == 422
        assert err_missing["error"] == "missing_image"

        c_unknown, err_unknown = _post({"mode": "meal", "image_base64": tiny_jpeg_b64, "extra": 1})
        assert c_unknown == 422
        assert err_unknown["error"] == "unexpected_field"

        c_mode, err_mode = _post({"mode": "xray", "image_base64": tiny_jpeg_b64})
        assert c_mode == 422
        assert err_mode["error"] == "invalid_mode"

        c_banned, err_banned = _post({"mode": "meal", "image_base64": tiny_jpeg_b64, "hint": "turkey slices"})
        assert c_banned == 422
        assert err_banned["error"] == "dietary_ban_violation"
    finally:
        srv.shutdown()
        srv.server_close()


def test_reminders_bridge_endpoints_and_cron_hooks(tmp_path: Path):
    import json
    import threading
    import urllib.error
    import urllib.request
    from http.server import ThreadingHTTPServer

    from server import create_handler

    conn = _make_db(tmp_path, "2026-11-28")
    conn.execute(
        "INSERT INTO water_logs (id, timestamp, date, amount_ml, beverage_type, source, created_at) "
        "VALUES ('w_test', '2026-11-28T10:30:00Z', '2026-11-28', 1000, 'water', 'quick_preset', '2026-11-28T10:30:00Z')"
    )
    conn.commit()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(conn))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    def _get(path: str):
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def _post(path: str, payload: dict):
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    try:
        s1, hyd = _get("/api/apps/somatic/reminders/hydration?date=2026-11-28&now=15:00&target_ml=3750")
        assert s1 == 200
        assert hyd["consumed_ml"] == 1000
        assert hyd["deficit_ml"] > 0
        assert hyd["pacing_status"] == "behind"
        assert hyd["due"] is True

        s2, etre = _get("/api/apps/somatic/reminders/etre?date=2026-11-28&now=19:00")
        assert s2 == 200
        assert etre["window_status"] == "closing_soon"
        assert etre["minutes_until_close"] == 30
        assert etre["kitchen_warning_30m"] is True

        s3, hooks = _get("/api/apps/somatic/reminders/hooks?date=2026-11-28&now=19:00")
        assert s3 == 200
        assert hooks["hook"] == "all"
        assert hooks["triggered_count"] >= 1

        s4, cron_res = _post("/api/apps/somatic/reminders/cron", {
            "hook": "etre",
            "now_hhmm": "14:15",
            "date": "2026-11-28",
            "dry_run": True,
        })
        assert s4 == 200
        assert cron_res["hook"] == "etre"
        assert cron_res["dry_run"] is True
        assert cron_res["etre"]["caffeine_allowed"] is False

        s_bad, err_bad = _post("/api/apps/somatic/reminders/cron", {"hook": "unknown_hook"})
        assert s_bad == 422
        assert err_bad["error"] == "invalid_hook"
    finally:
        srv.shutdown()
        srv.server_close()


def test_14_day_synthetic_telemetry_acceptance(tmp_path: Path, monkeypatch):
    """Simulate 14 consecutive days of user telemetry via HTTP endpoints and verify protocol state transitions."""
    import json
    import threading
    import urllib.request
    from datetime import date, timedelta
    from http.server import ThreadingHTTPServer

    import server as somatic_server

    start_date = date(2026, 11, 22)
    end_date = start_date + timedelta(days=13)  # 2026-12-05 (Day 14)
    monkeypatch.setattr(somatic_server, "_madrid_today_iso", lambda: end_date.isoformat())

    conn = _make_db(tmp_path, start_date.isoformat())
    srv = ThreadingHTTPServer(("127.0.0.1", 0), somatic_server.create_handler(conn))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    def _get(path: str):
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def _post(path: str, payload: dict):
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    try:
        # Day 1 measurement baseline (104.0 kg, 101.0 cm waist)
        c, _ = _post("/api/apps/somatic/measurements", {
            "date": start_date.isoformat(),
            "weight_kg": 104.0,
            "waist_cm": 101.0,
            "neck_cm": 41.0,
            "mutation_id": "acc_m_day1",
        })
        assert c == 200

        # Simulate 14 days of user actions
        for offset in range(14):
            d_iso = (start_date + timedelta(days=offset)).isoformat()
            is_train = offset % 2 == 0
            sleep_h = 5.2 if offset == 4 else 7.4  # Day 5 short sleep triggers Covassin defense
            steps = 8500 if offset % 3 == 0 else 4200

            c_h, _ = _post("/api/apps/somatic/habits", {
                "date": d_iso,
                "day_mode": "training" if is_train else "rest",
                "sleep_hours": sleep_h,
                "steps_count": steps,
                "tva_vacuums_done": 1,
                "etre_168_adhered": 1,
                "caffeine_before_1400": 1,
                "kitchen_closed_1930": 1,
                "screens_off_2130": 1,
                "epa_dha_2000mg": 1,
                "morning_stretch_done": 1,
                "mutation_id": f"acc_h_{offset}",
            })
            assert c_h == 200

            c_w, _ = _post("/api/apps/somatic/water", {
                "date": d_iso,
                "timestamp": f"{d_iso}T11:30:00Z",
                "amount_ml": 2800 if offset != 7 else 900,
                "beverage_type": "water",
                "mutation_id": f"acc_w_{offset}",
            })
            assert c_w == 200

            c_f, _ = _post("/api/apps/somatic/food", {
                "date": d_iso,
                "timestamp": f"{d_iso}T13:00:00Z",
                "meal_slot": "meal_1",
                "items": [{"name": "Chicken Breast + Quinoa", "grams": 320}],
                "total_kcal": 2150,
                "total_protein_g": 200,
                "total_carbs_g": 220,
                "total_fat_g": 52,
                "total_sfa_g": 18.0 if offset == 7 else 9.0,  # Day 8 intentionally high SFA during MED test
                "total_fiber_g": 28,
                "total_soluble_fiber_g": 13,
                "total_epa_dha_mg": 2200,
                "mutation_id": f"acc_f_{offset}",
            })
            assert c_f == 200

            if is_train and offset >= 7:
                # Week-2 strength + zone-2 sessions accumulate weekly MET-min
                c_wk, _ = _post("/api/apps/somatic/strength/log", {
                    "date": d_iso,
                    "workout_day": "day_1",
                    "exercise_id": "bench_press",
                    "exercise_name": "Bench Press",
                    "sets_completed": 3,
                    "reps": 8,
                    "weight_kg": 50.0 + offset,
                    "duration_min": 25,
                    "met_value": 5.5,
                    "mutation_id": f"acc_wk_{offset}",
                })
                assert c_wk == 200

            # Days 6, 7, 8 (offsets 5, 6, 7): consecutive depressed check-ins -> MED Survival
            mood_val = "depressed" if offset in (5, 6, 7) else "focused_energized"
            c_md, _ = _post("/api/apps/somatic/mood", {
                "date": d_iso,
                "period": "evening",
                "mood": mood_val,
                "mutation_id": f"acc_md_{offset}",
            })
            assert c_md == 200

        # Verify Day 5 Short-Sleep Defense state transition
        _, st_day5 = _get(f"/api/apps/somatic/state?date={(start_date + timedelta(days=4)).isoformat()}")
        assert st_day5["diagnostics"]["short_sleep_defense_active"] is True
        assert any(i["category"] == "sleep_defense" for i in st_day5["diagnostics"]["insights"])

        # Verify Day 8 MED Survival suppression of non-safety SFA warning
        _, st_day8 = _get(f"/api/apps/somatic/state?date={(start_date + timedelta(days=7)).isoformat()}")
        assert st_day8["diagnostics"]["med_survival_active"] is True
        assert st_day8["diagnostics"]["consecutive_depressed_days"] == 3
        assert st_day8["diagnostics"]["effective_day_mode"] == "med_survival"
        assert all(i["category"] not in ("lipogain_sfa", "hydration") for i in st_day8["diagnostics"]["insights"])

        # Day 14: plateau measurement (weight stable 104.0 -> 103.9 kg, waist drops 101.0 -> 99.4 cm)
        c_m14, st_day14 = _post("/api/apps/somatic/measurements", {
            "date": end_date.isoformat(),
            "weight_kg": 103.9,
            "waist_cm": 99.4,
            "neck_cm": 41.0,
            "mutation_id": "acc_m_day14",
        })
        assert c_m14 == 200
        assert st_day14["diagnostics"]["med_survival_active"] is False
        assert st_day14["diagnostics"]["weekly_met_min"] >= 400.0
        assert any(i["category"] == "plateau_filter" for i in st_day14["diagnostics"]["insights"])

        # Day 14 explicit leptin_refeed transition verifies 3000 kcal / 380g carb bump, then restore rest (236g)
        c_ref, st_ref = _post("/api/apps/somatic/habits", {
            "date": end_date.isoformat(),
            "day_mode": "leptin_refeed",
            "mutation_id": "acc_refeed_on",
        })
        assert c_ref == 200
        assert st_ref["diagnostics"]["targets"]["kcal"] == 3000
        assert st_ref["diagnostics"]["targets"]["carbs_g"] == 380

        c_rest, st_rest = _post("/api/apps/somatic/habits", {
            "date": end_date.isoformat(),
            "day_mode": "rest",
            "mutation_id": "acc_refeed_off",
        })
        assert c_rest == 200
        assert st_rest["diagnostics"]["targets"]["kcal"] == 2400
        assert st_rest["diagnostics"]["targets"]["carbs_g"] == 236
    finally:
        srv.shutdown()
        srv.server_close()





def test_db_uses_madrid_date_after_local_midnight(tmp_path: Path, monkeypatch):
    from datetime import datetime, timezone

    import db as somatic_db

    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            instant = datetime(2026, 11, 22, 23, 30, tzinfo=timezone.utc)
            return instant.astimezone(tz) if tz is not None else instant.replace(tzinfo=None)

    monkeypatch.setattr(somatic_db, "datetime", FrozenDateTime)
    conn = get_connection(tmp_path / "madrid-midnight.db")
    try:
        init_db(conn)
        assert fetch_state(conn)["today"] == "2026-11-23"
        assert conn.execute("SELECT diet_start_date FROM user_profile").fetchone()[0] == "2026-11-23"
        conn.execute(
            "INSERT INTO water_logs (id, timestamp, date, amount_ml, beverage_type, source, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("midnight-water", "2026-11-22T23:30:00Z", "2026-11-23", 250, "water", "test", "2026-11-22T23:30:00Z"),
        )
        assert fetch_state(conn)["water_today"][0]["amount_ml"] == 250
        assert any(day["date"] == "2026-11-23" for day in fetch_history_summary(conn)["days"])
    finally:
        conn.close()
