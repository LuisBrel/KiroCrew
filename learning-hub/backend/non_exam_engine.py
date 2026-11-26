"""Guideline-aware workflow helpers for IU non-exam assessments."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import non_exam_store

_ROOT = Path(__file__).resolve().parents[1]
_PROGRESS = _ROOT / "data" / "degree" / "progress.json"

NON_EXAM_MODULES: dict[str, dict[str, Any]] = {
    "DLBDSOOFPP": {"assessment_type": "Portfolio", "guideline_slug": "portfolio", "skill_id": "iu-portfolio", "oral_timer_enabled": False},
    "DLBSEPCP_E": {"assessment_type": "Portfolio", "guideline_slug": "portfolio", "skill_id": "iu-portfolio", "oral_timer_enabled": False},
    "DLBAIPCV": {"assessment_type": "Project Report", "guideline_slug": "project-report", "skill_id": "iu-project-report", "oral_timer_enabled": False},
    "DLBAIPNLP": {"assessment_type": "Project Report", "guideline_slug": "project-report", "skill_id": "iu-project-report", "oral_timer_enabled": False},
    "DLBDSMLUSL": {"assessment_type": "Case Study", "guideline_slug": "case-study", "skill_id": "iu-case-study", "oral_timer_enabled": False},
    "DLBDSNNDL": {"assessment_type": "Oral Assignment", "guideline_slug": "oral-assignment", "skill_id": "iu-oral-assignment", "oral_timer_enabled": True},
    "DLBDSMTP": {"assessment_type": "Oral Project Report", "guideline_slug": "oral-project-report", "skill_id": "iu-oral-project-report", "oral_timer_enabled": True},
    "DLBDSSECDS": {"assessment_type": "Research Essay", "guideline_slug": "research-essay", "skill_id": "iu-research-essay", "oral_timer_enabled": False},
}

# Scores are percentages per criterion; the published IU weights are applied here.
RUBRIC_WEIGHTS = {
    "portfolio": {"Problem definition/objective": 10, "Methodology/ideas/procedure": 20, "Quality of implementation": 40, "Creativity/correctness": 20, "Formal requirements": 10},
    "project-report": {"Transfer": 15, "Documentation": 10, "Resources": 10, "Process": 25, "Creativity": 15, "Quality": 25},
    "case-study": {"Problem identification": 15, "Analysis": 25, "Concepts": 25, "Result": 25, "Language/formalities": 10},
    "research-essay": {"Research question/structure": 15, "Theory": 20, "Methodology": 20, "Argumentation": 20, "Conclusion": 15, "Language/formalities": 10},
    "oral-assignment": {"Content focus": 10, "Content accuracy": 10, "Content completeness": 5, "Argumentation": 10, "Research appropriateness": 5, "Critical reflection": 5, "Practice transfer": 10, "Conclusion/insights": 10, "Outline": 5, "Citation/formal criteria": 5, "Time allocation": 5, "Visualizations": 5, "Rhetoric": 5, "Audience orientation": 5, "Slides/speech alignment": 5},
    "oral-project-report": {"Relation to task": 10, "Project/task definition": 15, "Process": 15, "Creativity": 15, "Critical reflection/outcome": 15, "Presentation structure": 10, "Rhetoric": 10, "Visualization": 10},
}
PASS_FLOOR = 50.0

PORTFOLIO_STEPS = {
    "phase_1": (("objective", "Define the objective and approach"), ("design", "Prepare the first design and concept explanation")),
    "phase_2": (("implementation", "Develop the intermediate deliverable"), ("reflection", "Explain and reflect on the implementation")),
    "phase_3": (("abstract", "Prepare the PDF abstract and final product"), ("earlier_phases", "Collect both earlier phase results for resubmission")),
}
PROJECT_STEPS = {
    "plan": (("scope", "Define the topic and scope"), ("sources", "Collect sources and outline the deliverable")),
    "draft": (("first_draft", "Create the first draft"), ("review", "Check the structure and review the rubric")),
    "final": (("revision", "Revise from feedback"), ("submission", "Prepare the final submission files")),
}
ORAL_STEPS = {
    **PROJECT_STEPS,
    "draft": (("slides", "Draft slides and speaker notes"), ("rehearsal", "Run a timed rehearsal and revise pacing")),
    "final": (("revision", "Revise from feedback"), ("pdf", "Prepare the presentation PDF")),
}


def prepare_workspace(module_code: str) -> None:
    definition = NON_EXAM_MODULES[module_code]
    steps = PROJECT_STEPS
    if definition["guideline_slug"] == "portfolio":
        steps = PORTFOLIO_STEPS
    elif definition["oral_timer_enabled"]:
        steps = ORAL_STEPS
    non_exam_store.ensure_milestone_steps(module_code, steps)


def course_assessments(course_id: str) -> list[str]:
    """Find non-exam requirements for this course using the degree mapping only."""
    try:
        raw = json.loads(_PROGRESS.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    return [row["code"] for row in raw.get("modules", []) if row.get("code") in NON_EXAM_MODULES
            and row.get("learning_hub_course_id") == course_id]


def list_non_exam_modules(*, db_path=None) -> list[dict[str, Any]]:
    raw = json.loads(_PROGRESS.read_text(encoding="utf-8"))
    modules = {row["code"]: row for row in raw.get("modules", [])}
    result = []
    for code, definition in NON_EXAM_MODULES.items():
        module = modules.get(code)
        if module is None:
            continue
        workspace = non_exam_store.ensure_project_initialized(code, db_path=db_path)
        result.append({**module, **definition, "code": code, "title": module.get("title", code), "status": module.get("status", "unknown"), "exam_type": module.get("exam_type", ""), "credits": module.get("credits"), "stats": workspace["stats"]})
    return result


def _sections_for(code: str) -> list[str]:
    kind = NON_EXAM_MODULES[code]["guideline_slug"]
    if kind == "portfolio":
        return ["conception phase", "development", "reflection", "finalization"]
    if kind == "project-report":
        return ["introduction", "implementation", "main body", "conclusion"]
    if kind == "case-study":
        return ["introduction", "analysis", "solution", "conclusion"]
    if kind == "research-essay":
        return ["introduction", "research question", "theoretical", "argument", "conclusion"]
    return []


def run_structure_citation_check(module_code: str, draft_text: str) -> dict[str, Any]:
    code = str(module_code).strip().upper()
    if code not in NON_EXAM_MODULES:
        raise ValueError(f"Unsupported non-exam module: {code}")
    text = str(draft_text or "")
    lower = text.lower()
    definition = NON_EXAM_MODULES[code]
    guideline = definition["guideline_slug"]
    findings: list[dict[str, str]] = []
    missing = [section for section in _sections_for(code) if section not in lower]
    for section in missing:
        findings.append({"severity": "warning", "code": "missing_section", "message": f"Expected section or content for '{section}'."})
    body_text = re.split(r"(?:^|\n)\s*(?:references|reference list|literature)\s*(?:\n|$)", text, maxsplit=1, flags=re.I)[0]
    words = re.findall(r"\b[\w'-]+\b", body_text)
    word_count = len(words)
    page_estimate = word_count / 325.0
    min_pages, max_pages = (7, 10) if guideline in {"project-report", "case-study", "research-essay"} else (None, None)
    if min_pages is not None and page_estimate < min_pages:
        findings.append({"severity": "warning", "code": "below_length", "message": f"Estimated {page_estimate:.1f} text pages ({word_count} words); IU guideline is {min_pages}–{max_pages} pages."})
    elif max_pages is not None and page_estimate > max_pages:
        findings.append({"severity": "warning", "code": "above_length", "message": f"Estimated {page_estimate:.1f} text pages ({word_count} words); IU guideline is {min_pages}–{max_pages} pages."})
    citations = set(re.findall(r"\(([A-Z][A-Za-z'’\-]+(?:\s+(?:&|and)\s+[A-Z][A-Za-z'’\-]+)?),\s*(\d{4})[a-z]?\)|\[(\d+)\]", body_text))
    refs_match = re.search(r"(?:^|\n)\s*(?:references|reference list|literature)\s*\n(.*)", text, flags=re.I | re.S)
    refs = refs_match.group(1) if refs_match else ""
    citation_labels = {f"{a}, {b}" for a, b, _ in citations if a}
    numeric_labels = {n for _, _, n in citations if n}
    if citation_labels and not refs:
        findings.append({"severity": "warning", "code": "references_missing", "message": "In-text author-date citations found, but no References list was detected."})
    elif citation_labels:
        for label in sorted(citation_labels):
            surname = label.split(",", 1)[0].lower()
            if surname not in refs.lower():
                findings.append({"severity": "warning", "code": "citation_unmatched", "message": f"Citation {label} was not matched to a References entry."})
    if numeric_labels:
        if not refs:
            findings.append({"severity": "warning", "code": "references_missing", "message": "Numeric in-text citations found, but no References list was detected."})
        else:
            ref_numbers = set(re.findall(r"(?:^|\n)\s*\[(\d+)\]", refs))
            for number in sorted(numeric_labels - ref_numbers):
                findings.append({"severity": "warning", "code": "citation_unmatched", "message": f"Numeric citation [{number}] has no matching numbered References entry."})
    if refs:
        if numeric_labels:
            ref_numbers = set(re.findall(r"(?:^|\n)\s*\[(\d+)\]", refs))
            for number in sorted(ref_numbers - numeric_labels):
                findings.append({"severity": "warning", "code": "reference_uncited", "message": f"Numbered References entry [{number}] has no matching in-text citation."})
        if citation_labels:
            reference_authors = {f"{author}, {year}".lower() for author, year in re.findall(r"(?:^|\n)\s*([A-Z][A-Za-z'’\-]+).*?\((\d{4})[a-z]?\)", refs)}
            for author_year in sorted(reference_authors - {label.lower() for label in citation_labels}):
                findings.append({"severity": "warning", "code": "reference_uncited", "message": f"References entry {author_year} has no matching in-text author-date citation."})
    if "affidavit" not in lower:
        findings.append({"severity": "reminder", "code": "affidavit", "message": "IU requires the electronic Affidavit via myCampus before submission."})
    if guideline == "portfolio":
        order = [lower.find("conception phase"), lower.find("development"), lower.find("finalization")]
        if all(i >= 0 for i in order) and order != sorted(order):
            findings.append({"severity": "error", "code": "portfolio_phase_order", "message": "PebblePad phase order must be Conception → Development/Reflection → Finalization."})
        elif any(i < 0 for i in order):
            findings.append({"severity": "warning", "code": "portfolio_phase_order", "message": "Confirm all three PebblePad phases are present in order: Conception → Development/Reflection → Finalization."})
    if guideline in {"oral-assignment", "oral-project-report"}:
        findings.append({"severity": "reminder", "code": "oral_duration", "message": "IU presentation duration is 15 minutes; use the oral rehearsal timer to practice a 900-second delivery."})
        if "pdf" not in lower:
            findings.append({"severity": "reminder", "code": "pdf_submission", "message": "IU guidelines require the presentation to be converted to PDF format."})
    return {"module_code": code, "word_count": word_count, "estimated_pages": round(page_estimate, 2), "page_bounds": {"min": min_pages, "max": max_pages} if min_pages is not None else None, "findings": findings, "passed": not any(row["severity"] == "error" for row in findings)}


def score_rubric(module_code: str, evaluator: str, criterion_scores: dict[str, Any], feedback_md: str = "", *, db_path=None) -> dict[str, Any]:
    code = str(module_code).strip().upper()
    if code not in NON_EXAM_MODULES:
        raise ValueError(f"Unsupported non-exam module: {code}")
    slug = NON_EXAM_MODULES[code]["guideline_slug"]
    weights = RUBRIC_WEIGHTS.get(slug)
    if not weights:
        raise ValueError(f"No rubric is defined for {slug}")
    if not isinstance(criterion_scores, dict) or set(criterion_scores) != set(weights):
        missing, extra = set(weights) - set(criterion_scores or {}), set(criterion_scores or {}) - set(weights)
        raise ValueError(f"Criterion scores must match IU rubric; missing={sorted(missing)}, extra={sorted(extra)}")
    normalized = {}
    for criterion, score in criterion_scores.items():
        value = float(score)
        if not 0 <= value <= 100:
            raise ValueError(f"Score for {criterion} must be between 0 and 100")
        normalized[criterion] = value
    total_weight = sum(weights.values())
    if total_weight != 100:
        raise ValueError(f"Configured rubric weights must total 100 (got {total_weight})")
    weighted = sum(normalized[key] * weight for key, weight in weights.items()) / 100.0
    saved = non_exam_store.save_rubric_evaluation(code, evaluator, normalized, feedback_md, weighted, PASS_FLOOR, db_path=db_path)
    return {**saved, "criterion_weights": weights, "weighted_score": round(weighted, 2), "pass_floor": PASS_FLOOR, "passed": weighted >= PASS_FLOOR}
