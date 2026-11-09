"""Agents, skills, SOP pointers and sidebar folders agree with what the package ships.

Source contracts only: they prove the files are consistent, not that KiroCrew Core
mounted a tool or that an agent ran.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = "venture-control"
CONDUCTOR = APP + "-conductor"
KEYS = {"name", "description", "model", "prompt", "tools", "allowedTools", "resources", "includeMcpJson"}
TOOLS = {"fs_read", "grep", "glob", "code", "thinking", "fs_write", "execute_bash"}
READ_ONLY = {"fs_read", "grep", "glob", "code", "thinking"}
# R18 V2: the conductor alone may hold the two approval-gated session verbs (Venture 0.18.0: and the
# two tag verbs it puts the role tag on a chat with).
CONDUCTOR_SESSION_TOOLS = {"@kirocrew-dashboard/session_create", "@kirocrew-dashboard/session_send",
                           "@kirocrew-dashboard/chat_tag_assign", "@kirocrew-dashboard/chat_tag_create"}
# R20 W1: the three research roles alone hold web_fetch/web_search, in tools only.
RESEARCH_WEB = {"research-opportunity-lead", "ux-researcher", "lead-researcher"}
WEB_TOOLS = {"web_fetch", "web_search"}
URI = re.compile(r"skill://~/\.kiro/crew/skills/venture-control/([a-z0-9-]+)/SKILL\.md")
STALE = ("grants no tools", "kit's SQLite store", "browser-qa", "${AGENTS_ROOT}", "existing Venture Research app")


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


MANIFEST = read("app.json")
SKILLS = {Path(s).name: s for s in MANIFEST["skills"]}
AGENTS = [(rel, read(rel)) for rel in MANIFEST["agents"]]


@pytest.mark.parametrize("rel", MANIFEST["skills"])
def test_every_skill_has_front_matter_matching_its_folder(rel):
    text = (ROOT / rel / "SKILL.md").read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert match, rel + " has no front matter"
    fm = match.group(1)
    assert re.search(r"^name:\s*" + re.escape(Path(rel).name) + r"\s*$", fm, re.M)
    description = re.search(r"^description:\s*(.+)$", fm, re.M)
    assert description and description.group(1).strip()
    for stale in STALE[1:]:  # a skill may say a workflow grants no tools
        assert stale not in text


@pytest.mark.parametrize("rel,spec", AGENTS, ids=[r for r, _ in AGENTS])
def test_every_agent_uses_the_shared_pattern(rel, spec):
    assert set(spec) == KEYS and spec["model"] == "auto" and spec["includeMcpJson"] is False
    granted = TOOLS | (CONDUCTOR_SESSION_TOOLS if spec["name"] == CONDUCTOR else set())
    granted |= WEB_TOOLS if spec["name"] in RESEARCH_WEB else set()
    assert set(spec["tools"]) <= granted and "fs_read" in spec["tools"]
    assert set(spec["allowedTools"]) <= READ_ONLY and set(spec["allowedTools"]) <= set(spec["tools"])
    skills = []
    for uri in spec["resources"]:
        match = URI.fullmatch(uri)
        assert match, uri
        assert match.group(1) in SKILLS, f"{spec['name']} maps unshipped skill {match.group(1)}"
        skills.append(match.group(1))
    assert skills and len(set(skills)) == len(skills)
    if spec["name"] != CONDUCTOR:
        line = re.search(r"App-local skill references: ([a-z0-9, -]+)\.", spec["prompt"])
        assert line and [s.strip() for s in line.group(1).split(",")] == skills
    for stale in STALE:
        assert stale not in spec["prompt"]
    # The prompt's tool sentence must not promise what the tools cannot do.
    if "fs_write" not in spec["tools"]:
        assert "every fs_write" not in spec["prompt"]
    if "execute_bash" not in spec["tools"]:
        assert "execute_bash call" not in spec["prompt"]


def test_app_ships_its_own_read_only_conductor_first():
    rel, spec = AGENTS[0]
    assert rel == f"agents/{CONDUCTOR}.json" and spec["name"] == CONDUCTOR
    assert "fs_write" not in spec["tools"] and "execute_bash" not in spec["allowedTools"]
    names = [URI.fullmatch(u).group(1) for u in spec["resources"]]
    assert {"venture-control", "venture-workspace"} <= set(names)
    for mode in ("Teach me", "Build with me", "Execute and report"):
        assert mode in spec["prompt"]
    for agent in ("chief-of-staff", "research-opportunity-lead", "finance-lead", "security-privacy-reviewer"):
        assert agent in spec["prompt"]


def test_roster_index_matches_every_agent_file():
    index = read("company/suite-display-index.v2.json")
    assert [r["agentPath"] for r in index["agents"]] == MANIFEST["agents"]
    for row, (rel, spec) in zip(index["agents"], AGENTS):
        assert row["agentId"] == spec["name"]
        assert row["declaredToolAccess"] == spec["tools"]
        assert row["skillRefs"] == [URI.fullmatch(u).group(1) for u in spec["resources"]]
        assert row["sourceSha256"] == hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


@pytest.mark.parametrize("rel", MANIFEST["sops"])
def test_sop_skill_and_prompt_refs_resolve(rel):
    text = (ROOT / rel).read_text(encoding="utf-8")
    for ref in re.findall(r"skill_ref: (\S+)", text):
        assert (ROOT / ref).is_file(), ref
    for ref in re.findall(r"prompt_ref: (\S+)", text):
        path, _, anchor = ref.partition("#")
        target = (ROOT / path).read_text(encoding="utf-8")
        assert anchor == "app-local-instruction" and "\n## App-local instruction\n" in target, ref


def _folders_module():
    spec = importlib.util.spec_from_file_location("venture_session_folders", ROOT / "setup/session-folders/session_folders.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_session_folders_are_valid_and_mirror_the_workspace_layout():
    folders = _folders_module()
    decl, errors = folders.load(ROOT)
    assert errors == []
    assert "setup/session-folders" in MANIFEST["skills"]
    rows = {f["path"]: f["default_agent"] for f in decl["folders"]}
    assert rows["Venture"] is None and rows["Venture/Conductor"] == CONDUCTOR
    layout = read("workspace/layout.v1.json")["nodes"]
    by_key = {n["key"]: n for n in layout}

    def path(node):
        return path(by_key[node["parent"]]) + "/" + node["name"] if node["parent"] else node["name"]

    # Venture 0.18.0: the layout makes the two shared folders; every other declared folder is one
    # agent's own (Venture/<agent>, the session-folders kit's tree), and a tag carries the role.
    assert {path(n): n["agent"] for n in layout} == {"Venture": CONDUCTOR, "Venture/Conductor": CONDUCTOR}
    expected = {"Venture": None, "Venture/Conductor": CONDUCTOR}
    expected.update({"Venture/" + a: a for a in (read(p)["name"] for p in MANIFEST["agents"]) if a != CONDUCTOR})
    assert rows == expected and len(rows) == 24


def test_manifest_does_not_promise_features_the_app_lacks():
    text = json.dumps({k: MANIFEST[k] for k in ('description', 'highlights', 'contributes')})
    for claim in ('handoffs', 'receipts', 'company movement'):
        assert claim not in text


def test_no_orphaned_module_ui_is_shipped():
    for module in ("finance", "research"):
        assert not (ROOT / "modules" / module / "ui").exists()


README_TEST_PATH = re.compile(r"^\s*((?:venture-control|tools)/\S+?\.py)\b", re.M)


@pytest.mark.parametrize("rel", sorted(str(p.relative_to(ROOT)).replace("\\", "/") for p in ROOT.glob("modules/**/README.md")))
def test_readme_pytest_commands_cite_existing_test_files(rel):
    """A README reproduce block must not run a test file that was deleted (SH-2, capture_neural)."""
    text = (ROOT / rel).read_text(encoding="utf-8")
    checkout = ROOT.parent
    missing = [m for m in README_TEST_PATH.findall(text) if not (checkout / m).is_file()]
    assert not missing, f"{rel} runs test files that do not exist: {missing}"
