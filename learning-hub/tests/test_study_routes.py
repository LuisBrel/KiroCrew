"""The study HTTP surface: shapes, validation and the 409 mapping.

Drives ``dispatch_study`` (the module the app's request handler calls for every
``/api/study/...`` path) against a minimal fake hub and the real
``study_timer``, in a temporary data directory. Covers exactly what the UI's
protocol depends on: the timer envelope (presets + reason vocabulary), the
start/action field contracts, the one-timer-refusal, the ledger read bounds,
the prefs and reflection validators, and the course roll-up used by the
Learning dashboard.
"""
import sys
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import study_timer
import study_done
import degree_progress
import german_pace
from study_routes import dispatch_study
from service import course_view


class FakeHub:
    def __init__(self):
        self.topic_payload = {"progress": {"active_topic_id": "P0.1",
                                           "sessions": [{"id": "s-old", "started_at": "2026-09-14T01:34:24Z"}],
                                           "topics": {}},
                              "reviews": {"items": []}}

    def catalog(self):
        return {"courses": [{"id": "math-analysis", "title": "Mathematics: Analysis",
                             "topics": [{"id": "P0.1", "title": "Fractions", "estimated_minutes": 60},
                                        {"id": "P0.2", "title": "Decimals"}]}]}

    def resume(self, course):
        return self.topic_payload


class StudyRouteTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.data = Path(self._tmp.name)
        self.patcher = patch.object(study_timer, "_app_data", lambda: self.data)
        self.patcher.start()
        self.degree_patcher = patch.object(degree_progress, "_app_data", lambda: self.data)
        self.degree_patcher.start()
        self.hub = FakeHub()
        self.now = ["2026-09-16T10:00:00Z"]
        self.clock = patch.object(study_timer, "now_utc", lambda: self.now[0])
        self.clock.start()

    def tearDown(self):
        self.clock.stop()
        self.degree_patcher.stop()
        self.patcher.stop()
        self._tmp.cleanup()

    def dispatch(self, method, path, payload=None, query=""):
        parts = [p for p in path.split("/") if p]
        return dispatch_study(self.hub, method, parts, payload or {}, query)

    def advance(self, seconds):
        import datetime as dt
        current = dt.datetime.strptime(self.now[0], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        self.now[0] = (current + dt.timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


class TimerEnvelopeTests(StudyRouteTestCase):
    def test_learning_paths_share_canonical_study_completion(self):
        self.assertEqual(self.dispatch("GET", "learning-paths"),
                         {"version": 1, "roadmaps": [], "careers": []})
        root = self.data / "learning-paths"
        (root / "roadmaps").mkdir(parents=True)
        (root / "careers").mkdir()
        roadmap, career = "python-roadmap", "engineering"
        (root / "index.json").write_text(json.dumps({
            "version": 1, "roadmaps": [{"id": roadmap}], "careers": [{"id": career}],
        }), encoding="utf-8")
        lesson = {"course_id": "python", "unit_id": "u5", "section_id": "s-5-1", "title": "Functions"}
        row = {"lessons": [lesson]}
        (root / "roadmaps" / f"{roadmap}.json").write_text(json.dumps({"id": roadmap, "nodes": [row]}), encoding="utf-8")
        stages = [{"groups": [{"steps": [row]}]}]
        (root / "careers" / f"{career}.json").write_text(json.dumps({"id": career, "stages": stages}), encoding="utf-8")
        original = self.dispatch("GET", f"learning-paths/roadmaps/{roadmap}")
        self.assertFalse(original["nodes"][0]["lessons"][0]["completed"])

        study_done.set_sections("python", ["s-5-1"], True)
        from_roadmap = self.dispatch("GET", f"learning-paths/roadmaps/{roadmap}")["nodes"][0]["lessons"][0]
        from_career = self.dispatch("GET", f"learning-paths/careers/{career}")["stages"][0]["groups"][0]["steps"][0]["lessons"][0]
        self.assertEqual(from_roadmap, {**lesson, "available": True, "completed": True})
        self.assertEqual(from_career, from_roadmap)
        with self.assertRaises(KeyError):
            self.dispatch("GET", "learning-paths/roadmaps/..")

    def test_degree_route_returns_the_template_without_inferring_completion(self):
        result = self.dispatch("GET", "degree")
        self.assertEqual(result["program"]["total_credits"], 180)
        self.assertEqual(result["totals"]["passed_credits"], 0)
        self.assertEqual(result["totals"]["remaining_credits"], 180)
        self.assertEqual(result["verification"]["curriculum"].startswith("The supplied IU handbook"), True)

    def test_degree_route_uses_the_hosts_local_calendar_day(self):
        with patch.object(study_timer, "local_date", return_value="2026-10-25") as local_date, \
                patch.object(degree_progress, "view", return_value={"date": "viewed"}) as view:
            result = self.dispatch("GET", "degree")
        self.assertEqual(result, {"date": "viewed"})
        local_date.assert_called_once_with(self.now[0])
        view.assert_called_once_with(as_of="2026-10-25")

    def test_timer_read_has_presets_reasons_and_no_active_timer(self):
        result = self.dispatch("GET", "timer")
        self.assertIsNone(result["active"])
        ids = {p["id"] for p in result["presets"]}
        self.assertEqual(ids, {"focus25", "focus50"})
        self.assertEqual(set(result["reasons"]), set(study_timer.REASONS))
        self.assertEqual(result["server_now"], self.now[0])

    def test_german_b2_metric_route_is_read_only_and_uses_shared_clocks(self):
        sentinel = {"course_id": "german", "target_level": "B2"}
        with patch.object(german_pace, "view", return_value=sentinel) as view:
            result = self.dispatch("GET", "german-b2")
        self.assertEqual(result, sentinel)
        kwargs = view.call_args.kwargs
        self.assertEqual(kwargs["entries"], [])
        self.assertEqual(kwargs["prefs"]["daily_goal_minutes"], None)
        self.assertEqual(kwargs["now"], self.now[0])
        with self.assertRaises(KeyError):
            self.dispatch("POST", "german-b2", {})

    def test_summary_carries_the_same_reason_vocabulary(self):
        summary = self.dispatch("GET", "summary")
        self.assertEqual(set(summary["reasons"]), set(study_timer.REASONS))
        self.assertIn("totals", summary)
        self.assertIn("weekly_goal", summary)
        self.assertIn("monthly_goal", summary)
        self.assertIn("daily_goal", summary)
        self.assertIn("year_minutes", summary["totals"])
        self.assertIsNone(summary["daily_goal"]["target_minutes"])
        self.assertIsNone(summary["daily_goal"]["needs_checkin"])
        # The 30-day target reports the SAME window as the "Last 30 days" figure.
        self.assertEqual(summary["monthly_goal"]["window"], "last-30-days")
        self.assertEqual(summary["monthly_goal"]["progress_minutes"], summary["totals"]["month_minutes"])

    def test_daily_goal_reports_the_remaining_gap_and_checkin_only_from_real_time(self):
        self.dispatch("POST", "prefs", {"daily_goal_minutes": 30})
        self.dispatch("POST", "timer/start", {"course_id": "math-analysis"})
        self.advance(600)
        self.dispatch("POST", "timer/stop", {})
        summary = self.dispatch("GET", "summary")
        self.assertEqual(summary["daily_goal"]["target_minutes"], 30)
        self.assertEqual(summary["daily_goal"]["progress_minutes"], 10.0)
        self.assertEqual(summary["daily_goal"]["remaining_minutes"], 20.0)
        self.assertIs(summary["daily_goal"]["needs_checkin"], True)
        self.assertEqual(summary["totals"]["periods"]["day"]["minutes"], 10.0)
        self.assertGreaterEqual(summary["totals"]["current_streak_days"], 1)

    def test_legacy_migration_runs_once_and_zeroes_the_open_session(self):
        self.dispatch("GET", "summary")
        record = study_timer.read_migration()
        self.assertEqual(record["policy"], study_timer.MIGRATION_POLICY)
        rows = [r for r in record["sessions"] if r["course_id"] == "math-analysis"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["session_id"], "s-old")
        self.assertEqual(rows[0]["classification"], "unverified/abandoned")
        self.assertEqual(rows[0]["counted_seconds"], 0)
        # A second read reuses the recorded classification rather than rewriting it.
        first_applied = record["applied_at"]
        self.dispatch("GET", "summary")
        self.assertEqual(study_timer.read_migration()["applied_at"], first_applied)

    def test_course_view_exposes_zero_counted_time_and_the_legacy_row(self):
        self.dispatch("GET", "summary")
        course = self.dispatch("GET", "course/math-analysis")
        self.assertEqual(course["metrics"]["all_time_minutes"], 0.0)
        self.assertEqual(course["metrics"]["completed_focus_sessions"], 0)
        self.assertIsNone(course["metrics"]["last_studied_at"])
        self.assertEqual(len(course["legacy"]), 1)
        self.assertEqual(course["legacy"][0]["classification"], "unverified/abandoned")
        self.assertEqual(course["estimate_source"], "catalog")
        self.assertEqual(course["estimated_total_minutes"], 60.0)


class TimerActionTests(StudyRouteTestCase):
    def test_start_then_second_start_is_refused_with_the_active_timer(self):
        started = self.dispatch("POST", "timer/start",
                                {"course_id": "math-analysis", "topic_id": "P0.1", "preset_id": "focus25"})
        self.assertEqual(started["status"], "started")
        self.assertEqual(started["timer"]["course_id"], "math-analysis")
        with self.assertRaises(study_timer.ActiveTimerError) as caught:
            self.dispatch("POST", "timer/start", {"course_id": "german"})
        self.assertEqual(caught.exception.view["course_id"], "math-analysis")

    def test_start_rejects_unknown_topics_and_unsupported_fields(self):
        with self.assertRaises(ValueError):
            self.dispatch("POST", "timer/start", {"course_id": "math-analysis", "topic_id": "NOPE"})
        with self.assertRaises(ValueError):
            self.dispatch("POST", "timer/start", {"course_id": "math-analysis", "sneaky": "x"})
        self.assertIsNone(study_timer.read_timer())

    def test_full_lifecycle_through_the_routes_writes_one_ledger_entry(self):
        self.dispatch("POST", "timer/start",
                      {"course_id": "math-analysis", "topic_id": "P0.1", "preset_id": "custom",
                       "focus_minutes": 30, "break_minutes": 6, "goal": "Finish worksheet"})
        self.advance(600)
        paused = self.dispatch("POST", "timer/pause", {"op_id": "p1"})
        self.assertEqual(paused["status"], "paused")
        self.dispatch("POST", "timer/resume", {"op_id": "r1"})
        self.advance(300)
        self.dispatch("POST", "timer/phase", {"target": "break"})
        self.advance(120)
        stopped = self.dispatch("POST", "timer/stop", {"note": "done for today"})
        self.assertEqual(stopped["status"], "stopped")
        self.assertEqual(stopped["counted_focus_seconds"], 900.0)
        self.assertEqual(stopped["entry"]["note"], "done for today")
        self.assertEqual(stopped["entry"]["break_seconds"], 120.0)
        ledger = self.dispatch("GET", "ledger", query="course_id=math-analysis&limit=10")
        self.assertEqual(ledger["count"], 1)
        self.assertEqual(ledger["entries"][0]["counted_minutes"], 15.0)
        course = self.dispatch("GET", "course/math-analysis")
        self.assertEqual(course["metrics"]["all_time_minutes"], 15.0)
        self.assertEqual(course["metrics"]["topics"]["P0.1"]["all_time_minutes"], 15.0)

    def test_cancel_keeps_free_text_reason_bounded_and_counts_nothing(self):
        # Unlike a reflection (which is vocabulary-bound), a discard reason is
        # the person's own short note: any bounded text is accepted, an
        # over-long one is refused.
        self.dispatch("POST", "timer/start", {"course_id": "math-analysis"})
        self.advance(900)
        with self.assertRaises(ValueError):
            self.dispatch("POST", "timer/cancel", {"reason": "x" * 300})
        cancelled = self.dispatch("POST", "timer/cancel", {"reason": "interrupted"})
        self.assertEqual(cancelled["entry"]["counted_seconds"], 0)
        self.assertEqual(cancelled["entry"]["discarded_seconds"], 900.0)
        summary = self.dispatch("GET", "summary")
        self.assertEqual(summary["totals"]["all_time_minutes"], 0.0)
        self.assertEqual(summary["totals"]["completed_sessions"], 0)

    def test_actions_without_a_timer_are_state_errors(self):
        for action in ("pause", "resume", "stop", "cancel"):
            with self.assertRaises(study_timer.NoActiveTimerError):
                self.dispatch("POST", f"timer/{action}", {})

    def test_unknown_action_and_extra_fields_are_refused(self):
        with self.assertRaises(KeyError):
            self.dispatch("POST", "timer/teleport", {})
        self.dispatch("POST", "timer/start", {"course_id": "math-analysis"})
        with self.assertRaises(ValueError):
            self.dispatch("POST", "timer/pause", {"decision": "x"})
        with self.assertRaises(ValueError):
            self.dispatch("POST", "timer/stop", {"reason": "interrupted"})
        with self.assertRaises(ValueError):
            self.dispatch("POST", "timer/cancel", {"note": "x"})

class PrefsAndLedgerRouteTests(StudyRouteTestCase):
    def test_prefs_round_trip_and_validation(self):
        saved = self.dispatch("POST", "prefs", {"daily_goal_minutes": 90,
                                                "weekly_goal_minutes": 300,
                                                "monthly_goal_minutes": 1200,
                                                "reminder": {"enabled": True, "time_of_day": "19:30",
                                                             "days": ["mon", "wed"]}})
        self.assertEqual(saved["prefs"]["daily_goal_minutes"], 90)
        self.assertEqual(saved["prefs"]["weekly_goal_minutes"], 300)
        self.assertEqual(saved["prefs"]["monthly_goal_minutes"], 1200)
        self.assertTrue(saved["prefs"]["reminder"]["enabled"])
        with self.assertRaises(ValueError):
            self.dispatch("POST", "prefs", {"weekly_goal_minutes": 1})
        with self.assertRaises(ValueError):
            self.dispatch("POST", "prefs", {"monthly_goal_minutes": 1})
        with self.assertRaises(ValueError):
            self.dispatch("POST", "prefs", {"daily_goal_minutes": 1})
        with self.assertRaises(ValueError):
            self.dispatch("POST", "prefs", {"unknown": 1})

    def test_ledger_query_bounds_are_enforced(self):
        for query in ("limit=0", "limit=501", "limit=abc"):
            with self.assertRaises(ValueError):
                self.dispatch("GET", "ledger", query=query)
        with self.assertRaises(ValueError):
            self.dispatch("GET", "ledger", query="unknown=1")


class CourseTopicEstimateTests(StudyRouteTestCase):
    def test_plan_minutes_per_topic_round_trips_and_validates(self):
        saved = self.dispatch("POST", "prefs", {"plan_minutes_per_topic": 30})
        self.assertEqual(saved["prefs"]["plan_minutes_per_topic"], 30)
        for bad in (4, 601, 30.5):
            with self.assertRaises(ValueError):
                self.dispatch("POST", "prefs", {"plan_minutes_per_topic": bad})
        cleared = self.dispatch("POST", "prefs", {"plan_minutes_per_topic": None})
        self.assertIsNone(cleared["prefs"]["plan_minutes_per_topic"])

    def test_topic_estimate_is_catalog_then_plan_then_null(self):
        # The fake catalogue authors 60 min for P0.1 and nothing for P0.2.
        view = course_view(self.hub, "math-analysis")
        self.assertEqual(view["topics"]["P0.1"]["estimate_minutes"], 60)
        self.assertEqual(view["topics"]["P0.1"]["estimate_source"], "catalog")
        self.assertIsNone(view["topics"]["P0.1"]["invested_minutes"])
        self.assertIsNone(view["topics"]["P0.2"]["estimate_minutes"])
        self.assertIsNone(view["topics"]["P0.2"]["estimate_source"])
        # A plan fills ONLY the topic the catalogue left unestimated; it never
        # overrides an authored catalogue figure.
        self.dispatch("POST", "prefs", {"plan_minutes_per_topic": 45})
        view = course_view(self.hub, "math-analysis")
        self.assertEqual(view["topics"]["P0.2"]["estimate_minutes"], 45)
        self.assertEqual(view["topics"]["P0.2"]["estimate_source"], "plan")
        self.assertEqual(view["topics"]["P0.1"]["estimate_minutes"], 60)
        self.assertEqual(view["topics"]["P0.1"]["estimate_source"], "catalog")

    def test_reflection_binds_to_the_recorded_vocabulary(self):
        with self.assertRaises(ValueError):
            self.dispatch("POST", "reflection", {"course_id": "german", "reason": "because"})
        saved = self.dispatch("POST", "reflection", {"course_id": "german",
                                                     "signal_id": "gap-since-last",
                                                     "reason": "lost focus", "note": "tired evenings"})
        self.assertEqual(saved["status"], "recorded")

    def test_reminder_handoff_creates_no_schedule(self):
        handoff = self.dispatch("GET", "reminder-handoff")
        self.assertFalse(handoff["created"])
        self.assertIn("cron_definition", handoff)
        self.assertFalse((self.data / "study" / "crons.json").exists())


if __name__ == "__main__":
    unittest.main()
