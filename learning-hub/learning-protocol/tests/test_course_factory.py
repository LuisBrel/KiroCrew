"""Course factory units: HTML intake, missing-library messages, the model brief, validation,
each quality gate's pass and fail, CLI routing and the bootstrap options.

The synthetic Field Ecology course (tests/fixtures/course_factory) is materialized into tmp_path;
no real course is read or written (only ``math_analysis``'s folder is checked to exist, for routing).
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import coursepack_cli  # noqa: E402
from aion_forge import cli as aion_cli  # noqa: E402
from tools import course_intake  # noqa: E402
from tools.course_factory import GATES, brief, gates, pipeline, validation  # noqa: E402

_spec = importlib.util.spec_from_file_location("course_factory_e2e_helpers", ROOT / "tests" / "test_course_factory_e2e.py")
e2e = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e2e)
CONTRACT = json.loads((e2e.FIXTURE / "study_package.json").read_text(encoding="utf-8"))


@pytest.fixture
def built(tmp_path, monkeypatch):
    """The synthetic course with intake done and the guide built, all in tmp_path."""
    from tools.build_docs import build_html_guide

    course = e2e.materialize(tmp_path)
    e2e.model_step(course)
    monkeypatch.setattr(course_intake, "get_course_path", lambda slug: str(course))
    manifest = course_intake.build_intake(e2e.SLUG, tmp_path / "intake")
    out = tmp_path / "out"
    assert build_html_guide(copy.deepcopy(CONTRACT), out)["ok"] is True
    return types.SimpleNamespace(course=course, manifest=manifest, out=out,
                                 html=(out / "Study_Guide.html").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- intake
def test_html_source_is_read_with_stdlib_only(tmp_path):
    page = tmp_path / "lecture.html"
    page.write_text("<html><head><title>T  one</title><style>.x{}</style><script>SECRET()</script></head>"
                    "<body><h2>Rates</h2><p>Speed is\n distance over time.</p><ul><li>first</li><li>second</li></ul>"
                    "<table><tr><th>a</th><th>b</th></tr><tr><td>1</td><td>2</td></tr></table>"
                    "<svg><text>DRAWN</text></svg><!-- hidden --><pre>x = 1\n  y = 2</pre></body></html>",
                    encoding="utf-8")
    text, extra = course_intake._extract_html(page)
    assert text.splitlines()[:6] == ["[Title] T one", "## Rates", "Speed is distance over time.", "- first",
                                     "- second", "a | b"]
    assert "1 | 2" in text and "x = 1\n  y = 2" in text
    for hidden in ("SECRET", ".x{}", "DRAWN", "hidden"):
        assert hidden not in text
    assert extra == {"extractor": "html.parser", "html_title": "T one", "headings": 1, "tables": 1}


def _course(tmp_path, monkeypatch, files):
    course = tmp_path / "course"
    for name, data in files.items():
        (course / name).parent.mkdir(parents=True, exist_ok=True)
        (course / name).write_bytes(data)
    monkeypatch.setattr(course_intake, "get_course_path", lambda slug: str(course))
    return course


def test_intake_reads_html_and_skips_the_method_card_overlay(tmp_path, monkeypatch):
    _course(tmp_path, monkeypatch, {"notes.htm": b"<p>Plain lecture text.</p>", "method_cards.json": b"{}"})
    manifest = course_intake.build_intake("demo", tmp_path / "out")
    assert [(s["path"], s["type"], s["status"]) for s in manifest["sources"]] == [("notes.htm", "htm", "extracted")]
    assert "Plain lecture text." in (tmp_path / "out" / "corpus.md").read_text(encoding="utf-8")
    assert manifest["summary"]["missing_dependencies"] == 0 and manifest["missing_libraries"] == {}


@pytest.mark.parametrize("name,blocked,library", [
    ("deck.pptx", ("pptx",), "python-pptx"),
    ("notes.docx", ("docx",), "python-docx"),
    ("book.pdf", ("fitz", "pypdf"), "PyMuPDF or pypdf"),
])
def test_a_missing_library_is_named_never_installed_and_never_a_traceback(tmp_path, monkeypatch, capsys,
                                                                          name, blocked, library):
    _course(tmp_path, monkeypatch, {name: b"not read", "ok.md": b"read me"})
    for module in blocked:
        monkeypatch.setitem(sys.modules, module, None)          # import now raises ModuleNotFoundError
    manifest = course_intake.build_intake("demo", tmp_path / "out")
    entry = next(s for s in manifest["sources"] if s["path"] == name)
    ext = Path(name).suffix
    assert entry["status"] == "missing_dependency" and entry["missing_library"] == library
    assert entry["note"] == (f"Not read: {ext} sources need the Python library {library}, "
                             "which is not importable here. Nothing was installed.")
    assert manifest["summary"]["missing_dependencies"] == 1 and manifest["summary"]["errors"] == 0
    assert manifest["missing_libraries"] == {library: [ext]}
    monkeypatch.setattr(sys, "argv", ["course_intake.py", "demo", "--output-dir", str(tmp_path / "out2")])
    assert course_intake.main() == 1
    printed = capsys.readouterr()
    assert f"Missing library: {library} (needed for {ext}; 1 source(s) not read). Nothing was installed." in printed.out
    assert "Traceback" not in printed.out + printed.err


def test_an_unrelated_missing_module_stays_a_named_error(tmp_path, monkeypatch):
    _course(tmp_path, monkeypatch, {"deck.pptx": b"x"})

    def broken(path):
        raise ModuleNotFoundError("No module named 'lxml'", name="lxml")
    monkeypatch.setattr(course_intake, "_extract_pptx", broken)
    manifest = course_intake.build_intake("demo", tmp_path / "out")
    assert manifest["sources"][0]["status"] == "error" and "lxml" in manifest["sources"][0]["error"]


# ---------------------------------------------------------------- brief and validation
def test_brief_names_structure_sources_and_unread_sources(tmp_path):
    course = e2e.materialize(tmp_path)
    manifest = {"sources": [
        {"path": "COURSE_PROJECT.md", "role": "course_config", "status": "extracted"},
        {"path": "sources/Coursebook.pdf", "role": "coursebook", "status": "extracted"},
        {"path": "sources/deck.pptx", "role": "slides", "status": "missing_dependency",
         "note": "Not read: .pptx sources need the Python library python-pptx"}],
        "missing_libraries": {"python-pptx": [".pptx"]}}
    data = brief.brief_data(e2e.SLUG, course, manifest)
    assert [r["title"] for r in data["official_structure"]] == [
        "Quadrat Sampling", "Mark and Recapture", "Species Richness and Evenness", "Simpson's Diversity Index"]
    assert data["read_sources"] == ["sources/Coursebook.pdf"]
    assert data["unresolved_sources"] == [{"path": "sources/deck.pptx", "status": "missing_dependency",
                                           "why": "Not read: .pptx sources need the Python library python-pptx"}]
    assert data["requirements"][-1].startswith("hybrid:") and "{" not in data["requirements"][0]
    text = brief.render_brief(data)
    assert "## Sources NOT read" in text and "sources/deck.pptx" in text and "never writes course content" in text


def test_validation_runs_partial_and_says_so_when_a_visual_library_is_missing(tmp_path, monkeypatch):
    # matplotlib is imported only to draw; numpy is still needed to import the visual checks.
    course = e2e.materialize(tmp_path)
    monkeypatch.setitem(sys.modules, "numpy", None)
    for name in ("tools.visual_content_checks", "tools.concept_illustrations", "tools.visual_assets"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    report = validation.validate_contract(copy.deepcopy(CONTRACT), course_dir=course)
    assert report["valid"] is True and report["mode"] == "partial", report["errors"]
    assert report["not_checked"] == ["visual_content_checks"] and "NOT CHECKED" in report["reason"]
    assert "tools.visual_content_checks" not in sys.modules      # the stub lived for that one call only
    assert validation.validation_line(report).startswith("VALIDATION VALID mode=partial errors=0")



# ---------------------------------------------------------------- gates
def test_every_gate_passes_on_the_synthetic_course(built):
    report = gates.run_gates(copy.deepcopy(CONTRACT), course_dir=built.course, output_dir=built.out,
                             manifest=built.manifest)
    assert [g["gate"] for g in report["gates"]] == list(GATES)
    assert {g["gate"]: g["status"] for g in report["gates"]} == dict.fromkeys(GATES, "pass"), report
    assert report["verdict"] == "GATES OK" and report["ok"] is True
    assert gates.gate_lines(report)[-1] == "GATES OK"


def test_coverage_gate_fails_without_a_guide_or_with_text_missing(built):
    assert gates.gate_coverage(CONTRACT, None)["status"] == "fail"
    cut = built.html.replace("Lincoln-Petersen estimate", "", 1)
    row = gates.gate_coverage(CONTRACT, cut)
    assert row["status"] == "fail" and row["reason"].startswith("COVERAGE FAILED")


def test_structure_gate_names_each_problem(built):
    ok = gates.gate_structure(CONTRACT, course_dir=built.course, manifest=built.manifest)
    assert ok["status"] == "pass", ok["reason"]
    broken = copy.deepcopy(CONTRACT)
    del broken["units"][1]["sections"][1]
    broken["units"][0]["sections"][0]["source_refs"].append({"file": "sources/missing.pdf", "pages": "1"})
    row = gates.gate_structure(broken, course_dir=built.course, manifest=built.manifest)
    assert row["status"] == "fail"
    assert "missing official sections 2.2 Simpson's Diversity Index" in row["details"]["problems"]
    assert "section 1.1 cites 'sources/missing.pdf', which intake did not read" in row["details"]["problems"]
    assert gates.gate_structure(CONTRACT, course_dir=built.course, manifest=None)["status"] == "fail"
    project = built.course / "COURSE_PROJECT.md"
    project.write_text(project.read_text(encoding="utf-8").replace("1.1 Quadrat Sampling", "1.1 Official Section Title"),
                       encoding="utf-8")
    placeholder = gates.gate_structure(CONTRACT, course_dir=built.course, manifest=built.manifest)
    assert placeholder["status"] == "fail" and "bootstrap placeholder" in placeholder["reason"]


def test_priorities_gate(tmp_path):
    assert gates.gate_priorities(CONTRACT)["status"] == "pass"
    none = copy.deepcopy(CONTRACT)
    for unit in none["units"]:
        unit.pop("exam_priority")
        for section in unit["sections"]:
            section.pop("priority")
    assert gates.gate_priorities(none)["reason"].startswith("no unit or section carries a priority")
    same = copy.deepcopy(CONTRACT)
    for unit in same["units"]:
        for section in unit["sections"]:
            section["priority"] = "HIGH"
    assert "do not say what to focus on first" in gates.gate_priorities(same)["reason"]
    odd = copy.deepcopy(CONTRACT)
    odd["units"][0]["exam_priority"] = "CRITICAL"
    odd["units"][0].pop("priority_rationale")
    reason = gates.gate_priorities(odd)["reason"]
    assert "'CRITICAL' is not HIGH, MEDIUM or LOW" in reason and "without priority_rationale" in reason


def test_exam_signals_gate():
    assert gates.gate_exam_signals(CONTRACT)["status"] == "pass"
    quiet = copy.deepcopy(CONTRACT)
    quiet["assessment"]["signals"] = []
    assert gates.gate_exam_signals(quiet)["reason"].startswith("assessment.signals is empty")
    none = copy.deepcopy(quiet)
    none["meta"]["assessment_type"] = "no formal assessment"
    assert gates.gate_exam_signals(none)["status"] == "pass"
    assert gates.gate_exam_signals({"meta": {}})["status"] == "fail"


def test_diagrams_gate_fails_on_an_undrawable_diagram_or_a_bare_unit(built):
    assert gates.gate_diagrams(CONTRACT, html=built.html)["status"] == "pass"
    bad = copy.deepcopy(CONTRACT)
    bad["units"][0]["sections"][0]["visuals"][0]["kind"] = "image_asset"
    assert "diagram does not draw: FEM-1.1-FLOW (image_asset)" in gates.gate_diagrams(bad)["reason"]
    bare = copy.deepcopy(CONTRACT)
    for section in bare["units"][1]["sections"]:
        section.pop("visuals")
    assert "no drawn diagram in unit 2" in gates.gate_diagrams(bare)["reason"]
    assert gates.gate_diagrams(CONTRACT, html="<html></html>")["status"] == "fail"


def test_method_card_gate_is_not_available_never_pass_without_the_module(monkeypatch, built):
    monkeypatch.setitem(sys.modules, "tools.method_cards", None)
    row = gates.gate_method_cards(CONTRACT, course_dir=built.course)
    assert row["status"] == "not-available" and "not built yet" in row["reason"]
    report = gates.run_gates(copy.deepcopy(CONTRACT), course_dir=built.course, output_dir=built.out,
                             manifest=built.manifest)
    assert report["verdict"] == "GATES INCOMPLETE" and report["ok"] is False and report["not_available"] == ["method_cards"]


@pytest.mark.parametrize("answer,status,needle", [
    ({"found": 2, "carded": 2, "missing": [], "overlay": "x.json"}, "pass", "found=2 carded=2 missing=0"),
    ({"found": 2, "carded": 1, "missing": ["S#formula:F"], "overlay": "x.json"}, "fail", "S#formula:F"),
    ({"found": 2, "carded": 2, "missing": [], "overlay": None}, "fail", "no method-card overlay"),
    ({"found": 1, "carded": 1, "missing": [], "overlay": "x", "stale_covers": ["Old#procedure"]}, "fail", "Old#procedure"),
    ({"found": "2"}, "fail", "returned no {found:int"),
])
def test_method_card_gate_reads_check_coverage(monkeypatch, answer, status, needle):
    fake = types.ModuleType("tools.method_cards")
    fake.check_coverage = lambda contract, cards=None: answer
    monkeypatch.setitem(sys.modules, "tools.method_cards", fake)
    row = gates.gate_method_cards(CONTRACT)
    assert row["status"] == status and needle in row["reason"]


def test_method_card_gate_uses_the_courses_own_overlay(built):
    pytest.importorskip("tools.method_cards", reason="G2's method cards are not built on this checkout")
    row = gates.gate_method_cards(CONTRACT, course_dir=built.course)
    assert row["status"] == "pass" and row["reason"].startswith("found=3 carded=3 missing=0"), row
    assert row["details"]["overlay"].endswith("method_cards.json")


# ---------------------------------------------------------------- CLI routing and bootstrap
def _routed(monkeypatch, argv):
    calls = []
    monkeypatch.setattr(coursepack_cli, "_run", lambda script, *args: calls.append((script, *args)) or 0)
    return coursepack_cli.run_command(coursepack_cli.parser().parse_args(argv)), calls


def test_factory_and_gates_route_to_the_pipeline(monkeypatch, tmp_path):
    assert _routed(monkeypatch, ["factory", "math_analysis"]) == (0, [(
        "course_factory/pipeline.py", "factory", "math_analysis", "--from-stage", "intake", "--to-stage", "gates")])
    assert _routed(monkeypatch, ["factory", "math_analysis", "--from-stage", "validate", "--publish",
                                 "--data-root", str(tmp_path)]) == (0, [(
        "course_factory/pipeline.py", "factory", "math_analysis", "--from-stage", "validate", "--to-stage", "gates",
        "--publish", "--data-root", str(tmp_path))])
    assert _routed(monkeypatch, ["gates", "math_analysis", "--output-dir", str(tmp_path)]) == (0, [(
        "course_factory/pipeline.py", "gates", "math_analysis", "--output-dir", str(tmp_path))])
    forwarded = aion_cli.build_parser().parse_known_args(["course", "factory", "x", "--to-stage", "brief"])
    assert forwarded[0].course_command == "factory" and forwarded[1] == ["--to-stage", "brief"]


def test_pipeline_refuses_publish_before_the_gates_and_unknown_courses(tmp_path, capsys):
    assert pipeline.main(["factory", "math_analysis", "--to-stage", "brief", "--publish"]) == 2
    assert pipeline.main(["factory", "no_such_course_xyz"]) == 2
    assert "Course not found" in capsys.readouterr().err


def test_bootstrap_defaults_are_unchanged_and_new_options_apply():
    from tools.bootstrap_course import render_course_project

    default = render_course_project("Stats", "S1", "procedural", "de")
    assert "- **Institution:** IU International University of Applied Sciences\n" in default
    assert "- **Assessment Type:** exam\n" in default
    custom = render_course_project("Herbs", "", "conceptual", "en", institution="none (self-study)",
                                   assessment_type="no formal assessment")
    assert "- **Institution:** none (self-study)\n" in custom and "- **Assessment Type:** no formal assessment\n" in custom
