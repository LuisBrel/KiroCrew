#!/usr/bin/env python3
"""Validate the canonical German and Python/AI knowledge extensions."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import german_lexical


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def refresh_lexical_reports(german_root, records, projections, lexical_counts, incomplete):
    coverage_path = german_root / "coverage-report.json"
    coverage = load(coverage_path)
    count = sum(lexical_counts.values())
    coverage.update({
        "generated_at": date.today().isoformat(),
        "unique_lexical_records": count,
        "counts_by_level": lexical_counts,
        "part_of_speech_counts": {level: dict(Counter(row["pos"] for row in items))
                                 for level, items in projections.items()},
        "rule_inferred_regular_verb_records": sum(row.get("morphology_provenance") == "rule-derived-regular"
                                                   for row in records),
        "records_missing_required_metadata": len(incomplete),
        "missing_metadata_sample": incomplete[:100],
        "lexical_requirements_version": german_lexical.VERSION,
        "primary_dictionary_transcriptions": sum(bool(row.get("dictionary_forms")) for row in records),
        "selected_lexical_review_records": sum(bool(row["reviewed_fields"])
                                              for items in projections.values() for row in items),
        "metadata_complete": not incomplete,
        "canonical_lexical_records": count,
        "canonical_by_level": lexical_counts,
    })
    contracts = []
    for slug in ("german_a1", "german_a1_b2_researched", "german_a2", "german_b1", "german_b2"):
        report = german_lexical.audit(load(ROOT / "input" / slug / "study_package.json"))
        contracts.append({"course": slug, **{key: value for key, value in report.items() if key != "pending"}})
    write_json(coverage_path, coverage)
    write_json(german_root / "lexical-requirements-report.json", contracts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--published", action="store_true")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--refresh-lexical-reports", action="store_true",
                        help="recompute the checked-in German lexical coverage from the current records and contracts")
    args = parser.parse_args()
    errors, warnings = [], []
    german_root = ROOT / "knowledge/german-a1-b2"
    python_root = ROOT / "knowledge/python-zero-to-ai"
    german = load(german_root / "program.json")
    grammar_inventory = load(german_root / "grammar-inventory.json")
    grammar_curriculum = load(german_root / "grammar/grammar-curriculum.json")
    python = load(python_root / "program.json")
    python_matrix = load(python_root / "competency-matrix.json")
    python_sources = load(python_root / "source-manifest.json")
    expected = {"A1": 500, "A2": 500, "B1": 1000, "B2": 1400}
    lexical_counts = {}
    all_lexemes = set()
    missing = Counter()
    records, projections, incomplete = [], {}, []
    for level, target in expected.items():
        path = german_root / "lexicon" / f"{level.lower()}.jsonl"
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        lexical_counts[level] = len(rows)
        projections[level] = []
        records.extend(rows)
        if len(rows) < target: errors.append(f"{level}: {len(rows)} records below internal planning target {target}")
        for row in rows:
            lemma = row.get("normalized_lemma")
            projected = german_lexical.project(row)
            # A lexical base can share its spelling with a separately taught form, such as vergessen.
            key = (lemma, projected["pos"])
            if key in all_lexemes: errors.append(f"duplicate cross-level lexical entry: {lemma} ({projected['pos']})")
            all_lexemes.add(key)
            projections[level].append(projected)
            errors.extend(f"{row.get('id')}: {issue}" for issue in projected["errors"])
            if row.get("missing_required_metadata", []) != projected["missing"]:
                errors.append(f"{row.get('id')}: stored required fields differ from the current lexical projection")
            if projected["missing"] or projected["withheld_inferred_forms"]:
                incomplete.append({"id": row.get("id"), "lemma": projected["term"], "missing": projected["missing"]})
            missing.update(projected["missing"])
    if missing: warnings.append(f"explicit morphology/government enrichment queue: {dict(missing)}")
    for phase in german.get("phases", []):
        if not phase.get("topic_ids") or not phase.get("pronunciation"): errors.append(f"German phase incomplete: {phase.get('id')}")
    grammar_counts = {}
    for level in ("A1", "A2", "B1", "B2"):
        lessons = grammar_curriculum.get("levels", {}).get(level, [])
        grammar_counts[level] = len(lessons)
        expected_domains = grammar_inventory["levels"][level]
        actual_domains = [item.get("domain") for item in lessons]
        if actual_domains != expected_domains:
            errors.append(f"{level}: grammar curriculum does not exactly match canonical inventory")
        for item in lessons:
            required = ("id", "domain", "explanation", "patterns", "examples", "common_error", "source_sections", "evidence_gate")
            absent = [field for field in required if not item.get(field)]
            if absent: errors.append(f"{level} grammar lesson {item.get('domain')}: missing {absent}")
    required_python = {
        "neural networks from scratch",
        "reliable deep learning with pytorch",
        "cnns and computer vision",
        "rnn, lstm, gru, and sequence models",
        "attention and transformers",
        "embeddings and vector search",
        "evaluated retrieval-augmented generation",
        "bounded tool-using agents",
        "production ai, mlops, and independent capstone",
    }
    titles = {x.get("title", "").lower() for x in python.get("phases", [])}
    missing_phases = sorted(required_python - titles)
    if missing_phases: errors.append(f"Python advanced phases missing: {missing_phases}")
    projects = python.get("project_ladder", [])
    if len(projects) < 15: errors.append(f"Python project ladder has {len(projects)} projects; expected at least 15")
    python_phase_ids = [phase.get("id") for phase in python.get("phases", [])]
    matrix_phase_ids = [phase.get("phase_id") for phase in python_matrix.get("phases", [])]
    project_phase_ids = [project.get("phase") for project in projects]
    if python_phase_ids != [f"P{i:02d}" for i in range(15)]: errors.append(f"Python program phase order invalid: {python_phase_ids}")
    if matrix_phase_ids != python_phase_ids: errors.append(f"Python competency matrix phase mismatch: {matrix_phase_ids}")
    if project_phase_ids != python_phase_ids: errors.append(f"Python project phase mismatch: {project_phase_ids}")
    if len(python_sources.get("sources", [])) < 40: errors.append("Python source manifest has fewer than 40 retained authorities")
    if not (python_root / "research-update-2026-08-26.md").is_file(): errors.append("Python official-source refresh note is missing")
    if args.published:
        for slug in ('german_a1_b2_researched','python_zero_to_ml_ai'):
            root = ROOT / 'output' / slug
            if not (root/'Study_Guide.docx').is_file(): errors.append('Missing unified guide: '+slug)
            for legacy in ('Worked_Examples.docx','Revision_Companion.docx','Assessment_Companion.docx'):
                if (root/legacy).is_file(): errors.append('Unexpected learner-facing companion: '+slug+'/'+legacy)
            if not (root/'assets/study_package.json').is_file():errors.append('Missing internal contract: '+slug)
    if args.refresh_lexical_reports and not errors:
        refresh_lexical_reports(german_root, records, projections, lexical_counts, incomplete)
    report = {"ok": not errors, "errors": errors, "warnings": warnings, "german_unique_lexical_records": len(all_lexemes), "german_counts": lexical_counts, "german_lexical_records_missing_required_metadata": len(incomplete), "german_grammar_lessons": grammar_counts, "python_phases": len(python.get("phases", [])), "python_matrix_phases": len(matrix_phase_ids), "python_projects": len(projects), "python_sources": len(python_sources.get("sources", []))}
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        write_json(args.report, report)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
