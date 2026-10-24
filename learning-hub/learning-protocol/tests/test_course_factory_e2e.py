"""Course factory end to end on a synthetic course of a type no golden fixture covers.

Field Ecology Methods (hybrid; field-science methods) from sources in four formats - PDF, DOCX,
HTML and Markdown - through ``aion course factory``: intake -> model brief -> the factory waits
for the model (exit 3) -> the fixture contract stands in for the model step -> validate -> HTML
build -> every quality gate -> ``COVERAGE OK`` with ``missing=0``.  Everything runs in a temporary
``UNIVERSITY_ROOT``; no real course under ``input/`` is read or written.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "course_factory" / "field_ecology"
SLUG = "field_ecology_methods"
SOURCES = ["sources/Coursebook.pdf", "sources/Field_Notes.md", "sources/Lecture_Diversity.html",
           "sources/Practice_Exam_Questions.docx"]


def materialize(root: Path) -> Path:
    """Write the fixture course into ``<root>/input/<SLUG>``: text files copied, PDF and DOCX generated."""
    fitz = pytest.importorskip("fitz", reason="PyMuPDF writes the synthetic PDF source")
    docx = pytest.importorskip("docx", reason="python-docx writes the synthetic DOCX source")
    course = root / "input" / SLUG
    shutil.copytree(FIXTURE / "course", course)
    spec = json.loads((FIXTURE / "binary_sources.json").read_text(encoding="utf-8"))
    pdf = fitz.open()
    for text in spec["sources/Coursebook.pdf"]["pages"]:
        page = pdf.new_page()
        assert page.insert_textbox(fitz.Rect(50, 50, 545, 800), text, fontsize=9) >= 0, "text overflowed the page"
    pdf.save(str(course / "sources" / "Coursebook.pdf"))
    pdf.close()
    part = spec["sources/Practice_Exam_Questions.docx"]
    document = docx.Document()
    for paragraph in part["paragraphs"]:
        document.add_paragraph(paragraph)
    table = document.add_table(rows=0, cols=len(part["table"][0]))
    for row in part["table"]:
        for cell, value in zip(table.add_row().cells, row):
            cell.text = value
    document.save(str(course / "sources" / "Practice_Exam_Questions.docx"))
    return course


def model_step(course: Path) -> None:
    """Stand-in for the model: the fixture contract and its method-card overlay, written by hand."""
    for name in ("study_package.json", "method_cards.json"):
        shutil.copyfile(FIXTURE / name, course / name)


def aion(root: Path, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "UNIVERSITY_ROOT": str(root), "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([sys.executable, "-B", str(ROOT / "aion.py"), "course", *args], cwd=ROOT, env=env,
                          capture_output=True, text=True, encoding="utf-8", timeout=600)


def method_cards_available() -> bool:
    return (ROOT / "tools" / "method_cards").is_dir() or (ROOT / "tools" / "method_cards.py").is_file()


def stamp_method_cards(root: Path) -> None:
    """Run and record the fixture's Python checks, as the authoring workflow does before quality."""
    if not method_cards_available():
        return
    env = {**os.environ, "METHOD_CARDS_DIRS": str(root / "input"), "PYTHONDONTWRITEBYTECODE": "1"}
    run = subprocess.run(
        [sys.executable, "-B", "-m", "tools.method_cards", "build",
         str(root / "input" / SLUG / "study_package.json"), "--write"],
        cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=600,
    )
    assert run.returncode == 0, run.stdout + run.stderr


def test_new_course_from_four_formats_to_a_gated_guide(tmp_path):
    course = materialize(tmp_path)
    factory = tmp_path / "output" / SLUG / "assets" / "factory"

    first = aion(tmp_path, "factory", SLUG)
    assert first.returncode == 3, first.stdout + first.stderr
    assert "INTAKE 5 sources: 5 extracted, 0 partial" in first.stdout
    assert "WAITING FOR MODEL" in first.stdout and "Traceback" not in first.stdout + first.stderr
    manifest = json.loads((tmp_path / "output" / SLUG / "assets" / "intake" / "manifest.json").read_text(encoding="utf-8"))
    assert {s["path"]: s["type"] for s in manifest["sources"] if s["path"] in SOURCES} == {
        "sources/Coursebook.pdf": "pdf", "sources/Field_Notes.md": "md",
        "sources/Lecture_Diversity.html": "html", "sources/Practice_Exam_Questions.docx": "docx"}
    corpus = (tmp_path / "output" / SLUG / "assets" / "intake" / "corpus.md").read_text(encoding="utf-8")
    for evidence in ("N = M x C / R", "Species 4 | 25 | 5", "2 calculation tasks", "D = 8 plants per m2"):
        assert evidence in corpus, evidence
    assert "SCRIPT TEXT MUST NOT BE INGESTED" not in corpus and "must not be ingested" not in corpus
    brief = json.loads((factory / "model-brief.json").read_text(encoding="utf-8"))
    assert [r["number"] for r in brief["official_structure"]] == ["1.1", "1.2", "2.1", "2.2"]
    assert sorted(brief["read_sources"]) == sorted(SOURCES) and brief["unresolved_sources"] == []
    assert brief["course_type"] == "hybrid" and any(r.startswith("hybrid:") for r in brief["requirements"])
    assert not (course / "study_package.json").exists()   # the factory never writes the contract

    model_step(course)
    second = aion(tmp_path, "factory", SLUG, "--from-stage", "validate")
    out = second.stdout + second.stderr
    assert "Traceback" not in out, out
    assert "COVERAGE OK" in second.stdout and " missing=0 " in second.stdout, out
    validation = json.loads((factory / "validation.json").read_text(encoding="utf-8"))
    assert validation["valid"] is True and validation["mode"] in {"full", "partial"}, validation.get("errors")
    gates = json.loads((factory / "gates.json").read_text(encoding="utf-8"))
    status = {g["gate"]: g["status"] for g in gates["gates"]}
    expected_cards = "pass" if method_cards_available() else "not-available"
    assert status == {"coverage": "pass", "structure": "pass", "priorities": "pass", "exam_signals": "pass",
                      "diagrams": "pass", "method_cards": expected_cards}, gates
    assert second.returncode == (0 if expected_cards == "pass" else 4), out
    assert gates["gates"][0]["reason"].startswith("COVERAGE OK atoms=") and " missing=0 " in gates["gates"][0]["reason"]
    html = (tmp_path / "output" / SLUG / "Study_Guide.html").read_text(encoding="utf-8")
    assert html.count("<svg") >= 4 and "Lincoln-Petersen" in html
    status_file = json.loads((factory / "status.json").read_text(encoding="utf-8"))
    assert [s for s in ("intake", "brief", "validate", "build", "gates") if s in status_file["stages"]] == \
        ["intake", "brief", "validate", "build", "gates"]


def test_publish_happens_only_after_every_gate_passes(tmp_path):
    course = materialize(tmp_path)
    assert aion(tmp_path, "factory", SLUG, "--to-stage", "brief").returncode == 0
    model_step(course)
    stamp_method_cards(tmp_path)
    data = tmp_path / "app-data"
    run = aion(tmp_path, "factory", SLUG, "--from-stage", "validate", "--publish", "--data-root", str(data))
    published = data / "guides" / SLUG / "Study_Guide.html"
    if method_cards_available():
        assert run.returncode == 0 and published.is_file(), run.stdout + run.stderr
    else:
        assert run.returncode == 4 and "Not published" in run.stdout and not published.exists(), run.stdout


def test_gates_command_on_the_built_course(tmp_path):
    course = materialize(tmp_path)
    model_step(course)
    assert aion(tmp_path, "factory", SLUG).returncode in (0, 4)
    run = aion(tmp_path, "gates", SLUG)
    assert run.returncode in (0, 4), run.stdout + run.stderr
    lines = [line for line in run.stdout.splitlines() if line.startswith("GATE ")]
    assert [line.split(":")[0] for line in lines] == [f"GATE {g}" for g in (
        "coverage", "structure", "priorities", "exam_signals", "diagrams", "method_cards")]
    assert run.stdout.strip().splitlines()[-1].startswith(("GATES OK", "GATES INCOMPLETE"))
