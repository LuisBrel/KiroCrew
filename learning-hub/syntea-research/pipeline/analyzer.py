"""Frequency, difficulty, Course Book section mapping, and analytics generator."""
from __future__ import annotations

import difflib
import json
import math
import os
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import get_course_dirs
from .rubric_extractor import extract_rubric_from_probes
from .schemas import (
    SCHEMA_VERSION,
    OpenEndedRubric,
    ProbeAttempt,
    QuestionBankItem,
    RubricProbeRecord,
    normalize_stem,
    question_hash,
)

_TOKEN_RE = re.compile(r"[a-z0-9]{3,}")
_SECTION_HEADING_RE = re.compile(r"^(?:Unit\s+(\d+)[:.\s-]+(.+)|(\d+\.\d+)\s+([A-Z][^\n]{3,80}))$", re.MULTILINE)


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _atomic_write_json(path: Path, payload: Any) -> None:
    _atomic_write_text(path, json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


def _extract_pdf_pages(pdf_path: Path) -> list[tuple[int, str]]:
    try:
        import fitz  # type: ignore

        with fitz.open(pdf_path) as doc:
            return [(i + 1, page.get_text() or "") for i, page in enumerate(doc)]
    except ImportError:
        try:
            from pypdf import PdfReader  # type: ignore

            reader = PdfReader(str(pdf_path))
            return [(i + 1, page.extract_text() or "") for i, page in enumerate(reader.pages)]
        except Exception:
            return []
    except Exception:
        return []


def build_coursebook_index(materials_dir: Path) -> list[dict[str, Any]]:
    """Extract section headings and page text snippets from the Course Book PDF."""
    if not materials_dir.is_dir():
        return []
    candidates = sorted(
        p for p in materials_dir.glob("*.pdf")
        if "course_book" in p.name.lower() or "coursebook" in p.name.lower()
    )
    if not candidates:
        return []
    pages = _extract_pdf_pages(candidates[0])
    if not pages:
        return []

    sections: list[dict[str, Any]] = []
    current_unit = "Unit 1"
    for page_num, text in pages:
        for m in _SECTION_HEADING_RE.finditer(text):
            if m.group(1):
                current_unit = f"Unit {m.group(1)}"
                title = m.group(2).strip()
                sections.append({
                    "unit_id": current_unit,
                    "section": f"{current_unit}: {title}",
                    "page": page_num,
                    "tokens": Counter(_TOKEN_RE.findall(text.lower())),
                })
            elif m.group(3):
                sec_num = m.group(3).strip()
                sec_title = m.group(4).strip()
                unit_num = sec_num.split(".")[0]
                sections.append({
                    "unit_id": f"Unit {unit_num}",
                    "section": f"{sec_num} {sec_title}",
                    "page": page_num,
                    "tokens": Counter(_TOKEN_RE.findall(text.lower())),
                })
    return sections


def _cosine(c1: Counter[str], c2: Counter[str]) -> float:
    if not c1 or not c2:
        return 0.0
    common = set(c1) & set(c2)
    num = sum(c1[k] * c2[k] for k in common)
    if num == 0:
        return 0.0
    den = math.sqrt(sum(v * v for v in c1.values()) * sum(v * v for v in c2.values()))
    return num / den if den else 0.0


def map_question_to_section(
    stem: str,
    explicit_unit: str | None,
    explicit_cycle: str | None,
    section_index: list[dict[str, Any]],
) -> tuple[str, str, list[int]]:
    """Map a question to (unit_id, coursebook_section, page_refs)."""
    unit_id = explicit_unit or (f"Unit {explicit_cycle.split('.')[0]}" if explicit_cycle and "." in explicit_cycle else "Unit 1")
    if not section_index:
        sec_label = f"Cycle {explicit_cycle}" if explicit_cycle else unit_id
        return unit_id, sec_label, []

    q_tokens = Counter(_TOKEN_RE.findall(stem.lower()))
    best_score = -1.0
    best_entry: dict[str, Any] | None = None
    for entry in section_index:
        score = _cosine(q_tokens, entry["tokens"])
        if explicit_unit and entry["unit_id"].lower() == explicit_unit.lower():
            score += 0.15
        if score > best_score:
            best_score = score
            best_entry = entry

    if best_entry and best_score > 0.05:
        return best_entry["unit_id"], best_entry["section"], [best_entry["page"]]
    return unit_id, (f"Cycle {explicit_cycle}" if explicit_cycle else unit_id), []


def _compute_difficulty(
    observations: list[dict[str, Any]],
    rubric: OpenEndedRubric | None,
    q_type: str,
) -> tuple[float, str]:
    # Signal 1: observed miss/partial rate across runs or probes
    outcomes = [o.get("is_correct") for o in observations if o.get("is_correct") is not None]
    fail_rate = (sum(1 for x in outcomes if not x) / len(outcomes)) if outcomes else 0.35

    # Signal 2: explicit difficulty label if Syntea provided one (Mock Exam shows Easy/Medium/Hard)
    label_scores = {"easy": 0.2, "medium": 0.55, "hard": 0.85}
    labels = [label_scores.get((o.get("difficulty_label") or "").lower()) for o in observations]
    labels = [x for x in labels if x is not None]
    label_component = (sum(labels) / len(labels)) if labels else 0.45

    # Signal 3: rubric density for open-ended questions
    rubric_density = 0.0
    if q_type == "open_ended" and rubric:
        rubric_density = min(1.0, (len(rubric.what_to_include) + len(rubric.common_fail_traps)) / 6.0)

    # Signal 4: calculation/proof complexity heuristic
    stem = observations[0].get("stem", "")
    calc_cues = ("calculate", "compute", "derive", "prove", "probability", "variance", "expectation", "integral", "bayes")
    calc_score = 0.7 if any(c in stem.lower() for c in calc_cues) else 0.3

    if q_type == "open_ended":
        score = 0.35 * fail_rate + 0.25 * label_component + 0.25 * rubric_density + 0.15 * calc_score
    else:
        score = 0.45 * fail_rate + 0.35 * label_component + 0.20 * calc_score

    score = round(min(1.0, max(0.0, score)), 3)
    tier = "hard" if score >= 0.70 else ("medium" if score >= 0.35 else "easy")
    return score, tier


def _load_probes(rubric_probes_dir: Path) -> dict[str, RubricProbeRecord]:
    out: dict[str, RubricProbeRecord] = {}
    if not rubric_probes_dir.is_dir():
        return out
    for path in sorted(rubric_probes_dir.glob("oe_probe_*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        qid = raw.get("question_id") or question_hash(raw.get("stem", ""))
        attempts = [ProbeAttempt(**p) for p in raw.get("probes", []) if isinstance(p, dict)]
        out[qid] = RubricProbeRecord(
            question_id=qid,
            stem=raw.get("stem", ""),
            unit_id=raw.get("unit_id"),
            cycle_id=raw.get("cycle_id"),
            probes=attempts,
        )
    return out


def _numbers_in(text: str) -> list[str]:
    return re.findall(r"\b\d+(?:\.\d+)?\b", text)


def cluster_observations(raw_runs: list[dict[str, Any]], similarity_threshold: float = 0.88) -> list[dict[str, Any]]:
    """Cluster question observations across runs by exact hash then fuzzy similarity."""
    clusters: list[dict[str, Any]] = []
    by_hash: dict[str, dict[str, Any]] = {}

    for run in raw_runs:
        mode = run.get("mode", "cycle_quiz")
        run_id = run.get("run_id", "")
        for q in run.get("questions", []):
            stem = (q.get("stem") or "").strip()
            if not stem:
                continue
            qid = q.get("question_id") or question_hash(stem)
            obs = dict(q)
            obs["_mode"] = mode
            obs["_run_id"] = run_id

            if qid in by_hash:
                by_hash[qid]["observations"].append(obs)
                by_hash[qid]["run_ids"].add(run_id)
                by_hash[qid]["modes"].add(mode)
                continue

            # Fuzzy check for minor phrasing drift (but keep parameterized numeric variants separate)
            norm = normalize_stem(stem)
            nums = _numbers_in(norm)
            matched = None
            is_variant = False
            for existing in clusters:
                ratio = difflib.SequenceMatcher(None, norm, existing["norm_stem"]).ratio()
                if ratio >= similarity_threshold:
                    if _numbers_in(existing["norm_stem"]) == nums:
                        matched = existing
                        break
                    else:
                        is_variant = True

            if matched is not None:
                matched["observations"].append(obs)
                matched["run_ids"].add(run_id)
                matched["modes"].add(mode)
            else:
                cluster = {
                    "question_id": qid,
                    "norm_stem": norm,
                    "observations": [obs],
                    "run_ids": {run_id},
                    "modes": {mode},
                    "is_parameterized_variant": is_variant,
                }
                clusters.append(cluster)
                by_hash[qid] = cluster
    return clusters


def generate_analytics(
    course_name: str,
    course_slug: str,
    course_code: str,
    root: Path | None = None,
) -> tuple[Path, Path, Path]:
    """Compile raw_runs + rubric_probes + Course Book index into analytics artifacts."""
    dirs = get_course_dirs(course_name, root)
    raw_runs: list[dict[str, Any]] = []
    for path in sorted(dirs["raw_runs"].glob("*.json")):
        if path.name.endswith(".partial.json"):
            continue
        try:
            raw_runs.append(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            continue

    probes_by_qid = _load_probes(dirs["rubric_probes"])
    section_index = build_coursebook_index(dirs["materials"])
    clusters = cluster_observations(raw_runs)

    mode_counts = Counter(r.get("mode", "unknown") for r in raw_runs)
    total_assessment_runs = max(1, mode_counts.get("cycle_quiz", 0) + mode_counts.get("mock_exam", 0) + mode_counts.get("study_loop", 0))

    items: list[QuestionBankItem] = []
    unit_stats: dict[str, dict[str, Any]] = {}

    for c in clusters:
        obs = c["observations"]
        first = obs[0]
        qid = c["question_id"]
        q_type = first.get("question_type", "mcq")
        options = next((o.get("options") for o in obs if o.get("options")), [])
        correct_answer = next((o.get("correct_answer") for o in obs if o.get("correct_answer")), None)
        explanation = next((o.get("explanation") for o in obs if o.get("explanation")), "")
        explicit_unit = next((o.get("unit_id") for o in obs if o.get("unit_id")), None)
        explicit_cycle = next((o.get("cycle_id") for o in obs if o.get("cycle_id")), None)

        unit_id, cb_section, page_refs = map_question_to_section(
            first["stem"], explicit_unit, explicit_cycle, section_index
        )

        rubric_obj: OpenEndedRubric | None = None
        if q_type == "open_ended" and qid in probes_by_qid:
            rubric_obj = extract_rubric_from_probes([probes_by_qid[qid]])

        diff_score, diff_tier = _compute_difficulty(obs, rubric_obj, q_type)
        appearance_count = len(c["run_ids"])
        freq_rate = round(min(1.0, appearance_count / total_assessment_runs), 3)

        item = QuestionBankItem(
            question_id=qid,
            question_type=q_type,
            stem=first["stem"],
            options=options,
            correct_answer=correct_answer,
            explanation=explanation,
            source_modes=sorted(c["modes"]),
            appearance_count=appearance_count,
            eligible_run_count=total_assessment_runs,
            frequency_rate=freq_rate,
            difficulty_score=diff_score,
            difficulty_tier=diff_tier,
            unit_id=unit_id,
            cycle_id=explicit_cycle,
            coursebook_section=cb_section,
            page_refs=page_refs,
            is_parameterized_variant=c["is_parameterized_variant"],
            open_ended_rubric=rubric_obj.to_dict() if rubric_obj else None,
        )
        items.append(item)

        u = unit_stats.setdefault(unit_id, {
            "unit_id": unit_id,
            "question_count": 0,
            "total_appearances": 0,
            "mcq_count": 0,
            "open_ended_count": 0,
            "difficulty_sum": 0.0,
            "sections": Counter(),
        })
        u["question_count"] += 1
        u["total_appearances"] += appearance_count
        u["mcq_count"] += 1 if q_type == "mcq" else 0
        u["open_ended_count"] += 1 if q_type == "open_ended" else 0
        u["difficulty_sum"] += diff_score
        u["sections"][cb_section] += appearance_count

    items.sort(key=lambda x: (-x.frequency_rate, -x.difficulty_score, x.question_id))
    total_app = max(1, sum(u["total_appearances"] for u in unit_stats.values()))
    unit_table = []
    for u in sorted(unit_stats.values(), key=lambda x: (-x["total_appearances"], x["unit_id"])):
        unit_table.append({
            "unit_id": u["unit_id"],
            "question_count": u["question_count"],
            "total_appearances": u["total_appearances"],
            "exam_weight_pct": round(100.0 * u["total_appearances"] / total_app, 1),
            "avg_difficulty": round(u["difficulty_sum"] / max(1, u["question_count"]), 3),
            "mcq_count": u["mcq_count"],
            "open_ended_count": u["open_ended_count"],
            "top_sections": [{"section": s, "appearances": cnt} for s, cnt in u["sections"].most_common(5)],
        })

    pz_notes: list[str] = []
    for r in raw_runs:
        if r.get("pz_before") or r.get("pz_after"):
            pz_notes.append(f"{r.get('run_id')}: before={r.get('pz_before')} after={r.get('pz_after')}")

    qb_payload = {
        "schema_version": SCHEMA_VERSION,
        "course_name": course_name,
        "course_slug": course_slug,
        "course_code": course_code,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_runs": {
            "cycle_quiz": mode_counts.get("cycle_quiz", 0),
            "mock_exam": mode_counts.get("mock_exam", 0),
            "study_loop": mode_counts.get("study_loop", 0),
        },
        "pz_rules_inferred": {
            "summary": "Best result per cycle in Cycle-based Quiz counts toward exam admission (PZ).",
            "observations": pz_notes[:20],
        },
        "questions": [i.to_dict() for i in items],
    }

    qb_path = dirs["analytics"] / "question_bank.json"
    ui_path = dirs["analytics"] / "unit_importance.json"
    md_path = dirs["analytics"] / "COURSE_ANALYSIS.md"

    _atomic_write_json(qb_path, qb_payload)
    _atomic_write_json(ui_path, {"schema_version": SCHEMA_VERSION, "course_slug": course_slug, "units": unit_table})

    # Generate concise human-readable report
    lines = [
        f"# Course Analysis: {course_name} ({course_code})",
        "",
        f"- Generated: {qb_payload['generated_at']}",
        f"- Runs analyzed: Cycle Quiz={qb_payload['total_runs']['cycle_quiz']}, Mock Exam={qb_payload['total_runs']['mock_exam']}, Study Loop={qb_payload['total_runs']['study_loop']}",
        f"- Unique questions: {len(items)} (MCQs: {sum(1 for i in items if i.question_type == 'mcq')}, Open-Ended: {sum(1 for i in items if i.question_type == 'open_ended')})",
        "",
        "## Unit & Section Importance",
        "",
        "| Unit | Questions | Exam Weight % | Avg Difficulty | MCQs | Open-Ended |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for u in unit_table:
        lines.append(f"| {u['unit_id']} | {u['question_count']} | {u['exam_weight_pct']}% | {u['avg_difficulty']} | {u['mcq_count']} | {u['open_ended_count']} |")

    hardest = sorted(items, key=lambda x: (-x.difficulty_score, -x.frequency_rate))[:10]
    if hardest:
        lines.extend(["", "## Hardest Questions Leaderboard", ""])
        for idx, q in enumerate(hardest, 1):
            lines.append(f"{idx}. **[{q.difficulty_tier.upper()} {q.difficulty_score}]** ({q.unit_id} / {q.coursebook_section}) — {q.stem[:140]}")

    open_ended = [i for i in items if i.question_type == "open_ended"]
    if open_ended:
        lines.extend(["", "## Open-Ended Rubric Playbook", ""])
        for q in open_ended:
            rub = q.open_ended_rubric or {}
            lines.append(f"### {q.stem[:120]}")
            lines.append(f"- Unit/Section: `{q.unit_id}` · `{q.coursebook_section}`")
            if rub.get("what_to_include"):
                lines.append("- **What to include**: " + "; ".join(rub["what_to_include"]))
            if rub.get("what_to_avoid"):
                lines.append("- **What to avoid**: " + "; ".join(rub["what_to_avoid"]))
            if rub.get("common_fail_traps"):
                lines.append("- **Common fail traps**: " + "; ".join(rub["common_fail_traps"]))
            lines.append("")

    _atomic_write_text(md_path, "\n".join(lines) + "\n")
    return qb_path, ui_path, md_path
