"""learning-hub-conductor and learning-hub-study-coach: shape, prompt contract, folders, install gate.

Source contracts plus one real prepare() over the shipped agent files. No gateway,
learner state or model is touched.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
COURSES = ("math-analysis", "computer-vision", "statistics", "artificial-intelligence",
           "german", "german-c1", "spanish", "python", "cloud-computing", "oop-functional-python", "sql-databases",
           "research-methods", "interdisciplinary-knowledge", "communication-business",
           # Career and skill roadmap courses (sidebar folders are created on first use, not declared).
           "git-github-from-zero", "linux-from-zero", "docker-from-zero", "aws-cloud-foundations",
           "ai-engineer-from-zero", "data-analyst-from-zero", "machine-learning-from-zero",
           "ai-data-scientist-from-zero", "full-stack-from-zero", "rust-from-zero", "ios-swift-from-zero",
           "ux-design-from-zero", "system-design-from-zero", "oncall-incident-response", "aws-cdk-cloudformation",
           "typescript-from-zero", "algorithms-timed-drills", "behavioral-interviews-star", "product-management-craft")
ROADMAP = COURSES[14:]
KEYS = {"name", "description", "model", "includeMcpJson", "prompt", "tools", "allowedTools", "resources"}
WRITE_TOOLS = {"fs_write", "execute_bash", "fs_read", "use_aws", "web_fetch", "web_search", "*"}
MARKER, END = "<!-- canonical-team-modes:v1 -->", "<!-- /canonical-team-modes:v1 -->"


def agent(name):
    return json.loads((ROOT / "agents" / f"{name}.json").read_text(encoding="utf-8"))


def load_module(monkeypatch, name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def preparer(monkeypatch):
    service = types.ModuleType("backend.service")
    service.COURSES = COURSES
    monkeypatch.setitem(sys.modules, "backend.service", service)
    module = load_module(monkeypatch, "conductor_agent_preparer", "prepare_install.py")
    if sys.platform == "win32":
        # Same POSIX-only ctime guard the bundled-protocol tests drop on Windows.
        monkeypatch.setattr(module, "_stamp", lambda i: (i.st_dev, i.st_ino, i.st_size, i.st_mtime_ns))
    return module


@pytest.mark.parametrize("name", ["learning-hub-conductor", "learning-hub-study-coach"])
def test_app_agent_shape_matches_the_install_allowlist(preparer, name):
    spec = agent(name)
    scope = preparer.APP_AGENTS[name]
    assert set(spec) == KEYS and spec["name"] == name
    assert spec["model"] == "auto" and spec["includeMcpJson"] is False
    assert spec["tools"] == list(scope["tools"]) and spec["allowedTools"] == list(scope["allowedTools"])
    assert not set(spec["tools"]) & WRITE_TOOLS and not set(spec["allowedTools"]) & WRITE_TOOLS
    assert spec["resources"] == preparer.approved_resources(name)
    assert spec["prompt"].count(MARKER) == 1 and spec["prompt"].count(END) == 1
    for mode in ("## Teach me", "## Build with me", "## Execute and report"):
        assert mode in spec["prompt"]
    assert "FastMetal" not in spec["prompt"]


def test_manifest_ships_both_app_agents_first_and_the_conductor_server():
    assert MANIFEST["agents"][:2] == ["agents/learning-hub-conductor.json", "agents/learning-hub-study-coach.json"]
    assert MANIFEST["mcpServers"]["conductor"] == {"command": "python3", "args": ["mcp/conductor.py"]}
    assert "setup/session-folders" in MANIFEST["skills"] and MANIFEST["ui"]["entry"] == "index.mjs"


def test_manifest_discloses_the_dashboard_tools_the_agents_mount():
    # Declarative disclosure, as SEC, pipeline-studio and the voice bridge declare it: the
    # grant itself is each agent's tools/allowedTools (KiroCrew 0.8.0.3 never calls
    # apps.permissions.check_tool_permission), so this must only ever mirror them.
    mounted = sorted({tool for rel in MANIFEST["agents"]
                      for tool in json.loads((ROOT / rel).read_text(encoding="utf-8"))["tools"]
                      if tool.startswith("@kirocrew-dashboard/")})
    expected = ["@kirocrew-dashboard/chat_folder_create", "@kirocrew-dashboard/chat_folder_file_self",
                "@kirocrew-dashboard/chat_folder_tree"]
    assert mounted == expected
    assert sorted(MANIFEST["permissions"]["mcpTools"]) == expected


def test_every_manifest_path_exists_except_the_a2_ui_entry():
    paths = [MANIFEST["iconPath"], MANIFEST["iconPathDark"], MANIFEST["backend"]["entryPoint"]]
    paths += MANIFEST["agents"] + [s + "/SKILL.md" for s in MANIFEST["skills"]]
    paths += [entry["args"][0] for entry in MANIFEST["mcpServers"].values()]
    missing = [p for p in paths if not (ROOT / p).is_file()]
    assert missing == []
    # ui/index.mjs is created by the GUI shell item (A2), not here.
    assert MANIFEST["ui"]["entry"] == "index.mjs"


def test_conductor_prompt_explains_the_app_modes_tools_and_routing(monkeypatch):
    prompt = agent("learning-hub-conductor")["prompt"]
    for view in ("Home", "Study", "Guided study", "Tutor", "Notes", "Sources", "Practice", "Progress", "Library",
                 "Course Radio", "Content studio", "Owner tools", "\"Create quiz\"", "\"Create flashcards\"",
                 "\"Explain it differently\"", "\"Listen\""):
        assert view in prompt, view
    assert "Guided Study Loop appears as an inline card" in prompt
    assert "same transcript" in prompt
    assert "32 sidebar folders" in prompt and "a Tutor chats child for each of the fourteen core courses" in prompt
    assert "returned tutor_folder" in prompt
    assert "Add content imports a local file" in prompt
    # Round 2 (G7): every view exists, so the prompt no longer promises a "not built yet" card.
    assert "All learner views are built." in prompt and "not built yet" not in prompt
    assert "book-to-skill" not in prompt
    for mode in ("learn", "practice", "review", "teach-me", "build-with-me", "execute-and-report"):
        assert mode in prompt, mode
    monkeypatch.syspath_prepend(str(ROOT / "backend"))
    conductor = load_module(monkeypatch, "conductor_prompt_tools", "mcp/conductor.py")
    for tool in conductor.TOOL_NAMES + ("chat_folder_tree", "chat_folder_create", "chat_folder_file_self"):
        assert tool in prompt, tool
    for tutor in COURSES + ("learning-hub-study-coach",):
        assert tutor in prompt, tutor
    assert "Set up session folders for learning-hub." in prompt
    assert '{"state": "not-built"}' in prompt
    assert "course-factory skill" in prompt and "aion course factory" in prompt


def test_study_coach_only_auto_approves_its_read_and_proposal_tools(monkeypatch):
    spec = agent("learning-hub-study-coach")
    monkeypatch.syspath_prepend(str(ROOT / "backend"))
    conductor = load_module(monkeypatch, "coach_tools", "mcp/conductor.py")
    names = [re.fullmatch(r"@learning-hub:conductor/([a-z_]+)", t).group(1) for t in spec["allowedTools"]]
    assert names == [
        "list_courses", "study_summary", "get_weak_areas",
        "get_cross_course_coach_brief", "accept_proposal", "dismiss_proposal",
    ]
    assert set(names) <= set(conductor.TOOL_NAMES)
    for forbidden in ("record_attempt", "confirm", "request_content"):
        assert forbidden not in " ".join(spec["allowedTools"])


def test_tutors_lost_fastmetal_and_carry_weak_areas_and_team_modes():
    for course in COURSES:
        prompt = agent(course)["prompt"]
        assert "FastMetal" not in prompt, course
        assert prompt.count(MARKER) == 1 and prompt.count(END) == 1, course
        for tool in ("get_weak_areas", "save_practice_set", "save_content_script", "request_content",
                     "content_job_status", "link_variant", "not-built"):
            assert tool in prompt, (course, tool)


def test_session_folders_declare_the_grouped_course_tree(monkeypatch):
    folders = load_module(monkeypatch, "lh_session_folders", "setup/session-folders/session_folders.py")
    decl, errors = folders.load(ROOT)
    # The roadmap tutors deliberately have no declared folder (the planner caps an app at 40 folders);
    # the gateway creates their folders on first use. Nothing else may be wrong.
    missing = {f"agent {cid!r} needs a folder inside 'Learning Hub' with that default_agent" for cid in ROADMAP}
    assert set(errors) == missing and len(errors) == 19 and len(decl["folders"]) == 32
    rows = {f["path"]: f["default_agent"] for f in decl["folders"]}
    assert decl["folders"][0] == {"path": "Learning Hub", "default_agent": None}
    assert rows["Learning Hub/Conductor"] == "learning-hub-conductor"
    assert rows["Learning Hub/Study Coach"] == "learning-hub-study-coach"
    assert rows["Learning Hub/Courses"] is None
    catalog = load_module(monkeypatch, "lh_titles", "backend/course_catalog.py")
    for course in COURSES[:14]:
        label = catalog.SESSION_FOLDER_LABELS.get(course, catalog.COURSE_TITLES[course])
        assert rows[f"Learning Hub/Courses/{label}"] == course
        assert rows[f"Learning Hub/Courses/{label}/Tutor chats"] == course
        assert not any(path.endswith("/Guided study") for path in rows)
    for course in ROADMAP:
        assert course not in rows.values()


@pytest.fixture
def real_source(preparer, tmp_path):
    """A candidate source with the shipped agents and manifest, stub skills and runtime."""
    source = tmp_path / "source"
    (source / "agents").mkdir(parents=True)
    for rel in MANIFEST["agents"]:
        (source / rel).write_bytes((ROOT / rel).read_bytes())
    (source / "app.json").write_bytes((ROOT / "app.json").read_bytes())
    for rel in ("backend/course_catalog.py", "mcp/course.py", "mcp/conductor.py") + preparer.BUNDLED_PROTOCOL:
        (source / rel).parent.mkdir(parents=True, exist_ok=True)
        (source / rel).write_text("# synthetic\n")
    for skill in MANIFEST["skills"]:
        (source / skill).mkdir(parents=True, exist_ok=True)
        (source / skill / "SKILL.md").write_text("---\nname: synthetic\n---\n")
    ambient = tmp_path / "ambient.json"
    ambient.write_text(json.dumps({"mcpServers": {"external": {"command": "never-run"},
                                                  "kirocrew-dashboard": {"command": "host-managed"}}}))
    return types.SimpleNamespace(m=preparer, src=source, dest=source / "data/candidate",
                                 installed=tmp_path / "installed/learning-hub", ambient=ambient)


def prepare(c):
    return c.m.prepare(c.src, c.dest, c.installed, c.ambient)


def test_shipped_agents_pass_the_gate_with_their_scopes_intact(real_source):
    c = real_source
    result = prepare(c)
    assert result["course_count"] == 33 and result["app_agent_count"] == 2 and result["activated"] is False
    manifest = json.loads((c.dest / "app.json").read_text())
    assert manifest["mcpServers"]["conductor"]["args"] == [str(c.installed / "mcp/conductor.py")]
    for name in ("learning-hub-conductor", "learning-hub-study-coach"):
        spec = json.loads((c.dest / "agents" / f"{name}.json").read_text())
        assert spec["name"] == name and spec["tools"] == agent(name)["tools"]
        assert spec["resources"] == agent(name)["resources"]
        for course in COURSES:
            assert spec["mcpServers"]["learning-hub:" + course]["disabled"] is True
        assert "learning-hub:conductor" not in spec["mcpServers"]
        assert spec["mcpServers"]["external"]["disabled"] is True
        assert "never-run" not in json.dumps(spec) and "host-managed" not in json.dumps(spec)
    conductor = json.loads((c.dest / "agents/learning-hub-conductor.json").read_text())
    assert "kirocrew-dashboard" not in conductor["mcpServers"]  # its own folder tools stay reachable
    coach = json.loads((c.dest / "agents/learning-hub-study-coach.json").read_text())
    assert coach["mcpServers"]["kirocrew-dashboard"]["disabled"] is True
    for course in COURSES:
        spec = json.loads((c.dest / "agents" / f"{course}.json").read_text())
        assert spec["mcpServers"]["learning-hub:conductor"]["disabled"] is True
        assert spec["resources"] == agent(course)["resources"]


@pytest.mark.parametrize("field,value", [
    ("name", "learning-hub--learning-hub-conductor"), ("tools", ["@learning-hub:conductor", "execute_bash"]),
    ("allowedTools", ["*"]), ("resources", ["skill://~/.kiro/crew/skills/other-app/x/SKILL.md"]),
    ("hooks", {"run": "x"}), ("mcpServers", {"x": {"command": "y"}}),
    ("toolsSettings", {"execute_bash": {"autoAllowReadonly": True}}), ("includeMcpJson", True)])
def test_widened_conductor_is_refused_before_output(real_source, field, value):
    c = real_source
    path = c.src / "agents/learning-hub-conductor.json"
    spec = json.loads(path.read_text())
    spec[field] = value
    path.write_text(json.dumps(spec))
    with pytest.raises(ValueError, match="scope"):
        prepare(c)
    assert not c.dest.exists()


def test_tutor_mapping_a_conductor_only_skill_is_refused(real_source):
    c = real_source
    path = c.src / "agents/python.json"
    spec = json.loads(path.read_text())
    spec["resources"] = spec["resources"] + ["skill://~/.kiro/crew/skills/learning-hub/study-pack/SKILL.md"]
    path.write_text(json.dumps(spec))
    with pytest.raises(ValueError, match="scope"):
        prepare(c)
    assert not c.dest.exists()


def test_resource_for_an_undeclared_skill_is_refused(real_source):
    c = real_source
    manifest = json.loads((c.src / "app.json").read_text())
    manifest["skills"] = [s for s in manifest["skills"] if s != "setup/session-folders"]
    (c.src / "app.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="scope"):
        prepare(c)
    assert not c.dest.exists()


@pytest.mark.parametrize("problem", ["missing-coach", "missing-conductor-entry"])
def test_missing_app_agent_or_conductor_entry_is_refused(real_source, problem):
    c = real_source
    if problem == "missing-coach":
        manifest = json.loads((c.src / "app.json").read_text())
        manifest["agents"].remove("agents/learning-hub-study-coach.json")
        (c.src / "app.json").write_text(json.dumps(manifest))
    else:
        (c.src / "mcp/conductor.py").unlink()
    with pytest.raises(ValueError):
        prepare(c)
    assert not c.dest.exists()


def test_install_exclusions_cover_examples_history_reports_and_doc_assets(real_source):
    c = real_source
    for rel in c.m.EXCLUDED_PATHS - {"learning-protocol/input",
                                     "learning-protocol/knowledge/german-a1-b2/morphology-migration-journal.json"}:
        (c.src / rel).mkdir(parents=True, exist_ok=True)
        (c.src / rel / "private.md").write_text("never packaged")
    prepare(c)
    receipt = json.loads((c.dest / "install-candidate-provenance.json").read_text())
    assert not any(rel.startswith("github-public-skills/") for rel in c.m.EXCLUDED_PATHS)
    for rel in ("learning-protocol/examples", "learning-protocol/docs/history",
                "learning-protocol/docs/reports"):
        assert rel in c.m.EXCLUDED_PATHS and not (c.dest / rel).exists()
        assert not any(p.startswith(rel + "/") for p in receipt["output_hashes"])



# Round 2, G9: tutor access to the owner's knowledge library is opt-in, default OFF.
def test_default_candidate_keeps_every_tutor_on_its_own_course_server(real_source):
    c = real_source
    result = prepare(c)
    assert result["tutor_knowledge_search"] is False
    for course in COURSES:
        source = agent(course)
        spec = json.loads((c.dest / "agents" / f"{course}.json").read_text())
        assert source["tools"] == source["allowedTools"] == ["@learning-hub:" + course]
        assert spec["tools"] == spec["allowedTools"] == ["@learning-hub:" + course]
        assert "local_knowledge_search" not in spec["tools"] + spec["allowedTools"]
        assert "local_knowledge_search" in spec["managedToolPolicy"]["exclude"]
        assert spec["prompt"] == source["prompt"]
    manifest = json.loads((c.dest / "app.json").read_text())
    assert manifest["permissions"]["mcpTools"] == MANIFEST["permissions"]["mcpTools"]
    receipt = json.loads((c.dest / "install-candidate-provenance.json").read_text())
    assert receipt["tutor_knowledge_search"] is False


def test_opted_in_candidate_adds_only_the_read_only_knowledge_search(real_source):
    c = real_source
    result = c.m.prepare(c.src, c.dest, c.installed, c.ambient, tutor_knowledge_search=True)
    assert result["tutor_knowledge_search"] is True
    for course in COURSES:
        spec = json.loads((c.dest / "agents" / f"{course}.json").read_text())
        expected = ["@learning-hub:" + course, "@kirocrew-core/local_knowledge_search"]
        assert spec["tools"] == spec["allowedTools"] == expected
        assert "local_knowledge_search" not in spec["managedToolPolicy"]["exclude"]
        assert spec["prompt"] == agent(course)["prompt"] + c.m.KNOWLEDGE_PROMPT
        assert "never course evidence" in spec["prompt"]
    for name in ("learning-hub-conductor", "learning-hub-study-coach"):
        spec = json.loads((c.dest / "agents" / f"{name}.json").read_text())
        assert spec["tools"] == agent(name)["tools"] and "local_knowledge_search" not in json.dumps(spec["tools"])
    manifest = json.loads((c.dest / "app.json").read_text())
    assert manifest["permissions"]["mcpTools"] == MANIFEST["permissions"]["mcpTools"] + [
        "@kirocrew-core/local_knowledge_search"]


def test_knowledge_search_setting_must_be_a_boolean(real_source):
    c = real_source
    with pytest.raises(ValueError, match="true or false"):
        c.m.prepare(c.src, c.dest, c.installed, c.ambient, tutor_knowledge_search="yes")
    assert not c.dest.exists()
