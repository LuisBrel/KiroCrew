"""Data schemas and deterministic IDs for Syntea Courses Analysis."""
from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from typing import Any

SCHEMA_VERSION = "1.0.0"

_WS_RE = re.compile(r"\s+")
_PREFIX_RE = re.compile(r"^(?:question\s*\d+\s*[:.)-]|\d+\s*[.)])\s*", re.IGNORECASE)


def normalize_stem(text: str) -> str:
    """Normalize a question stem for deterministic hashing and deduplication."""
    cleaned = _PREFIX_RE.sub("", (text or "").strip())
    cleaned = _WS_RE.sub(" ", cleaned).strip().lower()
    return cleaned


def question_hash(stem: str) -> str:
    """Return 16-char SHA-256 hex digest of a normalized question stem."""
    return hashlib.sha256(normalize_stem(stem).encode("utf-8")).hexdigest()[:16]


@dataclass
class MaterialRecord:
    original_name: str
    canonical_name: str
    relative_path: str
    category: str  # course_book | formulary | review_book | session | practice_exam | mastersolution | other
    sha256: str
    size_bytes: int
    page_count: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ProbeAttempt:
    tier: str  # tier_0_fail | tier_1_partial | tier_2_full
    submitted_answer: str
    syntea_feedback: str
    score_pct: float | None = None
    passed: bool | None = None
    captured_at: str = ""
    mode: str = "cycle_quiz"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class OpenEndedRubric:
    what_to_include: list[str] = field(default_factory=list)
    what_to_avoid: list[str] = field(default_factory=list)
    common_fail_traps: list[str] = field(default_factory=list)
    required_keywords: list[str] = field(default_factory=list)
    model_answer: str = ""
    probe_evidence: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RubricProbeRecord:
    question_id: str
    stem: str
    unit_id: str | None = None
    cycle_id: str | None = None
    probes: list[ProbeAttempt] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["probes"] = [p.to_dict() for p in self.probes]
        return data


@dataclass
class RawQuestionObservation:
    stem: str
    question_type: str  # mcq | open_ended
    options: list[str] = field(default_factory=list)
    correct_answer: str | None = None
    selected_answer: str | None = None
    explanation: str = ""
    is_correct: bool | None = None
    points: float | None = None
    difficulty_label: str | None = None
    unit_id: str | None = None
    cycle_id: str | None = None
    question_id: str = ""

    def __post_init__(self) -> None:
        if not self.question_id and self.stem:
            self.question_id = question_hash(self.stem)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RawRunRecord:
    run_id: str
    mode: str  # cycle_quiz | mock_exam | study_loop | pz_probe
    course_name: str
    course_code: str
    started_at: str
    completed_at: str = ""
    cycle_id: str | None = None
    score_pct: float | None = None
    pz_before: dict[str, Any] = field(default_factory=dict)
    pz_after: dict[str, Any] = field(default_factory=dict)
    questions: list[RawQuestionObservation] = field(default_factory=list)
    study_loop_phases: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["questions"] = [q.to_dict() for q in self.questions]
        return data


@dataclass
class QuestionBankItem:
    question_id: str
    question_type: str
    stem: str
    options: list[str]
    correct_answer: str | None
    explanation: str
    source_modes: list[str]
    appearance_count: int
    eligible_run_count: int
    frequency_rate: float
    difficulty_score: float
    difficulty_tier: str
    unit_id: str
    cycle_id: str | None
    coursebook_section: str
    page_refs: list[int] = field(default_factory=list)
    is_parameterized_variant: bool = False
    open_ended_rubric: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
