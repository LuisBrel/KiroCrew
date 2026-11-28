"""life-os engine: state thresholds, sprint math, logging and memory.

Deterministic and offline: every test points LIFEOS_DATA at a temporary
directory, so the suite never reads or writes the owner's real log.
"""

from __future__ import annotations

import importlib.util
import json
import os
from datetime import date, timedelta
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1]
SCRIPT = APP / "skills" / "life-os" / "scripts" / "lifeos.py"


def load(tmp_path, monkeypatch):
    monkeypatch.setenv("LIFEOS_DATA", str(tmp_path / "data"))
    spec = importlib.util.spec_from_file_location("lifeos_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_state_thresholds(tmp_path, monkeypatch):
    m = load(tmp_path, monkeypatch)
    assert m.compute_state(7.5, 3)[0] == "GREEN"
    assert m.compute_state(6.5, 5)[0] == "GREEN"
    assert m.compute_state(6.0, 3)[0] == "YELLOW"
    assert m.compute_state(7.0, 6)[0] == "YELLOW"
    assert m.compute_state(5.0, 3)[0] == "RED"
    assert m.compute_state(7.0, 8)[0] == "RED"
    assert m.compute_state(5.0, 9)[0] == "RED"
    # Unknown inputs must not invent a crisis.
    assert m.compute_state(None, None)[0] == "GREEN"


def test_plan_falls_back_to_green_and_weekend_has_one_shape(tmp_path, monkeypatch):
    m = load(tmp_path, monkeypatch)
    m.ensure()
    monday = date(2026, 11, 16)
    saturday = date(2026, 11, 21)
    assert m.blocks_for(monday, "GREEN")
    assert m.blocks_for(monday, "YELLOW")[0]["id"] == "hang"
    assert m.blocks_for(monday, "RED")[0]["id"] == "reset"
    assert [b["id"] for b in m.blocks_for(saturday, "GREEN")][0] == "spine"
    assert m.blocks_for(saturday, "RED") == m.blocks_for(saturday, "GREEN")


def test_sprint_line_and_pace_are_computed_from_the_start_date(tmp_path, monkeypatch):
    m = load(tmp_path, monkeypatch)
    monkeypatch.setattr(m, "today", lambda: date(2026, 11, 13))
    m.ensure()
    start = (m.today() - timedelta(days=4)).isoformat()
    s = m.sprint()
    s["start"] = start
    m.write_json(m.sprint_path(), s)
    assert m.sprint_day(s) == 5
    line = m.sprint_line(s)
    assert "day 5/14" in line
    assert "~%.1f days per unit" % ((14 - 5 + 1) / 4.0) in line
    assert "2.14 ECTS/week" in m.pace_line(s) or "2.1" in m.pace_line(s)


def test_pace_uses_current_targets_and_computes_slack(tmp_path, monkeypatch):
    m = load(tmp_path, monkeypatch)
    today = date(2026, 11, 13)
    monkeypatch.setattr(m, "today", lambda: today)
    monkeypatch.setattr(m, "targets", lambda: {"ects_remaining": 7, "ects_per_module": 5,
                                              "graduation": (today + timedelta(weeks=10)).isoformat()})
    line = m.pace_line({})
    assert "7 ECTS" in line
    assert "0.70 ECTS/week" in line
    assert "2 modules at 5 ECTS" in line
    assert "~6.0 weeks of slack" in line
    monkeypatch.setattr(m, "targets", lambda: {"ects_remaining": 7, "ects_per_module": 5,
                                              "graduation": (today + timedelta(weeks=2)).isoformat()})
    assert "~2.0 weeks after graduation" in m.pace_line({})


def test_log_writes_daily_record_and_sheet_row(tmp_path, monkeypatch):
    m = load(tmp_path, monkeypatch)
    assert m.main(["log", "--sleep", "7.5", "--stress", "3", "--weight", "104",
                   "--walk", "3.1", "--lift", "upper-a", "--iu-morning-h", "2.5",
                   "--iu-examples", "5", "--pages", "20", "--german", "20",
                   "--violin", "25", "--protein", "200", "--diet", "1", "--clean", "1"]) == 0
    rec = json.loads((m.DATA / "daily" / (m.today().isoformat() + ".json")).read_text())
    assert rec["alert_state"] == "GREEN"
    assert rec["score"] == 100
    rows = (m.DATA / "kpi.csv").read_text().splitlines()
    assert rows[0].startswith("Date,Alert_State")
    assert len(rows) == 2
    assert ",100" in rows[1]


def test_partial_log_preserves_earlier_fields(tmp_path, monkeypatch):
    m = load(tmp_path, monkeypatch)
    m.main(["log", "--sleep", "7", "--stress", "4", "--weight", "104.2"])
    m.main(["log", "--violin", "25"])
    rec = json.loads((m.DATA / "daily" / (m.today().isoformat() + ".json")).read_text())
    assert rec["weight_kg"] == 104.2
    assert rec["violin_min"] == 25
    assert rec["alert_state"] == "GREEN"


def test_json_flag_works_before_or_after_the_subcommand(tmp_path, monkeypatch, capsys):
    m = load(tmp_path, monkeypatch)
    m.main(["--json", "status"])
    first = json.loads(capsys.readouterr().out)
    m.main(["status", "--json"])
    second = json.loads(capsys.readouterr().out)
    assert first["alert_state"] == second["alert_state"] == "GREEN"
    assert "next" in first


def test_learn_appends_once_per_call(tmp_path, monkeypatch, capsys):
    m = load(tmp_path, monkeypatch)
    m.main(["learn", "red days follow a fight, not a missed workout"])
    m.main(["learn", "German before 16:45 survives; after 21:00 does not"])
    text = (m.DATA / "memory.md").read_text()
    assert text.count("- 2026-") >= 1
    assert text.count("German before 16:45") == 1
    capsys.readouterr()


def test_review_reports_a_one_day_sample_without_false_misses(tmp_path, monkeypatch, capsys):
    m = load(tmp_path, monkeypatch)
    m.main(["log", "--sleep", "7.5", "--stress", "2", "--pages", "20",
            "--german", "20", "--violin", "25", "--walk", "3.1"])
    capsys.readouterr()
    m.main(["review"])
    out = capsys.readouterr().out
    assert "reading under" not in out
    assert "German under" not in out


def test_streak_counts_consecutive_non_zero_days(tmp_path, monkeypatch):
    m = load(tmp_path, monkeypatch)
    m.ensure()
    for offset in (0, 1, 2):
        d = m.today() - timedelta(days=offset)
        m.write_json(m.DATA / "daily" / (d.isoformat() + ".json"),
                     {"date": d.isoformat(), "walk_km": 3.1})
    assert m.streak(m.rows(30)) == 3
    gap = m.today() - timedelta(days=5)
    m.write_json(m.DATA / "daily" / (gap.isoformat() + ".json"),
                 {"date": gap.isoformat(), "walk_km": 3.1})
    assert m.streak(m.rows(30)) == 3


def test_seed_is_idempotent_and_never_clobbers_the_sprint(tmp_path, monkeypatch):
    m = load(tmp_path, monkeypatch)
    m.main(["seed"])
    s = m.sprint()
    s["code"] = "DLBDSSPDS01-01"
    s["module"] = "Statistics"
    m.write_json(m.sprint_path(), s)
    m.main(["seed"])
    assert m.sprint()["code"] == "DLBDSSPDS01-01"


def test_no_machine_specific_path_in_the_skill(tmp_path, monkeypatch):
    text = "\n".join(p.read_text(encoding="utf-8") for p in (APP / "skills" / "life-os").rglob("*") if p.is_file() and p.suffix in (".md", ".py", ".json"))
    assert ("/" + "Users/") not in text
