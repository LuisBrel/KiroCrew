"""Study-signal derivation: every field derived only from real records.

The load-bearing rule this file pins: an OPEN session (a tutor chat never
closed) is NOT active study and adds zero time -- the false reading that once
showed a 45-hour "session in progress" can never come back from this module.
Counted study time arrives only from the explicit timer ledger.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from study import course_study, topic_study, session_signals, _elapsed_minutes


NOW = "2026-09-15T12:00:00Z"


class StudySignalTests(unittest.TestCase):
    def test_open_session_is_never_active_study(self):
        closed = session_signals({"id": "s1", "started_at": "2026-09-15T10:00:00Z", "ended_at": "2026-09-15T10:45:00Z"})
        self.assertEqual(closed["duration_minutes"], 45.0)
        self.assertFalse(closed["open"])
        open_session = session_signals({"id": "s2", "started_at": "2026-09-14T01:34:24Z"})
        self.assertTrue(open_session["open"])
        self.assertIsNone(open_session["duration_minutes"])
        self.assertNotIn("elapsed_minutes", open_session)
        self.assertNotIn("active", open_session)

    def test_open_session_carries_the_migration_classification(self):
        signals = session_signals({"id": "s2", "started_at": "2026-09-14T01:34:24Z"},
                                  legacy={"classification": "unverified/abandoned"})
        self.assertEqual(signals["classification"], "unverified/abandoned")

    def test_malformed_or_reversed_timestamps_yield_none_never_zero(self):
        self.assertIsNone(_elapsed_minutes("not-a-date", NOW))
        self.assertIsNone(_elapsed_minutes(None, NOW))
        self.assertIsNone(_elapsed_minutes("2026-09-15T11:00:00Z", "2026-09-15T10:00:00Z"))

    def test_counted_time_comes_only_from_the_ledger_and_open_sessions_add_zero(self):
        progress = {"sessions": [
            {"id": "a", "started_at": "2026-09-15T09:00:00Z", "ended_at": "2026-09-15T09:30:00Z"},
            {"id": "b", "started_at": "2026-09-15T10:00:00Z", "ended_at": "2026-09-15T10:20:00Z"},
            {"id": "c", "started_at": "2026-09-14T01:34:24Z"},  # never closed
        ]}
        legacy = [{"session_id": "c", "classification": "unverified/abandoned", "counted_seconds": 0}]
        study = course_study(progress, {"topics": []}, [], ledger={"all_time_minutes": 12.5},
                             legacy=legacy, now=NOW)
        self.assertEqual(study["all_time_minutes"], 12.5)          # ledger only
        self.assertEqual(study["recorded_session_minutes"], 50.0)  # labelled secondary number
        self.assertEqual(study["closed_session_count"], 2)
        self.assertEqual(len(study["unverified_open_sessions"]), 1)
        self.assertEqual(study["unverified_open_sessions"][0]["classification"], "unverified/abandoned")
        for gone in ("active_elapsed_minutes", "active_session_count", "time_learned_minutes"):
            self.assertNotIn(gone, study)

    def test_no_estimate_source_when_catalog_has_no_minutes(self):
        study = course_study({"sessions": []}, {"topics": [{"id": "t1"}]}, [], now=NOW)
        self.assertIsNone(study["estimated_total_minutes"])
        self.assertEqual(study["estimate_source"], "none")
        self.assertIsNone(study["estimated_remaining_minutes"])

    def test_non_map_topics_degrades_instead_of_raising(self):
        """An owner-edited record can carry ``topics`` as a list.

        ``topics.values()`` then raised AttributeError, which the signed route
        reported as the generic "Learning record unavailable" 503 -- misleading,
        because the record was readable and only its shape was wrong. Every other
        malformed field here is skipped, so this one is too.
        """
        study = course_study({"sessions": [], "topics": ["P0.1"]}, {"topics": []}, [], now=NOW)
        self.assertIsNone(study["last_practiced_at"])
        self.assertEqual(study["closed_session_count"], 0)

    def test_estimate_remaining_subtracts_counted_ledger_minutes_only(self):
        info = {"topics": [{"id": "t1", "estimated_minutes": 60}, {"id": "t2", "estimated_minutes": 40}]}
        progress = {"sessions": [{"id": "a", "started_at": "2026-09-15T09:00:00Z", "ended_at": "2026-09-15T09:30:00Z"}]}
        study = course_study(progress, info, [], ledger={"all_time_minutes": 30.0}, now=NOW)
        self.assertEqual(study["estimated_total_minutes"], 100.0)
        self.assertEqual(study["estimate_source"], "catalog")
        self.assertEqual(study["estimated_remaining_minutes"], 70.0)

    def test_estimate_without_ledger_time_reports_no_remaining(self):
        info = {"topics": [{"id": "t1", "estimated_minutes": 60}]}
        study = course_study({"sessions": []}, info, [], ledger={"all_time_minutes": None}, now=NOW)
        self.assertIsNone(study["estimated_remaining_minutes"])

    def test_first_started_and_last_activity_are_real_instants(self):
        progress = {"sessions": [
            {"id": "a", "started_at": "2026-09-14T09:00:00Z", "ended_at": "2026-09-14T09:30:00Z",
             "checkpoints": [{"created_at": "2026-09-14T09:29:00Z"}]},
            {"id": "b", "started_at": "2026-09-15T10:00:00Z", "ended_at": "2026-09-15T10:20:00Z"},
        ], "attempts": [{"created_at": "2026-09-15T10:15:00Z"}]}
        study = course_study(progress, {"topics": []}, [], now=NOW)
        self.assertEqual(study["first_started_at"], "2026-09-14T09:00:00Z")
        self.assertEqual(study["last_activity_at"], "2026-09-15T10:20:00Z")

    def test_reviews_next_due_and_overdue_count(self):
        reviews = [
            {"topic_id": "t1", "status": "pending", "due_at": "2026-09-14T00:00:00Z"},  # overdue
            {"topic_id": "t2", "status": "pending", "due_at": "2026-09-16T00:00:00Z"},
            {"topic_id": "t3", "status": "done", "due_at": "2026-09-10T00:00:00Z"},     # not pending
        ]
        study = course_study({"sessions": []}, {"topics": []}, reviews, now=NOW)
        self.assertEqual(study["next_review_due_at"], "2026-09-14T00:00:00Z")
        self.assertEqual(study["reviews_overdue"], 1)
        self.assertEqual(study["reviews_pending"], 2)

    def test_empty_course_reports_unknown_not_fabricated_zero(self):
        study = course_study({"sessions": []}, {"topics": []}, [], now=NOW)
        self.assertIsNone(study["all_time_minutes"])
        self.assertIsNone(study["last_studied_at"])
        self.assertIsNone(study["first_started_at"])
        self.assertEqual(study["completed_focus_sessions"], 0)
        self.assertEqual(study["unverified_open_sessions"], [])
        self.assertIsNone(study["average_focus_minutes"])

    def test_live_timer_view_is_attached_as_a_separate_fact(self):
        view = {"course_id": "math-analysis", "status": "running", "counted_focus_seconds": 300.0}
        study = course_study({"sessions": []}, {"topics": []}, [], timer=view, now=NOW)
        self.assertEqual(study["timer"]["counted_focus_seconds"], 300.0)
        self.assertIsNone(study["all_time_minutes"])  # the live timer is not folded into totals

    def test_topic_study_reads_real_state_and_ledger_metrics(self):
        signals = topic_study("t1", {"status": "practising", "confidence": 3, "last_practiced_at": "2026-09-15T09:00:00Z"},
                              [{"topic_id": "t1", "due_at": "2026-09-18T00:00:00Z"}],
                              ledger={"all_time_minutes": 42.5, "completed_sessions": 3,
                                      "last_studied_at": "2026-09-15T11:00:00Z"})
        self.assertEqual(signals["status"], "practising")
        self.assertEqual(signals["confidence"], 3)
        self.assertEqual(signals["last_practiced_at"], "2026-09-15T09:00:00Z")
        self.assertEqual(signals["next_review_due_at"], "2026-09-18T00:00:00Z")
        self.assertEqual(signals["all_time_minutes"], 42.5)
        self.assertEqual(signals["completed_focus_sessions"], 3)

    def test_topic_study_unstudied_reports_unknown(self):
        signals = topic_study("t9", {}, [])
        self.assertEqual(signals["status"], "not-started")
        self.assertIsNone(signals["last_practiced_at"])
        self.assertIsNone(signals["next_review_due_at"])
        self.assertIsNone(signals["all_time_minutes"])
        self.assertIsNone(signals["completed_focus_sessions"])


if __name__ == "__main__":
    unittest.main()
