from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from render_status_dashboard import render_dashboard  # noqa: E402
from state_store import StateStore  # noqa: E402


class StatusDashboardTests(unittest.TestCase):
    def test_dashboard_contains_all_governed_domains_from_one_revision(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = StateStore(td)
            store.ensure_current()
            progress = {
                "schema_version": "1.0",
                "active_track_id": "python",
                "topics": {
                    "python.functions": {
                        "status": "learning",
                        "highest_evidence_stage": "recall",
                        "review_required": True,
                    }
                },
                "evidence": [],
                "exact_next_action": "Implement three small pure functions.",
            }
            updates = {
                "roadmap": {"schema_version": "1.0", "roadmap_id": "python-roadmap", "version": "2", "active_topic_id": "python.functions", "milestones": []},
                "progress": progress,
                "reviews": {"schema_version": "1.0", "items": [{"id": "rev_1", "topic_id": "python.functions", "stage": "recall", "due_at": "2000-01-01T00:00:00Z", "status": "scheduled"}]},
                "misconceptions": {"schema_version": "1.0", "items": [{"id": "mis_1", "topic_id": "python.functions", "status": "active", "summary": "Confuses print with return."}]},
                "projects": {"schema_version": "1.0", "items": [{"project_id": "project_1", "title": "Typed CLI", "status": "active", "current_milestone": "Argument contract"}]},
            }
            store.commit(updates, expected_revision=0)
            store.write_record_once("provisional", "rpt_waiting", {"object_hash": store.put_object({"report_digest": "a" * 64}), "report_digest": "a" * 64})
            store.write_record_once("conflicts", "cfl_test", {"kind": "test"})

            result = render_dashboard(td)
            text = Path(result["markdown"]).read_text(encoding="utf-8")
            self.assertIn("Canonical revision: `1`", text)
            self.assertIn("python.functions", text)
            self.assertIn("Due or overdue: **1**", text)
            self.assertIn("Confuses print with return", text)
            self.assertIn("Typed CLI", text)
            self.assertIn("Provisional reports awaiting decision | 1", text)
            self.assertIn("Conflicts requiring review | 1", text)
            self.assertIn("Integrity: `PASS`", text)


if __name__ == "__main__":
    unittest.main()
