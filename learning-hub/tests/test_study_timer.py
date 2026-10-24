"""The explicit study timer + append-only ledger: boundaries and honesty.

Covers the acceptance boundaries directly: a stale legacy session is never
active and adds zero time; start/pause/resume/stop/cancel; breaks never count;
a reload recovers from persisted anchors; course/topic isolation; a single
global timer (no overlap); local day/week rollups; malformed and duplicate
requests; unknown course/topic validation; and the legacy migration.
"""
import json
import sys
import threading
import time
import unittest
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import study_timer


class StudyTimerTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.data = Path(self._tmp.name)
        self.patcher = patch.object(study_timer, "_app_data", lambda: self.data)
        self.patcher.start()
        self.now = ["2026-09-16T10:00:00Z"]
        self.clock = patch.object(study_timer, "now_utc", lambda: self.now[0])
        self.clock.start()

    def tearDown(self):
        self.clock.stop()
        self.patcher.stop()
        self._tmp.cleanup()

    def advance(self, seconds):
        import datetime as dt
        current = dt.datetime.strptime(self.now[0], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        self.now[0] = (current + dt.timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def start(self, **kw):
        payload = {k: v for k, v in kw.items() if k in ("preset_id", "focus_minutes", "break_minutes")}
        return study_timer.start_timer(
            course_id=kw.get("course_id", "math-analysis"),
            topic_id=kw.get("topic_id"),
            goal=kw.get("goal"),
            payload=payload,
            op_id=kw.get("op_id"),
            topic_exists=kw.get("topic_exists"),
        )


class TimerLifecycleTests(StudyTimerTestCase):
    def test_start_pause_resume_stop_counts_only_focus_time(self):
        started = self.start()
        self.assertEqual(started["status"], "started")
        self.advance(600)                      # 10 min focus
        paused = study_timer.pause_timer()
        self.assertEqual(paused["status"], "paused")
        self.assertEqual(paused["timer"]["counted_focus_seconds"], 600.0)
        self.advance(600)                      # 10 min paused -> must not count
        paused_read = study_timer.timer_view(study_timer.read_timer(), now=self.now[0])
        self.assertEqual(paused_read["counted_focus_seconds"], 600.0)
        study_timer.resume_timer()
        self.advance(300)                      # 5 min focus
        stopped = study_timer.stop_timer()
        self.assertEqual(stopped["counted_focus_seconds"], 900.0)
        entries = study_timer.read_entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["kind"], "session")
        self.assertEqual(entries[0]["counted_seconds"], 900.0)
        self.assertIsNone(study_timer.read_timer())

    def test_breaks_never_count_as_study(self):
        self.start(preset_id="focus25")
        self.advance(1500)                     # 25 min focus
        study_timer.switch_phase(target="break")
        self.advance(300)                      # 5 min break
        view = study_timer.timer_view(study_timer.read_timer(), now=self.now[0])
        self.assertEqual(view["counted_focus_seconds"], 1500.0)
        self.assertEqual(view["counted_break_seconds"], 300.0)
        study_timer.switch_phase(target="focus")
        self.advance(600)                      # 10 more focus
        stopped = study_timer.stop_timer()
        self.assertEqual(stopped["counted_focus_seconds"], 2100.0)
        self.assertEqual(stopped["entry"]["break_seconds"], 300.0)

    def test_cancel_discards_time_and_records_zero(self):
        self.start()
        self.advance(900)
        cancelled = study_timer.cancel_timer(reason="interrupted")
        self.assertEqual(cancelled["status"], "cancelled")
        self.assertEqual(cancelled["entry"]["counted_seconds"], 0)
        self.assertEqual(cancelled["entry"]["discarded_seconds"], 900.0)
        self.assertEqual(study_timer.totals(study_timer.read_entries())["all_time_minutes"], 0.0)
        self.assertIsNone(study_timer.read_timer())

    def test_restart_recovers_the_running_timer_from_persisted_anchors(self):
        self.start()
        self.advance(420)
        # A fresh read (what a restarted gateway does) sees the same anchors.
        recovered = study_timer.timer_view(study_timer.read_timer(), now=self.now[0])
        self.assertEqual(recovered["status"], "running")
        self.assertEqual(recovered["counted_focus_seconds"], 420.0)
        self.assertEqual(recovered["spans"][0]["start"], "2026-09-16T10:00:00Z")
        self.assertEqual(recovered["spans"][0]["end"], None)

    def test_second_start_is_refused_while_a_timer_runs(self):
        self.start(course_id="math-analysis")
        with self.assertRaises(study_timer.ActiveTimerError) as caught:
            self.start(course_id="german")
        self.assertEqual(caught.exception.view["course_id"], "math-analysis")
        self.assertEqual(len(study_timer.read_entries()), 0)

    def test_stopping_without_a_timer_is_a_state_error_not_a_write(self):
        with self.assertRaises(study_timer.NoActiveTimerError):
            study_timer.stop_timer()
        self.assertEqual(study_timer.read_entries(), [])

    def test_pause_resume_replay_is_unchanged_not_double_counted(self):
        self.start()
        self.advance(300)
        first = study_timer.pause_timer(op_id="op-pause-1")
        second = study_timer.pause_timer(op_id="op-pause-1")
        self.assertEqual(second["timer"]["counted_focus_seconds"], first["timer"]["counted_focus_seconds"])
        self.assertTrue(second.get("replayed") or second.get("unchanged"))
        self.assertEqual(len(study_timer.read_timer()["spans"]), 1)

    def test_duplicate_start_with_same_op_id_replays_the_result(self):
        first = self.start(op_id="op-start-1")
        second = self.start(op_id="op-start-1")
        self.assertEqual(second["timer"]["timer_id"], first["timer"]["timer_id"])
        self.assertTrue(second.get("replayed"))
        self.assertEqual(len(study_timer.read_timer()["spans"]), 1)

    def test_duplicate_stop_with_same_op_id_does_not_write_twice(self):
        self.start()
        self.advance(600)
        first = study_timer.stop_timer(op_id="op-stop-1")
        second = study_timer.stop_timer(op_id="op-stop-1")
        self.assertEqual(second["entry"]["seq"], first["entry"]["seq"])
        self.assertEqual(len(study_timer.read_entries()), 1)

    def test_reusing_an_op_id_for_a_different_action_is_refused_not_replayed(self):
        """An op_id belongs to ONE operation; a different action must not replay it.

        Observed live: ``timer/cancel`` sent with the op_id already used for
        ``timer/start`` answered ``{"status": "started"}`` and left the timer
        running, so the caller was told a cancel had been applied when nothing
        had happened and no ledger entry existed.
        """
        started = self.start(op_id="op-shared-1")
        self.assertEqual(started["status"], "started")
        with self.assertRaises(ValueError) as caught:
            study_timer.cancel_timer(op_id="op-shared-1")
        self.assertIn("different action", str(caught.exception))
        # The refused call wrote nothing, and the running timer is untouched.
        self.assertIsNotNone(study_timer.read_timer())
        self.assertEqual(study_timer.read_entries(), [])
        # The same action may still be retried with its own key, and a new key cancels.
        self.assertTrue(study_timer.start_timer(course_id="math-analysis", payload={},
                                                op_id="op-shared-1").get("replayed"))
        cancelled = study_timer.cancel_timer(op_id="op-shared-2", reason="interrupted")
        self.assertEqual(cancelled["status"], "cancelled")
        self.assertIsNone(study_timer.read_timer())
        self.assertEqual(len(study_timer.read_entries()), 1)

    def test_unknown_course_and_topic_are_refused(self):
        from service import course_id as route_course_id
        with self.assertRaises(ValueError):
            route_course_id("no-such-course")        # route-level membership check
        with self.assertRaises(ValueError):
            study_timer.start_timer(course_id="!!bad!!", payload={})
        with self.assertRaises(ValueError):
            self.start(topic_id="!!bad topic!!")
        with self.assertRaises(ValueError):
            self.start(topic_id="unknown-topic", topic_exists=lambda t: False)
        self.start(topic_id="P0.1", topic_exists=lambda t: t == "P0.1")

    def test_custom_preset_is_validated(self):
        with self.assertRaises(ValueError):
            self.start(preset_id="custom", focus_minutes=0, break_minutes=5)
        with self.assertRaises(ValueError):
            self.start(preset_id="custom", focus_minutes=25)
        started = self.start(preset_id="custom", focus_minutes=40, break_minutes=8)
        self.assertEqual(started["timer"]["preset"]["focus_minutes"], 40)
        self.assertEqual(started["timer"]["preset"]["break_minutes"], 8)

    def test_malformed_timer_state_is_refused_not_interpreted(self):
        study_timer.timer_path().parent.mkdir(parents=True, exist_ok=True)
        study_timer.timer_path().write_text(json.dumps({
            "schema_version": 1, "status": "running", "phase": "focus",
            "spans": [{"phase": "focus", "start": "not-a-date", "end": None}],
        }))
        with self.assertRaises(ValueError):
            study_timer.timer_view(study_timer.read_timer())


class ConcurrentMutationTests(StudyTimerTestCase):
    """Overlapping HTTP requests must behave like sequential timer operations."""

    def test_simultaneous_start_requests_create_exactly_one_timer(self):
        barrier = threading.Barrier(2)

        def start(course_id):
            barrier.wait()
            try:
                return "started", self.start(course_id=course_id)["timer"]["timer_id"]
            except study_timer.ActiveTimerError as exc:
                return "refused", exc.view["course_id"]

        with ThreadPoolExecutor(max_workers=2) as pool:
            rows = list(pool.map(start, ("math-analysis", "german")))
        self.assertEqual([row[0] for row in rows].count("started"), 1)
        self.assertEqual([row[0] for row in rows].count("refused"), 1)
        self.assertIsNotNone(study_timer.read_timer())
        self.assertEqual(study_timer.read_entries(), [])

    def test_simultaneous_stop_requests_write_one_sequential_entry(self):
        self.start()
        self.advance(600)
        barrier = threading.Barrier(2)

        def stop(_):
            barrier.wait()
            try:
                return "stopped", study_timer.stop_timer()
            except study_timer.NoActiveTimerError:
                return "refused", None

        with ThreadPoolExecutor(max_workers=2) as pool:
            rows = list(pool.map(stop, range(2)))
        self.assertEqual([row[0] for row in rows].count("stopped"), 1)
        self.assertEqual([row[0] for row in rows].count("refused"), 1)
        entries = study_timer.read_entries()
        self.assertEqual([entry["seq"] for entry in entries], [1])
        self.assertIsNone(study_timer.read_timer())

    def test_simultaneous_preference_saves_do_not_lose_each_other(self):
        barrier = threading.Barrier(2)

        def save(payload):
            barrier.wait()
            return study_timer.write_prefs(payload=payload)["status"]

        with ThreadPoolExecutor(max_workers=2) as pool:
            rows = list(pool.map(save, (
                {"daily_goal_minutes": 45},
                {"weekly_goal_minutes": 240},
            )))
        self.assertEqual(rows, ["saved", "saved"])
        prefs = study_timer.read_prefs()
        self.assertEqual(prefs["daily_goal_minutes"], 45)
        self.assertEqual(prefs["weekly_goal_minutes"], 240)


class AbandonedTimerTests(StudyTimerTestCase):
    """A timer left running is not study: a span beyond the supported maximum never counts.

    The app already refuses to let a person configure a focus phase longer than
    ``MAX_FOCUS_MINUTES`` (or a break longer than ``MAX_BREAK_MINUTES``), so a single
    span longer than that cannot be a sitting -- it is the fingerprint of a timer left
    running across a sleep or a closed window. It must add zero counted time and be
    reported as unverified rather than inflating the ledger.
    """

    def test_a_week_long_run_counts_nothing_and_is_reported_as_unverified(self):
        self.start()
        self.advance(7 * 24 * 3600)
        view = study_timer.timer_view(study_timer.read_timer())
        self.assertEqual(view["counted_focus_seconds"], 0.0)
        self.assertEqual(view["unverified_seconds"], float(7 * 24 * 3600))
        stopped = study_timer.stop_timer()
        self.assertEqual(stopped["entry"]["counted_seconds"], 0.0)
        self.assertEqual(stopped["entry"]["unverified_seconds"], float(7 * 24 * 3600))
        self.assertEqual(study_timer.totals(study_timer.read_entries())["all_time_minutes"], 0.0)

    def test_the_longest_supported_session_still_counts(self):
        self.start(preset_id="custom", focus_minutes=240, break_minutes=5)
        self.advance(240 * 60)
        stopped = study_timer.stop_timer()
        self.assertEqual(stopped["entry"]["counted_seconds"], float(240 * 60))
        self.assertEqual(stopped["entry"]["unverified_seconds"], 0.0)

    def test_a_deliberate_overrun_past_the_target_still_counts(self):
        self.start()                       # 25-minute preset
        self.advance(90 * 60)              # a real 90-minute sitting
        stopped = study_timer.stop_timer()
        self.assertEqual(stopped["entry"]["counted_seconds"], float(90 * 60))
        self.assertEqual(stopped["entry"]["unverified_seconds"], 0.0)


class RollupBoundaryTests(StudyTimerTestCase):
    def _local_iso(self, epoch):
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))

    def test_today_and_week_rollups_use_local_day_boundaries(self):
        # Two completed sessions: one just before local midnight, one just after.
        now = time.time()
        lt = time.localtime(now)
        midnight = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
        before = midnight - 60          # 23:59 local yesterday
        after = midnight + 60           # 00:01 local today
        entry = lambda end, secs: {"kind": "session", "counted_seconds": secs,
                                   "ended_at": self._local_iso(end)}
        totals = study_timer.totals([entry(before, 600.0), entry(after, 300.0)])
        self.assertEqual(totals["today_minutes"], 5.0)     # only the after-midnight session
        self.assertEqual(totals["week_minutes"], 15.0 if time.localtime(after).tm_wday != 0 else 5.0)
        self.assertEqual(totals["all_time_minutes"], 15.0)

    def test_cancelled_entries_never_enter_totals(self):
        entries = [
            {"kind": "session", "counted_seconds": 1200.0, "ended_at": self._local_iso(time.time())},
            {"kind": "cancelled", "counted_seconds": 0, "discarded_seconds": 9999.0,
             "ended_at": self._local_iso(time.time())},
        ]
        totals = study_timer.totals(entries)
        self.assertEqual(totals["all_time_minutes"], 20.0)
        self.assertEqual(totals["completed_sessions"], 1)

    def test_this_week_window_starts_monday_local(self):
        now = time.time()
        lt = time.localtime(now)
        midnight = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
        week0 = midnight - lt.tm_wday * 86400
        inside = week0 + 3600
        outside = week0 - 3600
        entries = [
            {"kind": "session", "counted_seconds": 600.0, "ended_at": self._local_iso(inside)},
            {"kind": "session", "counted_seconds": 600.0, "ended_at": self._local_iso(outside)},
        ]
        totals = study_timer.totals(entries)
        if inside <= now:
            self.assertGreaterEqual(totals["week_minutes"], 10.0)
        self.assertEqual(totals["all_time_minutes"], 20.0)

    def test_year_window_study_days_and_current_streak_use_local_calendar_days(self):
        now = "2026-10-24T12:00:00Z"
        reference = study_timer.parse_iso(now)
        lt = time.localtime(reference)
        midnight = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
        at = lambda days_ago, hour=10: self._local_iso(midnight - days_ago * 86400 + hour * 3600)
        entry = lambda end, secs: {"kind": "session", "counted_seconds": secs, "ended_at": end}
        entries = [
            entry(at(0), 600.0),
            entry(at(0, 12), 300.0),   # second session, same study day
            entry(at(1), 600.0),
            entry(at(2), 600.0),
            entry(at(4), 1200.0),
            entry(at(400), 600.0),     # older than the rolling year
            {"kind": "cancelled", "counted_seconds": 0, "ended_at": at(0)},
        ]
        totals = study_timer.totals(entries, now=now)
        self.assertEqual(totals["year_minutes"], 55.0)
        self.assertEqual(totals["periods"]["year"]["study_days"], 4)
        self.assertEqual(totals["periods"]["month"]["study_days"], 4)
        self.assertEqual(totals["periods"]["day"]["study_days"], 1)
        self.assertEqual(totals["study_days"]["year"], 4)
        self.assertEqual(totals["current_streak_days"], 3)
        self.assertTrue(totals["study_today"])
        self.assertEqual(totals["last_study_date"], study_timer._local_date(reference))

    def test_streak_survives_through_yesterday_but_not_after_a_gap(self):
        now = "2026-10-24T12:00:00Z"
        reference = study_timer.parse_iso(now)
        lt = time.localtime(reference)
        midnight = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
        at = lambda days_ago: self._local_iso(midnight - days_ago * 86400 + 3600)
        entry = lambda end: {"kind": "session", "counted_seconds": 60.0, "ended_at": end}
        through_yesterday = study_timer.totals([entry(at(1)), entry(at(2))], now=now)
        self.assertEqual(through_yesterday["current_streak_days"], 2)
        self.assertFalse(through_yesterday["study_today"])
        after_gap = study_timer.totals([entry(at(2)), entry(at(3))], now=now)
        self.assertEqual(after_gap["current_streak_days"], 0)


class CourseTopicIsolationTests(StudyTimerTestCase):
    def test_counters_are_per_course_and_per_topic(self):
        self.start(course_id="math-analysis", topic_id="P0.1")
        self.advance(600)
        study_timer.stop_timer()
        self.start(course_id="math-analysis", topic_id="P0.2")
        self.advance(300)
        study_timer.stop_timer()
        self.start(course_id="german")
        self.advance(120)
        study_timer.stop_timer()
        entries = study_timer.read_entries()
        math = study_timer.course_metrics(entries, "math-analysis")
        german = study_timer.course_metrics(entries, "german")
        stats = study_timer.course_metrics(entries, "statistics")
        self.assertEqual(math["all_time_minutes"], 15.0)
        self.assertEqual(math["completed_focus_sessions"], 2)
        self.assertEqual(math["topics"]["P0.1"]["all_time_minutes"], 10.0)
        self.assertEqual(math["topics"]["P0.2"]["all_time_minutes"], 5.0)
        self.assertEqual(german["all_time_minutes"], 2.0)
        self.assertEqual(stats["all_time_minutes"], 0.0)
        self.assertEqual(stats["completed_focus_sessions"], 0)
        self.assertIsNone(stats["last_studied_at"])

    def test_average_focus_and_last_studied_reflect_real_entries(self):
        self.start()
        self.advance(600)
        study_timer.stop_timer()
        self.advance(60)
        self.start()
        self.advance(1800)
        study_timer.stop_timer()
        metrics = study_timer.course_metrics(study_timer.read_entries(), "math-analysis")
        self.assertEqual(metrics["average_focus_minutes"], 20.0)
        self.assertIsNotNone(metrics["last_studied_at"])


class MigrationTests(StudyTimerTestCase):
    def test_legacy_open_sessions_classify_unverified_and_contribute_zero(self):
        record = study_timer.migrate_legacy({
            "math-analysis": [
                {"id": "session-late", "started_at": "2026-09-14T01:34:24Z"},
                {"id": "session-closed", "started_at": "2026-09-13T01:00:00Z", "ended_at": "2026-09-13T01:30:00Z"},
            ],
            "german": [{"id": "session-de", "started_at": "2026-09-14T01:34:24Z"}],
        })
        self.assertEqual(record["count"], 2)
        rows = [r for r in record["sessions"] if r["course_id"] == "math-analysis"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["classification"], "unverified/abandoned")
        self.assertEqual(rows[0]["counted_seconds"], 0)
        # Idempotent: a second call without force reads the recorded file.
        again = study_timer.migrate_legacy({}, force=False)
        self.assertEqual(again["applied_at"], record["applied_at"])
        self.assertEqual(study_timer.legacy_classification()["math-analysis"][0]["session_id"], "session-late")
        self.assertEqual(study_timer.totals(study_timer.read_entries())["all_time_minutes"], 0.0)

    def test_legacy_classification_reaches_course_study_as_zero(self):
        study_timer.migrate_legacy({"math-analysis": [{"id": "s1", "started_at": "2026-09-14T01:34:24Z"}]})
        sys.path.insert(0, str(ROOT / "backend"))
        from study import course_study
        legacy = study_timer.legacy_classification().get("math-analysis")
        study = course_study({"sessions": [{"id": "s1", "started_at": "2026-09-14T01:34:24Z"}]},
                             {"topics": []}, [], ledger={"all_time_minutes": None}, legacy=legacy)
        self.assertEqual(study["unverified_open_sessions"][0]["classification"], "unverified/abandoned")
        self.assertIsNone(study["all_time_minutes"])
        self.assertEqual(study["completed_focus_sessions"], 0)
        self.assertNotIn("active_elapsed_minutes", study)


class PrefsAndReflectionTests(StudyTimerTestCase):
    def test_prefs_validate_goal_timezone_and_days(self):
        daily = study_timer.write_prefs(payload={"daily_goal_minutes": 90})
        self.assertEqual(daily["prefs"]["daily_goal_minutes"], 90)
        for bad in (0, 4, 1441, 30.5, True, "30"):
            with self.assertRaises(ValueError):
                study_timer.write_prefs(payload={"daily_goal_minutes": bad})
        self.assertIsNone(study_timer.write_prefs(payload={"daily_goal_minutes": None})["prefs"]["daily_goal_minutes"])
        saved = study_timer.write_prefs(payload={"weekly_goal_minutes": 300})
        self.assertEqual(saved["prefs"]["weekly_goal_minutes"], 300)
        monthly = study_timer.write_prefs(payload={"monthly_goal_minutes": 1200})
        self.assertEqual(monthly["prefs"]["monthly_goal_minutes"], 1200)
        cleared = study_timer.write_prefs(payload={"monthly_goal_minutes": None})
        self.assertIsNone(cleared["prefs"]["monthly_goal_minutes"])
        with self.assertRaises(ValueError):
            study_timer.write_prefs(payload={"monthly_goal_minutes": 5})
        with self.assertRaises(ValueError):
            study_timer.write_prefs(payload={"monthly_goal_minutes": 99999})
        # The per-topic plan: 5..600 whole minutes, None clears.
        plan = study_timer.write_prefs(payload={"plan_minutes_per_topic": 30})
        self.assertEqual(plan["prefs"]["plan_minutes_per_topic"], 30)
        for bad in (0, 4, 601, 30.5, True, "30"):
            with self.assertRaises(ValueError):
                study_timer.write_prefs(payload={"plan_minutes_per_topic": bad})
        self.assertIsNone(study_timer.write_prefs(payload={"plan_minutes_per_topic": None})["prefs"]["plan_minutes_per_topic"])
        with self.assertRaises(ValueError):
            study_timer.write_prefs(payload={"weekly_goal_minutes": 5})
        with self.assertRaises(ValueError):
            study_timer.write_prefs(payload={"reminder": {"time_of_day": "25:00"}})
        with self.assertRaises(ValueError):
            study_timer.write_prefs(payload={"reminder": {"days": ["monday"]}})
        ok = study_timer.write_prefs(payload={"reminder": {"enabled": True, "time_of_day": "19:30", "days": ["mon", "wed"]}})
        self.assertTrue(ok["prefs"]["reminder"]["enabled"])

    def test_a_malformed_state_file_is_named_not_the_raw_json_error(self):
        """The single-document reader leaked json.loads' own message as the 400.

        prefs.json/timer.json/migration.json are app-owned but user-editable, so a
        damaged one reached the caller as "Expecting property name enclosed in
        double quotes: line 1 column 2 (char 1)". Every other reader here names the
        file ("... contains a malformed record").
        """
        root=self.data/"study"; root.mkdir(parents=True,exist_ok=True)
        (root/"prefs.json").write_text("{not json")
        with self.assertRaises(ValueError) as caught: study_timer.read_prefs()
        message=str(caught.exception)
        self.assertIn("prefs.json",message)
        self.assertNotIn("Expecting property name",message)

    def test_reflection_records_reason_only_from_the_vocabulary(self):
        with self.assertRaises(ValueError):
            study_timer.write_reflection(payload={"course_id": "german", "reason": "because"})
        saved = study_timer.write_reflection(payload={"course_id": "german", "signal_id": "gap-since-last",
                                                      "reason": "interrupted", "note": "travel"})
        self.assertEqual(saved["status"], "recorded")

    def test_reminder_handoff_creates_nothing(self):
        handoff = study_timer.reminder_handoff(courses=("math-analysis",))
        self.assertFalse(handoff["created"])
        self.assertIn("cron_definition", handoff)
        self.assertIn("schedule", handoff["cron_definition"])
        # No jobs file, no crons directory: a handoff is data, not an action.
        self.assertFalse((self.data / "study" / "crons.json").exists())


class SignalsTests(StudyTimerTestCase):
    def test_signal_phrase_is_observational_and_evidence_bound(self):
        entries = [{"kind": "cancelled", "counted_seconds": 0, "ended_at": self.now[0]},
                   {"kind": "cancelled", "counted_seconds": 0, "ended_at": self.now[0]},
                   {"kind": "cancelled", "counted_seconds": 0, "ended_at": self.now[0]}]
        signals = study_timer.signals(entries, courses=("math-analysis",), catalog_by_course={},
                                      prefs={"weekly_goal_minutes": None, "reminder": {}},
                                      reviews_by_course={}, now=self.now[0])
        friction = [s for s in signals if s["id"] == "repeated-short-cancelled"]
        self.assertEqual(len(friction), 1)
        self.assertIn("cancelled", friction[0]["observation"])
        self.assertIn("evidence", friction[0])

    def test_weekly_goal_signal_counts_only_real_minutes(self):
        entries = [{"kind": "session", "counted_seconds": 600.0, "ended_at": self.now[0]}]
        signals = study_timer.signals(entries, courses=(), catalog_by_course={},
                                      prefs={"weekly_goal_minutes": 300, "reminder": {}},
                                      reviews_by_course={}, now=self.now[0])
        behind = [s for s in signals if s["id"] == "weekly-goal-behind"]
        self.assertEqual(len(behind), 1)
        self.assertEqual(behind[0]["evidence"]["goal_minutes"], 300)

    def test_pending_review_with_a_due_date_is_reported_not_a_crash(self):
        """`isinstance(r.get('due_at'))` passed one argument.

        The comprehension only runs when a course actually has a pending review,
        so every existing test (which passed reviews_by_course={}) missed it and
        /api/study/summary raised TypeError for any learner with a due review --
        the ordinary result of a failed, confirmed attempt.
        """
        def review(due):
            return study_timer.signals([], courses=("math-analysis",), catalog_by_course={},
                                       prefs={"weekly_goal_minutes": None, "reminder": {}},
                                       reviews_by_course={"math-analysis": [{"id": "review-1", "due_at": due}]},
                                       now=self.now[0])
        overdue = [s["id"] for s in review("2000-01-01T00:00:00+00:00") if s["id"].startswith("overdue-review")]
        self.assertEqual(overdue, ["overdue-review-math-analysis"])
        self.assertEqual([s for s in review("2999-01-01T00:00:00+00:00") if s["id"].startswith("overdue-review")], [])
        self.assertEqual([s for s in review(None) if s["id"].startswith("overdue-review")], [])
        # A pending list can also hold a non-dict row; the item shape must be
        # skipped like the fields, not raised as a misleading "record unavailable".
        mixed = study_timer.signals([], courses=("math-analysis",), catalog_by_course={},
                                    prefs={"weekly_goal_minutes": None, "reminder": {}},
                                    reviews_by_course={"math-analysis": ["not-a-dict", {"id": "review-1", "due_at": "2000-01-01T00:00:00+00:00"}]},
                                    now=self.now[0])
        self.assertEqual([s["id"] for s in mixed if s["id"].startswith("overdue-review")], ["overdue-review-math-analysis"])


class OpLogBoundTests(StudyTimerTestCase):
    """The op-replay cache must survive its own growth.

    Each ops row stores the whole result it replayed, so the cache passes a
    small fixed read cap long before ``MAX_OPS`` entries. When the reader
    refused it, ``_load_ops`` returned an empty list: every ``op_id`` replay was
    silently re-applied (a duplicated start/stop double-wrote) and the trim
    never ran, so the file grew without bound too.
    """

    def test_op_replay_survives_an_oversized_op_log(self):
        path = study_timer.ops_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        filler = [{"op_id": f"filler-{i}", "action": "timer/start", "at": "2026-09-16T09:00:00Z",
                   "result": {"status": "started", "note": "x" * 900}} for i in range(300)]
        path.write_text("".join(json.dumps(row) + "\n" for row in filler))
        self.assertGreater(path.stat().st_size, 262144)
        first = self.start(op_id="op-after-cap")
        self.assertEqual(first["status"], "started")
        # The same op_id is replayed, not re-applied: a re-apply would refuse
        # because a timer is already running.
        replay = self.start(op_id="op-after-cap")
        self.assertTrue(replay.get("replayed"))
        self.assertEqual(replay["status"], "started")
        self.assertIn("op-after-cap", [row.get("op_id") for row in study_timer._load_ops()])

    def test_op_log_is_trimmed_to_its_bound(self):
        with patch.object(study_timer, "MAX_OPS", 5):
            for i in range(12):
                study_timer._record_op(f"op-{i}", "reflection", {"status": "recorded", "i": i})
        rows = study_timer._load_ops()
        self.assertEqual([row["op_id"] for row in rows], [f"op-{i}" for i in range(7, 12)])

    def test_reason_counts_survive_a_large_reflection_log(self):
        # The reflection log has no rotation, so a fixed read cap that eventually
        # trips turned every study summary into a permanent 400.
        path = study_timer.reflections_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        rows = [{"at": "2026-09-16T09:00:00Z", "course_id": "math-analysis",
                 "signal_id": "repeated-short-cancelled", "reason": "too-short",
                 "note": "y" * 200} for _ in range(1500)]
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        self.assertGreater(path.stat().st_size, 262144)
        counts = study_timer._recorded_reasons()
        self.assertTrue(0 < counts["repeated-short-cancelled:too-short"] <= 1500)

    def test_atomic_write_uses_a_unique_temp_name(self):
        """Two writers to one file must not share a single "*.tmp" name.

        Observed shape: _atomic_write wrote "<name>.tmp", so two overlapping
        writes to the same file could replace each other's half-written temp.
        """
        seen = []
        real = study_timer.os.replace
        def capture(src, dst):
            seen.append(Path(src).name)
            return real(src, dst)
        target = study_timer.study_root() / "timer.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        with patch.object(study_timer.os, "replace", capture):
            study_timer._atomic_write(target, {"a": 1})
            study_timer._atomic_write(target, {"a": 2})
        self.assertEqual(len(seen), 2)
        self.assertNotEqual(seen[0], seen[1])
        self.assertTrue(all(name.endswith(".tmp") for name in seen))

    def test_a_torn_final_line_is_dropped_not_fatal(self):
        # An fsynced append can leave the last line half-written after a crash;
        # the module has always documented that as the one tolerated
        # corruption, but the reader used to refuse the whole file for it.
        path = study_timer.ledger_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.start()
        study_timer.stop_timer()
        with open(path, "a", encoding="utf-8") as handle:
            handle.write('{"schema": 1, "kind": "sess')
        self.assertEqual(len(study_timer.read_entries()), 1)

    def test_a_malformed_interior_line_is_still_refused(self):
        path = study_timer.ledger_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.start()
        study_timer.stop_timer()
        text = path.read_text(encoding="utf-8")
        path.write_text("not json\n" + text)
        with self.assertRaises(ValueError):
            study_timer.read_entries()


if __name__ == "__main__":
    unittest.main()
