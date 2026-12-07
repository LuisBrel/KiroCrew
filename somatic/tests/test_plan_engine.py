"""Cover catalog parity, pantry snapshots, and weekly plan accounting."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import date, timedelta

import pytest
from conftest import ROOT
from nutrition import DAILY_MICRONUTRIENT_TARGETS, EXERCISE_MUSCLES
from plan_engine import (
    DEFAULT_FOOD_CATALOG,
    DietaryViolation,
    compute_daily_intake_and_audit,
    compute_exposure_and_frequency,
    compute_week_plan_and_shopping,
    enrich_food_payload_from_catalog,
    fetch_custom_foods,
    log_planned_meal,
    normalize_additives,
    restore_pantry_for_ref,
    save_label_catalog,
    seed_plan_defaults,
    update_meal_plan_entry,
    validate_food_allowed,
    validate_label,
)

DAY = "2026-11-24"
CATALOG = {row["id"]: row for row in DEFAULT_FOOD_CATALOG}


@pytest.mark.parametrize(
    ("overrides", "expect"),
    [
        ({"total_sugar_g": 6}, (6, 0, 800)),
        ({"total_sodium_mg": 35}, (2.4, 0, 35)),
        ({"total_added_sugar_g": 2}, (2.4, 2, 800)),
    ],
)
def test_catalog_nutrients_fill_independently(db_conn: sqlite3.Connection, overrides: dict, expect: tuple) -> None:
    payload = {"items": [{"food_id": "lidl_hummus_clasico", "grams": 200}], **overrides}
    enriched = enrich_food_payload_from_catalog(db_conn, payload)
    assert (enriched["total_sugar_g"], enriched["total_added_sugar_g"], enriched["total_sodium_mg"]) == expect
    assert enriched["nova_group"] == 3
    assert "E202" in enriched["additives_json"]


def test_nova_counts_empty_and_unitemized_food_calories_once(db_conn: sqlite3.Connection) -> None:
    db_conn.executemany(
        """
        INSERT INTO food_logs (
            id, timestamp, date, meal_slot, items_json, total_kcal, total_protein_g, total_carbs_g, total_fat_g,
            total_sfa_g, total_fiber_g, total_soluble_fiber_g, total_epa_dha_mg, nova_group, source, created_at
        )
        VALUES (?, ?, ?, 'meal_1', ?, ?, 0, 0, 0, 0, 0, 0, 0, ?, 'manual', ?)
        """,
        [
            ("empty", DAY, DAY, "[]", 100, 1, DAY),
            ("mixed", DAY, DAY, '[{"name":"Custom A","kcal":25},{"name":"Custom B"},{"name":"Custom C"}]', 300, 4, DAY),
        ],
    )
    summary = compute_daily_intake_and_audit(db_conn, DAY, {})
    assert summary["audit"]["nova_kcal_pct"] == {"1": 25, "2": 0, "3": 0, "4": 75}


def test_update_builtin_label_preserves_micronutrients_source_and_edit(db_conn: sqlite3.Connection) -> None:
    food_id = "milbona_skyr_natural"
    original = CATALOG[food_id]["micronutrients_per_100g"]
    label = validate_label({
        "name": "Skyr Natural, verified", "kcal_per_100g": 60, "default_pack_grams": 150,
        "micronutrients_per_100g": {"calcium_mg": 144, "vitamin_c_mg": 2},
    })
    assert save_label_catalog(db_conn, label, "label_scan", food_id) == food_id
    # Startup should keep the verified edit and the picker should use it.
    seed_plan_defaults(db_conn)
    item, = fetch_custom_foods(db_conn)
    assert item["id"] == food_id
    assert item["source"] == "catalog"
    assert item["name"] == label["name"]
    assert item["default_pack_grams"] == 150
    expected = {**original, "calcium_mg": 144, "vitamin_c_mg": 2}
    assert item["micronutrients_per_100g"] == label["micronutrients_per_100g"] == expected
    empty_micros = validate_label({"name": label["name"]})
    save_label_catalog(db_conn, empty_micros, "custom", food_id)
    assert fetch_custom_foods(db_conn)[0]["micronutrients_per_100g"] == expected


@pytest.mark.parametrize(("part", "parent"), [
    ("sfa_per_100g", "fat_per_100g"),
    ("added_sugar_per_100g", "total_sugar_per_100g"),
])
def test_verified_label_requires_parent_macro_for_nonzero_sub_macro(part: str, parent: str) -> None:
    data = {"name": "Dip", part: 1.0}
    with pytest.raises(ValueError, match=f"inconsistent_{part}"):
        validate_label(data)
    assert validate_label(data, allow_partial=True)[part] == 1
    with pytest.raises(ValueError, match=f"inconsistent_{part}"):
        validate_label({**data, parent: 0.5}, allow_partial=True)


@pytest.mark.parametrize("data", [{"name": "Chia dip"}, {"name": "Dip", "ingredients_text": "Chickpeas, chia"}])
def test_label_validation_rejects_excluded_foods(data: dict) -> None:
    with pytest.raises(DietaryViolation, match="chia"):
        validate_label(data)


def put_exposure_log(
    conn: sqlite3.Connection, log_id: str, day: str, items: list[dict], kcal: float, nova: int,
    additives: list | None = None,
) -> None:
    conn.execute(
        """INSERT INTO food_logs (
            id, timestamp, date, meal_slot, items_json, total_kcal, total_protein_g, total_carbs_g, total_fat_g,
            total_sfa_g, total_fiber_g, total_soluble_fiber_g, total_epa_dha_mg, nova_group, additives_json, source, created_at
        ) VALUES (?, ?, ?, 'meal_2', ?, ?, 0, 0, 0, 0, 0, 0, 0, ?, ?, 'manual', ?)""",
        (log_id, day, day, json.dumps(items), kcal, nova, json.dumps(additives or []), day),
    )


def test_rolling_nova_credits_manual_calories_and_keeps_unknown_label_calories(db_conn: sqlite3.Connection) -> None:
    put_exposure_log(db_conn, "manual", DAY, [{"name": "Homemade bowl", "grams": 300}], 550, 1)
    put_exposure_log(db_conn, "unitemized", DAY, [], 250, 3)
    put_exposure_log(db_conn, "unknown", DAY, [{"name": "Unknown food", "nova_group": None, "additives": []}], 200, 1)
    stats = compute_exposure_and_frequency(db_conn, DAY)["chemical_exposure"]
    assert stats["nova_7d_kcal_pct"] == {"nova_1": 55, "nova_2": 0, "nova_3": 25, "nova_4": 0}
    assert stats["unclassified_7d_kcal_pct"] == 20


def test_additive_free_streak_crosses_week_and_stops_on_older_exposure(db_conn: sqlite3.Connection) -> None:
    today = date.fromisoformat(DAY)
    for offset in range(17):
        day = (today - timedelta(days=offset)).isoformat()
        put_exposure_log(db_conn, day, day, [], 100, 1, [{"code": "e-330"}] if offset == 15 else None)
    stats = compute_exposure_and_frequency(db_conn, DAY)["chemical_exposure"]
    assert stats["additive_free_streak"] == 15
    assert stats["additive_free_days_7d"] == stats["logged_days_7d"] == 7
    additive, = stats["additives"]
    assert (additive["code"], additive["count_7d"], additive["count_30d"]) == ("E330", 0, 1)


def test_legacy_additives_are_normalized_and_attributed_once(db_conn: sqlite3.Connection) -> None:
    put_exposure_log(db_conn, "legacy", DAY, [{
        "name": "Chocolate", "kcal": 100, "nova_group": 3,
        "additives": [None, "E322", {}, {"code": " e - 322 "}, {"code": "e322"}],
    }], 100, 3, [None, {}, {"code": "E322"}, {"code": ""}])
    rolling, = compute_exposure_and_frequency(db_conn, DAY)["chemical_exposure"]["additives"]
    assert (rolling["code"], rolling["category"], rolling["count_7d"]) == ("E322", "emulsifier", 1)
    assert rolling["sources_7d"] == {"Chocolate": 1}
    daily = compute_daily_intake_and_audit(db_conn, DAY, {})["audit"]
    additive, = daily["additives_tally"]
    assert (additive["code"], additive["count"], additive["sources"]) == ("E322", 1, ["Chocolate"])


def test_e322_and_named_additives_have_catalog_categories() -> None:
    additives = normalize_additives([], "Lecitina de soja, ácido ascórbico, E516, E900")
    assert {a["code"]: a["category"] for a in additives} == {
        "E322": "emulsifier", "E300": "antioxidant", "E516": "firming agent", "E900": "antifoaming agent",
    }
    for food_id in ("dark_chocolate_85", "whey_protein_isolate"):
        additive, = CATALOG[food_id]["additives"]
        assert (additive["code"], additive["category"]) == ("E322", "emulsifier")


def test_log_and_restore_pantry_excludes_logged_meal_from_week_need(db_conn: sqlite3.Connection) -> None:
    before = compute_week_plan_and_shopping(db_conn, 1, DAY)
    meal = next(m for day in before["days"] for m in day["meals"] if any(i["food_id"] == "eggs_whole_cooked" for i in m["items"]))
    eggs = next(item for item in meal["items"] if item["food_id"] == "eggs_whole_cooked")
    initial = next(item for item in before["pantry"] if item["food_id"] == eggs["food_id"])
    result = log_planned_meal(db_conn, meal["id"], DAY)
    next_day = compute_week_plan_and_shopping(db_conn, 1, "2026-11-25")
    remaining = next(item for item in next_day["pantry"] if item["food_id"] == eggs["food_id"])
    assert remaining["weekly_need_grams"] == initial["weekly_need_grams"] - eggs["planned_grams"]
    assert remaining["stock_grams"] == initial["stock_grams"] - eggs["planned_grams"]
    restore_pantry_for_ref(db_conn, result["food_log_id"])
    db_conn.execute("DELETE FROM food_logs WHERE id = ?", (result["food_log_id"],))
    restored = compute_week_plan_and_shopping(db_conn, 1, DAY)
    assert restored["pantry"] == before["pantry"]


def test_meal_edit_propagates_to_matching_future_weeks(db_conn: sqlite3.Connection) -> None:
    entry = db_conn.execute("SELECT id, day_of_week, meal_slot FROM meal_plan_entries WHERE week_number = 2 LIMIT 1").fetchone()
    def grams(week: int) -> list[dict]:
        return [dict(row) for row in db_conn.execute(
            """SELECT i.food_id, i.planned_grams FROM meal_plan_entries e JOIN meal_plan_items i ON e.id=i.meal_entry_id
            WHERE e.week_number=? AND e.day_of_week=? AND e.meal_slot=?""",
            (week, entry["day_of_week"], entry["meal_slot"]),
        )]
    prior = grams(1)
    replacement = [{"food_id": "quinoa_dry", "planned_grams": 42.5}]
    update_meal_plan_entry(db_conn, entry["id"], replacement, apply_to_future_weeks=True)
    assert grams(1) == prior
    assert grams(2) == grams(3) == grams(24) == replacement

    with pytest.raises(ValueError, match="meal_requires_positive_grams"):
        update_meal_plan_entry(db_conn, entry["id"], [{"food_id": "quinoa_dry", "planned_grams": 0}])
    with pytest.raises(ValueError, match="invalid_planned_grams"):
        update_meal_plan_entry(db_conn, entry["id"], [{"food_id": "quinoa_dry", "planned_grams": float("nan")}])
    assert grams(2) == replacement


def test_food_catalog_ui_ids_and_nutrient_values_match_backend() -> None:
    source = (ROOT / "ui" / "src" / "nutritionDb.ts").read_text()
    fields = {
        "kcal": "kcal_per_100g", "protein_g": "protein_per_100g", "fat_g": "fat_per_100g",
        "carbs_g": "carbs_per_100g", "sfa_g": "sfa_per_100g", "fiber_g": "fiber_per_100g",
        "soluble_fiber_g": "soluble_fiber_per_100g", "epa_dha_mg": "epa_dha_mg_per_100g",
    }
    ui_foods = dict(re.findall(r"id: '([^']+)',(.*?)(?=\n  },)", source, re.DOTALL))
    assert set(ui_foods) == set(CATALOG)
    for food_id, entry in ui_foods.items():
        backend = CATALOG[food_id]
        expected = {ui: backend[key] for ui, key in fields.items()} | backend["micronutrients_per_100g"]
        values = {key: float(value) for key, value in re.findall(r"\b(\w+): ([\d.]+)", entry)}
        assert {key: values[key] for key in expected} == expected, food_id
        assert validate_food_allowed(backend["name"], backend["ingredients_text"])[0], food_id
    referenced = {item["food_id"] for target in DAILY_MICRONUTRIENT_TARGETS.values() for item in target["alternatives"]}
    assert referenced <= set(CATALOG)


def test_exercise_program_muscles_match_backend_for_every_ui_exercise() -> None:
    source = (ROOT / "ui" / "src" / "workoutProgram.ts").read_text()
    entries = re.findall(r"id: '([^']+)'(?:(?!\bid: ').)*?primary_muscles: \[([^\]]*)\],\s*secondary_muscles: \[([^\]]*)\]", source, re.DOTALL)
    ids = {key for key, _, _ in entries}
    assert ids == set(EXERCISE_MUSCLES) - {"squat", "rdl", "trap_deadlift", "lat_pulldown", "cable_row", "overhead_press"}
    for key, primary, secondary in entries:
        assert set(re.findall(r"'([^']+)'", f"{primary}, {secondary}")) == set(EXERCISE_MUSCLES[key]), key


def test_exposure_tracks_rolling_windows_and_cumulative_hummus_grams(db_conn: sqlite3.Connection) -> None:
    item = {"food_id": "lidl_hummus_clasico", "name": "Lidl Hummus Clásico", "grams": 50}
    enriched = enrich_food_payload_from_catalog(db_conn, {"items": [item]})
    assert enriched["total_sugar_g"] == 0.6
    assert enriched["total_added_sugar_g"] == 0
    assert enriched["total_sodium_mg"] == 200
    potato = enrich_food_payload_from_catalog(db_conn, {"items": [{"food_id": "potato_oven_190c", "grams": 100}]})
    rows = [
        ("outside", "2026-10-25", enriched, 136),
        ("monthly", "2026-10-26", enriched, 136),
        ("weekly", "2026-11-18", enriched, 136),
        ("hummus", "2026-11-22", enriched, 136),
        ("potato", "2026-11-23", potato, 112),
        ("potato_today", DAY, potato, 112),
        ("future", "2026-11-25", enriched, 136),
    ]
    for log_id, day, entry, kcal in rows:
        db_conn.execute(
            """INSERT INTO food_logs (
                id, timestamp, date, meal_slot, items_json, total_kcal, total_protein_g, total_carbs_g, total_fat_g,
                total_sfa_g, total_fiber_g, total_soluble_fiber_g, total_epa_dha_mg, nova_group, additives_json, source, created_at
            ) VALUES (?, ?, ?, 'meal_2', ?, ?, 0, 0, 0, 0, 0, 0, 0, ?, ?, 'manual', ?)""",
            (log_id, day, day, entry["items_json"], kcal, entry["nova_group"], entry["additives_json"], day),
        )
    stats = compute_exposure_and_frequency(db_conn, DAY)
    foods = stats["food_frequency"]
    assert foods["diversity_7d"] == foods["diversity_30d"] == 2
    hummus = next(food for food in foods["top_foods"] if food["food_id"] == item["food_id"])
    assert (hummus["count_7d"], hummus["count_30d"], hummus["days_7d"]) == (2, 3, 2)
    assert (hummus["total_grams_7d"], hummus["total_grams_30d"], hummus["last_date"]) == (100, 150, "2026-11-22")
    exposure = stats["chemical_exposure"]
    preservative = next(additive for additive in exposure["additives"] if additive["code"] == "E202")
    assert (preservative["count_7d"], preservative["count_30d"]) == (2, 3)
    assert preservative["sources_7d"] == {CATALOG[item["food_id"]]["name"]: 2}
    assert exposure["nova_7d_kcal_pct"]["nova_3"] > exposure["nova_7d_kcal_pct"]["nova_1"]
    assert exposure["additive_free_days_7d"] == exposure["additive_free_streak"] == 2
    assert exposure["logged_days_7d"] == 4
