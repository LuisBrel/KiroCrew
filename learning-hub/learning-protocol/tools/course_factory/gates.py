"""Quality gates on a built course; each answers ``pass`` or ``fail`` with a reason.

``run_gates(contract, course_dir=..., output_dir=..., manifest=...)`` runs, in order:

* coverage     every contract text leaf reaches ``Study_Guide.html`` (``tools/guide_coverage.py``),
               0 external references, and every CEFR level file gated when there are levels
* structure    units and sections match ``COURSE_PROJECT.md`` (numbers, order, type), each
               section has a summary and source refs, refs name intake sources, every source
               is used or listed unresolved
* priorities   what to focus on: every unit carries a priority (its own or on every section),
               each with a rationale, levels HIGH/MEDIUM/LOW, and section levels discriminate
* exam_signals the assessment block: overview, task types and signals from the sources
* diagrams     every authored diagram draws as inline SVG and every unit has at least one
* method_cards ``tools.method_cards.check_coverage(contract)`` (with the course's own
               ``method_cards.json`` overlay when it has one): every formula, procedure and
               grammar rule is carded, no stale cover, and an overlay exists when there are
               methods; ``not-available`` (never pass) while that module is absent

A gate reads only the contract, the course folder, the intake manifest and the build output.
"""
from __future__ import annotations

import importlib
import json
import re
from pathlib import Path

from . import GATES
from .pedagogy_gate import gate_pedagogy

PASS, FAIL, NOT_AVAILABLE = "pass", "fail", "not-available"
LEVELS = {"high", "medium", "low"}
#: Lines ``tools/bootstrap_course.py`` writes as a starter structure; a real course replaces them.
PLACEHOLDER_TITLES = {"official section title", "official unit title", "section theme",
                      "section theme (grammar point or vocabulary theme)"}
NO_ASSESSMENT = re.compile(r"^\s*(?:none|no(?:\s+formal)?\s+assessment|self[- ]study)\b", re.I)


def result(gate: str, status: str, reason: str, **details) -> dict:
    return {"gate": gate, "status": status, "reason": reason, "details": details}


def _units(contract):
    return [u for u in contract.get("units") or [] if isinstance(u, dict)]


def _sections(unit):
    return [s for s in unit.get("sections") or [] if isinstance(s, dict)]


def _num(item) -> str:
    return str(item.get("number", "")).strip()


def _summarise(problems, limit=6) -> str:
    more = f" (+{len(problems) - limit} more)" if len(problems) > limit else ""
    return "; ".join(problems[:limit]) + more


# ---------------------------------------------------------------- coverage
def gate_coverage(contract, html, *, view=None, output_dir=None):
    from tools import guide_coverage
    from tools.guide_html.learner_view import learner_view

    if html is None:
        return result("coverage", FAIL, "no Study_Guide.html: run the build stage first")
    report = guide_coverage.check(view or learner_view(contract), html, contract=contract)
    c = report.get("contract") or {}
    external = report["offline"]["external_references"]
    line = (f"atoms={report['atoms']} rendered={report['rendered']} missing={report['missing']} "
            f"mismatched={report['mismatched']} unaccounted={c.get('unaccounted_count', 0)} "
            f"changed={c.get('changed_count', 0)} external_refs={external}")
    problems = [] if report["ok"] else ["COVERAGE FAILED " + line]
    if external:
        problems.append(f"{external} external reference(s): the guide must open offline")
    levels = []
    folder = Path(output_dir) / "levels" if output_dir else None
    if folder is not None and (folder / "levels.json").is_file():
        for row in json.loads((folder / "levels.json").read_text(encoding="utf-8")).get("files", []):
            path = folder / f"{row['name']}.coverage.json"
            ok = path.is_file() and json.loads(path.read_text(encoding="utf-8")).get("ok") is True
            levels.append({"name": row["name"], "ok": ok})
            if not ok:
                problems.append(f"level file {row['name']} has no passing coverage report")
    reason = _summarise(problems) if problems else "COVERAGE OK " + line
    return result("coverage", FAIL if problems else PASS, reason, missing_ids=report["missing_ids"][:20],
                  mismatched_ids=report["mismatched_ids"][:20], unaccounted=c.get("unaccounted", [])[:20],
                  levels=levels, atoms=report["atoms"], missing=report["missing"])


# ---------------------------------------------------------------- structure
def _manifest_problems(contract, manifest):
    problems = []
    sources = {s.get("path"): s for s in manifest.get("sources", []) if isinstance(s, dict)}
    for unit in _units(contract):
        for section in _sections(unit):
            for ref in section.get("source_refs") or []:
                name = ref if isinstance(ref, str) else (ref or {}).get("file", "")
                if name not in sources:
                    problems.append(f"section {_num(section)} cites {name!r}, which intake did not read")
                elif sources[name].get("type") in {"pdf", "pptx"} and not (
                        isinstance(ref, dict) and str(ref.get("pages") or ref.get("location") or "").strip()):
                    problems.append(f"section {_num(section)} cites {name} without a page or slide")
    meta = contract.get("meta") or {}
    used = {str(x) for x in meta.get("generated_from") or []}
    unresolved = " ".join(str(x) for x in meta.get("unresolved_sources") or [])
    for path, info in sources.items():
        if info.get("role") in {"course_config", "archive_container"} or path == "COURSE_PROJECT.md":
            continue
        if path not in used and path not in unresolved:
            problems.append(f"source {path} is neither in meta.generated_from nor in meta.unresolved_sources")
    return problems



def gate_structure(contract, *, course_dir=None, manifest=None):
    from tools.validate_study_package import parse_course_structure, parse_course_type

    problems = []
    project = Path(course_dir) / "COURSE_PROJECT.md" if course_dir else None
    expected = parse_course_structure(project) if project is not None else []
    if project is None or not project.is_file():
        problems.append("COURSE_PROJECT.md is missing")
    elif not expected:
        problems.append("COURSE_PROJECT.md lists no N.M sections under its Required structure heading")
    elif any(title.lower() in PLACEHOLDER_TITLES for _, title in expected):
        problems.append("COURSE_PROJECT.md still holds the bootstrap placeholder structure; "
                        "write the official unit and section titles")
    units = _units(contract)
    if not units:
        problems.append("the contract has no units")
    numbers = []
    for unit in units:
        if not any(str(o).strip() for o in unit.get("objectives") or []):
            problems.append(f"unit {_num(unit)} has no objectives")
        if not _sections(unit):
            problems.append(f"unit {_num(unit)} has no sections")
        for section in _sections(unit):
            numbers.append(_num(section))
            if not str(section.get("summary", "")).strip():
                problems.append(f"section {_num(section)} has no summary")
            if not section.get("source_refs"):
                problems.append(f"section {_num(section)} has no source_refs")
    duplicates = sorted({n for n in numbers if numbers.count(n) > 1})
    if duplicates:
        problems.append("duplicate section numbers " + ", ".join(duplicates))
    if expected:
        official = [n for n, _ in expected]
        missing = [f"{n} {t}" for n, t in expected if n not in numbers]
        if missing:
            problems.append("missing official sections " + ", ".join(missing))
        extra = [n for n in numbers if n not in official]
        if extra:
            problems.append("sections not in COURSE_PROJECT.md " + ", ".join(extra))
        shared = [n for n in numbers if n in official]
        if shared != [n for n in official if n in shared]:
            problems.append("section order differs from COURSE_PROJECT.md")
        declared = parse_course_type(project)
        actual = (contract.get("meta") or {}).get("course_type")
        if declared and actual != declared:
            problems.append(f"meta.course_type {actual!r} differs from COURSE_PROJECT.md {declared!r}")
    if manifest is None:
        problems.append("no intake manifest: run the intake stage so source references can be checked")
    else:
        problems += _manifest_problems(contract, manifest)
    reason = _summarise(problems) if problems else (
        f"{len(units)} unit(s), {len(numbers)} section(s) match COURSE_PROJECT.md; every source ref names an "
        "intake source and every source is used or listed unresolved")
    return result("structure", FAIL if problems else PASS, reason, problems=problems,
                  units=len(units), sections=len(numbers))


# ---------------------------------------------------------------- priorities
def gate_priorities(contract):
    problems, marked, section_levels = [], 0, []
    for unit in _units(contract):
        own = unit.get("exam_priority")
        sections = _sections(unit)
        for item, key, label in [(unit, "exam_priority", f"unit {_num(unit)}")] + [
                (s, "priority", f"section {_num(s)}") for s in sections]:
            value = item.get(key)
            if not value:
                continue
            marked += 1
            if str(value).strip().lower() not in LEVELS:
                problems.append(f"{label} priority {value!r} is not HIGH, MEDIUM or LOW")
            if not str(item.get("priority_rationale", "")).strip():
                problems.append(f"{label} has a priority without priority_rationale")
            if key == "priority":
                section_levels.append(str(value).strip().lower())
        if not own and not (sections and all(s.get("priority") for s in sections)):
            problems.append(f"unit {_num(unit)} has no priority (none on the unit, or not on every section)")
    if not marked:
        problems.insert(0, "no unit or section carries a priority: the guide cannot say what to focus on")
    if len(section_levels) >= 4 and len(set(section_levels)) == 1:
        problems.append(f"all {len(section_levels)} section priorities are {section_levels[0].upper()}: "
                        "they do not say what to focus on first")
    reason = _summarise(problems) if problems else (
        f"{marked} priorities with rationales; section levels "
        + ", ".join(f"{lvl.upper()}={section_levels.count(lvl)}" for lvl in ("high", "medium", "low")))
    return result("priorities", FAIL if problems else PASS, reason, problems=problems, marked=marked)


# ---------------------------------------------------------------- exam signals
def gate_exam_signals(contract):
    meta, block = contract.get("meta") or {}, contract.get("assessment")
    if not isinstance(block, dict):
        return result("exam_signals", FAIL, "the contract has no assessment block")
    overview = str(block.get("overview", "")).strip()
    tasks = [t for t in block.get("task_types") or [] if str(t).strip()]
    signals = [s for s in block.get("signals") or [] if str(s).strip()]
    marks = [m for m in block.get("where_marks_are") or [] if str(m).strip()]
    sections = [s for u in _units(contract) for s in _sections(u)]
    noted = sum(1 for s in sections if s.get("exam_notes"))
    if NO_ASSESSMENT.match(str(meta.get("assessment_type", ""))):
        if overview:
            return result("exam_signals", PASS, "the course declares no formal assessment and the overview says so")
        return result("exam_signals", FAIL, "no formal assessment declared, but assessment.overview is empty")
    problems = []
    if not overview:
        problems.append("assessment.overview is empty")
    if not tasks:
        problems.append("assessment.task_types is empty: say what to practise")
    if not signals:
        problems.append("assessment.signals is empty: record what the sources say about the exam")
    reason = _summarise(problems) if problems else (
        f"{len(signals)} signal(s), {len(tasks)} task type(s), {len(marks)} mark location(s); "
        f"exam notes in {noted} of {len(sections)} sections")
    return result("exam_signals", FAIL if problems else PASS, reason, signals=len(signals), task_types=len(tasks))



# ---------------------------------------------------------------- diagrams
def _visual_specs(blocks):
    from tools.guide_html.learner_view import _walk_blocks

    for block in _walk_blocks(blocks):
        if block.get("kind") == "visual":
            yield (block.get("data") or {}).get("spec") or {}


def gate_diagrams(contract, *, view=None, html=None):
    from tools.guide_html import svg
    from tools.guide_html.learner_view import learner_view

    view = view or learner_view(contract)
    drawn, failed, bare_units = 0, [], []
    groups = [("course", view.get("front", []) + [b for p in view.get("back", []) for b in p.get("blocks", [])])]
    for unit in view.get("units", []):
        blocks = list(unit.get("blocks", [])) + [b for s in unit.get("sections", []) for b in s.get("blocks", [])]
        groups.append((f"unit {unit.get('number') or unit.get('id')}", blocks + list(unit.get("end", []))))
    bare_numbers = []
    for name, blocks in groups:
        in_group = 0
        for spec in _visual_specs(blocks):
            try:
                ok = svg.render(spec).lstrip().startswith("<svg")
            except Exception as exc:  # noqa: BLE001 - UnsupportedVisual or a renderer bug: not drawn
                ok, why = False, str(exc) if isinstance(exc, svg.UnsupportedVisual) else f"{type(exc).__name__}: {exc}"
            else:
                why = "renderer returned no <svg>"
            if ok:
                drawn += 1
                in_group += 1
            else:
                failed.append(f"{spec.get('id') or spec.get('title') or '?'} ({spec.get('kind')}): {why}")
        if name != "course" and not in_group:
            bare_units.append(name)
            bare_numbers.append(name[len("unit "):])
    authored = drawn + len(failed)
    problems = [f"diagram does not draw: {f}" for f in failed]
    if bare_units:
        problems.append("no drawn diagram in " + ", ".join(bare_units))
    if html is not None and html.count("<svg") < drawn:
        problems.append(f"the guide holds {html.count('<svg')} <svg> element(s) for {drawn} drawn diagram(s)")
    missing = (view.get("meta") or {}).get("visuals_missing", [])
    reason = _summarise(problems) if problems else (
        f"{drawn} of {authored} authored diagrams draw; every unit has one; "
        f"{len(missing)} section(s) without their own diagram")
    return result("diagrams", FAIL if problems else PASS, reason, drawn=drawn, authored=authored,
                  failed=failed, bare_units=bare_numbers, sections_without=[m.get("number") for m in missing])


# ---------------------------------------------------------------- method cards
def gate_method_cards(contract, *, course_dir=None):
    try:
        module = importlib.import_module("tools.method_cards")
    except ModuleNotFoundError as exc:
        if (exc.name or "").startswith("tools.method_cards") or exc.name == "tools":
            return result("method_cards", NOT_AVAILABLE, "tools/method_cards is not built yet; this gate cannot pass")
        return result("method_cards", NOT_AVAILABLE, f"tools.method_cards needs {exc.name}, which is not importable here")
    check = getattr(module, "check_coverage", None)
    if not callable(check):
        return result("method_cards", NOT_AVAILABLE, "tools.method_cards has no check_coverage() yet")
    own = Path(course_dir) / "method_cards.json" if course_dir else None
    try:
        # The course's own overlay sits beside its contract; without one, method_cards finds it by course code.
        if own is not None and own.is_file():
            report = check(contract, cards=module.load(own))
        else:
            report = check(contract)
    except Exception as exc:  # noqa: BLE001 - a crash is a failed gate with its reason, not a crash here
        return result("method_cards", FAIL, f"check_coverage raised {type(exc).__name__}: {exc}")
    found, carded = (report or {}).get("found"), (report or {}).get("carded")
    missing = (report or {}).get("missing")
    if not (isinstance(found, int) and isinstance(carded, int) and isinstance(missing, list)):
        return result("method_cards", FAIL, "check_coverage returned no {found:int, carded:int, missing:list}")
    stale = list((report or {}).get("stale_covers") or [])
    overlay = (report or {}).get("overlay")
    problems = []
    if missing:
        problems.append(f"{len(missing)} method(s) without a card: " + ", ".join(str(m) for m in missing[:5]))
    if found and not overlay:
        problems.append("no method-card overlay (input/<slug>/method_cards.json) for this course")
    if stale:
        problems.append(f"{len(stale)} card cover(s) name no contract item: " + ", ".join(stale[:3]))
    examples = (report or {}).get("examples") or {}
    tail = f"; worked examples with numbers {examples.get('found', 0)}, checks verified {examples.get('verified', 0)}"
    reason = _summarise(problems) if problems else f"found={found} carded={carded} missing=0" + tail
    return result("method_cards", FAIL if problems else PASS, reason, found=found, carded=carded,
                  missing=missing[:50], stale_covers=stale[:50], overlay=overlay, examples=examples)


# ---------------------------------------------------------------- all gates
def run_gates(contract, *, course_dir=None, output_dir=None, manifest=None, unit0_path=None) -> dict:
    """Run the standard gates and the pedagogy gate for opted-in Unit 0 content."""
    from tools.guide_html.learner_view import learner_view

    page = Path(output_dir) / "Study_Guide.html" if output_dir else None
    html = page.read_text(encoding="utf-8") if page is not None and page.is_file() else None
    view = learner_view(contract)
    rows = {
        "coverage": lambda: gate_coverage(contract, html, view=view, output_dir=output_dir),
        "structure": lambda: gate_structure(contract, course_dir=course_dir, manifest=manifest),
        "priorities": lambda: gate_priorities(contract),
        "exam_signals": lambda: gate_exam_signals(contract),
        "diagrams": lambda: gate_diagrams(contract, view=view, html=html),
        "method_cards": lambda: gate_method_cards(contract, course_dir=course_dir),
    }
    gates = [rows[name]() for name in GATES]
    if unit0_path is not None or "unit0" in contract:
        fixes = gate_pedagogy(contract, unit0_path=unit0_path)
        gates.append(result("pedagogy", FAIL if fixes else PASS,
                            f"{len(fixes)} Unit 0 findings" if fixes else "Unit 0 pedagogy checks passed",
                            fixes=fixes))
    failed = [g["gate"] for g in gates if g["status"] == FAIL]
    unavailable = [g["gate"] for g in gates if g["status"] == NOT_AVAILABLE]
    verdict = "GATES FAILED" if failed else "GATES INCOMPLETE" if unavailable else "GATES OK"
    return {"verdict": verdict, "ok": not failed and not unavailable, "failed": failed,
            "not_available": unavailable, "gates": gates}


def gate_lines(report: dict) -> list[str]:
    """One printable line per gate, then the verdict."""
    lines = []
    for g in report["gates"]:
        lines.append(f"GATE {g['gate']}: {g['status']} - {g['reason']}")
        lines.extend(f"  {fix}" for fix in g["details"].get("fixes", ()))
    return lines + [report["verdict"] + (f" (failed: {', '.join(report['failed'])})" if report["failed"] else "")
                    + (f" (not available: {', '.join(report['not_available'])})" if report["not_available"] else "")]
