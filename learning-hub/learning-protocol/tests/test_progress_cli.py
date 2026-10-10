"""The operator CLI must not be able to write mastery without evidence."""
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import progress_cli as cli


class StatusGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ws = Path(self.temp.name)
        (self.ws / "progress").mkdir(parents=True)
        (self.ws / "progress/progress.json").write_text(json.dumps(
            {"learner_id": "fixture", "topics": {}, "evidence": []}))

    def add(self, **kwargs):
        args = types.SimpleNamespace(topic_id="P0.1", status=None, notes=None)
        for key, value in kwargs.items(): setattr(args, key, value)
        return cli.cmd_add_topic(self.ws, args)

    def transition(self, **kwargs):
        args = types.SimpleNamespace(topic_id="P0.1", status="mastered", force=False)
        for key, value in kwargs.items(): setattr(args, key, value)
        return cli.cmd_transition(self.ws, args)

    def status(self):
        return json.loads((self.ws / "progress/progress.json").read_text())["topics"].get("P0.1", {})

    def test_add_topic_cannot_write_mastery_without_evidence(self):
        """add-topic wrote any STATUSES value straight into the record.

        Observed: the tree's only mastery gate lived in `transition`, so
        `add-topic --status mastered` fabricated mastery with no evidence at all.
        """
        with self.assertRaises(SystemExit) as raised:
            self.add(status="mastered")
        self.assertIn("--force", str(raised.exception))
        self.assertNotEqual(self.status().get("status"), "mastered")

    def test_add_topic_still_admits_a_first_status_inside_the_gate(self):
        self.add(status="learning")
        self.assertEqual(self.status()["status"], "learning")

    def test_a_non_adjacent_transition_without_force_still_refuses(self):
        with self.assertRaises(SystemExit):
            self.transition(force=False)

    def test_forced_transition_records_that_it_was_forced(self):
        self.transition(force=True)
        self.assertEqual(self.status()["status"], "mastered")
        self.assertEqual(self.status()["status_provenance"], "operator-forced")
