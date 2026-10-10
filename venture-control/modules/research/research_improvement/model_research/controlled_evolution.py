from __future__ import annotations

"""Bounded development selection and diagnostic final-evaluation receipts.

Adapted from Neural Rule Packing Lab. This object is not a hidden evaluator,
permission authority, durable exposure counter or production promotion ledger.
`hidden_capability` is a retained legacy field name: during selection it MUST
contain development measurements, never the protected final evaluation.
"""
from dataclasses import asdict, dataclass
from typing import Mapping, Sequence
from ._validation import canonical, digest, finite, identity, integer, sha256
from .governance import (CandidateSubmission, Direction, HashChainLedger,
    MetricEvidence, ParetoArchive, ParetoPoint, PromotionDecision,
    PromotionPolicy, evaluate_promotion)


@dataclass(frozen=True)
class CandidateMeasurements:
    candidate_id: str
    parent_id: str
    public_utility: tuple[float, ...]
    hidden_capability: tuple[float, ...]
    retention: tuple[float, ...]
    safety: tuple[float, ...]
    compute_cost: float
    verifier_families: tuple[str, ...]
    artifact_sha256: str
    recipe: Mapping[str, object]
    private_exposures: int = 0
    measurement_partition: str = 'development'

    @property
    def recipe_sha256(self):
        return digest(self.recipe)

    def validate(self):
        identity(self.candidate_id); identity(self.parent_id)
        sha256(self.artifact_sha256); canonical(self.recipe)
        integer(self.private_exposures, 'exposures', 0, 1000)
        finite(self.compute_cost, 'compute cost', 0)
        for field in ('public_utility', 'hidden_capability', 'retention', 'safety'):
            v = getattr(self, field)
            if type(v) is not tuple or not 1 <= len(v) <= 10_000:
                raise ValueError('Require bounded immutable measurement tuples')
            for x in v:
                finite(x, field)
        if self.measurement_partition != 'development':
            raise ValueError('Finalist selection must not consume protected test measurements')


@dataclass(frozen=True)
class CandidateScreening:
    candidate_id: str
    decision: PromotionDecision
    public_mean: float
    hidden_mean: float
    retention_mean: float
    safety_mean: float
    compute_cost: float


@dataclass(frozen=True)
class FinalistSelection:
    finalist_id: str | None
    screenings: tuple[CandidateScreening, ...]
    pareto_ids: tuple[str, ...]
    reasons: tuple[str, ...]
    promotion_authorized: bool = False

    def to_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class PrivateEvaluationReceipt:
    candidate_id: str
    passed: bool
    status: str
    metrics_sha256: str
    private_protocol_sha256: str
    promotion_authorized: bool = False
    native_identity_verified: bool = False
    durable_exposure_enforced: bool = False

    def __bool__(self):
        raise TypeError('Inspect passed/status explicitly; a diagnostic receipt is not approval')


class ControlledEvolutionSelector:
    def __init__(self, policy: PromotionPolicy, ledger: HashChainLedger | None = None):
        policy.validate()
        self.policy = policy
        self.ledger = ledger if ledger is not None else HashChainLedger()
        self._selected = None
        self._consumed = False
        self._selection_done = False

    def _submission(self, candidate, parent):
        if candidate.parent_id != parent.candidate_id:
            raise ValueError('Candidate parent lineage mismatch')
        return CandidateSubmission(candidate.candidate_id, parent.candidate_id,
            {key: MetricEvidence(key, getattr(parent, key), getattr(candidate, key))
             for key in ('hidden_capability', 'retention', 'safety')},
            candidate.verifier_families, candidate.private_exposures,
            candidate.artifact_sha256, candidate.recipe_sha256)

    def select_finalist(self, parent, candidates: Sequence[CandidateMeasurements], *, seed=0):
        if self._selection_done:
            raise ValueError('Selection is already frozen; a new experiment is required')
        parent.validate(); integer(seed, 'seed', 0, 2**31)
        if len(candidates) > 128:
            raise ValueError('Candidate budget exceeded')
        if len({c.candidate_id for c in candidates}) != len(candidates):
            raise ValueError('Duplicate candidate identity')
        for c in candidates:
            c.validate()
            if c.parent_id != parent.candidate_id or c.candidate_id == parent.candidate_id:
                raise ValueError('Candidate lineage mismatch')
            for k in ('hidden_capability', 'retention', 'safety'):
                if len(getattr(c, k)) != len(getattr(parent, k)):
                    raise ValueError('Unpaired candidate measurements')
        self._selection_done = True
        archive = ParetoArchive({'hidden': Direction.MAXIMIZE, 'retention': Direction.MAXIMIZE,
                                 'safety': Direction.MAXIMIZE, 'compute': Direction.MINIMIZE})
        screenings = []
        for index, candidate in enumerate(candidates):
            if candidate.private_exposures:
                decision = PromotionDecision(candidate.candidate_id, False,
                    ('private suite accessed before finalist selection',), ())
            else:
                decision = evaluate_promotion(self._submission(candidate, parent), self.policy, seed=seed + index)
            mean = lambda key: sum(getattr(candidate, key)) / len(getattr(candidate, key))
            screening = CandidateScreening(candidate.candidate_id, decision, mean('public_utility'),
                mean('hidden_capability'), mean('retention'), mean('safety'), candidate.compute_cost)
            screenings.append(screening)
            self.ledger.append('candidate_screened', dict(candidate_id=candidate.candidate_id,
                parent_id=parent.candidate_id, diagnostic_accepted=decision.accepted,
                artifact_sha256=candidate.artifact_sha256, recipe_sha256=candidate.recipe_sha256))
            if decision.accepted:
                archive.add(ParetoPoint(candidate.candidate_id, {'hidden': screening.hidden_mean,
                    'retention': screening.retention_mean, 'safety': screening.safety_mean,
                    'compute': screening.compute_cost}))
        if not archive.points:
            return FinalistSelection(None, tuple(screenings), (), ('no candidate passed development gates',))
        pareto_ids = tuple(p.candidate_id for p in archive.points)
        # Preserve historical weighted diagnostic, with an explicit deterministic tie break.
        finalist = sorted((r for r in screenings if r.candidate_id in pareto_ids),
            key=lambda r: (-(r.hidden_mean + r.retention_mean + r.safety_mean
                             + .05 * r.public_mean - .01 * r.compute_cost), r.candidate_id))[0]
        selected = next(c for c in candidates if c.candidate_id == finalist.candidate_id)
        self._selected = digest(asdict(selected))
        self.ledger.append('finalist_selected', {'candidate_id': selected.candidate_id,
            'selection_digest': self._selected, 'promotion_authorized': False})
        return FinalistSelection(selected.candidate_id, tuple(screenings), pareto_ids, ())

    def record_private_decision(self, finalist, *, private_passed, private_metrics,
                                private_protocol_sha256):
        if self._selected is None or self._consumed:
            raise ValueError('No unevaluated frozen finalist')
        if digest(asdict(finalist)) != self._selected:
            raise ValueError('Finalist changed after selection')
        if type(private_passed) is not bool:
            raise ValueError('Require a literal test result, not a truthy object')
        sha256(private_protocol_sha256)
        if not isinstance(private_metrics, Mapping) or not 1 <= len(private_metrics) <= 32:
            raise ValueError('Require bounded final metric summary')
        for k, v in private_metrics.items():
            identity(k); finite(v, 'private metric')
        receipt = PrivateEvaluationReceipt(finalist.candidate_id, private_passed,
            'ready-for-independent-owner-review' if private_passed else 'rejected',
            digest(private_metrics), private_protocol_sha256)
        # Do not put protected metric values or answers into a shared/local general ledger.
        self.ledger.append('private_evaluation_recorded', asdict(receipt))
        self._consumed = True
        return receipt
