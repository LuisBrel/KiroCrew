from __future__ import annotations

"""Paired evidence diagnostics adapted from Neural Rule Packing Lab.

Historical API names are retained for callers. `accepted` means the supplied
numbers meet this diagnostic policy, NEVER native approval or model promotion.
Bootstrap fractions are empirical resampling summaries, not posterior probabilities
or automatically calibrated p-values. Native identity/exposure/approval is external.
"""
from dataclasses import asdict, dataclass
from enum import Enum
import copy
import json
from pathlib import Path
import random
from typing import Iterable, Mapping

from ._validation import canonical, digest, finite, identity, integer, sha256


class Direction(str, Enum):
    MAXIMIZE = 'maximize'
    MINIMIZE = 'minimize'


@dataclass(frozen=True)
class MetricSpec:
    name: str
    direction: Direction = Direction.MAXIMIZE
    minimum_delta: float = 0.0
    maximum_regression: float = 0.0
    required: bool = True

    def validate(self):
        identity(self.name, 'metric name')
        if not isinstance(self.direction, Direction) or type(self.required) is not bool:
            raise ValueError('Invalid metric direction/requirement')
        finite(self.minimum_delta, 'minimum delta')
        finite(self.maximum_regression, 'maximum regression', 0)


@dataclass(frozen=True)
class MetricEvidence:
    name: str
    parent: tuple[float, ...]
    candidate: tuple[float, ...]
    direction: Direction = Direction.MAXIMIZE

    def validate(self):
        identity(self.name, 'evidence name')
        if not isinstance(self.direction, Direction):
            raise ValueError('Invalid evidence direction')
        if type(self.parent) is not tuple or type(self.candidate) is not tuple:
            raise ValueError('Evidence must use immutable tuples')
        if not 1 <= len(self.parent) == len(self.candidate) <= 10_000:
            raise ValueError('Nonempty bounded paired evidence required')
        for value in self.parent + self.candidate:
            finite(value, 'metric sample')

    @property
    def paired_deltas(self):
        self.validate()
        sign = 1.0 if self.direction is Direction.MAXIMIZE else -1.0
        return tuple(sign * (c - p) for p, c in zip(self.parent, self.candidate))


@dataclass(frozen=True)
class BootstrapEstimate:
    mean_delta: float
    lower: float
    upper: float
    probability_positive: float
    probability_above_threshold: float
    threshold: float
    samples: int
    resamples: int


def paired_bootstrap(evidence: MetricEvidence, *, resamples=10_000, confidence=0.95,
                     seed=0, threshold=0.0):
    evidence.validate()
    integer(resamples, 'resamples', 1, 100_000)
    integer(seed, 'seed', 0, 2**32 - 1)
    finite(confidence, 'confidence', 0, 1)
    if confidence in (0, 1):
        raise ValueError('Confidence must be strictly between 0 and 1')
    finite(threshold, 'threshold')
    if len(evidence.parent) * resamples > 2_000_000:
        raise ValueError('Bootstrap work budget exceeded')
    deltas = evidence.paired_deltas
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(deltas) for _ in deltas) / len(deltas)
                   for _ in range(resamples))
    tail = (1 - confidence) / 2
    low = min(resamples - 1, max(0, int(tail * resamples)))
    high = min(resamples - 1, max(0, int((1 - tail) * resamples) - 1))
    return BootstrapEstimate(sum(deltas) / len(deltas), means[low], means[high],
        sum(x > 0 for x in means) / resamples,
        sum(x >= threshold - 1e-12 for x in means) / resamples,
        threshold, len(deltas), resamples)


@dataclass(frozen=True)
class PromotionPolicy:
    metrics: tuple[MetricSpec, ...]
    minimum_seeds: int = 3
    minimum_probability_positive: float = 0.95
    minimum_independent_verifier_families: int = 2
    maximum_private_exposures: int = 1
    bootstrap_resamples: int = 5_000

    def validate(self):
        if type(self.metrics) is not tuple or not 1 <= len(self.metrics) <= 32:
            raise ValueError('Require 1..32 declared metrics')
        if len({m.name for m in self.metrics}) != len(self.metrics):
            raise ValueError('Duplicate metric specifications')
        if not any(m.required for m in self.metrics):
            raise ValueError('At least one required metric is necessary')
        for m in self.metrics:
            m.validate()
        integer(self.minimum_seeds, 'minimum seeds', 1, 10_000)
        finite(self.minimum_probability_positive, 'bootstrap fraction', 0, 1)
        integer(self.minimum_independent_verifier_families, 'verifier families', 1, 32)
        integer(self.maximum_private_exposures, 'maximum exposures', 0, 1000)
        integer(self.bootstrap_resamples, 'resamples', 1, 100_000)


@dataclass(frozen=True)
class CandidateSubmission:
    candidate_id: str
    parent_id: str
    evidence: Mapping[str, MetricEvidence]
    verifier_families: tuple[str, ...]
    private_exposures: int = 0
    artifact_sha256: str | None = None
    recipe_sha256: str | None = None


@dataclass(frozen=True)
class MetricDecision:
    metric: str
    accepted: bool
    estimate: BootstrapEstimate
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class PromotionDecision:
    candidate_id: str
    accepted: bool
    reasons: tuple[str, ...]
    metrics: tuple[MetricDecision, ...]
    promotion_authorized: bool = False
    verifier_identity_authenticated: bool = False

    def to_dict(self):
        return asdict(self)


def evaluate_promotion(submission, policy, *, seed=0):
    """Historical name: perform input-based review only; no state/promotion writes."""
    policy.validate()
    integer(seed, 'seed', 0, 2**32 - 33)
    identity(submission.candidate_id); identity(submission.parent_id)
    if submission.candidate_id == submission.parent_id:
        raise ValueError('Candidate must differ from parent')
    integer(submission.private_exposures, 'exposures', 0, 1000)
    if type(submission.verifier_families) is not tuple or not len(submission.verifier_families) <= 32:
        raise ValueError('Invalid verifier set')
    for family in submission.verifier_families:
        identity(family, 'verifier family')
    for h in (submission.artifact_sha256, submission.recipe_sha256):
        if h is not None:
            sha256(h)
    if set(submission.evidence) - {m.name for m in policy.metrics}:
        raise ValueError('Undeclared evidence metric')
    reasons = []; decisions = []
    if len(set(submission.verifier_families)) < policy.minimum_independent_verifier_families:
        reasons.append('insufficient independent verifier families (declared, not authenticated)')
    if submission.private_exposures > policy.maximum_private_exposures:
        reasons.append('private evaluation exposure budget exceeded')
    for index, spec in enumerate(policy.metrics):
        evidence = submission.evidence.get(spec.name)
        if evidence is None:
            if spec.required:
                reasons.append('missing required metric: ' + spec.name)
            continue
        if evidence.name != spec.name or evidence.direction is not spec.direction:
            raise ValueError('Evidence identity/direction mismatch')
        evidence.validate(); findings = []
        if len(evidence.parent) < policy.minimum_seeds:
            findings.append('insufficient paired seeds')
        estimate = paired_bootstrap(evidence, resamples=policy.bootstrap_resamples,
                                    seed=seed + index, threshold=spec.minimum_delta)
        if estimate.mean_delta < spec.minimum_delta:
            findings.append('minimum mean effect not reached')
        if estimate.probability_above_threshold < policy.minimum_probability_positive:
            findings.append('insufficient bootstrap fraction meeting threshold')
        if min(evidence.paired_deltas) < -spec.maximum_regression:
            findings.append('individual regression budget exceeded')
        decisions.append(MetricDecision(spec.name, not findings, estimate, tuple(findings)))
        reasons.extend(f'{spec.name}: {r}' for r in findings)
    return PromotionDecision(submission.candidate_id, not reasons, tuple(reasons), tuple(decisions))


@dataclass(frozen=True)
class ParetoPoint:
    candidate_id: str
    metrics: Mapping[str, float]
    payload: Mapping[str, object] | None = None


class ParetoArchive:
    def __init__(self, metric_directions):
        if not metric_directions or len(metric_directions) > 32:
            raise ValueError('Declare bounded Pareto metrics')
        if any(not isinstance(d, Direction) for d in metric_directions.values()):
            raise ValueError('Invalid Pareto direction')
        self.metric_directions = dict(metric_directions)
        self._points = {}; self._seen = set()

    def _value(self, point, metric):
        value = finite(point.metrics[metric], metric)
        return value if self.metric_directions[metric] is Direction.MAXIMIZE else -value

    def dominates(self, left, right):
        pairs = [(self._value(left, k), self._value(right, k)) for k in self.metric_directions]
        return all(a >= b for a, b in pairs) and any(a > b for a, b in pairs)

    def add(self, point):
        identity(point.candidate_id)
        if point.candidate_id in self._seen:
            raise ValueError('Duplicate candidate identity')
        if set(point.metrics) != set(self.metric_directions):
            raise ValueError('Pareto metric schema differs')
        for key in point.metrics:
            self._value(point, key)
        canonical(point.payload)
        self._seen.add(point.candidate_id)
        if any(self.dominates(p, point) for p in self._points.values()):
            return False
        self._points = {k: p for k, p in self._points.items() if not self.dominates(point, p)}
        self._points[point.candidate_id] = copy.deepcopy(point)
        return True

    @property
    def points(self):
        return tuple(copy.deepcopy(p) for p in sorted(self._points.values(), key=lambda p: p.candidate_id))


@dataclass(frozen=True)
class LedgerEvent:
    index: int
    event_type: str
    payload: Mapping[str, object]
    previous_hash: str
    event_hash: str


class HashChainLedger:
    """Local diagnostic log, not Core's task, exposure or approval ledger."""
    def __init__(self, events: Iterable[LedgerEvent] = ()):
        self.events = copy.deepcopy(list(events)); self.verify()

    @staticmethod
    def _hash(index, event_type, payload, previous_hash):
        return digest(dict(index=index, event_type=event_type, payload=payload, previous_hash=previous_hash))

    def append(self, event_type, payload):
        identity(event_type); self.verify()
        if len(self.events) >= 10_000:
            raise ValueError('Local event budget exceeded')
        clean = json.loads(canonical(payload))
        previous = self.events[-1].event_hash if self.events else '0' * 64
        event = LedgerEvent(len(self.events), event_type, clean, previous,
                            self._hash(len(self.events), event_type, clean, previous))
        self.events.append(copy.deepcopy(event)); return event

    def verify(self):
        previous = '0' * 64
        for i, event in enumerate(self.events):
            if event.index != i or event.previous_hash != previous or event.event_hash != self._hash(i, event.event_type, event.payload, previous):
                raise ValueError('Ledger chain integrity mismatch')
            previous = event.event_hash

    def write(self, path):
        """Explicit fresh-file export only; caller owns external storage admission."""
        self.verify(); p = Path(path).absolute()
        if p.resolve() != p or any((d / '.git').exists() for d in p.parents):
            raise ValueError('Ledger output must be outside Git and not a symlink')
        raw = canonical([asdict(e) for e in self.events])
        with p.open('xb') as f:
            f.write(raw + b'\n')

    @classmethod
    def read(cls, path):
        p = Path(path).absolute()
        if p.resolve() != p or not p.is_file() or p.stat().st_size > 1_048_576:
            raise ValueError('Invalid bounded ledger path')
        return cls(LedgerEvent(**r) for r in json.loads(p.read_bytes()))
