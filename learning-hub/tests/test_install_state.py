"""The tutor-install readiness check that /health reports.

A prepared tree (what prepare_install.py writes) is ready; the portable source
tree is not, and every reason it gives names the file a reader can open. The
check is read-only: it must not repair, create or touch anything.
"""
import json
import pathlib
import sys

import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LH / "backend"))
from install_state import problems, readiness  # noqa: E402

COURSES = ("math-analysis", "python")
ALIAS = {course: f"learning-hub--{course}" for course in COURSES}


def _spec(course, *, name=None, disabled=True, extra=None, own=False):
    """A prepared spec: only the sibling servers, all disabled (the host adds the
    course's own server from app.json). ``own`` adds it as the host would."""
    servers = {}
    for other in COURSES:
        if other == course:
            continue
        entry = {"command": "python3", "args": ["mcp/course.py", "--course", other]}
        if disabled:
            entry["disabled"] = True
        servers["learning-hub:" + other] = entry
    if extra:
        servers["ambient-thing"] = extra
    if own:
        servers["learning-hub:" + course] = {"command": "python3",
                                             "args": ["-s", "/opt/boot.py", "/opt/app/mcp/course.py", "--course", course]}
    return {"name": name if name is not None else ALIAS[course], "mcpServers": servers}


def _tree(root, *, name=None, target="/opt/app/mcp/course.py", disabled=True, extra=None, own=False):
    agents = root / "agents"
    agents.mkdir(parents=True)
    launches = {course: {"command": "python3", "args": [target, "--course", course]} for course in COURSES}
    (root / "app.json").write_text(json.dumps({"name": "learning-hub", "mcpServers": launches}), encoding="utf-8")
    for course in COURSES:
        (agents / f"{course}.json").write_text(
            json.dumps(_spec(course, name=name, disabled=disabled, extra=extra, own=own)), encoding="utf-8")


def test_prepared_tree_is_ready(tmp_path):
    _tree(tmp_path)
    assert problems(tmp_path, COURSES) == []
    assert readiness(tmp_path, COURSES) == {"ready": True, "problem_count": 0, "problems": []}


def test_a_host_materialized_own_server_is_also_ready(tmp_path):
    _tree(tmp_path, own=True)
    assert problems(tmp_path, COURSES) == []


def test_portable_source_tree_names_every_blocker(tmp_path):
    _tree(tmp_path, name="math-analysis", target="mcp/course.py", disabled=False)
    found = problems(tmp_path, COURSES)
    assert readiness(tmp_path, COURSES)["ready"] is False
    assert any("not 'learning-hub--math-analysis'" in line for line in found)
    assert any("app.json launch" in line and "not an absolute course path" in line for line in found)
    assert any("server(s) enabled" in line for line in found)
    assert any(line.startswith("agents/") for line in found)


def test_an_enabled_ambient_server_is_never_ready(tmp_path):
    _tree(tmp_path, extra={"command": "npx", "args": ["-y", "some-server"]})
    found = problems(tmp_path, COURSES)
    assert any("ambient-thing" in line for line in found)
    assert readiness(tmp_path, COURSES)["ready"] is False


def test_missing_or_malformed_files_are_reported_not_guessed(tmp_path):
    (tmp_path / "app.json").write_text("{not json", encoding="utf-8")
    assert problems(tmp_path, COURSES) == ["app.json is missing or unreadable"]
    (tmp_path / "app.json").write_text(json.dumps({"mcpServers": {}}), encoding="utf-8")
    assert problems(tmp_path, COURSES) == ["app.json declares no MCP servers"]


def test_the_check_writes_nothing(tmp_path):
    _tree(tmp_path, name="math-analysis")
    before = sorted(p.name for p in tmp_path.rglob("*"))
    problems(tmp_path, COURSES)
    assert sorted(p.name for p in tmp_path.rglob("*")) == before


@pytest.mark.parametrize("course", COURSES)
def test_one_broken_course_is_named(course, tmp_path):
    _tree(tmp_path)
    path = tmp_path / "agents" / f"{course}.json"
    spec = json.loads(path.read_text(encoding="utf-8"))
    spec["name"] = course
    path.write_text(json.dumps(spec), encoding="utf-8")
    found = problems(tmp_path, COURSES)
    assert found and all(course in line for line in found)
