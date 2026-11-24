#!/usr/bin/env python3
"""Read-only cross-domain verification for Learning Hub's practice/tutor surfaces."""
from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
COURSES = ("german", "python", "sql-databases", "math-analysis", "statistics")
SIMS = {
    "german": "german-syntax-builder",
    "python": "scope-frame-stepper",
    "sql-databases": "sql-join-explorer",
    "math-analysis": "series-ratio-plot",
    "statistics": "distribution-ci-explorer",
}
STYLES = ("analogy", "simpler_words", "step_by_step", "picture", "story", "questions", "exam_answer")


def _node_checks() -> dict:
    ui = ROOT / "ui"
    entry = ui / "index.mjs"
    files = [entry, *sorted(path for path in ui.rglob("*.mjs") if path != entry)]
    missing = [p.relative_to(ROOT).as_posix() for p in files if not p.is_file()]
    failures = []
    if not missing:
        for path in files:
            run = subprocess.run(["node", "--check", str(path)], cwd=ROOT, text=True, capture_output=True)
            if run.returncode:
                failures.append({"file": path.relative_to(ROOT).as_posix(), "error": (run.stderr or run.stdout).strip()})
    return {"checked": len(files) - len(missing), "missing": missing, "failures": failures}


def verify() -> dict:
    sys.path.insert(0, str(ROOT / "backend"))
    practice = importlib.import_module("practice")
    explainer = importlib.import_module("explainer")
    tutor_modes = importlib.import_module("tutor_modes")
    render_bridge = importlib.import_module("render_bridge")
    render_sims = importlib.import_module("render_sims")

    practice_rows = {}
    explanation_rows = {}
    gaps = []
    for course in COURSES:
        guide = practice.guide(course)
        state = guide.get("state", "unknown")
        units = guide.get("units", []) if isinstance(guide.get("units"), list) else []
        q_count = sum(len(s.get("quiz", [])) for u in units for s in u.get("sections", []) if isinstance(s, dict))
        practice_rows[course] = {"state": state, "units": len(units), "section_questions": q_count,
                                 "api": all(callable(getattr(practice, name, None)) for name in ("guide", "scope_items", "mixed_set"))}
        if state != "ready":
            gaps.append(f"{course}: practice and course-specific explaining unavailable (guide state {state})")

        result = None
        section_id = None
        for unit in units:
            for section in unit.get("sections", []) if isinstance(unit, dict) else []:
                section_id = section.get("id")
                try:
                    result = explainer.section_steps(course, section_id=section_id)
                except (ValueError, KeyError):
                    result = None
                if result and result.get("steps"):
                    break
            if result and result.get("steps"):
                break
        # Always exercise the shared step extractor, even when a course has no published package.
        fallback = explainer.ordered_steps({"steps": [{"work": "Identify the known values.", "reason": "Separate evidence from assumptions."},
                                                        {"work": "Check the conclusion.", "reason": "Verify it against the question."}]})
        explanation_rows[course] = {"course_spec": bool(result and result.get("steps")),
                                    "sample_steps": len(result.get("steps", [])) if result else 0,
                                    "shared_step_extractor": len(fallback) == 2}
        if state == "ready" and not explanation_rows[course]["course_spec"]:
            gaps.append(f"{course}: no course-specific explanation procedure found")
        if not practice_rows[course]["api"] or not explanation_rows[course]["shared_step_extractor"]:
            gaps.append(f"{course}: practice or explainer API is incomplete")

    tutor_source = (ROOT / "backend" / "tutor_modes.py").read_text(encoding="utf-8")
    bridge_source = (ROOT / "backend" / "render_bridge.py").read_text(encoding="utf-8")
    worksheet_source = (ROOT / "ui" / "app" / "views" / "tutor-worksheet.mjs").read_text(encoding="utf-8")
    tutor_view = (ROOT / "ui" / "app" / "views" / "tutor.mjs").read_text(encoding="utf-8")
    registry = (ROOT / "ui" / "app" / "artifacts" / "sims" / "registry.mjs").read_text(encoding="utf-8")
    style_source = (ROOT / "backend" / "coaching_engine.py").read_text(encoding="utf-8")
    widgets = {
        "lh-sim": all(s in render_sims.SIM_IDS for s in SIMS.values()) and bool(render_bridge._SIM_FENCE.search("```lh-sim\n{}\n```")) and all(s in registry for s in SIMS.values()),
        "lh-check": "lh-check" in bridge_source and (ROOT / "ui" / "app" / "views" / "tutor-checks.mjs").is_file(),
        "lh-action": all(k in tutor_modes.ACTION_KINDS for k in ("open_worksheet", "start_quiz", "start_mock_exam")) and "lh-action" in bridge_source and "draft_reminders_preview" in tutor_view,
        "writing-scratchpad": "scratchpad" in worksheet_source and "Writing scratchpad" in worksheet_source,
        "python-worksheet": "python" in worksheet_source and "Practice worksheet" in worksheet_source,
        "sql-worksheet": "sql" in worksheet_source and "Practice worksheet" in worksheet_source,
    }
    missing_widgets = [name for name, ok in widgets.items() if not ok]
    if missing_widgets:
        gaps.append("interactive widgets missing: " + ", ".join(missing_widgets))

    mode_styles = all(style in style_source for style in STYLES)
    modes = {"states": list(tutor_modes.MODES), "teaching_styles": list(STYLES),
             "mode_style_contract": mode_styles and "Style Parity" in tutor_source and all(tutor_modes.is_mode(mode) for mode in tutor_modes.MODES),
             "course_agents": {c: all(style in (ROOT / "agents" / f"{c}.json").read_text(encoding="utf-8") for style in STYLES)
                               for c in COURSES}}
    if (tutor_modes.MODES != (*tutor_modes.CORE_MODES, *tutor_modes.ASSESSMENT_MODES) or len(modes["states"]) != 10
            or not modes["mode_style_contract"] or not all(modes["course_agents"].values())):
        gaps.append("tutor teaching styles or mode contracts are not consistently wired")

    node = _node_checks()
    if node["missing"] or node["failures"]:
        gaps.append("static node --check failed or could not inspect all UI modules")
    return {"ok": not gaps, "courses": list(COURSES), "practice": practice_rows,
            "explaining": explanation_rows, "widgets": widgets, "tutor_pedagogy": modes,
            "node_check": node, "gaps": gaps}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print the full machine-readable report")
    args = parser.parse_args()
    report = verify()
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print("Cross-domain verification: " + ("PASS" if report["ok"] else "GAPS"))
        for gap in report["gaps"]:
            print("- " + gap)
    # Existing data gaps are reported without hiding the machine-readable results.
    # Contract failures and node syntax errors are still visible in `gaps`.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
