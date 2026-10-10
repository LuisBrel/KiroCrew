"""Governed Knowledge & Capability Engine.

The engine deliberately separates:

* external research sources;
* deterministic source verification;
* normalized claim candidates;
* claim-level evidence and disagreement;
* reviewed knowledge units and digests; and
* demonstrated human capability.

External or model-generated text is never published directly and never raises a
human capability level merely because LifeOS can state an answer.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable

from .store import utc_now


class KnowledgeError(RuntimeError):
    pass


CAPABILITY_LEVELS = [
    "unseen", "exposed", "recognizes", "recalls", "explains",
    "applies_guided", "applies_independently", "transfers",
    "teaches_derives_builds",
]

CERTAINTY_LEVELS = ["very_low", "low", "moderate", "high"]
SOURCE_KINDS = {
    "primary_research", "systematic_review", "meta_analysis",
    "official_standard", "official_guidance", "official_data", "textbook",
    "scholarly_review", "preprint", "news", "opinion", "user_material",
    "other",
}
TRUST_CLASSES = {"primary", "authoritative", "secondary", "untrusted"}
INTEGRITY_STATES = {
    "current", "corrected", "expression_of_concern", "retracted",
    "withdrawn", "unknown",
}
FRESHNESS_DAYS = {
    "foundational": 3650,
    "slow": 365,
    "fast": 90,
    "frontier": 30,
}


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception as exc:
        raise KnowledgeError("invalid timestamp") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _certainty_from_score(value: float) -> str:
    value = _clamp(value)
    if value >= 0.85:
        return "high"
    if value >= 0.65:
        return "moderate"
    if value >= 0.40:
        return "low"
    return "very_low"


def _worst_certainty(values: Iterable[str]) -> str:
    rows = [item for item in values if item in CERTAINTY_LEVELS]
    if not rows:
        return "very_low"
    return min(rows, key=CERTAINTY_LEVELS.index)


def _freshness_rank(value: str) -> int:
    return {"current": 0, "unknown": 1, "due": 2, "stale": 3}.get(value, 3)


class KnowledgeEngine:
    """Deterministic, schema-enforced KCE domain service."""

    _DIMENSION_WEIGHTS = {
        "identity": 0.08,
        "authority": 0.16,
        "methodological_rigor": 0.20,
        "directness": 0.14,
        "independence": 0.10,
        "transparency": 0.12,
        "recency": 0.10,
        "applicability": 0.10,
    }
    _TRUST_DEFAULTS = {
        "primary": {
            "identity": 0.90, "authority": 0.76,
            "methodological_rigor": 0.74, "directness": 0.90,
            "independence": 0.70, "transparency": 0.75,
            "applicability": 0.75,
        },
        "authoritative": {
            "identity": 0.96, "authority": 0.92,
            "methodological_rigor": 0.82, "directness": 0.86,
            "independence": 0.82, "transparency": 0.90,
            "applicability": 0.86,
        },
        "secondary": {
            "identity": 0.85, "authority": 0.64,
            "methodological_rigor": 0.55, "directness": 0.52,
            "independence": 0.58, "transparency": 0.64,
            "applicability": 0.64,
        },
        "untrusted": {
            "identity": 0.40, "authority": 0.25,
            "methodological_rigor": 0.20, "directness": 0.35,
            "independence": 0.30, "transparency": 0.28,
            "applicability": 0.35,
        },
    }
    _INTEGRITY_FACTORS = {
        "current": 1.0,
        "corrected": 0.88,
        "expression_of_concern": 0.52,
        "unknown": 0.78,
        "retracted": 0.0,
        "withdrawn": 0.0,
    }

    def __init__(self, store, review=None):
        self.store = store
        self.review = review

    @staticmethod
    def candidate_score(
        *, relevance=.5, importance=.5, reliability=.5, novelty=.5,
        durability=.5, transfer=.5, urgency=.0, cognitive_cost=.3,
        hype_risk=.2,
    ) -> float:
        values = {
            name: _clamp(value)
            for name, value in {
                "relevance": relevance, "importance": importance,
                "reliability": reliability, "novelty": novelty,
                "durability": durability, "transfer": transfer,
                "urgency": urgency, "cognitive_cost": cognitive_cost,
                "hype_risk": hype_risk,
            }.items()
        }
        raw = (
            .18 * values["relevance"] + .18 * values["importance"]
            + .18 * values["reliability"] + .08 * values["novelty"]
            + .14 * values["durability"] + .16 * values["transfer"]
            + .08 * values["urgency"] - .06 * values["cognitive_cost"]
            - .08 * values["hype_risk"]
        )
        return round(_clamp(raw), 4)

    def _find_external_source(self, external_id: str) -> dict[str, Any] | None:
        for row in self.store.query(
            ["knowledge_source"], max_sensitivity="ordinary", limit=5000
        ):
            if row["payload"].get("source_id") == external_id:
                return row
        return None

    @staticmethod
    def _infer_source_kind(trust_class: str) -> str:
        return {
            "primary": "primary_research",
            "authoritative": "official_guidance",
            "secondary": "scholarly_review",
            "untrusted": "other",
        }[trust_class]

    def register_source(
        self,
        title: str,
        source_id: str,
        *,
        publisher: str | None = None,
        url: str | None = None,
        quality: float = .5,
        recency: float = .5,
        trust_class: str = "secondary",
        source_kind: str | None = None,
        integrity_status: str = "current",
        doi: str | None = None,
        publication_date: str | None = None,
        content_sha256: str | None = None,
        tainted: bool = False,
        research_fetch_record_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        actor: str = "knowledge_scout",
    ) -> str:
        if not str(title).strip() or not str(source_id).strip():
            raise KnowledgeError("knowledge source requires title and source identifier")
        if trust_class not in TRUST_CLASSES:
            raise KnowledgeError("unknown source trust class")
        source_kind = source_kind or self._infer_source_kind(trust_class)
        if source_kind not in SOURCE_KINDS:
            raise KnowledgeError("unknown source kind")
        if integrity_status not in INTEGRITY_STATES:
            raise KnowledgeError("unknown source integrity status")
        existing = self._find_external_source(str(source_id))
        if existing:
            return existing["id"]
        registered_at = utc_now()
        payload: dict[str, Any] = {
            "title": str(title).strip(),
            "source_id": str(source_id).strip(),
            "publisher": publisher,
            "url": url,
            "doi": doi,
            "publication_date": publication_date,
            "retrieved_at": registered_at,
            "quality": _clamp(quality),
            "recency": _clamp(recency),
            "trust_class": trust_class,
            "source_kind": source_kind,
            "integrity_status": integrity_status,
            "tainted": bool(tainted),
            "content_sha256": content_sha256,
            "provenance": {
                "registered_by": actor,
                "registered_at": registered_at,
                "research_fetch_record_id": research_fetch_record_id,
                "raw_content_persisted": False,
            },
            "metadata": dict(metadata or {}),
        }
        oid = self.store.put(
            "knowledge_source", payload, sensitivity="public", actor=actor
        )
        if research_fetch_record_id:
            row = self.store.get(research_fetch_record_id)
            if row:
                self.store.link(
                    research_fetch_record_id, oid, "produced", actor=actor
                )
        return oid

    def _default_dimensions(self, source: dict[str, Any]) -> dict[str, float]:
        payload = source["payload"]
        trust_class = payload["trust_class"]
        defaults = dict(self._TRUST_DEFAULTS[trust_class])
        defaults["recency"] = _clamp(payload.get("recency", .5))
        return defaults

    def verify_source(
        self,
        source_id: str,
        *,
        dimensions: dict[str, float] | None = None,
        integrity_status: str | None = None,
        source_kind: str | None = None,
        freshness_class: str = "slow",
        stale_after_days: int | None = None,
        limitations: list[str] | None = None,
        notes: list[str] | None = None,
        method: str = "manual",
        actor: str = "source_verifier",
    ) -> str:
        source = self.store.get(source_id)
        if not source or source["object_type"] != "knowledge_source":
            raise KnowledgeError("knowledge source not found")
        source_payload = source["payload"]
        integrity_status = integrity_status or source_payload["integrity_status"]
        source_kind = source_kind or source_payload["source_kind"]
        if integrity_status not in INTEGRITY_STATES:
            raise KnowledgeError("unknown source integrity status")
        if source_kind not in SOURCE_KINDS:
            raise KnowledgeError("unknown source kind")
        if freshness_class not in FRESHNESS_DAYS:
            raise KnowledgeError("unknown freshness class")
        if method not in {
            "manual", "metadata", "fixture", "model_assisted", "derived_defaults"
        }:
            raise KnowledgeError("unknown verification method")

        final_dimensions = self._default_dimensions(source)
        for key, value in (dimensions or {}).items():
            if key not in self._DIMENSION_WEIGHTS:
                raise KnowledgeError(f"unknown source-quality dimension: {key}")
            final_dimensions[key] = _clamp(value)
        if set(final_dimensions) != set(self._DIMENSION_WEIGHTS):
            raise KnowledgeError("source verification dimensions are incomplete")

        raw_score = sum(
            self._DIMENSION_WEIGHTS[key] * final_dimensions[key]
            for key in self._DIMENSION_WEIGHTS
        )
        quality_score = _clamp(raw_score * self._INTEGRITY_FACTORS[integrity_status])
        if integrity_status in {"retracted", "withdrawn"} or quality_score < .35:
            status = "rejected"
        elif quality_score < .60 or integrity_status in {
            "unknown", "expression_of_concern"
        }:
            status = "provisional"
        else:
            status = "verified"
        certainty = _certainty_from_score(quality_score)
        days = int(stale_after_days or FRESHNESS_DAYS[freshness_class])
        if days < 1 or days > 36500:
            raise KnowledgeError("stale-after interval out of range")
        verified_at = utc_now()
        review_due = (
            datetime.now(timezone.utc) + timedelta(days=days)
        ).isoformat()
        payload = {
            "source_id": source_id,
            "status": status,
            "source_kind": source_kind,
            "dimensions": final_dimensions,
            "quality_score": round(quality_score, 4),
            "certainty_ceiling": certainty,
            "integrity_status": integrity_status,
            "freshness": {
                "class": freshness_class,
                "as_of": verified_at,
                "stale_after_days": days,
                "review_due_at": review_due,
                "status": "current" if status != "rejected" else "stale",
            },
            "limitations": [str(item) for item in (limitations or [])],
            "notes": [str(item) for item in (notes or [])],
            "verified_at": verified_at,
            "verified_by": actor,
            "method": method,
        }
        oid = self.store.put(
            "source_verification", payload, sensitivity="public", actor=actor
        )
        self.store.link(source_id, oid, "produced", actor=actor)
        return oid

    def latest_verification(self, source_id: str) -> dict[str, Any] | None:
        candidates = [
            row for row in self.store.query(
                ["source_verification"], max_sensitivity="ordinary", limit=5000
            )
            if row["payload"].get("source_id") == source_id
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda row: row["payload"].get("verified_at", ""))

    def verify_sources(
        self,
        source_ids: list[str],
        *,
        assessments: dict[str, dict[str, Any]] | None = None,
        actor: str = "source_verifier",
    ) -> list[str]:
        if not source_ids:
            raise KnowledgeError("source verification requires source identifiers")
        results = []
        for source_id in source_ids:
            kwargs = dict((assessments or {}).get(source_id, {}))
            kwargs["actor"] = actor
            results.append(self.verify_source(source_id, **kwargs))
        return results

    def create_claim(
        self,
        text: str,
        source_ids: list[str],
        *,
        confidence: float = .0,
        domain: str = "general",
        status: str = "candidate",
        claim_type: str = "other",
        scope: str = "",
        limitations: list[str] | None = None,
        actor: str = "knowledge_synthesizer",
    ) -> str:
        if not str(text).strip():
            raise KnowledgeError("knowledge claim text is required")
        if not source_ids:
            raise KnowledgeError("knowledge claims require source provenance")
        if status not in {
            "candidate", "provisional", "supported", "contested", "unsupported",
            "rejected", "stale", "superseded",
        }:
            raise KnowledgeError("unknown claim status")
        for source_id in source_ids:
            row = self.store.get(source_id)
            if not row or row["object_type"] != "knowledge_source":
                raise KnowledgeError(f"source not found: {source_id}")
        now = utc_now()
        payload = {
            "title": str(text).strip()[:240],
            "summary": str(text).strip(),
            "status": status,
            "created_at": now,
            "updated_at": now,
            "data": {
                "text": str(text).strip(),
                "source_ids": sorted(set(source_ids)),
                "evidence_link_ids": [],
                "confidence": _clamp(confidence),
                "certainty": _certainty_from_score(confidence),
                "domain": str(domain or "general"),
                "claim_type": claim_type,
                "scope": str(scope or ""),
                "limitations": [str(item) for item in (limitations or [])],
                "freshness_status": "unknown",
                "review_due_at": None,
            },
        }
        oid = self.store.put(
            "knowledge_claim", payload, sensitivity="public", actor=actor
        )
        for source_id in sorted(set(source_ids)):
            self.store.link(source_id, oid, "produced", actor=actor)
        return oid

    def extract_supported_claims(
        self,
        source_id: str,
        claims: list[str | dict[str, Any]],
        *,
        actor: str = "knowledge_synthesizer",
    ) -> list[str]:
        source = self.store.get(source_id)
        if not source or source["object_type"] != "knowledge_source":
            raise KnowledgeError("knowledge source not found")
        if not claims:
            raise KnowledgeError("claim extraction requires candidate claims")
        ids: list[str] = []
        for item in claims:
            if isinstance(item, str):
                descriptor = {"text": item}
            elif isinstance(item, dict):
                descriptor = dict(item)
            else:
                raise KnowledgeError("unsupported claim candidate")
            ids.append(self.create_claim(
                str(descriptor.get("text", "")),
                [source_id],
                confidence=float(descriptor.get("confidence", 0.0)),
                domain=str(descriptor.get("domain", "general")),
                claim_type=str(descriptor.get("claim_type", "other")),
                scope=str(descriptor.get("scope", "")),
                limitations=list(descriptor.get("limitations", [])),
                actor=actor,
            ))
        return ids

    def _evidence_rows(self, claim: dict[str, Any]) -> list[dict[str, Any]]:
        ids = claim["payload"]["data"].get("evidence_link_ids", [])
        rows = []
        for oid in ids:
            row = self.store.get(oid)
            if row and row["object_type"] == "claim_evidence":
                rows.append(row)
        return rows

    def verify_claim_support(
        self,
        claim_id: str,
        source_id: str,
        *,
        verification_id: str | None = None,
        stance: str = "support",
        support_strength: float = .7,
        directness: float = .8,
        independence_group: str | None = None,
        rationale: str = "Source assessment supports this normalized claim.",
        locator: dict[str, Any] | None = None,
        actor: str = "source_verifier",
    ) -> str:
        claim = self.store.get(claim_id)
        if not claim or claim["object_type"] != "knowledge_claim":
            raise KnowledgeError("knowledge claim not found")
        if source_id not in claim["payload"]["data"].get("source_ids", []):
            raise KnowledgeError("source is not linked to claim")
        if stance not in {"support", "oppose", "qualify", "unclear"}:
            raise KnowledgeError("unknown evidence stance")
        verification = (
            self.store.get(verification_id) if verification_id
            else self.latest_verification(source_id)
        )
        if not verification or verification["object_type"] != "source_verification":
            raise KnowledgeError("claim support requires source verification")
        if verification["payload"].get("source_id") != source_id:
            raise KnowledgeError("verification does not belong to source")
        if verification["payload"].get("status") == "rejected":
            raise KnowledgeError("rejected source cannot support a claim")
        locator_payload = dict(locator or {})
        locator_payload = {
            "kind": str(locator_payload.get("kind", "document")),
            "value": str(locator_payload.get("value", "")),
            "content_hash": locator_payload.get("content_hash"),
            "raw_excerpt_persisted": False,
        }
        payload = {
            "claim_id": claim_id,
            "source_id": source_id,
            "verification_id": verification["id"],
            "stance": stance,
            "support_strength": _clamp(support_strength),
            "directness": _clamp(directness),
            "independence_group": str(
                independence_group or claim["payload"]["data"].get("domain")
                or source_id
            ),
            "rationale": str(rationale).strip() or "No rationale supplied.",
            "locator": locator_payload,
            "created_at": utc_now(),
            "assessed_by": actor,
        }
        oid = self.store.put(
            "claim_evidence", payload, sensitivity="public", actor=actor
        )
        self.store.link(source_id, oid, "produced", actor=actor)
        relation = {
            "support": "supports",
            "oppose": "opposes",
            "qualify": "qualifies",
            "unclear": "depends_on",
        }[stance]
        self.store.link(oid, claim_id, relation, actor=actor)
        claim_payload = dict(claim["payload"])
        data = dict(claim_payload["data"])
        data["evidence_link_ids"] = sorted(set(data.get("evidence_link_ids", []) + [oid]))
        claim_payload["data"] = data
        claim_payload["updated_at"] = utc_now()
        self.store.put(
            "knowledge_claim", claim_payload, object_id=claim_id,
            sensitivity=claim["sensitivity"], privacy_mode=claim["privacy_mode"],
            actor=actor,
        )
        self.finalize_claim(claim_id, actor=actor)
        return oid

    def _conflicts_for_claim(self, claim_id: str) -> list[dict[str, Any]]:
        return [
            row for row in self.store.query(
                ["knowledge_conflict"], max_sensitivity="ordinary", limit=5000
            )
            if claim_id in row["payload"].get("claim_ids", [])
            and row["payload"].get("status") not in {"dismissed", "resolved"}
        ]

    def finalize_claim(
        self, claim_id: str, *, actor: str = "source_verifier"
    ) -> str:
        claim = self.store.get(claim_id)
        if not claim or claim["object_type"] != "knowledge_claim":
            raise KnowledgeError("knowledge claim not found")
        evidence = self._evidence_rows(claim)
        grouped: dict[tuple[str, str], float] = {}
        certainty_values: list[str] = []
        freshness_values: list[str] = []
        review_due_values: list[str] = []
        for row in evidence:
            p = row["payload"]
            verification = self.store.get(p["verification_id"])
            if not verification:
                continue
            vp = verification["payload"]
            weight = (
                _clamp(p["support_strength"])
                * _clamp(p["directness"])
                * _clamp(vp["quality_score"])
            )
            key = (p["stance"], p["independence_group"])
            grouped[key] = max(grouped.get(key, 0.0), weight)
            if p["stance"] in {"support", "qualify"}:
                certainty_values.append(vp["certainty_ceiling"])
                freshness_values.append(vp["freshness"]["status"])
                due = vp["freshness"].get("review_due_at")
                if due:
                    review_due_values.append(due)
        support = sum(value for (stance, _), value in grouped.items() if stance == "support")
        oppose = sum(value for (stance, _), value in grouped.items() if stance == "oppose")
        qualify = sum(value for (stance, _), value in grouped.items() if stance == "qualify")
        unclear = sum(value for (stance, _), value in grouped.items() if stance == "unclear")
        conflicts = self._conflicts_for_claim(claim_id)
        penalty = min(
            .65,
            sum(_clamp(row["payload"].get("confidence_penalty", 0.0)) for row in conflicts),
        )
        denominator = support + oppose + .35 * qualify + .25
        support_ratio = support / denominator if denominator else 0.0
        breadth = min(1.0, len({group for _, group in grouped}) / 3.0)
        confidence = _clamp(
            (support_ratio * (.75 + .15 * breadth) + min(support, 1.0) * .10)
            * (1.0 - penalty)
        )
        severe_conflict = any(
            row["payload"].get("severity", 0) >= .35 for row in conflicts
        )
        if not evidence or (support == 0 and qualify == 0):
            status = "unsupported" if evidence else "candidate"
        elif oppose >= .35 and support_ratio < .25:
            status = "rejected"
        elif severe_conflict or (support >= .20 and oppose >= .20):
            status = "contested"
        elif support_ratio >= .60 and support >= .25:
            status = "supported"
        else:
            status = "provisional"
        freshness = (
            max(freshness_values, key=_freshness_rank)
            if freshness_values else "unknown"
        )
        if freshness == "stale" and status in {"supported", "provisional"}:
            status = "stale"
        score_certainty = _certainty_from_score(confidence)
        certainty = _worst_certainty([score_certainty, *certainty_values])
        payload = dict(claim["payload"])
        data = dict(payload["data"])
        data.update({
            "confidence": round(confidence, 4),
            "certainty": certainty,
            "freshness_status": freshness,
            "review_due_at": min(review_due_values) if review_due_values else None,
        })
        payload.update(status=status, updated_at=utc_now(), data=data)
        return self.store.put(
            "knowledge_claim", payload, object_id=claim_id,
            sensitivity=claim["sensitivity"], privacy_mode=claim["privacy_mode"],
            actor=actor,
        )

    def create_conflict(
        self,
        claim_ids: list[str],
        *,
        conflict_type: str,
        severity: float,
        summary: str,
        status: str = "open",
        resolution: str | None = None,
        actor: str = "source_verifier",
    ) -> str:
        unique = sorted(set(claim_ids))
        if len(unique) < 2:
            raise KnowledgeError("knowledge conflict requires at least two claims")
        for claim_id in unique:
            row = self.store.get(claim_id)
            if not row or row["object_type"] != "knowledge_claim":
                raise KnowledgeError("knowledge conflict references unknown claim")
        if conflict_type not in {
            "direct", "heterogeneity", "context", "temporal", "methodological",
            "definition", "scope", "uncertain",
        }:
            raise KnowledgeError("unknown knowledge conflict type")
        if status not in {"open", "contextualized", "resolved", "unresolved", "dismissed"}:
            raise KnowledgeError("unknown knowledge conflict status")
        severity = _clamp(severity)
        penalty = 0.0 if status in {"resolved", "dismissed"} else round(.55 * severity, 4)
        now = utc_now()
        payload = {
            "claim_ids": unique,
            "conflict_type": conflict_type,
            "severity": severity,
            "status": status,
            "summary": str(summary).strip(),
            "resolution": resolution,
            "confidence_penalty": penalty,
            "created_at": now,
            "updated_at": now,
            "detected_by": actor,
        }
        oid = self.store.put(
            "knowledge_conflict", payload, sensitivity="public", actor=actor
        )
        for claim_id in unique:
            self.store.link(claim_id, oid, "conflicts_with", actor=actor)
        for claim_id in unique:
            self.finalize_claim(claim_id, actor=actor)
        return oid

    def _publication_gate(self, claims: list[dict[str, Any]]) -> dict[str, Any]:
        reasons: list[str] = []
        for claim in claims:
            cp = claim["payload"]
            if cp["status"] != "supported":
                reasons.append(f"claim {claim['id']} is {cp['status']}")
            evidence = self._evidence_rows(claim)
            if not evidence:
                reasons.append(f"claim {claim['id']} lacks claim-level evidence")
                continue
            verified = False
            for evidence_row in evidence:
                verification = self.store.get(evidence_row["payload"]["verification_id"])
                if not verification:
                    continue
                vp = verification["payload"]
                if vp["status"] == "verified" and vp["method"] != "derived_defaults":
                    verified = True
                    break
            if not verified:
                reasons.append(
                    f"claim {claim['id']} lacks independently verified source support"
                )
            for conflict in self._conflicts_for_claim(claim["id"]):
                if conflict["payload"].get("severity", 0) >= .50:
                    reasons.append(f"claim {claim['id']} has unresolved severe conflict")
        return {"ready": not reasons, "reasons": sorted(set(reasons))}

    def create_unit(
        self,
        title: str,
        claim_ids: list[str],
        *,
        domains: list[str],
        confidence: float | None = None,
        transfer_links: list[dict[str, Any]] | None = None,
        limitations: list[str] | None = None,
        auto_review: bool = False,
        actor: str = "knowledge_synthesizer",
    ) -> str:
        if not claim_ids:
            raise KnowledgeError("knowledge unit requires claims")
        if not domains:
            raise KnowledgeError("knowledge unit requires domains")
        claims: list[dict[str, Any]] = []
        source_ids: set[str] = set()
        verification_ids: set[str] = set()
        conflict_ids: set[str] = set()
        freshness_values: list[str] = []
        due_values: list[str] = []
        for claim_id in sorted(set(claim_ids)):
            row = self.store.get(claim_id)
            if not row or row["object_type"] != "knowledge_claim":
                raise KnowledgeError("claim not found")
            claims.append(row)
            data = row["payload"]["data"]
            source_ids.update(data.get("source_ids", []))
            freshness_values.append(data.get("freshness_status", "unknown"))
            if data.get("review_due_at"):
                due_values.append(data["review_due_at"])
            for evidence in self._evidence_rows(row):
                verification_ids.add(evidence["payload"]["verification_id"])
            conflict_ids.update(item["id"] for item in self._conflicts_for_claim(claim_id))
        if not source_ids:
            raise KnowledgeError("knowledge unit requires source provenance")
        gate = self._publication_gate(claims)
        calculated_confidence = sum(
            row["payload"]["data"].get("confidence", 0.0) for row in claims
        ) / len(claims)
        final_confidence = min(
            calculated_confidence,
            _clamp(confidence) if confidence is not None else calculated_confidence,
        )
        certainty = _worst_certainty(
            [row["payload"]["data"].get("certainty", "very_low") for row in claims]
        )
        freshness = max(freshness_values, key=_freshness_rank)
        now = utc_now()
        status = "reviewed" if auto_review and gate["ready"] else "draft"
        payload = {
            "title": str(title).strip(),
            "claims": [row["payload"]["data"]["text"] for row in claims],
            "claim_ids": [row["id"] for row in claims],
            "domains": sorted(set(str(item) for item in domains)),
            "sources": sorted(source_ids),
            "source_verification_ids": sorted(verification_ids),
            "confidence": round(_clamp(final_confidence), 4),
            "certainty": certainty,
            "limitations": [str(item) for item in (limitations or [])],
            "transfer_links": list(transfer_links or []),
            "conflict_ids": sorted(conflict_ids),
            "status": status,
            "publication_gate": gate,
            "freshness_status": freshness,
            "review_due_at": min(due_values) if due_values else None,
            "created_at": now,
            "reviewed_at": now if status == "reviewed" else None,
        }
        oid = self.store.put(
            "knowledge_unit", payload, sensitivity="public", actor=actor
        )
        for claim_id in payload["claim_ids"]:
            self.store.link(claim_id, oid, "summarized_into", actor=actor)
        for verification_id in payload["source_verification_ids"]:
            self.store.link(verification_id, oid, "supports", actor=actor)
        for conflict_id in payload["conflict_ids"]:
            self.store.link(conflict_id, oid, "contains", actor=actor)
        return oid

    def review_unit(
        self, unit_id: str, *, actor: str = "knowledge_capability_director"
    ) -> str:
        unit = self.store.get(unit_id)
        if not unit or unit["object_type"] != "knowledge_unit":
            raise KnowledgeError("knowledge unit not found")
        claims = [self.store.get(oid) for oid in unit["payload"]["claim_ids"]]
        if any(row is None for row in claims):
            raise KnowledgeError("knowledge unit contains missing claim")
        gate = self._publication_gate([row for row in claims if row])
        payload = dict(unit["payload"])
        payload["publication_gate"] = gate
        payload["status"] = "reviewed" if gate["ready"] else "draft"
        payload["reviewed_at"] = utc_now() if gate["ready"] else None
        return self.store.put(
            "knowledge_unit", payload, object_id=unit_id,
            sensitivity=unit["sensitivity"], privacy_mode=unit["privacy_mode"],
            actor=actor,
        )

    def create_learning_objective(
        self,
        title: str,
        topic: str,
        objective: str,
        unit_ids: list[str],
        *,
        target_level: str = "explains",
        actor: str = "knowledge_capability_director",
    ) -> str:
        if target_level not in CAPABILITY_LEVELS[2:]:
            raise KnowledgeError("learning objective requires a demonstrated target level")
        for unit_id in unit_ids:
            row = self.store.get(unit_id)
            if not row or row["object_type"] != "knowledge_unit":
                raise KnowledgeError("learning objective references unknown unit")
        payload = {
            "title": title,
            "topic": topic,
            "objective": objective,
            "target_level": target_level,
            "unit_ids": sorted(set(unit_ids)),
            "status": "active",
            "created_at": utc_now(),
        }
        oid = self.store.put(
            "learning_objective", payload, sensitivity="ordinary", actor=actor
        )
        for unit_id in payload["unit_ids"]:
            self.store.link(unit_id, oid, "produced", actor=actor)
        return oid

    def create_retrieval_prompt(
        self,
        objective_id: str,
        prompt: str,
        *,
        answer_outline: list[str] | None = None,
        difficulty: str = "intermediate",
        title: str | None = None,
        actor: str = "capability_transfer_coach",
    ) -> str:
        objective = self.store.get(objective_id)
        if not objective or objective["object_type"] != "learning_objective":
            raise KnowledgeError("retrieval prompt requires learning objective")
        payload = {
            "title": title or f"Retrieval: {objective['payload']['topic']}",
            "prompt": prompt,
            "answer_outline": [str(item) for item in (answer_outline or [])],
            "objective_id": objective_id,
            "difficulty": difficulty,
            "status": "active",
            "created_at": utc_now(),
        }
        oid = self.store.put(
            "retrieval_prompt", payload, sensitivity="ordinary", actor=actor
        )
        self.store.link(objective_id, oid, "produced", actor=actor)
        return oid

    def create_application_exercise(
        self,
        objective_id: str,
        prompt: str,
        *,
        domain: str,
        rubric: list[str],
        difficulty: str = "intermediate",
        title: str | None = None,
        actor: str = "capability_transfer_coach",
    ) -> str:
        objective = self.store.get(objective_id)
        if not objective or objective["object_type"] != "learning_objective":
            raise KnowledgeError("application exercise requires learning objective")
        if not rubric:
            raise KnowledgeError("application exercise requires a rubric")
        payload = {
            "title": title or f"Application: {objective['payload']['topic']}",
            "prompt": prompt,
            "objective_id": objective_id,
            "domain": domain,
            "rubric": [str(item) for item in rubric],
            "difficulty": difficulty,
            "status": "active",
            "created_at": utc_now(),
        }
        oid = self.store.put(
            "application_exercise", payload, sensitivity="ordinary", actor=actor
        )
        self.store.link(objective_id, oid, "produced", actor=actor)
        return oid

    def transfer_challenge(
        self,
        source_domain: str,
        target_domain: str,
        mental_model: str,
        prompt: str,
        *,
        break_condition: str,
        unit_ids: list[str] | None = None,
        objective_id: str | None = None,
        difficulty: str = "intermediate",
        actor: str = "capability_transfer_coach",
    ) -> str:
        for unit_id in unit_ids or []:
            row = self.store.get(unit_id)
            if not row or row["object_type"] != "knowledge_unit":
                raise KnowledgeError("transfer challenge references unknown unit")
        if objective_id:
            row = self.store.get(objective_id)
            if not row or row["object_type"] != "learning_objective":
                raise KnowledgeError("transfer challenge references unknown objective")
        now = utc_now()
        payload = {
            "title": f"{source_domain} → {target_domain}: {mental_model}",
            "summary": prompt,
            "status": "open",
            "created_at": now,
            "updated_at": now,
            "data": {
                "source_domain": source_domain,
                "target_domain": target_domain,
                "mental_model": mental_model,
                "prompt": prompt,
                "break_condition": break_condition,
                "unit_ids": sorted(set(unit_ids or [])),
                "objective_id": objective_id,
                "difficulty": difficulty,
                "completion_evidence": [],
            },
        }
        oid = self.store.put(
            "transfer_challenge", payload, sensitivity="ordinary", actor=actor
        )
        for unit_id in payload["data"]["unit_ids"]:
            self.store.link(unit_id, oid, "produced", actor=actor)
        if objective_id:
            self.store.link(objective_id, oid, "produced", actor=actor)
        return oid

    def create_digest(
        self,
        title: str,
        unit_ids: list[str],
        *,
        audience: str = "user",
        digest_type: str = "foundation",
        summary: str | None = None,
        key_points: list[str] | None = None,
        limitations: list[str] | None = None,
        uncertainty: list[str] | None = None,
        target_level: str = "explains",
        retrieval_prompts: list[str] | None = None,
        application_prompts: list[dict[str, Any]] | None = None,
        transfer_challenges: list[dict[str, Any]] | None = None,
        actor: str = "knowledge_capability_director",
    ) -> str:
        if not unit_ids:
            raise KnowledgeError("digest requires units")
        units = []
        source_ids: set[str] = set()
        claims: list[str] = []
        for unit_id in sorted(set(unit_ids)):
            row = self.store.get(unit_id)
            if not row or row["object_type"] != "knowledge_unit":
                raise KnowledgeError("knowledge unit not found")
            if row["payload"].get("status") not in {"reviewed", "published"}:
                self.review_unit(unit_id, actor=actor)
                row = self.store.get(unit_id)
            if not row or row["payload"].get("status") not in {"reviewed", "published"}:
                raise KnowledgeError("digest requires reviewed knowledge units")
            units.append(row)
            source_ids.update(row["payload"].get("sources", []))
            claims.extend(row["payload"].get("claims", []))
        points = [str(item) for item in (key_points or claims[:8]) if str(item).strip()]
        if not points:
            raise KnowledgeError("digest requires key points")
        objective_id = self.create_learning_objective(
            title=f"Learn: {title}",
            topic=title,
            objective=f"Explain and apply the central ideas in {title}.",
            unit_ids=[row["id"] for row in units],
            target_level=target_level,
            actor=actor,
        )
        retrieval_ids = []
        prompts = retrieval_prompts or [
            f"Without looking, explain the most important mechanism in {title}."
        ]
        for prompt in prompts:
            retrieval_ids.append(self.create_retrieval_prompt(
                objective_id,
                str(prompt),
                answer_outline=points[:5],
                actor=actor,
            ))
        exercise_ids = []
        exercises = application_prompts or [{
            "prompt": f"Apply one idea from {title} to a concrete problem and state its limits.",
            "domain": units[0]["payload"]["domains"][0],
            "rubric": [
                "Correctly identifies the mechanism.",
                "Applies it to the stated constraints.",
                "Names at least one boundary condition or failure mode.",
            ],
        }]
        for item in exercises:
            exercise_ids.append(self.create_application_exercise(
                objective_id,
                str(item["prompt"]),
                domain=str(item.get("domain") or "general"),
                rubric=[str(value) for value in item.get("rubric", [])],
                difficulty=str(item.get("difficulty", "intermediate")),
                actor=actor,
            ))
        transfer_ids = []
        for item in transfer_challenges or []:
            transfer_ids.append(self.transfer_challenge(
                str(item["source_domain"]), str(item["target_domain"]),
                str(item["mental_model"]), str(item["prompt"]),
                break_condition=str(item["break_condition"]),
                unit_ids=[row["id"] for row in units],
                objective_id=objective_id,
                difficulty=str(item.get("difficulty", "intermediate")),
                actor=actor,
            ))
        schedule_ids = []
        if self.review:
            for prompt_id in retrieval_ids:
                schedule_ids.append(self.review.schedule(
                    prompt_id, review_type="retrieval", level="exposed", actor=actor
                ))
            for exercise_id in exercise_ids:
                schedule_ids.append(self.review.schedule(
                    exercise_id, review_type="application", level="recognizes", actor=actor
                ))
            for challenge_id in transfer_ids:
                schedule_ids.append(self.review.schedule(
                    challenge_id, review_type="transfer", level="explains", actor=actor
                ))
        now = utc_now()
        payload = {
            "title": title,
            "summary": summary or f"Evidence-linked digest of {len(units)} reviewed knowledge unit(s).",
            "status": "active",
            "created_at": now,
            "updated_at": now,
            "data": {
                "digest_type": digest_type,
                "unit_ids": [row["id"] for row in units],
                "source_ids": sorted(source_ids),
                "key_points": points,
                "learning_objective_ids": [objective_id],
                "retrieval_prompt_ids": retrieval_ids,
                "application_exercise_ids": exercise_ids,
                "transfer_challenge_ids": transfer_ids,
                "limitations": [str(item) for item in (limitations or [])],
                "uncertainty": [str(item) for item in (uncertainty or [])],
                "audience": audience,
                "review_schedule_ids": schedule_ids,
            },
        }
        oid = self.store.put(
            "knowledge_digest", payload, sensitivity="ordinary", actor=actor
        )
        for unit_id in payload["data"]["unit_ids"]:
            self.store.link(unit_id, oid, "summarized_into", actor=actor)
        for child_id in [objective_id, *retrieval_ids, *exercise_ids, *transfer_ids, *schedule_ids]:
            self.store.link(oid, child_id, "contains", actor=actor)
        return oid

    @staticmethod
    def _evidence_type_for_level(level: str) -> str:
        return {
            "unseen": "none", "exposed": "none", "recognizes": "recognition",
            "recalls": "retrieval", "explains": "explanation",
            "applies_guided": "guided_application",
            "applies_independently": "independent_application",
            "transfers": "transfer",
            "teaches_derives_builds": "teaching_building",
        }[level]

    @staticmethod
    def _score_evidence(evidence: list[Any], level: str) -> float:
        if not evidence:
            return .5 if CAPABILITY_LEVELS.index(level) < CAPABILITY_LEVELS.index("recalls") else 0.0
        scores = []
        for item in evidence:
            if isinstance(item, dict) and isinstance(item.get("score"), (int, float)):
                scores.append(_clamp(item["score"]))
        return round(sum(scores) / len(scores), 4) if scores else 1.0

    def _find_capability_state(self, topic: str) -> dict[str, Any] | None:
        key = topic.strip().casefold()
        for row in self.store.query(
            ["capability_state"], max_sensitivity="private", limit=5000
        ):
            if row["payload"].get("topic", "").strip().casefold() == key:
                return row
        return None

    def assess(
        self,
        topic: str,
        level: str,
        evidence: list[Any],
        *,
        objective_id: str | None = None,
        exercise_id: str | None = None,
        transfer_challenge_id: str | None = None,
        notes: list[str] | None = None,
        actor: str = "capability_transfer_coach",
        schedule_review: bool = True,
    ) -> str:
        if level not in CAPABILITY_LEVELS:
            raise KnowledgeError("unknown capability level")
        if CAPABILITY_LEVELS.index(level) >= CAPABILITY_LEVELS.index("recalls") and not evidence:
            raise KnowledgeError("recall-or-higher capability requires demonstrated evidence")
        normalized = [
            item if isinstance(item, str)
            else json.dumps(item, sort_keys=True, ensure_ascii=False)
            for item in (evidence or [])
        ]
        score = self._score_evidence(evidence or [], level)
        passed = (
            True if CAPABILITY_LEVELS.index(level) < CAPABILITY_LEVELS.index("recalls")
            else score >= .60
        )
        payload = {
            "topic": topic,
            "level": level,
            "evidence": normalized,
            "evidence_type": self._evidence_type_for_level(level),
            "score": score,
            "passed": passed,
            "assessed_at": utc_now(),
            "assessor": actor,
            "objective_id": objective_id,
            "exercise_id": exercise_id,
            "transfer_challenge_id": transfer_challenge_id,
            "notes": [str(item) for item in (notes or [])],
        }
        oid = self.store.put(
            "capability_assessment", payload, sensitivity="private",
            privacy_mode="private", actor=actor,
        )
        state = self._find_capability_state(topic)
        current_level = state["payload"]["highest_confirmed_level"] if state else "unseen"
        confirmed = current_level
        if passed and CAPABILITY_LEVELS.index(level) >= CAPABILITY_LEVELS.index(current_level):
            confirmed = level
        prior_confidence = state["payload"].get("confidence", 0.0) if state else 0.0
        confidence = _clamp((prior_confidence + score) / 2 if state else score)
        review_id = None
        if schedule_review and self.review and confirmed != "teaches_derives_builds":
            review_id = self.review.schedule(
                oid, review_type="capability", level=confirmed, actor=actor
            )
        state_payload = {
            "topic": topic,
            "level": confirmed,
            "highest_confirmed_level": confirmed,
            "confidence": round(confidence, 4),
            "evidence": sorted(set((state["payload"].get("evidence", []) if state else []) + [oid])),
            "updated_at": utc_now(),
            "last_assessment_id": oid,
            "next_review_id": review_id,
        }
        state_id = self.store.put(
            "capability_state", state_payload,
            object_id=state["id"] if state else None,
            sensitivity="private", privacy_mode="private", actor=actor,
        )
        self.store.link(oid, state_id, "supports", actor=actor)
        if objective_id:
            self.store.link(objective_id, oid, "produced", actor=actor)
        if exercise_id:
            self.store.link(exercise_id, oid, "produced", actor=actor)
        if transfer_challenge_id:
            self.store.link(transfer_challenge_id, oid, "produced", actor=actor)
        return oid

    def record_transfer(
        self,
        challenge_id: str,
        evidence: list[Any],
        *,
        score: float | None = None,
        actor: str = "capability_transfer_coach",
    ) -> dict[str, str]:
        challenge = self.store.get(challenge_id)
        if not challenge or challenge["object_type"] != "transfer_challenge":
            raise KnowledgeError("transfer challenge not found")
        if not evidence:
            raise KnowledgeError("transfer completion requires demonstrated evidence")
        normalized = list(evidence)
        if score is not None:
            normalized.append({"score": _clamp(score), "kind": "transfer_score"})
        topic = challenge["payload"]["data"]["mental_model"]
        assessment_id = self.assess(
            topic, "transfers", normalized,
            objective_id=challenge["payload"]["data"].get("objective_id"),
            transfer_challenge_id=challenge_id,
            actor=actor,
        )
        payload = dict(challenge["payload"])
        data = dict(payload["data"])
        data["completion_evidence"] = [assessment_id]
        payload.update(status="completed", updated_at=utc_now(), data=data)
        self.store.put(
            "transfer_challenge", payload, object_id=challenge_id,
            sensitivity=challenge["sensitivity"], privacy_mode=challenge["privacy_mode"],
            actor=actor,
        )
        return {"challenge_id": challenge_id, "assessment_id": assessment_id}

    def schedule_capability_review(
        self,
        target_id: str,
        *,
        level: str = "exposed",
        due_at: str | None = None,
        actor: str = "capability_transfer_coach",
    ) -> str:
        if not self.review:
            raise KnowledgeError("review scheduler unavailable")
        if not self.store.get(target_id):
            raise KnowledgeError("review target not found")
        return self.review.schedule(
            target_id, review_type="capability", level=level,
            due_at=due_at, actor=actor,
        )

    def refresh_stale_knowledge(
        self,
        *,
        as_of: str | None = None,
        actor: str = "knowledge_scout",
    ) -> dict[str, list[str]]:
        now = _parse_time(as_of) or datetime.now(timezone.utc)
        stale_verifications: list[str] = []
        stale_claims: list[str] = []
        stale_units: list[str] = []
        stale_digests: list[str] = []
        for row in self.store.query(
            ["source_verification"], max_sensitivity="ordinary", limit=10000
        ):
            due = _parse_time(row["payload"]["freshness"].get("review_due_at"))
            if due and due <= now and row["payload"]["freshness"]["status"] != "stale":
                payload = dict(row["payload"])
                freshness = dict(payload["freshness"])
                freshness["status"] = "stale"
                payload["freshness"] = freshness
                self.store.put(
                    "source_verification", payload, object_id=row["id"],
                    sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"],
                    actor=actor,
                )
                stale_verifications.append(row["id"])
        if stale_verifications:
            for row in self.store.query(
                ["knowledge_claim"], max_sensitivity="ordinary", limit=10000
            ):
                if any(
                    evidence["payload"]["verification_id"] in stale_verifications
                    for evidence in self._evidence_rows(row)
                ):
                    self.finalize_claim(row["id"], actor=actor)
                    updated = self.store.get(row["id"])
                    if updated and updated["payload"]["status"] == "stale":
                        stale_claims.append(row["id"])
            for row in self.store.query(
                ["knowledge_unit"], max_sensitivity="ordinary", limit=10000
            ):
                if any(cid in stale_claims for cid in row["payload"]["claim_ids"]):
                    payload = dict(row["payload"])
                    payload["freshness_status"] = "stale"
                    payload["status"] = "stale"
                    gate = dict(payload["publication_gate"])
                    gate["ready"] = False
                    gate["reasons"] = sorted(set(gate["reasons"] + ["supporting knowledge is stale"]))
                    payload["publication_gate"] = gate
                    self.store.put(
                        "knowledge_unit", payload, object_id=row["id"],
                        sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"],
                        actor=actor,
                    )
                    stale_units.append(row["id"])
            if stale_units:
                for row in self.store.query(
                    ["knowledge_digest"], max_sensitivity="ordinary", limit=10000
                ):
                    data = dict(row["payload"]["data"])
                    if any(uid in stale_units for uid in data.get("unit_ids", [])):
                        payload = dict(row["payload"])
                        uncertainty = list(data.get("uncertainty", []))
                        uncertainty.append("One or more supporting knowledge units require freshness review.")
                        data["uncertainty"] = sorted(set(uncertainty))
                        payload.update(status="stale", updated_at=utc_now(), data=data)
                        self.store.put(
                            "knowledge_digest", payload, object_id=row["id"],
                            sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"],
                            actor=actor,
                        )
                        stale_digests.append(row["id"])
        return {
            "source_verifications": stale_verifications,
            "claims": stale_claims,
            "units": stale_units,
            "digests": stale_digests,
        }
