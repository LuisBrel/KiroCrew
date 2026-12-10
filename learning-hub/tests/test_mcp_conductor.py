"""The app-level conductor MCP: fixed tools, strict arguments, not-built answers, folder planner.

Offline. Providers are faked in sys.modules or left absent; the hub loader is a stub.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
F8 = ("list_courses", "study_summary", "get_weak_areas", "list_content_backends", "request_content",
      "content_job_status", "list_content", "accept_proposal", "dismiss_proposal",
      "session_folders_check", "session_folders_plan", "get_cross_course_coach_brief")
PROVIDER_TOOLS = {"get_weak_areas": {}, "accept_proposal": {"proposal_id": "p-1"},
                  "dismiss_proposal": {"proposal_id": "p-1"}, "list_content_backends": {},
                  "request_content": {"course_id": "german", "script_id": "s-1", "backend": "podcast"},
                  "content_job_status": {"job_id": "j-1"}, "list_content": {"course_id": "python"}}


@pytest.fixture
def conductor(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "backend"))
    spec = importlib.util.spec_from_file_location("conductor_under_test", ROOT / "mcp/conductor.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def never_load():
    raise AssertionError("the hub must not be loaded for this call")


def test_tool_list_is_exactly_the_frozen_f8_set(conductor):
    assert conductor.TOOL_NAMES == F8
    for tool in conductor.TOOLS:
        assert tool["inputSchema"]["additionalProperties"] is False
        assert tool["description"]


def test_source_has_no_shell_network_or_write_path():
    source = (ROOT / "mcp/conductor.py").read_text(encoding="utf-8")
    for banned in ("subprocess", "import socket", "urllib", "http.client", "requests", "os.system",
                   "write_text", "write_bytes", "open(", "shutil", "record_attempt", "confirm_attempt"):
        assert banned not in source, banned


@pytest.mark.parametrize("name,arguments", [
    ("get_weak_areas", {"course_id": "../private"}),
    ("get_weak_areas", {"course": "german"}),
    ("request_content", {"course_id": "german", "script_id": "s-1"}),
    ("request_content", {"course_id": "german", "script_id": "../etc", "backend": "podcast"}),
    ("content_job_status", {"job_id": "x" * 129}),
    ("session_folders_plan", {"existing": "[]", "budget": 11}),
    ("session_folders_plan", {"existing": "[]", "budget": True}),
    ("list_courses", {"extra": 1}),
    ("execute_bash", {}),
])
def test_bad_arguments_and_unknown_tools_are_refused(conductor, name, arguments):
    with pytest.raises(ValueError):
        conductor.invoke(name, arguments, load=never_load)


@pytest.mark.parametrize("name", sorted(PROVIDER_TOOLS))
def test_absent_provider_answers_not_built_without_raising(conductor, tmp_path, name):
    result = conductor.invoke(name, PROVIDER_TOOLS[name], load=never_load, root=tmp_path)
    assert result["state"] == "not-built"
    assert result["provider"] in ("backend/tutor_engine.py", "backend/content/api.py")
    assert "nothing was done" in result["detail"]


def test_provider_file_without_its_function_is_not_built(conductor, tmp_path, monkeypatch):
    (tmp_path / "backend").mkdir()
    (tmp_path / "backend/tutor_engine.py").write_text("# partial\n")
    monkeypatch.setitem(sys.modules, "tutor_engine", types.ModuleType("tutor_engine"))
    result = conductor.invoke("get_weak_areas", {}, load=never_load, root=tmp_path)
    assert result["state"] == "not-built" and "weak_areas" in result["detail"]


def test_present_providers_receive_the_frozen_f6_calls(conductor, tmp_path, monkeypatch):
    (tmp_path / "backend/content").mkdir(parents=True)
    (tmp_path / "backend/tutor_engine.py").write_text("# fake\n")
    (tmp_path / "backend/content/api.py").write_text("# fake\n")
    calls = []
    tutor = types.ModuleType("tutor_engine")
    tutor.weak_areas = lambda hub, course_id=None: calls.append(("weak_areas", hub, course_id)) or {"ok": 1}
    tutor.decide = lambda pid, decision: calls.append(("decide", pid, decision)) or {"ok": 2}
    content = types.ModuleType("content.api")
    content.list_backends = lambda: calls.append(("list_backends",)) or []
    content.request = lambda c, s, b: calls.append(("request", c, s, b)) or {"job_id": "j-1"}
    content.job_status = lambda j: calls.append(("job_status", j)) or {"state": "queued"}
    content.list_content = lambda course_id=None: calls.append(("list_content", course_id)) or []
    monkeypatch.setitem(sys.modules, "tutor_engine", tutor)
    monkeypatch.setitem(sys.modules, "content", types.ModuleType("content"))
    monkeypatch.setitem(sys.modules, "content.api", content)
    hub = object()
    for name, arguments in PROVIDER_TOOLS.items():
        conductor.invoke(name, arguments, load=lambda: hub, root=tmp_path)
    assert calls == [("weak_areas", hub, None), ("decide", "p-1", "accept"), ("decide", "p-1", "dismiss"),
                     ("list_backends",), ("request", "german", "s-1", "podcast"),
                     ("job_status", "j-1"), ("list_content", "python")]


def test_list_courses_names_every_course_tutor_and_declared_folder(conductor):
    result = conductor.invoke("list_courses", {}, load=never_load)
    declared = {f["path"]: f["default_agent"] for f in
                json.loads((ROOT / "setup/session-folders.json").read_text(encoding="utf-8"))["folders"]}
    assert len(result["courses"]) == 33
    for row in result["courses"]:
        assert row["tutor"] == row["id"]
        assert declared[row["folder"]] == row["id"]  # one declared folder per course, roadmap courses included
        assert row["tutor_folder"] == row["guided_folder"] == row["folder"] + "/Tutor chats"
        assert row["tutor_folder"] not in declared  # created by the gateway on the first tutor session
    german = next(row for row in result["courses"] if row["id"] == "german")
    assert german["title"] == "German A1 to C1"
    assert german["folder"] == "Learning Hub/Courses/German"
    assert german["tutor_folder"] == german["guided_folder"] == "Learning Hub/Courses/German/Tutor chats"


def test_session_folders_check_and_plan_use_the_vendored_planner(conductor):
    assert conductor.invoke("session_folders_check", {}, load=never_load) == \
        {"status": "ok", "app": "learning-hub", "folders": 37}
    first = conductor.invoke("session_folders_plan", {"existing": "[]"}, load=never_load)
    assert first["status"] == "pending" and len(first["calls"]) == 10 and first["remaining"] == 27
    assert first["calls"][0] == {"name": "Learning Hub", "parent": None, "path": "Learning Hub"}
    done = []
    for expected_remaining in (27, 17, 7, 0):
        batch = conductor.invoke("session_folders_plan", {"existing": json.dumps(done)}, load=never_load)
        assert batch["remaining"] == expected_remaining
        done += [c["path"] for c in batch["calls"]]
    assert len(done) == 37
    everything = done
    assert conductor.invoke("session_folders_plan", {"existing": json.dumps(everything)},
                            load=never_load)["status"] == "complete"
    clash = conductor.invoke("session_folders_plan", {"existing": json.dumps(["Learning Hub"] * 2)},
                             load=never_load)
    assert clash["status"] == "refused" and clash["calls"] == []


def test_session_folders_check_accepts_an_installed_copy_with_namespaced_tutors(conductor, tmp_path):
    """prepare_install renames every course tutor to learning-hub--<course>; the declaration keeps plain ids."""
    import shutil
    for rel in ("app.json", "setup", "agents"):
        src = ROOT / rel
        (shutil.copytree if src.is_dir() else shutil.copy)(src, tmp_path / rel)
    manifest = json.loads((tmp_path / "app.json").read_text(encoding="utf-8"))
    for rel in manifest["agents"]:
        path = tmp_path / rel
        spec = json.loads(path.read_text(encoding="utf-8"))
        if spec["name"] not in ("learning-hub-conductor", "learning-hub-study-coach"):
            spec["name"] = "learning-hub--" + spec["name"]
            path.write_text(json.dumps(spec), encoding="utf-8")
    assert conductor.invoke("session_folders_check", {}, load=never_load, root=tmp_path) == \
        {"status": "ok", "app": "learning-hub", "folders": 37}
    (tmp_path / "setup/session-folders.json").write_text(json.dumps(
        {"schema": 1, "app": "learning-hub", "folders": [{"path": "Learning Hub", "default_agent": None}]}), encoding="utf-8")
    refused = conductor.invoke("session_folders_check", {}, load=never_load, root=tmp_path)
    assert refused["status"] == "refused" and any("needs a folder" in e or "Conductor" in e for e in refused["errors"])
def test_missing_planner_is_not_built(conductor, tmp_path):
    result = conductor.invoke("session_folders_check", {}, load=never_load, root=tmp_path)
    assert result["state"] == "not-built"


def test_study_summary_reads_the_study_ledger_through_the_hub(conductor, tmp_path, monkeypatch):
    import study_timer
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path / "data")

    class Hub:
        def catalog(self):
            return {"courses": []}

        def resume(self, course):
            return {"reviews": {"items": []}}
    result = conductor.invoke("study_summary", {}, load=Hub)
    assert {"totals", "weekly_goal", "per_course", "signals"} <= set(result)
    assert not (tmp_path / "data").exists()


def test_stdio_server_lists_tools_and_answers_a_call():
    lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize"},
             {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
             {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
              "params": {"name": "session_folders_check", "arguments": {}}},
             {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
              "params": {"name": "get_weak_areas", "arguments": {"course_id": "../x"}}}]
    run = subprocess.run([sys.executable, str(ROOT / "mcp/conductor.py")], cwd=str(ROOT),
                         input="".join(json.dumps(line) + "\n" for line in lines),
                         capture_output=True, text=True, timeout=60,
                         env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    replies = [json.loads(line) for line in run.stdout.splitlines()]
    assert [r["id"] for r in replies] == [1, 2, 3, 4]
    assert replies[0]["result"]["serverInfo"]["name"] == "learning-hub-conductor"
    assert [t["name"] for t in replies[1]["result"]["tools"]] == list(F8)
    assert json.loads(replies[2]["result"]["content"][0]["text"])["folders"] == 37
    assert replies[3]["result"]["isError"] is True
