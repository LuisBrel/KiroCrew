"""Report validation must refuse by name, before the workspace is consulted."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import tutor_handoff


def report(**overrides):
    base = {"schema_version": "1.0", "report_id": "r1", "session_id": "s1", "learner_id": "fixture",
            "program_id": "p1", "started_at": "2026-01-01T00:00:00Z", "ended_at": "2026-01-01T01:00:00Z",
            "objective": "An objective", "topic_evidence": [], "misconceptions": [], "project_updates": [],
            "blockers": [], "exact_next_action": "A next action"}
    base.update(overrides)
    return base


class ReportShapeTests(unittest.TestCase):
    """validate_report checked only the top level, so a schema-violating report reached
    the importer and raised a raw KeyError/TypeError traceback instead of the module's
    usual refused-by-name SystemExit. The workspace path is deliberately absent: the
    shape checks run before any workspace read.
    """
    def refuse(self, **overrides):
        with self.assertRaises(SystemExit) as raised:
            tutor_handoff.validate_report(report(**overrides), Path("/nonexistent-workspace"))
        return str(raised.exception)

    def test_a_misconception_without_its_required_fields_is_named(self):
        message = self.refuse(misconceptions=[{"topic_id": "t1"}])
        self.assertIn("misconception", message.lower())

    def test_a_project_update_without_a_project_id_is_named(self):
        message = self.refuse(project_updates=[{"note": "no identifier"}])
        self.assertIn("project_id", message)

    def test_a_non_list_section_is_refused_not_iterated(self):
        self.assertIn("must be a list", self.refuse(blockers="not a list"))
        self.assertIn("must be a list", self.refuse(topic_evidence={"not": "a list"}))

    def test_a_missing_top_level_field_is_still_named_first(self):
        bad = report(); del bad["objective"]
        with self.assertRaises(SystemExit) as raised:
            tutor_handoff.validate_report(bad, Path("/nonexistent-workspace"))
        self.assertIn("missing fields", str(raised.exception))
