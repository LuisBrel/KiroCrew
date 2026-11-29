"""HTML is the default learner guide: CLI routing, gated build, levels, publish (F5), batch rebuild."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "fixtures" / "golden"
#: A complete course (the course-factory physics fixture): its contract passes full validation.
PHYSICS = ROOT / "tests" / "fixtures" / "course_factory" / "physics_kinematics"
PORTABLE = ROOT.parent / "skills" / "study-pack"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import coursepack_cli  # noqa: E402
from tools import build_docs, gen_utils, guide_coverage  # noqa: E402
from tools import rebuild_unified_guides as batch  # noqa: E402
from tools.guide_html.render import render_section  # noqa: E402


def _fixture(name):
    return json.loads((GOLDEN / name / "study_package.json").read_text(encoding="utf-8"))


def _routed(monkeypatch, argv):
    calls = []
    monkeypatch.setattr(coursepack_cli, "_run", lambda script, *args: calls.append((script, *args)) or 0)
    code = coursepack_cli.run_command(coursepack_cli.parser().parse_args(argv))
    return code, calls


def test_aion_build_defaults_to_html_and_docx_is_the_export(monkeypatch, tmp_path):
    assert _routed(monkeypatch, ["build", "math_analysis"]) == (
        0, [("build_docs.py", "math_analysis", "--format", "html")])
    assert _routed(monkeypatch, ["build", "math_analysis", "--format", "docx"]) == (
        0, [("build_docs.py", "math_analysis", "--format", "docx")])
    assert _routed(monkeypatch, ["build", "math_analysis", "study_guide", "workbook"]) == (
        0, [("build_docs.py", "math_analysis", "study_guide", "workbook", "--format", "docx")])
    assert _routed(monkeypatch, ["build", "math_analysis", "--publish", "--data-root", str(tmp_path)]) == (
        0, [("build_docs.py", "math_analysis", "--format", "html", "--publish", "--data-root", str(tmp_path))])
    assert _routed(monkeypatch, ["build", "math_analysis", "--format", "docx", "--publish"]) == (2, [])
    with pytest.raises(SystemExit):
        _routed(monkeypatch, ["build", "math_analysis", "--format", "html", "study_guide"])


def test_html_build_cli_writes_a_gated_guide_and_no_docx(tmp_path):
    # The build validates the contract against its course (COURSE_PROJECT.md, sources) wherever the
    # validator can run, so it needs a whole course: the golden procedural-math fixture is an excerpt of
    # math_analysis and is not a valid math_analysis contract. The physics course is copied into a
    # temporary UNIVERSITY_ROOT; no real course is read or written.
    root = tmp_path / "university"
    shutil.copytree(PHYSICS / "course", root / "input" / "physics_kinematics")
    out = tmp_path / "out"
    run = subprocess.run([sys.executable, "-B", str(ROOT / "tools" / "build_docs.py"), "physics_kinematics",
                          "--format", "html", "--content", str(PHYSICS / "study_package.json"),
                          "--output-dir", str(out)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                         timeout=300, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
                                           "UNIVERSITY_ROOT": str(root)})
    assert run.returncode == 0, run.stdout + run.stderr
    assert "COVERAGE OK" in run.stdout and "Build environment not qualified" not in run.stdout + run.stderr
    assert (out / "Study_Guide.html").is_file() and not (out / "Study_Guide.docx").exists()
    assert json.loads((out / "assets" / "coverage.json").read_text(encoding="utf-8"))["ok"] is True
    report = json.loads((out / "assets" / "html_build_report.json").read_text(encoding="utf-8"))
    assert report["ok"] is True and report["format"] == "html" and report["published"] is None
    # matplotlib is imported only to draw, so the validator runs in full with or without it.
    assert report["validation"] == {"valid": True, "not_run": None, "errors": 0}, report["validation"]
    view = json.loads((out / "assets" / "learner_view.json").read_text(encoding="utf-8"))
    assert view["units"] and "default-src 'none'" in (out / "Study_Guide.html").read_text(encoding="utf-8")


def test_failed_coverage_replaces_nothing(tmp_path, monkeypatch):
    real = guide_coverage.check
    monkeypatch.setattr(guide_coverage, "check", lambda *a, **k: {**real(*a, **k), "ok": False})
    (tmp_path / "Study_Guide.html").write_text("previous guide", encoding="utf-8")
    result = build_docs.build_html_guide(_fixture("procedural-math"), tmp_path)
    assert result["ok"] is False and result["files"] == [] and "COVERAGE FAILED" in result["coverage"]
    assert (tmp_path / "Study_Guide.html").read_text(encoding="utf-8") == "previous guide"
    assert not (tmp_path / "assets" / "learner_view.json").exists()
    assert json.loads((tmp_path / "assets" / "coverage.json").read_text(encoding="utf-8"))["ok"] is False
    with pytest.raises(SystemExit):
        build_docs.publish_html_guide(tmp_path, tmp_path / "data", "math-analysis")


def test_language_programme_gets_one_gated_file_per_level(tmp_path):
    result = build_docs.build_html_guide(_fixture("language-german"), tmp_path)
    assert result["ok"] is True and result["levels"]["ok"] is True
    names = [row["name"] for row in result["levels"]["files"]]
    assert names[0] == "index" and {"A1", "A2"} <= set(names)
    levels = tmp_path / "levels"
    for name in names:
        html = "index.html" if name == "index" else f"{name}.html"
        assert (levels / html).is_file()
        assert json.loads((levels / f"{name}.coverage.json").read_text(encoding="utf-8"))["ok"] is True
    manifest = json.loads((levels / "levels.json").read_text(encoding="utf-8"))
    assert all("/" not in row["html"] and "\\" not in row["html"] for row in manifest["files"])
    assert not (tmp_path / "levels.building").exists()



def test_publish_layout_is_f5_and_the_view_survives_json(tmp_path):
    package = _fixture("procedural-math")
    out, data = tmp_path / "out", tmp_path / "data"
    assert build_docs.build_html_guide(package, out)["ok"] is True
    target = build_docs.publish_html_guide(out, data, "math-analysis")
    assert target == data / "guides" / "math-analysis"
    assert sorted(p.name for p in target.iterdir()) == sorted(build_docs.PUBLISHED_FILES)
    from tools.guide_html.learner_view import learner_view
    view = learner_view(package)
    published = json.loads((target / "learner_view.json").read_text(encoding="utf-8"))
    sid = view["units"][0]["sections"][0]["id"]
    assert render_section(published, sid) == render_section(view, sid)
    (target / "stale.txt").write_text("old", encoding="utf-8")
    build_docs.publish_html_guide(out, data, "math-analysis")          # republish replaces the folder whole
    assert not (target / "stale.txt").exists()
    assert sorted(p.name for p in (data / "guides").iterdir()) == ["math-analysis"]
    for bad in ("../escape", "", "a/b"):
        with pytest.raises(ValueError):
            build_docs.publish_html_guide(out, data, bad)


def test_split_programme_publishes_its_level_files_beside_the_guide(tmp_path):
    out, data = tmp_path / "out", tmp_path / "data"
    assert build_docs.build_html_guide(_fixture("language-german"), out)["ok"] is True
    target = build_docs.publish_html_guide(out, data, "german")
    assert {"Study_Guide.html", "learner_view.json", "coverage.json", "index.html", "A1.html", "A2.html"} <= {
        p.name for p in target.iterdir()}


def test_app_course_ids_follow_the_catalog_and_programme_map():
    assert build_docs.app_course_id("math_analysis") == "math-analysis"
    assert build_docs.app_course_id("introduction_to_computer_vision") == "computer-vision"
    assert build_docs.app_course_id("german_a1_b2_researched") == "german"
    assert build_docs.app_course_id("python_zero_to_ml_ai") == "python"
    assert build_docs.app_course_id("cloud_computing") == "cloud-computing"  # course 9 since round 2
    assert build_docs.app_course_id("no_such_course") == "no_such_course"   # unregistered: the slug


def _batch(tmp_path, monkeypatch, argv, levels=()):
    root = tmp_path / "lp"
    (root / "input" / "course_a").mkdir(parents=True)
    (root / "input" / "course_a" / "study_package.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(batch, "ROOT", root)
    monkeypatch.setattr(gen_utils, "INPUT_DIR", root / "input")
    monkeypatch.setattr(gen_utils, "OUTPUT_DIR", root / "output")
    monkeypatch.setattr(gen_utils, "PROGRAMS_DIR", root / "knowledge/learning-hub/programs")
    monkeypatch.setattr(sys, "argv", ["rebuild_unified_guides.py", *argv])
    calls = []

    def run(command, **kwargs):
        calls.append([str(c) for c in command])
        if command[1].endswith("build_docs.py") and levels:
            folder = Path(command[command.index("--output-dir") + 1]) / "levels"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "levels.json").write_text(json.dumps({"files": [{"name": n} for n in levels]}),
                                                encoding="utf-8")
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(batch.subprocess, "run", run)
    return root, calls


def test_rebuild_html_builds_then_gates_every_course_and_level(tmp_path, monkeypatch):
    out = tmp_path / "out"
    root, calls = _batch(tmp_path, monkeypatch, ["--format", "html", "--all", "--out", str(out)],
                         levels=("index", "A1"))
    assert batch.main() == 0
    assert calls[0][1].endswith("build_docs.py") and calls[0][2:] == [
        "course_a", "--format", "html", "--output-dir", str(out.resolve() / "course_a")]
    gates = [c for c in calls if c[1].endswith("guide_coverage.py")]
    assert [Path(c[3]).name for c in gates] == ["Study_Guide.html", "index.html", "A1.html"]
    report = json.loads((out / "_batch" / "assets" / "rebuild_report.json").read_text(encoding="utf-8"))
    assert report["format"] == "html" and report["published"] is False
    assert [s["stage"] for s in report["courses"][0]["stages"]] == [
        "build", "coverage", "coverage-index", "coverage-A1"]


@pytest.mark.parametrize("argv", [["--format", "html", "--render", "--office", "x"],
                                  ["--all", "course_a"]])
def test_rebuild_rejects_contradictory_options(tmp_path, monkeypatch, argv):
    root, calls = _batch(tmp_path, monkeypatch, argv)
    with pytest.raises(SystemExit):
        batch.main()
    assert not calls


@pytest.mark.skipif(not (PORTABLE / "runtime" / "cli.py").is_file(), reason="study-pack adapter not bundled")
def test_portable_study_pack_builds_the_same_html_guide(tmp_path):
    course = tmp_path / "course"
    shutil.copytree(PORTABLE / "tests" / "fixtures" / "path-first-course", course,
                    ignore=shutil.ignore_patterns("output", "study_pack"))
    run = subprocess.run([sys.executable, "-B", "cli.py", "build", "--input-dir", str(course), "--format", "html"],
                         cwd=PORTABLE / "runtime", capture_output=True, text=True, encoding="utf-8", timeout=300,
                         env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    assert run.returncode == 0, run.stdout + run.stderr
    assert "COVERAGE OK" in run.stdout and (course / "study_pack" / "Study_Guide.html").is_file()
