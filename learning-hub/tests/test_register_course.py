"""register_course.py (round 2, G2): one record registers a course in every carrier.

Runs on a temporary copy of the six carriers; the shipped tree is only read.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CARRIERS = ("backend/course_catalog.py", "learning-protocol/knowledge/learning-hub/catalog.json",
            "app.json", "setup/session-folders.json")


def _module():
    spec = importlib.util.spec_from_file_location("register_course_under_test", ROOT / "register_course.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def tree(tmp_path):
    for rel in CARRIERS:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, tmp_path / rel)
    shutil.copytree(ROOT / "agents", tmp_path / "agents")
    package = tmp_path / "learning-protocol/input/demo_course/study_package.json"
    package.parent.mkdir(parents=True)
    package.write_text(json.dumps({"units": [
        {"number": "1", "title": "Basics", "sections": [{"number": "1.1", "title": "First idea"},
                                                        {"number": "1.2", "title": "Second idea"}]},
        {"number": "2", "title": "Practice", "sections": [{"number": "2.1", "title": "Apply it"}]}]}),
        encoding="utf-8")
    return tmp_path


def test_shipped_tree_carriers_agree_and_include_cloud_computing():
    rc = _module()
    assert rc.check(ROOT) == []
    titles, families = rc.catalog(ROOT)
    assert titles["cloud-computing"] == "Cloud Computing" and "cloud-computing" not in families
    row = next(r for r in json.loads((ROOT / rc.HUB_CATALOG).read_text(encoding="utf-8"))["courses"]
               if r["id"] == "cloud-computing")
    assert row["source_folder"] == "input/cloud_computing"
    package = json.loads((ROOT / "learning-protocol/input/cloud_computing/study_package.json").read_text(encoding="utf-8"))
    assert row["topics"] == rc.topics(package) and len(row["topics"]) == 25  # 6 units + 19 sections


def test_add_writes_every_carrier_from_one_record(tree):
    rc = _module()
    written = rc.add(tree, "demo-course", "Demo Course", "input/demo_course", "statistics")
    assert len(written) == 5 and rc.check(tree) == []
    titles, families = rc.catalog(tree)
    assert list(titles)[-3:] == ["demo-course", *families]  # families stay last
    spec = json.loads((tree / "agents/demo-course.json").read_text(encoding="utf-8"))
    source = json.loads((ROOT / "agents/statistics.json").read_text(encoding="utf-8"))
    assert spec["name"] == "demo-course" and spec["tools"] == spec["allowedTools"] == ["@learning-hub:demo-course"]
    assert spec["resources"] == source["resources"] and set(spec) == set(source)
    assert "You are the dedicated Demo Course tutor. Your course identifier is demo-course." in spec["prompt"]
    manifest = json.loads((tree / "app.json").read_text(encoding="utf-8"))
    assert manifest["mcpServers"]["demo-course"] == {"command": "python3", "args": ["mcp/course.py", "--course", "demo-course"]}
    assert list(manifest["mcpServers"])[-1] == "conductor"
    row = json.loads((tree / rc.HUB_CATALOG).read_text(encoding="utf-8"))["courses"][-1]
    assert [t["id"] for t in row["topics"]] == ["unit-1", "section-1.1", "section-1.2", "unit-2", "section-2.1"]
    folders = {f["path"]: f["default_agent"] for f in
               json.loads((tree / rc.FOLDERS).read_text(encoding="utf-8"))["folders"]}
    assert folders["Learning Hub/Courses/Demo Course"] == "demo-course"
    assert "Learning Hub/Courses/Demo Course/Tutor chats" not in folders  # created on the first tutor session


@pytest.mark.parametrize("kwargs, message", [
    ({"course": "cloud-computing"}, "already registered"),
    ({"course": "Bad_Id"}, "lowercase"),
    ({"title": "Statistics"}, "already used"),
    ({"title": "German"}, "session folder 'German' is already used"),
    ({"source_folder": "../escape"}, "input/<slug>"),
    ({"template": "communication-business"}, "template"),
])
def test_add_refuses_bad_records_and_writes_nothing(tree, kwargs, message):
    rc = _module()
    before = {rel: (tree / rel).read_bytes() for rel in CARRIERS}
    args = {"course": "demo-course", "title": "Demo Course", "source_folder": "input/demo_course",
            "template": "statistics", **kwargs}
    with pytest.raises(ValueError, match=message):
        rc.add(tree, args["course"], args["title"], args["source_folder"], args["template"])
    assert {rel: (tree / rel).read_bytes() for rel in CARRIERS} == before
    assert not (tree / "agents/demo-course.json").exists()


@pytest.mark.parametrize("break_it, expected", [
    ("drop-folder", "session-folders.json needs 'Learning Hub/Courses/Cloud Computing' -> cloud-computing"),
    ("drop-server", "app.json mcpServers differ: missing ['cloud-computing'], extra []"),
    ("drop-agent-file", "agents/cloud-computing.json is missing"),
    ("drop-catalog-row", "hub catalog.json differs: missing ['cloud-computing'], extra []"),
    ("widen-tutor", "agents/cloud-computing.json identity or tool scope is not its own course"),
])
def test_check_names_each_carrier_that_drifts(tree, break_it, expected):
    rc = _module()
    if break_it == "drop-folder":
        decl = json.loads((tree / rc.FOLDERS).read_text(encoding="utf-8"))
        decl["folders"] = [f for f in decl["folders"]
                           if f["path"] != "Learning Hub/Courses/Cloud Computing"]
        (tree / rc.FOLDERS).write_text(json.dumps(decl), encoding="utf-8")
    elif break_it == "drop-server":
        m = json.loads((tree / "app.json").read_text(encoding="utf-8"))
        del m["mcpServers"]["cloud-computing"]
        (tree / "app.json").write_text(json.dumps(m), encoding="utf-8")
    elif break_it == "drop-agent-file":
        (tree / "agents/cloud-computing.json").unlink()
    elif break_it == "drop-catalog-row":
        hub = json.loads((tree / rc.HUB_CATALOG).read_text(encoding="utf-8"))
        hub["courses"] = [r for r in hub["courses"] if r["id"] != "cloud-computing"]
        (tree / rc.HUB_CATALOG).write_text(json.dumps(hub), encoding="utf-8")
    else:
        spec = json.loads((tree / "agents/cloud-computing.json").read_text(encoding="utf-8"))
        spec["tools"] = spec["tools"] + ["execute_bash"]
        (tree / "agents/cloud-computing.json").write_text(json.dumps(spec), encoding="utf-8")
    assert expected in rc.check(tree)
    assert rc.main(["--root", str(tree), "check"]) == 1


def test_cli_check_passes_on_the_shipped_tree(capsys):
    assert _module().main(["check"]) == 0
    assert "OK: every carrier lists the same courses" in capsys.readouterr().out
