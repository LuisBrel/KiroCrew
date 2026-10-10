"""Journal ingestion, semantic proposal isolation, and memory promotion."""
from __future__ import annotations
from typing import Any
from .store import utc_now

class JournalError(RuntimeError):
    pass

PRIVACY_TO_SENS = {
    "normal": "ordinary",
    "private": "private",
    "restricted": "sensitive",
    "temporary": "private",
    "sealed": "restricted",
}

class JournalManager:
    def __init__(self, store, services=None):
        self.store = store
        self.services = services

    def ingest(self, text: str, *, privacy_mode="private", sensitivity=None, occurred_at=None, actor="user") -> dict[str, Any]:
        if privacy_mode not in PRIVACY_TO_SENS:
            raise JournalError("unknown journal privacy mode")
        # Event time is intentionally not silently embedded in the raw journal
        # schema. It may be promoted later as explicit evidence/memory metadata.
        payload = {
            "text": text,
            "privacy_mode": privacy_mode,
            "ingested_at": utc_now(),
            "interpretation_status": "raw_only",
        }
        if privacy_mode == "temporary":
            return {
                "persisted": False,
                "entry": payload,
                "event_time": occurred_at,
                "note": "temporary journal is not stored",
            }
        oid = self.store.put(
            "journal_entry",
            payload,
            sensitivity=sensitivity or PRIVACY_TO_SENS[privacy_mode],
            privacy_mode=privacy_mode,
            actor=actor,
        )
        return {"persisted": True, "id": oid}

    def create_proposals(self, journal_id: str, proposals: list[dict[str, Any]], *, summary="", questions=None, actor="reflection_companion") -> list[str]:
        journal = self.store.get(journal_id, include_sealed=True)
        if not journal or journal["object_type"] != "journal_entry":
            raise JournalError("journal entry not found")
        ids = []
        for proposal in proposals:
            payload = {
                "title": proposal.get("proposal_type", "journal proposal"),
                "summary": proposal["statement"],
                "status": "proposed",
                "created_at": utc_now(),
                "data": {
                    "journal_id": journal_id,
                    "statement": proposal["statement"],
                    "proposal_type": proposal.get("proposal_type", "fact"),
                    "epistemic_type": proposal.get("epistemic_type", "inferred"),
                    "confidence": float(proposal.get("confidence", 0.5)),
                    "needs_confirmation": bool(
                        proposal.get(
                            "needs_confirmation",
                            proposal.get("epistemic_type", "inferred") != "explicit",
                        )
                    ),
                    "reflection_summary": summary,
                    "questions": questions or [],
                },
            }
            oid = self.store.put(
                "journal_proposal",
                payload,
                sensitivity=journal["sensitivity"],
                privacy_mode=journal["privacy_mode"],
                actor=actor,
            )
            self.store.link(journal_id, oid, "derived_into", actor=actor)
            ids.append(oid)
        return ids

    def accept(self, proposal_id: str, *, confirmed=False, create_memory=False, actor="user") -> dict[str, Any]:
        proposal = self.store.get(proposal_id, include_sealed=True)
        if not proposal or proposal["object_type"] != "journal_proposal":
            raise JournalError("proposal not found")
        data = proposal["payload"].get("data", proposal["payload"])
        if data.get("needs_confirmation") and not confirmed:
            raise JournalError("inferred journal proposal requires explicit confirmation")
        if not self.services:
            raise JournalError("journal services are not connected")
        evidence = self.services.submit_personal_evidence(
            data["statement"],
            epistemic_type=data.get("epistemic_type", "explicit"),
            source_role="journal",
            sensitivity=proposal["sensitivity"],
            privacy_mode=proposal["privacy_mode"],
            actor=actor,
            tags=[data.get("proposal_type", "journal")],
        )
        if evidence.get("persisted"):
            self.store.link(proposal_id, evidence["id"], "accepted_as", actor=actor)
        memory_id = None
        if create_memory and evidence.get("persisted"):
            memory_id = self.services.create_memory(
                data["statement"], source_ids=[evidence["id"]], actor="memory_steward"
            )
        payload = dict(proposal["payload"])
        payload["status"] = "accepted"
        payload["updated_at"] = utc_now()
        self.store.put(
            "journal_proposal",
            payload,
            object_id=proposal_id,
            sensitivity=proposal["sensitivity"],
            privacy_mode=proposal["privacy_mode"],
            actor=actor,
        )
        return {"evidence": evidence, "memory_id": memory_id}

    def reject(self, proposal_id: str, actor="user") -> str:
        proposal = self.store.get(proposal_id, include_sealed=True)
        if not proposal:
            raise JournalError("proposal not found")
        payload = dict(proposal["payload"])
        payload["status"] = "rejected"
        payload["updated_at"] = utc_now()
        self.store.put(
            "journal_proposal",
            payload,
            object_id=proposal_id,
            sensitivity=proposal["sensitivity"],
            privacy_mode=proposal["privacy_mode"],
            actor=actor,
        )
        return proposal_id
