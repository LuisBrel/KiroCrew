"""`aion course quality <slug>`: the course-factory scorecard (the six gates + the rubric), with fixes.

Physics Kinematics (procedural physics: a subject no fixture covered) goes through the factory end to
end -- intake -> model brief -> wait for the model (exit 3) -> the fixture contract stands in for the
model step -> validate -> build -> gates -- and then gets a green scorecard.  A deliberately weak
copy of the same contract (a unit without a diagram, plain-text math, no glossary and a point the
built guide does not show) fails, and every miss prints its named fix.  Everything runs in a
temporary ``UNIVERSITY_ROOT``; no real course under ``input/`` is read or written.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FIXTURE = ROOT / "tests" / "fixtures" / "course_factory" / "physics_kinematics"
SLUG = "physics_kinematics"
RULEBOOK = ROOT.parent / "skills" / "course-factory" / "references" / "quality-rulebook.md"
GATES = ("coverage", "structure", "priorities", "exam_signals", "diagrams", "method_cards")
RUBRIC = ("validation", "key_points", "glossary", "math_delimited", "teaching_depth", "python_checks",
          "renderer_sync")
ROW = re.compile(r"^QUALITY (\w+): (pass|fail|not-available) - (.*)$")


def has_matplotlib() -> bool:
    return importlib.util.find_spec("matplotlib") is not None


def materialize(root: Path) -> Path:
    course = root / "input" / SLUG
    shutil.copytree(FIXTURE / "course", course)
    return course


def model_step(course: Path, contract: dict | None = None) -> None:
    """Stand-in for the model: the fixture contract (or a given one) and its method-card overlay."""
    shutil.copyfile(FIXTURE / "method_cards.json", course / "method_cards.json")
    if contract is None:
        shutil.copyfile(FIXTURE / "study_package.json", course / "study_package.json")
    else:
        (course / "study_package.json").write_text(json.dumps(contract, ensure_ascii=False, indent=1) + "\n",
                                                    encoding="utf-8", newline="\n")


def aion(root: Path, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "UNIVERSITY_ROOT": str(root), "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([sys.executable, "-B", str(ROOT / "aion.py"), "course", *args], cwd=ROOT, env=env,
                          capture_output=True, text=True, encoding="utf-8", timeout=600)


def rows(stdout: str) -> dict:
    found = {}
    for line in stdout.splitlines():
        m = ROW.match(line)
        if m:
            found[m.group(1)] = (m.group(2), m.group(3))
    return found


def contract() -> dict:
    return json.loads((FIXTURE / "study_package.json").read_text(encoding="utf-8"))


def build_good_course(root: Path) -> Path:
    course = materialize(root)
    model_step(course)
    run = aion(root, "factory", SLUG)
    assert run.returncode == 0, run.stdout + run.stderr
    return course


# ------------------------------------------------------------------ end to end
def test_physics_course_through_the_factory_gets_a_green_scorecard(tmp_path):
    course = materialize(tmp_path)
    factory = tmp_path / "output" / SLUG / "assets" / "factory"

    first = aion(tmp_path, "factory", SLUG)
    assert first.returncode == 3, first.stdout + first.stderr
    assert "INTAKE 4 sources: 4 extracted, 0 partial" in first.stdout, first.stdout
    assert "WAITING FOR MODEL" in first.stdout and "Traceback" not in first.stdout + first.stderr
    brief = json.loads((factory / "model-brief.json").read_text(encoding="utf-8"))
    assert brief["course_type"] == "procedural"
    assert [r["number"] for r in brief["official_structure"]] == ["1.1", "2.1"]
    rules = "\n".join(brief["requirements"])
    assert "skills/course-factory/references/quality-rulebook.md" in rules
    assert "skills/course-factory/references/playbook-math-statistics.md" in rules
    assert f"python aion.py course quality {SLUG}" in (factory / "model-brief.md").read_text(encoding="utf-8")

    model_step(course)
    second = aion(tmp_path, "factory", SLUG, "--from-stage", "validate")
    assert second.returncode == 0, second.stdout + second.stderr
    assert "GATES OK" in second.stdout

    quality = aion(tmp_path, "quality", SLUG)
    out = quality.stdout + quality.stderr
    assert "Traceback" not in out, out
    found = rows(quality.stdout)
    assert list(found) == list(GATES + RUBRIC), out
    # Round 2 (G5): matplotlib is imported only to draw, so validation runs in full with or without it.
    assert {k: v[0] for k, v in found.items()} == {name: "pass" for name in GATES + RUBRIC}, out
    assert quality.returncode == 0, out
    last = quality.stdout.strip().splitlines()[-1]
    assert last.startswith("QUALITY OK"), last
    assert found["coverage"][1].startswith("COVERAGE OK") and " missing=0 " in found["coverage"][1]
    assert "verified=" in found["python_checks"][1]
    report = json.loads((factory / "quality.json").read_text(encoding="utf-8"))
    assert report["ok"] is True and [r["name"] for r in report["rows"]] == list(GATES + RUBRIC)


def weaken(good: dict) -> dict:
    """The weak contract: unit 2 loses its diagram, a key point loses its $..$, the glossary is gone,
    and a key point is added that the built guide never shows (a dropped point)."""
    weak = json.loads(json.dumps(good))
    unit2 = weak["units"][1]
    unit2.pop("visuals", None)
    for section in unit2["sections"]:
        section.pop("visuals", None)
    points = weak["units"][0]["sections"][0]["key_points"]
    points[0] = points[0].replace("$", "")
    points.append("A point that the built guide does not show.")
    weak["glossary"] = []
    return weak


def test_weak_contract_fails_with_a_named_fix_for_each_miss(tmp_path):
    course = build_good_course(tmp_path)
    weak = weaken(contract())
    dropped = len(weak["units"][0]["sections"][0]["key_points"]) - 1
    model_step(course, weak)                     # the model rewrote the contract after the build

    quality = aion(tmp_path, "quality", SLUG)
    out = quality.stdout + quality.stderr
    assert quality.returncode == 1 and "Traceback" not in out, out
    found = rows(quality.stdout)
    for name in ("coverage", "diagrams", "glossary", "math_delimited", "validation"):
        assert found[name][0] == "fail", (name, out)
    for name in ("structure", "priorities", "exam_signals", "method_cards", "python_checks"):
        assert found[name][0] == "pass", (name, out)
    fixes = [line.strip()[4:] for line in quality.stdout.splitlines() if line.strip().startswith("FIX ")]
    assert "unit 2: no diagram -> add a visual to units[1].visuals, see references/quality-rulebook.md#diagrams" in fixes, out
    assert any(f.startswith("units[0].sections[0].key_points[0]: plain-text math ")
               and "-> write the whole expression inside $..$" in f
               and f.endswith("see references/quality-rulebook.md#math") for f in fixes), out
    assert any(f.startswith("glossary is empty -> add glossary[]") and f.endswith("#glossary") for f in fixes), out
    assert any(f.startswith(f"units[0].sections[0].key_points[{dropped}] is not in Study_Guide.html ->")
               and f.endswith("see references/quality-rulebook.md#coverage") for f in fixes), out
    assert quality.stdout.strip().splitlines()[-1].startswith("QUALITY FAILED (failed: coverage, diagrams")


def test_publish_requires_the_full_quality_scorecard(tmp_path, monkeypatch):
    from tools.course_factory import pipeline, quality

    course = materialize(tmp_path)
    model_step(course)
    run = pipeline.Run(SLUG, tmp_path / "output" / SLUG, course / "study_package.json")
    run.factory.mkdir(parents=True, exist_ok=True)
    report = {
        "verdict": "QUALITY FAILED", "ok": False, "score": "12/13",
        "failed": ["glossary"], "not_available": [], "rows": [],
        "gates": list(GATES), "rubric": list(RUBRIC),
    }
    monkeypatch.setattr(quality, "scorecard", lambda *args, **kwargs: report)
    monkeypatch.setattr(quality, "scorecard_lines", lambda value, slug="": [value["verdict"]])
    assert pipeline.publish_quality(run) == pipeline.FAILED
    status = json.loads((run.factory / "status.json").read_text(encoding="utf-8"))
    assert status["stages"]["quality"]["status"] == "fail"


def test_quality_without_a_contract_waits_for_the_model(tmp_path):
    materialize(tmp_path)
    run = aion(tmp_path, "quality", SLUG)
    assert run.returncode == 3 and "model step has not run" in run.stdout + run.stderr


# ------------------------------------------------------------------ unit level
def test_fix_paths_name_the_contract_field():
    from tools.course_factory import quality

    assert quality.path_of("/units/2/sections/0/key_points/1") == "units[2].sections[0].key_points[1]"
    assert quality.path_of("/glossary/3/definition") == "glossary[3].definition"
    assert quality.path_of("/how_to_use") == "how_to_use"


def test_math_rubric_reads_prose_with_the_shared_detector(monkeypatch):
    from tools.course_factory import quality
    from tools.guide_html import mathdetect

    good = contract()
    assert quality.rubric_math(good)["status"] == "pass"
    bad = json.loads(json.dumps(good))
    bad["units"][0]["sections"][0]["summary"] += " In short, v = d / t."
    row = quality.rubric_math(bad)
    assert row["status"] == "fail"
    assert any(f.startswith("units[0].sections[0].summary: plain-text math 'v = ") for f in row["fixes"]), row
    calls = []
    real = mathdetect.auto_math_segments
    monkeypatch.setattr(quality, "auto_math_segments", lambda *a, **k: calls.append(1) or real(*a, **k))
    quality.rubric_math(good)
    assert calls, "the math rubric must use tools/guide_html/mathdetect.auto_math_segments"


def test_math_rubric_leaves_typed_math_and_code_alone():
    from tools.course_factory import quality

    good = json.loads(json.dumps(contract()))
    section = good["units"][0]["sections"][0]
    section["formulas"][0]["expression"] = "v = \\frac{\\Delta x}{\\Delta t}"     # math by type
    section["worked_examples"][0]["steps"][0]["format"] = "math"
    section["worked_examples"][0]["steps"][0]["work"] = "v = 100 / 20 = 5"
    assert quality.rubric_math(good)["status"] == "pass"


def test_math_rubric_does_not_combine_prose_across_literal_code():
    from tools.course_factory import quality
    from tools.guide_html.learner_view import learner_view
    from tools.guide_html.render import render_guide

    good = contract()
    good["units"][0]["sections"][0]["worked_examples"][0]["answer"] = (
        "Choose the matching options (`alpha`/`beta`) and inspect `x == 12`."
    )
    assert quality.rubric_math(good)["status"] == "pass"
    report = quality.rubric_math(good, html=render_guide(learner_view(good)))
    assert report["status"] == "pass", report


def test_scorecard_reuses_the_gate_and_validator_code(monkeypatch, tmp_path):
    from tools.course_factory import gates, quality, validation

    seen = []

    def fake_gates(*args, **kwargs):
        seen.append("gates")
        return {"verdict": "GATES OK", "ok": True, "failed": [], "not_available": [],
                "gates": [gates.result(g, gates.PASS, "stub") for g in GATES]}

    def fake_validate(*args, **kwargs):
        seen.append("validate")
        return {"valid": True, "mode": "full", "errors": [], "warnings": [], "not_checked": [], "reason": "stub"}

    monkeypatch.setattr(gates, "run_gates", fake_gates)
    monkeypatch.setattr(validation, "validate_contract", fake_validate)
    report = quality.scorecard(contract(), slug=SLUG, course_dir=FIXTURE / "course", output_dir=tmp_path,
                               manifest=None, run_checks=False)
    assert seen == ["gates", "validate"]
    assert [r["name"] for r in report["rows"]][:6] == list(GATES)


def test_every_fix_anchor_is_a_heading_in_the_rulebook():
    from tools.course_factory import quality

    text = RULEBOOK.read_text(encoding="utf-8")
    anchors = {re.sub(r"[^a-z0-9 -]", "", h.strip().lower()).replace(" ", "-")
               for h in re.findall(r"^#{2,3} (.+)$", text, re.M)}
    missing = sorted(set(quality.ANCHORS.values()) - anchors)
    assert missing == [], missing
    assert set(quality.ANCHORS) == set(GATES + RUBRIC)


def test_quality_is_a_course_command_of_aion(tmp_path):
    (tmp_path / "input").mkdir()
    run = aion(tmp_path, "quality", "no_such_course")
    assert run.returncode == 2, run.stdout + run.stderr
    assert "invalid choice" not in run.stderr and "Course not found: no_such_course" in run.stderr
