from __future__ import annotations

import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from session_handoff import (  # noqa: E402
    END_MARKER,
    START_MARKER,
    StateStoreError,
    apply_decision,
    create_handoff,
    import_report,
    record_decision,
)
from state_store import StateStore  # noqa: E402


def marked(report: dict) -> str:
    return f"{START_MARKER}\n{json.dumps(report)}\n{END_MARKER}\n"


def sample_report(handoff: dict) -> dict:
    response_hash = hashlib.sha256(b"learner answer").hexdigest()
    return {
        "schema_version": "1.0",
        "report_id": "rpt_test_session",
        "handoff_id": handoff["handoff_id"],
        "session_id": handoff["session_id"],
        "binding_nonce": handoff["binding_nonce"],
        "base_revision": handoff["base_revision"],
        "provider": {"label": "test", "model": "test-model", "external_conversation_id": None},
        "timing": {"claimed_started_at": None, "claimed_ended_at": None},
        "learner_work": [{
            "attempt_local_id": "attempt_1",
            "topic_id": "python.functions",
            "stage": "recall",
            "response_summary": "Learner explained parameters and return values.",
            "response_sha256": response_hash,
            "support_used": [],
            "artifacts": [],
        }],
        "evaluations": [{
            "attempt_local_id": "attempt_1",
            "topic_id": "python.functions",
            "stage": "recall",
            "result": "pass",
            "score": 0.8,
            "confidence": 0.7,
            "rubric": [],
            "rationale": "The explanation distinguished inputs from outputs.",
            "verification": ["Asked a changed-context follow-up."],
            "status": "proposed",
        }],
        "state_proposals": [{
            "proposal_local_id": "proposal_1",
            "domain": "progress",
            "operation": "update",
            "target_ref": "python.functions",
            "rationale": "Record the completed recall practice.",
            "payload": {"changes": {"status": "learning", "highest_evidence_stage": "recall"}},
        }],
        "uncertainties": [],
        "privacy_declaration": {
            "raw_transcript_excluded": True,
            "sensitive_data_present": False,
            "redaction_performed": False,
            "notes": "No raw transcript included.",
        },
    }


class ExternalSessionHandoffTests(unittest.TestCase):
    def test_import_is_provisional_replay_is_idempotent_and_conflict_is_quarantined(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = StateStore(td)
            before = store.ensure_current()
            created = create_handoff(
                td,
                topic_ids=["python.functions"],
                objective="Explain and use Python functions.",
                acceptance_criteria=["Explain parameters and return values without hints."],
            )
            report = sample_report(created["handoff"])
            imported = import_report(td, report_text=marked(report))
            self.assertEqual(imported["status"], "imported")
            self.assertEqual(store.read_current(), before)

            replayed = import_report(td, report_text=marked(report))
            self.assertEqual(replayed["status"], "replayed")
            self.assertEqual(store.read_current(), before)

            conflicting = copy.deepcopy(report)
            conflicting["uncertainties"] = ["Changed content under the same report ID."]
            conflict = import_report(td, report_text=marked(conflicting))
            self.assertEqual(conflict["status"], "conflict")
            self.assertEqual(store.read_current(), before)

    def test_explicit_learner_decision_controls_confirmation_and_apply(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            created = create_handoff(
                td,
                topic_ids=["python.functions"],
                objective="Explain Python functions.",
                acceptance_criteria=["Produce an independent explanation."],
            )
            report = sample_report(created["handoff"])
            receipt = import_report(td, report_text=marked(report))
            bundle = StateStore(td).get_object(receipt["provisional_object_hash"])
            proposal_id = bundle["proposals"][0]["canonical_proposal_id"]
            decision = record_decision(
                td,
                report_id=report["report_id"],
                decision="approve",
                accepted_proposal_ids=[proposal_id],
                confirmed_attempt_ids=["attempt_1"],
                actor_role="learner",
            )
            result = apply_decision(td, decision_id=decision["decision_id"], expected_revision=0)
            self.assertEqual(result["workspace_revision"], 1)
            _, domains = StateStore(td).read_snapshot()
            self.assertTrue(domains["progress"]["evidence"][0]["confirmed"])

    def test_external_payload_cannot_set_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            created = create_handoff(
                td,
                topic_ids=["python.functions"],
                objective="Explain Python functions.",
                acceptance_criteria=["Give an explanation."],
            )
            report = sample_report(created["handoff"])
            report["state_proposals"][0]["payload"]["confirmed"] = True
            with self.assertRaises(StateStoreError):
                import_report(td, report_text=marked(report))


if __name__ == "__main__":
    unittest.main()
