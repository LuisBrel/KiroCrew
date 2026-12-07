"""Deterministic Clinical & Diagnostic Rule Engine for Kirocrew // SOMATIC."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from db import MADRID_TZ, utc_now_iso
from nutrition import (
    DAILY_MICRONUTRIENT_TARGETS,
    compute_muscle_activation_map,
    sum_micronutrients,
)

BMR_HARD_FLOOR_KCAL = 2110
TRAINING_DAY_TARGETS = {"kcal": 2670, "protein_g": 215, "carbs_g": 282, "fat_g": 75, "sfa_cap_g": 15.0, "soluble_fiber_g": 12.0}
REST_DAY_TARGETS = {"kcal": 2400, "protein_g": 205, "carbs_g": 236, "fat_g": 70, "sfa_cap_g": 15.0, "soluble_fiber_g": 12.0}
REFEED_DAY_TARGETS = {"kcal": 3000, "protein_g": 205, "carbs_g": 380, "fat_g": 72, "sfa_cap_g": 15.0, "soluble_fiber_g": 12.0}

LOW_MOOD_TRIGGERS = {"horrible", "depressed", "sad_hurt"}
STRESS_MOODS = {"stressed", "overwhelmed", "frustrated_angry", "low_self_esteem"}


def _iso_week_start(today: date) -> date:
    """Return Monday of the ISO week containing `today`."""
    return today - timedelta(days=today.weekday())


def _parse_hour(ts: str) -> int | None:
    try:
        if not ts:
            return None
        if "T" in ts:
            norm = ts.replace("Z", "+00:00")
            dt = datetime.fromisoformat(norm)
            if dt.tzinfo is not None:
                return dt.astimezone(MADRID_TZ).hour
            return dt.hour
        return None
    except (ValueError, IndexError):
        return None


def _build_insight(
    *,
    category: str,
    severity: str,
    title: str,
    message: str,
    action_label: str | None = None,
) -> dict:
    return {
        "id": f"ins_{category}",
        "generated_at": utc_now_iso(),
        "category": category,
        "severity": severity,
        "title": title,
        "message": message,
        "action_label": action_label,
        "dismissed": False,
    }


def evaluate_diagnostics(state: dict) -> dict:
    """Evaluate rolling telemetry and return active modes, daily targets, and insights."""
    today_str = state["today"]
    today_dt = date.fromisoformat(today_str)
    profile = state["profile"]
    measurements = state.get("measurements", [])
    water_14d = state.get("water_14d", [])
    food_14d = state.get("food_14d", [])
    food_today = state.get("food_today", [])
    workouts_14d = state.get("workouts_14d", [])
    habits_14d = state.get("habits_14d", [])
    moods_14d = state.get("moods_14d", [])

    insights: list[dict] = []

    # 1. Determine today's habit row & base day mode
    habit_today = next((h for h in habits_14d if h["date"] == today_str), None)
    sleep_today = float(habit_today["sleep_hours"]) if habit_today else 7.5
    base_mode = habit_today["day_mode"] if habit_today else ("training" if today_dt.weekday() in (0, 2, 4) else "rest")

    # 2. Low-Mood / Depressed Adaptive Mode check
    moods_today = [m for m in moods_14d if m["date"] == today_str]
    latest_mood = moods_today[0]["mood"] if moods_today else None
    recent_2_stress = len(moods_today) >= 2 and all(m["mood"] in STRESS_MOODS for m in moods_today[:2])
    med_survival_active = (latest_mood in LOW_MOOD_TRIGGERS) or recent_2_stress or (base_mode == "med_survival")

    # 3-day consecutive depressed safety boundary
    depressed_dates = {m["date"] for m in moods_14d if m["mood"] == "depressed"}
    consecutive_depressed_days = sum(
        1 for offset in range(3) if (today_dt - timedelta(days=offset)).isoformat() in depressed_dates
    )

    if med_survival_active:
        insights.append(
            _build_insight(
                category="mood_adaptive",
                severity="defense_active",
                title="Minimum Effective Dose (MED) Survival Plan Active",
                message=(
                    "Rough day noted — punitive warnings are muted. Skip heavy lifting today and focus on 4 gentle anchors: "
                    "1) drink water, 2) 15-min outdoor daylight walk, 3) hit protein without stressing perfection, "
                    "4) protect tonight's 19:30 kitchen guardrail & sleep."
                ),
                action_label="View MED Anchors",
            )
        )
    if consecutive_depressed_days >= 3:
        insights.append(
            _build_insight(
                category="mood_safety",
                severity="info_reassurance",
                title="Gentle Check-In: 3+ Days Feeling Very Low",
                message=(
                    "You've logged feeling very low for 3 consecutive days. Consider reaching out to a trusted friend, "
                    "family member, or healthcare professional today (or 024 in Spain)."
                ),
            )
        )

    # 3. Covassin et al. (2022) Short-Sleep Defense (< 6.0h)
    short_sleep_today = sleep_today < 6.0
    short_sleep_7d_count = sum(
        1 for h in habits_14d
        if h["sleep_hours"] < 6.0 and date.fromisoformat(h["date"]) >= today_dt - timedelta(days=6)
    )
    if short_sleep_today:
        insights.append(
            _build_insight(
                category="sleep_defense",
                severity="defense_active",
                title="Short-Sleep Defense Activated (<6h Sleep)",
                message=(
                    "3-Step Covassin Defense: (1) Calories locked at 2,400–2,670 kcal (do NOT slash intake), "
                    "(2) Pre-log dinner & enforce hard 19:30 kitchen closure to block +308 kcal evening hyperphagia, "
                    "(3) Anchor protein >190 g to blunt ghrelin and cortisol proteolysis."
                ),
                action_label="Pre-Log Dinner",
            )
        )

    # 4. 6-Week Leptin Maintenance Refeed Check
    diet_start = date.fromisoformat(profile["diet_start_date"])
    days_on_diet = max(0, (today_dt - diet_start).days)
    in_leptin_refeed = days_on_diet > 0 and (days_on_diet % 42) < 5
    if in_leptin_refeed or base_mode == "leptin_refeed":
        insights.append(
            _build_insight(
                category="leptin_refeed",
                severity="info_reassurance",
                title="6-Week Leptin Maintenance Refeed Window",
                message="Scheduled 5-to-7-day maintenance phase (2,900–3,100 kcal/day) to restore leptin signaling and prevent metabolic plateaus.",
            )
        )

    # 5. Daily Energy & Macro Targets (never below 2,110 kcal BMR floor)
    targets: dict[str, Any]
    if in_leptin_refeed or base_mode == "leptin_refeed":
        targets = dict(REFEED_DAY_TARGETS)
    elif base_mode == "rest":
        targets = dict(REST_DAY_TARGETS)
    else:
        targets = dict(TRAINING_DAY_TARGETS)
    targets["kcal"] = max(targets["kcal"], int(profile.get("bmr_floor_kcal", BMR_HARD_FLOOR_KCAL)))

    # 6. Glycogen / Water Plateau False-Alarm Filter
    # Check >= 10d weight stall + waist drop or lifting volume
    if len(measurements) >= 2:
        latest_m = measurements[0]
        oldest_window = [
            m for m in measurements
            if (date.fromisoformat(latest_m["date"]) - date.fromisoformat(m["date"])).days >= 10
        ]
        if oldest_window:
            ref_m = oldest_window[0]
            weight_delta = latest_m["weight_kg"] - ref_m["weight_kg"]
            waist_delta = latest_m["waist_cm"] - ref_m["waist_cm"]
            rt_sessions = [
                w for w in workouts_14d
                if (w["modality"].startswith("rt_") or w["modality"] in ("day_1", "day_2", "day_3")) and w["completed"]
            ]
            if weight_delta >= -0.15 and (waist_delta <= -0.5 or len(rt_sessions) >= 3):
                insights.append(
                    _build_insight(
                        category="plateau_filter",
                        severity="info_reassurance",
                        title="False Alarm Filtered: Glycogen & Water Supercompensation",
                        message=(
                            f"Scale weight held steady ({weight_delta:+.1f} kg) while waist shifted {waist_delta:+.1f} cm "
                            "alongside resistance training. Muscle glycogen binds 3–4 g water/g while VAT continues clearing. Keep going."
                        ),
                    )
                )

    # 7. Rolling 7-day Nutrition (LIPOGAIN-2 SFA & IRAS Soluble Fiber)
    cutoff_7d = today_dt - timedelta(days=6)
    food_7d = [f for f in food_14d if date.fromisoformat(f["date"]) >= cutoff_7d]
    food_days = {f["date"] for f in food_7d}
    if food_days:
        n_days = len(food_days)
        avg_sfa = sum(f["total_sfa_g"] for f in food_7d) / n_days
        avg_sol_fiber = sum(f["total_soluble_fiber_g"] for f in food_7d) / n_days
        evening_bolus = any(
            f["total_fat_g"] > 40.0 and (_parse_hour(f["timestamp"]) or 0) >= 18
            for f in food_today
        )
        if not med_survival_active:
            if avg_sfa > 15.0 or evening_bolus:
                insights.append(
                    _build_insight(
                        category="lipogain_sfa",
                        severity="warning",
                        title="LIPOGAIN-2 Saturated Fat Cap Exceeded",
                        message=(
                            f"SFA averaged {avg_sfa:.1f} g/day (cap <15 g/day). "
                            "Swap butter/processed fats for wild salmon, walnuts, pumpkin seeds, or EVOO to protect liver fat clearance."
                        ),
                    )
                )
            if avg_sol_fiber < 12.0:
                insights.append(
                    _build_insight(
                        category="fiber",
                        severity="warning",
                        title="Viscous Soluble Fiber Below 12 g Floor",
                        message=(
                            f"Soluble fiber averaged {avg_sol_fiber:.1f} g/day (IRAS target ≥12 g/day). "
                            "Add 5–10 g psyllium husk, oats, or black beans."
                        ),
                    )
                )

    # 8. Hydration Pacing & Evening Skew
    water_7d = [w for w in water_14d if date.fromisoformat(w["date"]) >= cutoff_7d]
    water_days = {w["date"] for w in water_7d}
    avg_water_7d_l = 0.0
    late_water_pct = 0.0
    if water_days:
        total_7d_ml = sum(w["amount_ml"] for w in water_7d)
        avg_water_7d_l = round((total_7d_ml / len(water_days)) / 1000.0, 2)
        late_ml = sum(w["amount_ml"] for w in water_7d if (_parse_hour(w["timestamp"]) or 0) >= 18)
        late_water_pct = round((late_ml / total_7d_ml * 100.0) if total_7d_ml > 0 else 0.0, 1)
        if not med_survival_active and avg_water_7d_l < 3.5 and (len(water_days) >= 2 or late_water_pct > 45.0):
            insights.append(
                _build_insight(
                    category="hydration",
                    severity="warning",
                    title="Hydration Pacing & Evening Skew",
                    message=(
                        f"Hydration averaged {avg_water_7d_l:.2f} L/day (target 3.5–4.0 L) with {late_water_pct:.0f}% after 18:00. "
                        "Front-load 500 ml at 07:00 and taper 90 min before 23:00 sleep."
                    ),
                )
            )

    # 9. Xu et al. (2026) Weekly MET-Minute U-Curve (ISO Mon-Sun week)
    week_start = _iso_week_start(today_dt)
    weekly_met_min = sum(
        float(w["met_minutes"])
        for w in workouts_14d
        if w["completed"] and date.fromisoformat(w["date"]) >= week_start
    )
    if weekly_met_min > 1420:
        insights.append(
            _build_insight(
                category="overtraining",
                severity="warning",
                title="MET-Min Overtraining Ceiling (>1,420)",
                message=(
                    f"Weekly structured load is {weekly_met_min:.0f} MET-min (>1,420 cortisol regression threshold). "
                    "Take a parasympathetic recovery day to prevent HPA-axis cortisol blunting."
                ),
            )
        )
    elif 950 <= weekly_met_min <= 1250:
        insights.append(
            _build_insight(
                category="overtraining",
                severity="positive",
                title="Xu et al. Optimal VAT-Loss Zone (1,100 MET-Min)",
                message=f"Weekly structured volume is {weekly_met_min:.0f} MET-min — right inside the peak VAT mobilization sweet spot.",
            )
        )
    elif today_dt.weekday() >= 3 and weekly_met_min < 430 and not med_survival_active:
        # Evaluated Thu-Sun (ISO Mon-Sun accumulator) so early-week Mon-Wed aren't falsely flagged
        insights.append(
            _build_insight(
                category="overtraining",
                severity="warning",
                title="Weekly MET-Min Below 430 Statistical Threshold",
                message=f"ISO-week structured load is {weekly_met_min:.0f} MET-min (minimum significance threshold: 430 MET-min/wk).",
            )
        )

    # 10. Micronutrient Gaps, Organ Alerts & 19-Zone Muscle Activation Map
    water_today = state.get("water_today", [])
    water_today_ml = sum(int(w.get("amount_ml", 0) or 0) for w in water_today)
    hydration_pct = round(min(100.0, (water_today_ml / 3750.0) * 100.0), 1)
    hydration_critical = hydration_pct < 40.0
    hydration_blocks = {"morning_ml": 0, "afternoon_ml": 0, "evening_ml": 0}
    for w in water_today:
        hr = _parse_hour(str(w.get("timestamp") or ""))
        amt = int(w.get("amount_ml", 0) or 0)
        if hr is None or hr < 12:
            hydration_blocks["morning_ml"] += amt
        elif hr < 18:
            hydration_blocks["afternoon_ml"] += amt
        else:
            hydration_blocks["evening_ml"] += amt

    steps_today = int(habit_today["steps_count"]) if habit_today else 0
    commute_to_work = bool(habit_today.get("commute_to_work")) if habit_today else False
    commute_to_home = bool(habit_today.get("commute_to_home")) if habit_today else False
    commute_km = round((3.1 if commute_to_work else 0.0) + (3.1 if commute_to_home else 0.0), 1)
    morning_stretch_done = bool(habit_today.get("morning_stretch_done")) if habit_today else False

    if steps_today >= 10000:
        activity_tier = "optimal"
    elif steps_today >= 7000 or commute_km >= 6.2:
        activity_tier = "active_commuter"
    elif steps_today >= 3500 or commute_km >= 3.1:
        activity_tier = "light"
    else:
        activity_tier = "sedentary"

    worked_out_today = any(w.get("completed") and w.get("date") == today_str for w in workouts_14d)
    sedentary_stagnation = activity_tier == "sedentary" and not worked_out_today
    stiffness_warning_active = not morning_stretch_done

    if not in_leptin_refeed and base_mode != "leptin_refeed" and not med_survival_active:
        if worked_out_today:
            targets["kcal"] = 2670
            targets["kcal_reason"] = "Training session logged"
        elif activity_tier in ("active_commuter", "optimal"):
            targets["kcal"] = 2550 if base_mode == "training" else 2450
            targets["kcal_reason"] = "Active commuter / 7k+ steps"
        elif activity_tier == "light":
            targets["kcal"] = 2400
            targets["kcal_reason"] = "1 commute leg / light activity"
        else:
            targets["kcal"] = 2300
            targets["kcal_reason"] = "No commute / <3.5k steps — trimmed for VAT deficit"
        if short_sleep_today:
            targets["kcal"] = max(2400, min(2670, targets["kcal"]))
            targets["kcal_reason"] = "Short-Sleep Defense (2,400–2,670 kcal)"
        targets["kcal"] = max(targets["kcal"], int(profile.get("bmr_floor_kcal", BMR_HARD_FLOOR_KCAL)))

    micros_today = sum_micronutrients(food_today)
    micros_today["epa_dha_mg"] = round(sum(float(f.get("total_epa_dha_mg", 0) or 0) for f in food_today), 1)

    nutrient_coverage: list[dict] = []
    nutrient_gaps: list[dict] = []
    missing_brain: list[str] = []
    mg_multiplier = 1.15 if short_sleep_today else 1.0

    for key, spec in DAILY_MICRONUTRIENT_TARGETS.items():
        target = spec["target"] * (mg_multiplier if key == "magnesium_mg" else 1.0)
        val = float(micros_today.get(key, 0.0))
        pct = round(min(100.0, (val / target) * 100.0), 1) if target > 0 else 100.0
        ratio = val / target if target > 0 else 1.0
        coverage = {
            "key": key,
            "label": spec["label"],
            "cluster": spec["cluster"],
            "value": val,
            "target": round(target, 1),
            "unit": spec["unit"],
            "pct": pct,
            "swap": spec["swap"],
            "alternatives": spec.get("alternatives", []),
        }
        nutrient_coverage.append(coverage)
        if ratio < 0.60:
            nutrient_gaps.append(coverage)
            if spec["cluster"] == "brain":
                missing_brain.append(spec["label"])
        elif short_sleep_today and spec["cluster"] == "brain" and ratio < 0.80:
            missing_brain.append(spec["label"])

    has_logged_food_today = len(food_today) > 0
    brain_deficit_active = (
        (has_logged_food_today and len(missing_brain) >= 2)
        or (short_sleep_today and len(missing_brain) >= 1)
        or (hydration_critical and ("Magnesium" in missing_brain or "Choline" in missing_brain))
    )

    if brain_deficit_active and not med_survival_active:
        insights.append(
            _build_insight(
                category="brain_deficit",
                severity="warning",
                title="Brain & CNS Processing Deficit Signal",
                message=(
                    f"Low {', '.join(missing_brain[:3]) or 'cognitive micronutrients'}"
                    f"{' + <6h sleep' if short_sleep_today else ''}. "
                    "Add 2 whole eggs (Choline), 150g wild salmon (EPA/DHA), or 150g steamed spinach (Magnesium)."
                ),
            )
        )

    if sedentary_stagnation and not med_survival_active:
        insights.append(
            _build_insight(
                category="sedentary_warning",
                severity="warning",
                title="Low-Movement Stagnation Risk",
                message=(
                    f"Only {steps_today:,} steps ({commute_km:.1f} km commute) and no structured training today. "
                    "Walk the Carrer de Rosselló 300 ↔ Carrer de Pallars 196 commute (3.1 km / ~4,000 steps) to restore LPL lipid clearance."
                ),
            )
        )

    if stiffness_warning_active and not med_survival_active:
        insights.append(
            _build_insight(
                category="stiffness_warning",
                severity="warning",
                title="Morning Mobility Not Done — Stiffness Risk",
                message=(
                    "You haven't completed your 12-step morning crocodile stretch routine today. "
                    "Expect cervical neck, lumbar spine, and hip-flexor stiffness until decompressed."
                ),
            )
        )

    muscle_activation_map = compute_muscle_activation_map(workouts_14d, today_str)

    critical_nutrient_alarms = [
        g["key"]
        for g in nutrient_gaps
        if g["pct"] < 40.0 and g["cluster"] in ("brain", "electrolytes")
    ]

    return {
        "effective_day_mode": "med_survival" if med_survival_active else ("leptin_refeed" if in_leptin_refeed else base_mode),
        "short_sleep_defense_active": short_sleep_today,
        "short_sleep_7d_count": short_sleep_7d_count,
        "med_survival_active": med_survival_active,
        "consecutive_depressed_days": consecutive_depressed_days,
        "weekly_met_min": round(weekly_met_min, 1),
        "targets": targets,
        "insights": insights,
        "micronutrients_today": micros_today,
        "nutrient_gaps": nutrient_gaps,
        "nutrient_coverage": nutrient_coverage,
        "nutrient_alarm_count": len(nutrient_gaps),
        "critical_nutrient_alarms": critical_nutrient_alarms,
        "brain_deficit_active": brain_deficit_active,
        "missing_brain_nutrients": missing_brain,
        "hydration_pct": hydration_pct,
        "hydration_critical": hydration_critical,
        "sedentary_stagnation": sedentary_stagnation,
        "stiffness_warning_active": stiffness_warning_active,
        "commute_km": commute_km,
        "activity_tier": activity_tier,
        "muscle_activation_map": muscle_activation_map,
        "avg_water_7d_l": avg_water_7d_l,
        "late_water_pct": late_water_pct,
        "days_until_leptin_refeed": 0 if in_leptin_refeed else (42 - (days_on_diet % 42)),
        "hydration_blocks": hydration_blocks,
    }
