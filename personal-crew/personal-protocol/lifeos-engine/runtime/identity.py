"""Temporal identity supersession and contradiction workflows."""
from __future__ import annotations

from .store import utc_now


class IdentityManager:
    def __init__(self, store):
        self.store = store

    def open_contradiction(
        self,
        claim_a_id,
        claim_b_id,
        *,
        reason,
        relationship="uncertain",
        confidence=0.5,
        actor="identity_auditor",
    ):
        for claim_id in (claim_a_id, claim_b_id):
            row = self.store.get(claim_id, include_sealed=True)
            if not row or row["object_type"] != "luis_b_claim":
                raise ValueError("claim not found")
        payload = {
            "claim_a_id": claim_a_id,
            "claim_b_id": claim_b_id,
            "reason": reason,
            "relationship": relationship,
            "confidence": float(confidence),
            "status": "open",
            "created_at": utc_now(),
        }
        oid = self.store.put(
            "contradiction_case", payload, sensitivity="private",
            privacy_mode="private", actor=actor,
        )
        self.store.link(claim_a_id, oid, "supports", actor=actor)
        self.store.link(claim_b_id, oid, "supports", actor=actor)
        return oid

    def supersede(
        self,
        old_claim_id,
        new_claim_id,
        *,
        valid_to=None,
        reason="temporal change",
        actor="luis_b_curator",
    ):
        old = self.store.get(old_claim_id, include_sealed=True)
        new = self.store.get(new_claim_id, include_sealed=True)
        if not old or not new:
            raise ValueError("claim not found")
        p = dict(old["payload"])
        p["status"] = "superseded"
        p["valid_to"] = valid_to or utc_now()
        p["superseded_reason"] = reason
        self.store.put(
            "luis_b_claim", p, object_id=old_claim_id,
            sensitivity=old["sensitivity"], privacy_mode=old["privacy_mode"],
            actor=actor,
        )
        self.store.link(
            old_claim_id, new_claim_id, "superseded_by", {"reason": reason}, actor=actor
        )
        return {"old": old_claim_id, "new": new_claim_id}

    def resolve_contradiction(
        self,
        case_id: str,
        *,
        resolution: str,
        notes: str,
        chosen_claim_id: str | None = None,
        actor: str = "user",
    ) -> str:
        row = self.store.get(case_id, include_sealed=True)
        if not row or row["object_type"] != "contradiction_case":
            raise ValueError("contradiction case not found")
        payload = dict(row["payload"])
        if payload["status"] != "open":
            raise ValueError("contradiction case is not open")
        if chosen_claim_id is not None and chosen_claim_id not in {
            payload["claim_a_id"], payload["claim_b_id"]
        }:
            raise ValueError("chosen claim is outside the contradiction case")
        payload.update(
            status="resolved",
            resolved_at=utc_now(),
            resolution=resolution,
            resolution_notes=notes,
            chosen_claim_id=chosen_claim_id,
        )
        self.store.put(
            "contradiction_case", payload, object_id=case_id,
            sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"],
            actor=actor,
        )
        if resolution == "claim_a_preferred":
            chosen_claim_id = payload["claim_a_id"]
        elif resolution == "claim_b_preferred":
            chosen_claim_id = payload["claim_b_id"]
        if chosen_claim_id:
            other = (
                payload["claim_b_id"]
                if chosen_claim_id == payload["claim_a_id"]
                else payload["claim_a_id"]
            )
            chosen = self.store.get(chosen_claim_id, include_sealed=True)
            other_row = self.store.get(other, include_sealed=True)
            if chosen and other_row and resolution in {"claim_a_preferred", "claim_b_preferred"}:
                p = dict(other_row["payload"])
                p["status"] = "contradicted"
                self.store.put(
                    "luis_b_claim", p, object_id=other,
                    sensitivity=other_row["sensitivity"],
                    privacy_mode=other_row["privacy_mode"], actor=actor,
                )
        return case_id
