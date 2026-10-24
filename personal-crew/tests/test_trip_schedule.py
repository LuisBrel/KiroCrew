"""Structured day programmes are complete, bounded and truthful about effort."""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path
import sys

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402
from tripdesk import workspace  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"


class StructuredScheduleTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        self.dir = self.root / "data" / "trips" / SLUG
        request = json.loads((self.dir / "request.json").read_text(encoding="utf-8"))
        request["parameters"] = {
            "max_ascent_m": 80,
            "max_gradient_percent": 6,
            "alternatives_per_day": 1,
            "nightlife": "food and small venues",
        }
        (self.dir / "request.json").write_text(json.dumps(request), encoding="utf-8")
        evidence = [
            json.loads(line)["id"]
            for line in (self.dir / "sources.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.evidence = evidence[2]
        plan = json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))
        plan["schedule_schema"] = 2
        for day in plan["days"]:
            day["title"] = f"{day['place']} day"
            day["summary"] = "A paced day with one main anchor and room to change shape."
            day["day_type"] = "full"
            day["hard_end"] = "23:00"
            structured = [
                {
                    "name": "Gentle neighbourhood walk",
                    "kind": "walk",
                    "period": "morning",
                    "start": "09:00",
                    "minutes": 90,
                    "address": "Local neighbourhood",
                    "evidence": [self.evidence],
                    "effort": {
                        "level": "low",
                        "ascent_m": 30,
                        "gradient_percent": 3,
                        "surface": "paved",
                    },
                    "scheduling": "flexible",
                    "alternatives": [
                        {
                            "name": "Indoor museum",
                            "start": "09:30",
                            "minutes": 90,
                            "why": "Rain-safe and less walking.",
                            "url": "https://example.org/museum",
                            "evidence": [self.evidence],
                        }
                    ],
                    "booking": {"route": "walk in", "language": "local", "no_show": "none"},
                },
                {
                    "name": "Market lunch and craft stop",
                    "kind": "market",
                    "period": "afternoon",
                    "start": "13:00",
                    "minutes": 120,
                    "address": "Covered market",
                    "local": True,
                    "evidence": [self.evidence],
                    "booking": {"route": "walk in", "language": "local", "no_show": "none"},
                },
                {
                    "name": "Small venue and dinner district",
                    "kind": "food",
                    "period": "evening",
                    "start": "18:00",
                    "minutes": 150,
                    "address": "Evening district",
                    "evidence": [self.evidence],
                    "booking": {"route": "walk in", "language": "local", "no_show": "none"},
                },
            ]
            for variant in ("balanced", "chill", "active"):
                day["variants"][variant]["items"] = copy.deepcopy(structured)
        (self.dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _plan(self) -> dict:
        return json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))

    def _write(self, plan: dict) -> None:
        (self.dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")

    def test_a_structured_schedule_passes_and_renders_its_timeline(self) -> None:
        result = workspace.check(SLUG)
        self.assertTrue(result["ok"], result["errors"])
        from render_trip_artifact import render

        render(SLUG, edition="full", _approval_verified=True)
        html = (self.dir / "trip.html").read_text(encoding="utf-8")
        for phrase in (
            "Holiday programme at a glance",
            "Recommended programme",
            "Morning",
            "Afternoon",
            "Evening",
            "30 m ascent",
            "Alternative for this slot",
            "Gentle neighbourhood walk",
            "Market lunch and craft stop",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, html)

    def test_a_full_day_needs_morning_afternoon_and_evening_or_night(self) -> None:
        plan = self._plan()
        plan["days"][0]["variants"]["balanced"]["items"] = [
            item
            for item in plan["days"][0]["variants"]["balanced"]["items"]
            if item["period"] != "afternoon"
        ]
        self._write(plan)
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("needs an afternoon option" in error for error in errors), errors)

    def test_a_hike_must_state_its_effort(self) -> None:
        plan = self._plan()
        plan["days"][0]["variants"]["balanced"]["items"][0].pop("effort")
        self._write(plan)
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("need an effort object" in error for error in errors), errors)

    def test_the_requested_ascent_limit_is_a_hard_filter(self) -> None:
        plan = self._plan()
        plan["days"][0]["variants"]["balanced"]["items"][0]["effort"]["ascent_m"] = 400
        self._write(plan)
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("exceeds the trip limit" in error for error in errors), errors)

    def test_the_ascent_limit_applies_to_every_pace_variant(self) -> None:
        plan = self._plan()
        plan["days"][0]["variants"]["active"]["items"][0]["effort"]["ascent_m"] = 400
        self._write(plan)
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(
            any("/active/" in error and "exceeds the trip limit" in error for error in errors),
            errors,
        )

    def test_a_slot_alternative_also_obeys_the_ascent_limit(self) -> None:
        plan = self._plan()
        alternative = plan["days"][0]["variants"]["balanced"]["items"][0]["alternatives"][0]
        alternative["effort"] = {
            "level": "high", "ascent_m": 400, "gradient_percent": 20,
            "surface": "mountain trail",
        }
        self._write(plan)
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("exceeds the trip limit" in error for error in errors), errors)

    def test_each_day_must_include_a_local_experience(self) -> None:
        plan = self._plan()
        plan["days"][0]["variants"]["balanced"]["items"][1].pop("local")
        plan["days"][0]["variants"]["balanced"]["items"][1]["kind"] = "museum"
        for item in plan["days"][0]["variants"]["balanced"]["items"]:
            item.pop("local", None)
            if item["kind"] in {"food", "market", "craft", "workshop", "neighborhood", "festival"}:
                item["kind"] = "museum"
        self._write(plan)
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("local food, craft or neighbourhood" in error for error in errors), errors)

    def test_a_whole_day_swap_must_be_timed_sourced_and_local(self) -> None:
        plan = self._plan()
        plan["days"][0]["alternate_days"] = [{
            "title": "Nearby garden day",
            "place": "Nearby town",
            "summary": "A complete replacement day with local food.",
            "evidence": [self.evidence],
            "items": [
                {
                    "name": "Local train",
                    "kind": "transit",
                    "period": "morning",
                    "start": "08:00",
                    "minutes": 45,
                    "evidence": [self.evidence],
                },
                {
                    "name": "Market lunch",
                    "kind": "market",
                    "period": "midday",
                    "start": "12:00",
                    "minutes": 75,
                    "local": True,
                    "evidence": [self.evidence],
                },
            ],
        }]
        self._write(plan)
        result = workspace.check(SLUG)
        self.assertTrue(result["ok"], result["errors"])

        broken = self._plan()
        broken["days"][0]["alternate_days"][0]["items"][1]["start"] = "noon"
        self._write(broken)
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("start must be HH:MM" in error for error in errors), errors)

    def test_a_whole_day_swap_renders_its_timed_programme(self) -> None:
        plan = self._plan()
        plan["days"][0]["alternate_days"] = [{
            "title": "Nearby garden day",
            "place": "Nearby town",
            "summary": "A complete replacement day with local food.",
            "evidence": [self.evidence],
            "items": [
                {
                    "name": "Local train",
                    "kind": "transit",
                    "period": "morning",
                    "start": "08:00",
                    "minutes": 45,
                    "evidence": [self.evidence],
                },
                {
                    "name": "Market lunch",
                    "kind": "market",
                    "period": "midday",
                    "start": "12:00",
                    "minutes": 75,
                    "local": True,
                    "evidence": [self.evidence],
                },
            ],
        }]
        self._write(plan)
        from render_trip_artifact import render

        render(SLUG, edition="full", _approval_verified=True)
        html = (self.dir / "trip.html").read_text(encoding="utf-8")
        self.assertIn("Swap the whole day", html)
        self.assertIn("Nearby garden day", html)
        self.assertIn("complete timed alternatives", html)

    def test_every_pace_variant_rejects_overlapping_intervals(self) -> None:
        plan = self._plan()
        plan["days"][0]["variants"]["active"]["items"][0]["minutes"] = 300
        self._write(plan)
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(
            any("/active/" in error and "overlaps" in error for error in errors),
            errors,
        )

    def test_a_slot_alternative_cannot_overlap_the_next_stop(self) -> None:
        plan = self._plan()
        alternative = plan["days"][0]["variants"]["balanced"]["items"][0]["alternatives"][0]
        alternative["minutes"] = 300
        self._write(plan)
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("alternative 1: overlaps" in error for error in errors), errors)

    def test_a_day_interval_cannot_overrun_hard_end(self) -> None:
        plan = self._plan()
        plan["days"][0]["variants"]["balanced"]["items"][2]["minutes"] = 360
        self._write(plan)
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("after the day's hard_end" in error for error in errors), errors)

    def test_an_overnight_interval_is_not_treated_as_same_day_overrun(self) -> None:
        plan = self._plan()
        flight = plan["days"][0]["variants"]["balanced"]["items"][2]
        flight.update({
            "kind": "air",
            "start": "19:45",
            "minutes": 1825,
            "overnight": True,
            "arrival_date": "2027-03-29",
        })
        self._write(plan)
        errors = workspace.check(SLUG)["errors"]
        self.assertFalse(any("runs past midnight" in error or "hard_end" in error for error in errors), errors)

    def test_a_whole_day_swap_rejects_overlapping_intervals(self) -> None:
        plan = self._plan()
        plan["days"][0]["alternate_days"] = [{
            "title": "Nearby garden day",
            "place": "Nearby town",
            "summary": "A complete replacement day with local food.",
            "evidence": [self.evidence],
            "items": [
                {
                    "name": "Local train",
                    "kind": "transit",
                    "period": "morning",
                    "start": "08:00",
                    "minutes": 300,
                    "evidence": [self.evidence],
                },
                {
                    "name": "Market lunch",
                    "kind": "market",
                    "period": "midday",
                    "start": "12:00",
                    "minutes": 75,
                    "local": True,
                    "evidence": [self.evidence],
                },
            ],
        }]
        self._write(plan)
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("whole-day alternative" in error and "overlaps" in error for error in errors), errors)
