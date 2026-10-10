from __future__ import annotations

import json
from pathlib import Path

from runtime.app import build_runtime

ROOT = Path(__file__).resolve().parents[1]
DB_PASSPHRASE = "encrypted-model-lifecycle-database-passphrase"
BACKUP_PASSPHRASE = "encrypted-model-lifecycle-backup-passphrase"
PRIVATE_EVIDENCE_MARKER = "PRIVATE-EVIDENCE-MARKER-9f13"
RAW_JOURNAL_MARKER = "RAW-JOURNAL-MARKER-a271"


def _journal_fixture(_request):
    return {
        "summary": "Luis described a frustrating study start and a useful recovery step.",
        "proposals": [
            {
                "statement": "Luis explicitly reported frustration while beginning the task.",
                "proposal_type": "emotion_state",
                "confidence": 0.96,
                "needs_confirmation": False,
            },
            {
                "statement": "A concrete first action may help Luis begin difficult study tasks.",
                "proposal_type": "pattern",
                "confidence": 0.66,
                "needs_confirmation": True,
            },
        ],
        "questions": ["Did defining the first action make starting easier?"],
    }


def _luis_b_fixture(request):
    evidence_id = request.context["allowed_evidence_ids"][0]
    return {
        "claim": "Luis may prefer a concrete first action before difficult study sessions.",
        "domain": "study_preferences",
        "epistemic_type": "inferred",
        "confidence": 0.76,
        "evidence_ids": [evidence_id],
        "requires_confirmation": True,
    }


def _knowledge_fixture(request):
    source_id = request.context["source_records_untrusted"][0]["source_id"]
    return {
        "title": "Feedback loops and deliberate practice",
        "claims": [
            "Feedback changes subsequent behavior when it is timely and actionable."
        ],
        "domains": ["systems", "learning_science"],
        "sources": [
            {
                "source_id": source_id,
                "claim_support": "The bounded source describes feedback changing later practice.",
                "quality": 0.9,
            }
        ],
        "limitations": [
            "A human learner is not equivalent to a simple linear control system."
        ],
        "transfer_links": [
            {
                "domain": "personal_planning",
                "connection": "Review outcomes can alter the next plan.",
                "break_condition": "Plans also depend on values, emotion, and changing context.",
            }
        ],
        "confidence": 0.84,
    }


def _fixtures():
    return {
        "journal_interpretation": _journal_fixture,
        "luis_b_update": _luis_b_fixture,
        "knowledge_synthesis": _knowledge_fixture,
    }


def test_encrypted_model_luis_b_lifecycle(tmp_path):
    db_path = tmp_path / "state" / "lifeos.db.enc"
    backup_path = tmp_path / "backups" / "lifeos.portable.enc"

    with build_runtime(
        ROOT,
        db_path,
        storage_backend="encrypted_memory",
        passphrase=DB_PASSPHRASE,
        model_fixtures=_fixtures(),
    ) as runtime:
        evidence_id = runtime.services.submit_personal_evidence(
            f"{PRIVATE_EVIDENCE_MARKER}: I often start better when the first action is concrete.",
            epistemic_type="explicit",
            source_role="user",
            sensitivity="restricted",
            privacy_mode="restricted",
        )["id"]

        model_claim = runtime.services.model_propose_luis_b_update(
            [evidence_id],
            {"bounded_summary": "User explicitly described a study-start preference."},
            provider_id="fixture",
        )["payload"]
        claim_id = runtime.services.propose_luis_b_update(
            model_claim["claim"],
            model_claim["evidence_ids"],
            confidence=model_claim["confidence"],
            domain=model_claim["domain"],
            epistemic_type=model_claim["epistemic_type"],
            sensitivity="restricted",
            privacy_mode="restricted",
        )
        claim_before = runtime.store.get(claim_id, include_sealed=True)
        assert claim_before["payload"]["status"] == "proposed"
        runtime.services.confirm_luis_b_update(claim_id, principal="user")
        assert runtime.store.get(claim_id, include_sealed=True)["payload"]["status"] == "confirmed"

        journal_text = (
            f"{RAW_JOURNAL_MARKER}: I felt frustrated starting mathematics, "
            "then defined one ten-minute action and continued."
        )
        journal_id = runtime.services.journal_add(journal_text, privacy="private")["id"]
        interpretation = runtime.services.model_interpret_journal(
            journal_text, provider_id="fixture"
        )["payload"]
        proposal_ids = runtime.services.journal.create_proposals(
            journal_id,
            interpretation["proposals"],
            summary=interpretation["summary"],
            questions=interpretation["questions"],
        )
        assert len(proposal_ids) == 2
        # Model interpretation remains a proposal boundary; it cannot silently
        # become personal evidence or a Luis-B claim.
        assert runtime.store.get(proposal_ids[0])["object_type"] == "journal_proposal"
        assert len(runtime.store.query(["personal_evidence"], max_sensitivity="restricted")) == 1

        source_record = {
            "source_id": "bounded-source-feedback-1",
            "title": "Bounded feedback source",
            "text": "Feedback can change later practice when the signal is actionable.",
            "publisher": "test fixture",
            "quality": 0.9,
        }
        synthesis = runtime.services.model_synthesize_knowledge(
            [source_record], provider_id="fixture"
        )["payload"]
        knowledge_id = runtime.services.create_knowledge_unit(
            synthesis["title"],
            synthesis["claims"],
            domains=synthesis["domains"],
            sources=synthesis["sources"],
            confidence=synthesis["confidence"],
            transfer_links=synthesis["transfer_links"],
            limitations=synthesis["limitations"],
        )
        assert runtime.store.get(knowledge_id)["object_type"] == "knowledge_unit"

        backup_receipt = runtime.services.backup_state_encrypted(
            backup_path, BACKUP_PASSPHRASE, principal="user"
        )
        assert backup_path.exists()
        assert backup_receipt["artifact_kind"] == "database_backup"
        backup_bytes = backup_path.read_bytes()
        assert b"SQLite format 3" not in backup_bytes
        assert PRIVATE_EVIDENCE_MARKER.encode() not in backup_bytes
        assert RAW_JOURNAL_MARKER.encode() not in backup_bytes

        affected = runtime.store.delete_with_lineage(
            evidence_id, "user correction/removal", actor="user"
        )
        assert evidence_id in affected
        assert claim_id in affected
        assert runtime.store.get(evidence_id) is None
        assert runtime.store.get(claim_id) is None
        assert runtime.store.get(journal_id) is not None
        assert runtime.store.get(knowledge_id) is not None

        model_audits = runtime.store.query(
            ["model_run_record"], max_sensitivity="ordinary", limit=20
        )
        assert len(model_audits) == 3
        audit_text = json.dumps(model_audits, sort_keys=True)
        assert PRIVATE_EVIDENCE_MARKER not in audit_text
        assert RAW_JOURNAL_MARKER not in audit_text
        assert all(not row["payload"]["raw_prompt_persisted"] for row in model_audits)
        assert all(not row["payload"]["raw_context_persisted"] for row in model_audits)
        assert all(not row["payload"]["raw_output_persisted"] for row in model_audits)

    encrypted_bytes = db_path.read_bytes()
    assert b"SQLite format 3" not in encrypted_bytes
    assert PRIVATE_EVIDENCE_MARKER.encode() not in encrypted_bytes
    assert RAW_JOURNAL_MARKER.encode() not in encrypted_bytes

    with build_runtime(
        ROOT,
        db_path,
        storage_backend="encrypted_memory",
        passphrase=DB_PASSPHRASE,
        model_fixtures=_fixtures(),
    ) as reopened:
        assert reopened.store.integrity_check() == "ok"
        invalid_evidence = reopened.store.get(
            evidence_id, include_sealed=True, include_invalidated=True
        )
        invalid_claim = reopened.store.get(
            claim_id, include_sealed=True, include_invalidated=True
        )
        assert invalid_evidence is not None and invalid_evidence["status"] == "invalidated"
        assert invalid_claim is not None and invalid_claim["status"] == "invalidated"
        assert reopened.store.get(journal_id) is not None
        assert reopened.store.get(knowledge_id) is not None
        assert len(
            reopened.store.query(
                ["model_run_record"], max_sensitivity="ordinary", limit=20
            )
        ) == 3
