#!/usr/bin/env python3
"""Parse captured Syntea Question Review text exports into RawRunRecord & RubricProbeRecord JSON."""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.config import ensure_course_dirs
from pipeline.schemas import (
    ProbeAttempt,
    RawQuestionObservation,
    RawRunRecord,
    RubricProbeRecord,
    question_hash,
)

_Q_SPLIT_RE = re.compile(r"(?=^Question\s+\d+\s+of\s+\d+\s*$)", re.MULTILINE)
_OPT_LETTER_RE = re.compile(r"^[A-D]\.\s+(.+)$")
_UNIT_RE = re.compile(r"^Unit\s+(\d+)\.(\d+)$")
_PTS_RE = re.compile(r"^(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)\s+points?$")


def parse_review_text(
    text: str,
    *,
    run_id: str,
    mode: str,
    course_name: str,
    course_code: str,
    cycle_id: str | None = None,
    pz_note: str = "",
) -> tuple[RawRunRecord, list[RubricProbeRecord]]:
    blocks = [b.strip() for b in _Q_SPLIT_RE.split(text) if b.strip().startswith("Question ")]
    questions: list[RawQuestionObservation] = []
    probes: list[RubricProbeRecord] = []

    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines()]
        # Drop empty trailing lines and UI footer
        lines = [ln for ln in lines if ln and ln != "Trainer Hub"]
        idx = 1  # skip "Question X of Y"
        unit_id = f"Unit {cycle_id.split('.')[0]}" if cycle_id and "." in cycle_id else None
        q_cycle = cycle_id
        points = None
        diff = None

        # Parse metadata header lines
        while idx < len(lines):
            ln = lines[idx]
            if ln == "·":
                idx += 1
                continue
            um = _UNIT_RE.match(ln)
            if um:
                unit_id = f"Unit {um.group(1)}"
                q_cycle = f"{um.group(1)}.{um.group(2)}"
                idx += 1
                continue
            pm = _PTS_RE.match(ln)
            if pm:
                points = float(pm.group(2))
                idx += 1
                continue
            if ln.lower() in ("easy", "medium", "hard"):
                diff = ln.lower()
                idx += 1
                continue
            break

        if idx >= len(lines):
            continue
        stem = lines[idx]
        idx += 1
        rest = lines[idx:]

        # Find status line ("Correct", "Not quite", "Incorrect")
        status_idx = next((i for i, ln in enumerate(rest) if ln in ("Correct", "Not quite", "Incorrect")), None)
        body = rest[:status_idx] if status_idx is not None else rest
        status = rest[status_idx] if status_idx is not None else ""
        feedback = " ".join(rest[status_idx + 1 :]).strip() if status_idx is not None else ""
        is_correct = status == "Correct"

        letter_opts = [_OPT_LETTER_RE.match(ln).group(1) for ln in body if _OPT_LETTER_RE.match(ln)]
        if letter_opts:
            q_type = "mcq"
            options = letter_opts
            selected = None
            correct = options[0] if is_correct and options else None
        elif len(body) >= 3 and all(len(ln) < 160 for ln in body):
            q_type = "mcq"
            options = body[:4]
            selected = None
            correct = options[0] if is_correct and options else None
        else:
            q_type = "open_ended"
            options = []
            selected = " ".join(body).strip()
            correct = None

        qid = question_hash(stem)
        obs = RawQuestionObservation(
            stem=stem,
            question_type=q_type,
            options=options,
            correct_answer=correct,
            selected_answer=selected,
            explanation=feedback,
            is_correct=is_correct,
            points=points,
            difficulty_label=diff,
            unit_id=unit_id,
            cycle_id=q_cycle,
            question_id=qid,
        )
        questions.append(obs)

        if q_type == "open_ended" and feedback:
            tier = "tier_0_fail" if "not sure" in (selected or "").lower() or "omitting" in (selected or "").lower() else "tier_1_partial"
            probes.append(
                RubricProbeRecord(
                    question_id=qid,
                    stem=stem,
                    unit_id=unit_id,
                    cycle_id=q_cycle,
                    probes=[
                        ProbeAttempt(
                            tier=tier,
                            submitted_answer=selected or "",
                            syntea_feedback=feedback,
                            score_pct=100.0 if is_correct else 0.0,
                            passed=is_correct,
                            captured_at=datetime.now(timezone.utc).isoformat(),
                            mode=mode,
                        )
                    ],
                )
            )

    run = RawRunRecord(
        run_id=run_id,
        mode=mode,
        course_name=course_name,
        course_code=course_code,
        started_at=datetime.now(timezone.utc).isoformat(),
        completed_at=datetime.now(timezone.utc).isoformat(),
        cycle_id=cycle_id,
        questions=questions,
        notes=[pz_note] if pz_note else [],
    )
    return run, probes


def main() -> int:
    course_name = "Statistics - Probability and Descriptive Statistics"
    course_code = "DLBDSSPDS01-01"
    dirs = ensure_course_dirs(course_name)

    sources = [
        ("quiz_cycle_1_1_run_1", "cycle_quiz", "1.1", "/tmp/p2_quiz_review.txt"),
        ("quiz_cycle_1_1_run_2", "cycle_quiz", "1.1", "/tmp/p2_quiz_run2.txt"),
        ("mock_exam_run_1", "mock_exam", None, "/tmp/p3_mock_expanded.txt"),
        ("mock_exam_run_2", "mock_exam", None, "/tmp/p3_mock_run2.txt"),
        ("mock_exam_run_3", "mock_exam", None, "/tmp/p3_mock_run3.txt"),
        ("mock_exam_run_4", "mock_exam", None, "/tmp/p3_mock_run4.txt"),
        ("mock_exam_run_5", "mock_exam", None, "/tmp/p3_mock_run5.txt"),
        ("mock_exam_run_6", "mock_exam", None, "/tmp/p3_mock_run6.txt"),
    ]

    pz_note = (
        "Syntea replied to PZ status query: 'I can't see your exam admission (PZ) status. "
        "I also found nothing in the FAQ that explains how it's calculated, so I won't guess at it. "
        "Your status is personal data, and you can check it yourself in myCampus.'"
    )

    total_q = 0
    total_probes = 0
    for run_id, mode, cycle_id, src_path in sources:
        p = Path(src_path)
        if not p.is_file():
            continue
        run, probes = parse_review_text(
            p.read_text(encoding="utf-8"),
            run_id=run_id,
            mode=mode,
            course_name=course_name,
            course_code=course_code,
            cycle_id=cycle_id,
            pz_note=pz_note if run_id == "quiz_cycle_1_1_run_1" else "",
        )
        (dirs["raw_runs"] / f"{run_id}.json").write_text(
            json.dumps(run.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        total_q += len(run.questions)
        for pr in probes:
            out_p = dirs["rubric_probes"] / f"oe_probe_{pr.question_id}.json"
            if out_p.is_file():
                existing = json.loads(out_p.read_text(encoding="utf-8"))
                existing.setdefault("probes", []).extend(x.to_dict() for x in pr.probes)
                out_p.write_text(json.dumps(existing, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            else:
                out_p.write_text(json.dumps(pr.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            total_probes += 1

    print(json.dumps({"parsed_runs": len(sources), "total_questions": total_q, "open_ended_probes": total_probes}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
