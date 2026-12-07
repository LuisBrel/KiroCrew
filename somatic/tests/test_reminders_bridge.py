"""Verify reminder timing and the shared GET/POST hook validation."""

from __future__ import annotations

import sqlite3

import pytest
from conftest import API_PREFIX, SomaticClient
from reminders_bridge import evaluate_cron_hooks, evaluate_hydration_pacing


@pytest.mark.parametrize(
    ("now", "consumed", "status", "due"),
    [
        ("00:00", 0, "on_track", False),
        ("03:00", 0, "on_track", False),
        ("06:59", 0, "on_track", False),
        ("07:00", 0, "behind", True),
        ("08:30", 100, "behind", True),
        ("15:00", 2250, "on_track", False),
        ("22:00", 2250, "taper_window", False),
    ],
)
def test_hydration_pacing(now: str, consumed: int, status: str, due: bool) -> None:
    pacing = evaluate_hydration_pacing([{"amount_ml": consumed}], now_hhmm=now)
    assert pacing["pacing_status"] == status
    assert pacing["due"] is due
    assert pacing["target_ml"] == 3750


def test_hook_respects_profile_and_quiet_hours(api: SomaticClient, db_conn: sqlite3.Connection) -> None:
    profile = {"caffeine_cutoff": "15:15", "screen_off_time": "22:15"}
    db_conn.execute("UPDATE user_profile SET caffeine_cutoff = ?, screen_off_time = ?", tuple(profile.values()))
    db_conn.commit()
    response = api.request("GET", f"{API_PREFIX}/reminders/etre?now=21:50")
    assert response.status == 200
    assert response.json()["screens_off"] == "22:15"
    assert response.json()["minutes_until_screens_off"] == 25
    result = evaluate_cron_hooks(
        {"profile": profile, "water_today": [{"timestamp": "2026-12-04T21:00:00+01:00", "amount_ml": 300}]},
        now_hhmm="03:00",
    )
    assert result["hydration"]["due"] is False
    assert result["triggered_hooks"] == []
    result = evaluate_cron_hooks({"profile": profile}, now_hhmm="15:00", hook="etre")
    assert result["etre"]["caffeine_cutoff"] == "15:15"
    assert result["triggered_hooks"][0]["notification_type"] == "caffeine_cutoff_30m"


@pytest.mark.parametrize(("value", "error"), [("50", "out_of_range_target_ml"), ("8001", "out_of_range_target_ml"), ("1e3", "invalid_target_ml"), ("", "invalid_target_ml")])
def test_get_and_post_reject_target_identically(api: SomaticClient, value: str, error: str) -> None:
    get_hook = api.request("GET", f"{API_PREFIX}/reminders/hooks?target_ml={value}")
    get_hydration = api.request("GET", f"{API_PREFIX}/reminders/hydration?target_ml={value}")
    post_hook = api.request("POST", f"{API_PREFIX}/reminders/cron", {"target_ml": value})
    assert get_hook.status == get_hydration.status == post_hook.status == 422
    assert get_hook.json() == get_hydration.json() == post_hook.json()
    assert post_hook.json()["error"] == error
    assert post_hook.json()["field"] == "target_ml"


@pytest.mark.parametrize("value", [True, float("inf"), float("nan"), 3750.9])
def test_non_integer_post_target_returns_validation_error(api: SomaticClient, value: object) -> None:
    response = api.request("POST", f"{API_PREFIX}/reminders/hooks", {"target_ml": value})
    assert response.status == 422
    assert response.json()["error"] == "invalid_target_ml"
