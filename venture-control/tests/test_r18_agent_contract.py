"""R18 V4: every Venture agent file meets KiroCrew Core's real agent contract.

Reads the agent DIRECTORIES (``agents/`` and ``modules/*/agents/``), not app.json, so an
agent that lands later is checked without editing this file. Offline and install-free:
what Core accepts was read from the installed source (KiroCrew 0.8.0.6, read only) and is
pinned below with ``file:line`` so a Core upgrade that moves a rule is visible here.
All 53 files were also run once through Core's real functions in a scratch interpreter
(``agent_discovery._read_agent_spec``, ``_global_agent_info``, ``expand_skill_uri``,
``apps.bridges._materialize_managed_refs`` + ``_unresolvable_tool_refs``,
``validation.is_registered_agent_name``): 53/53 accepted, 0 dangling refs.

Source contracts only: passing proves the files agree with Core's loader and with each
other, not that Core mounted a tool or that an agent ran.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECKOUT = ROOT.parent
APP = "venture-control"
CONDUCTOR = APP + "-conductor"
ROUTING_SKILLS = ("skills/venture-control/SKILL.md", "skills/venture-workspace/SKILL.md")
ROUTING_HEADING = "## Agent routing"

# --- Pinned from installed Core (paths under kiro_crew/) -------------------------------

# Builtin (kiro-cli native) tool names Core itself knows:
#   platform/governance.py:4051-4067 BUILTIN_TOOL_SCOPES (code, execute_bash, fs_read,
#     fs_write, glob, grep, web_fetch, web_search); :4077 use_subagent;
#   acp/kas_permissions.py:162-166 KIRO_TOOL_ALIASES (shell, read, write);
#   acp/types.py:202 todo_list; config/defaults.json:9-17 (introspect, session, report,
#   tool_search); apps/builtins/auto_improvement/agents/engineer.json:6 (thinking).
BUILTIN_TOOLS = frozenset({
    "code", "execute_bash", "fs_read", "fs_write", "glob", "grep", "web_fetch", "web_search",
    "use_subagent", "shell", "read", "write", "todo_list", "introspect", "session", "report",
    "tool_search", "thinking",
})
# Host-managed MCP servers (agent.py:1233-1341 _MANAGED_MCP_SERVERS). A ref to one is
# materialized into the app agent at registration (apps/bridges.py:644-673).
MANAGED_SERVERS = frozenset({
    "kirocrew-cron", "kirocrew-core", "kirocrew-computer", "kirocrew-dashboard",
    "kirocrew-work", "kirocrew-debug", "kirocrew-panel",
})
# Per-tool refs Venture may name: mcp_dashboard.py:162-765 and validation.py:3961-3965.
MANAGED_TOOLS = {
    "kirocrew-dashboard": frozenset({
        "chat_folder_tree", "chat_folder_create", "chat_folder_move", "chat_folder_move_session",
        "chat_folder_file_self", "chat_tag_list", "chat_tag_create", "chat_tag_update",
        "chat_tag_assign", "chat_session_pin", "session_create", "session_fork", "session_stop",
        "session_set_model", "session_close", "session_send", "session_adopt", "session_release",
        "session_read_message",
    }),
    "kirocrew-work": frozenset({
        "work_brief", "work_report", "work_ledger_read", "work_ledger_record", "work_ledger_rebuild",
    }),
}
# Every top-level key a Core-shipped agent spec uses (config/defaults.json and
# apps/builtins/*/agents/*.json) plus the framework-owned set (apps/bridges.py:719-735).
CORE_SPEC_KEYS = frozenset({
    "name", "description", "prompt", "model", "tools", "allowedTools", "toolsSettings",
    "resources", "hooks", "mcpServers", "includeMcpJson", "welcomeMessage", "managedToolPolicy",
})
# apps/bridges.py:818: a shipped spec holding one of these is NOT registered (no value for
# a non-builtin app, :838 -> :910-918 returns None).
PLACEHOLDER = re.compile(r"\{[A-Z][A-Z0-9_]*\}")
# validation.py:193 _AGENT_NAME_RE: what session_create / spawn_run accept as an agent name.
AGENT_NAME = re.compile(r"^(?:[a-zA-Z0-9][a-zA-Z0-9_-]{0,62}[a-zA-Z0-9]|[a-zA-Z0-9])\Z")
# agent_files.py:20-41: Core's own agent files; an app agent must not shadow one.
CORE_AGENT_NAMES = frozenset({
    "kirocrew", "kirocrew-lite", "kirocrew-guest", "kirocrew-conductor",
    "kirocrew-pipeline-conductor", "kirocrew-ledger-conductor", "kirocrew-security-conductor",
    "kirocrew-worker", "kirocrew-knowledge", "kirocrew-research", "kirocrew-heartbeat",
})
# apps/bridges.py:118-133 + :1208: an app skill is linked at
# ~/.kiro/crew/skills/<app>/<basename of its app.json skills entry>.
SKILL_URI = re.compile(r"skill://~/\.kiro/crew/skills/" + re.escape(APP) + r"/([^/]+)/SKILL\.md")


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def agent_files() -> list[Path]:
    files = sorted(ROOT.glob("agents/*.json")) + sorted(ROOT.glob("modules/*/agents/*.json"))
    assert files, "no agent files found"
    return files


AGENT_FILES = agent_files()
IDS = [rel(p) for p in AGENT_FILES]
MANIFEST = read(ROOT / "app.json")


def specs() -> dict[str, dict]:
    return {read(p)["name"]: read(p) for p in AGENT_FILES}


def names() -> set[str]:
    return set(specs())


def skill_registry() -> dict[str, str]:
    return {Path(s).name: s for s in MANIFEST["skills"]}


# --- Core reader and registration ------------------------------------------------------


def test_agent_directories_and_manifest_list_the_same_files():
    listed = MANIFEST["agents"]
    assert len(listed) == len(set(listed)), "app.json lists an agent twice"
    assert set(listed) == set(IDS), {
        "on disk, not in app.json (never registered)": sorted(set(IDS) - set(listed)),
        "in app.json, not on disk": sorted(set(listed) - set(IDS)),
    }


@pytest.mark.parametrize("path", AGENT_FILES, ids=IDS)
def test_core_reader_and_registration_accept_the_file(path):
    raw = path.read_bytes()
    text = raw.decode("utf-8")  # agent_discovery.py:_read_agent_spec refuses non-UTF-8
    assert not raw.startswith(b"\xef\xbb\xbf"), "BOM: json.loads refuses it at registration"
    spec = json.loads(text)
    assert isinstance(spec, dict), "bridges.py skips a spec that is not a JSON object"
    found = PLACEHOLDER.findall(text)
    assert not found, f"bridges.py:818 drops a spec with unresolved placeholders {found}"
    unknown = set(spec) - CORE_SPEC_KEYS
    assert not unknown, f"keys no Core-shipped spec uses: {sorted(unknown)}"
    assert "skills" not in spec, "Core reads skills only from resources skill:// (agent_discovery.py:1175)"
    name = spec.get("name")
    assert isinstance(name, str) and AGENT_NAME.fullmatch(name), f"invalid agent name {name!r}"
    assert not ({"/", "\\", "\x00"} & set(name)) and name not in ("", ".", ".."), "bridges.py:1024-1031"
    assert name not in CORE_AGENT_NAMES, f"{name} shadows a Core agent"
    for key in ("description", "prompt", "model"):
        assert isinstance(spec.get(key), str) and spec[key].strip(), f"{key} must be a non-empty string"
    assert spec["model"] == "auto"
    for key in ("tools", "allowedTools", "resources"):
        value = spec.get(key)
        assert isinstance(value, list) and all(isinstance(v, str) for v in value), f"{key} must be list[str]"
        assert len(value) == len(set(value)), f"{key} has a duplicate"
    assert spec.get("includeMcpJson") is False


def test_names_are_unique_match_their_files_and_link_names_do_not_collide():
    seen: dict[str, str] = {}
    for path in AGENT_FILES:
        name = read(path)["name"]
        assert name not in seen, f"{name} declared by {seen.get(name)} and {rel(path)}"
        seen[name] = rel(path)
        assert path.stem == name, f"{rel(path)} declares {name}"
    links = [f"{APP}--{n}.json" for n in seen]  # bridges.py:136-148 _safe_link_name
    assert len(links) == len(set(links))


@pytest.mark.parametrize("path", AGENT_FILES, ids=IDS)
def test_every_tool_is_a_real_core_or_kiro_cli_tool(path):
    spec = read(path)
    tools, allowed = spec["tools"], spec["allowedTools"]
    for tool in tools:
        if tool.startswith("@"):
            server, _, verb = tool[1:].partition("/")
            assert server in MANAGED_SERVERS, f"{tool}: no such host-managed server (agent.py:1233)"
            # includeMcpJson is false and no mcpServers ship, so only a managed ref resolves
            # (bridges.py:676-716); anything else is silently never mounted.
            assert verb, f"{tool}: whole-server grant; name the tool"
            assert verb in MANAGED_TOOLS.get(server, ()), f"{tool}: {server} has no tool {verb!r}"
        else:
            assert tool in BUILTIN_TOOLS, f"{tool}: not a kiro-cli builtin Core knows"
    assert set(allowed) <= set(tools), f"allowedTools not in tools: {sorted(set(allowed) - set(tools))}"
    # An auto-approved @ref never reaches the PreToolUse gate (bridges.py:467-486).
    assert not [t for t in allowed if t.startswith("@")], "an MCP verb is auto-approved"
    assert "mcpServers" not in spec


@pytest.mark.parametrize("path", AGENT_FILES, ids=IDS)
def test_every_skill_resource_resolves_to_a_skill_this_app_ships(path):
    spec = read(path)
    registry = skill_registry()
    assert spec["resources"], "no skill mapped"
    for uri in spec["resources"]:
        match = SKILL_URI.fullmatch(uri)
        assert match, f"{uri}: not this app's skill link path"
        skill = match.group(1)
        assert skill in registry, f"{uri}: no app.json skill named {skill}"
        folder = ROOT / registry[skill]
        body = (folder / "SKILL.md").read_text(encoding="utf-8")
        front = re.match(r"^---\n(.*?)\n---\n", body, re.S)
        assert front and re.search(r"^name:\s*" + re.escape(skill) + r"\s*$", front.group(1), re.M), (
            f"{registry[skill]}/SKILL.md front matter does not name {skill}"
        )


def test_skill_registry_link_names_do_not_collide():
    basenames = [Path(s).name for s in MANIFEST["skills"]]  # bridges.py:1208
    assert len(basenames) == len(set(basenames)), "two app.json skills share a link name"
    for entry in MANIFEST["skills"]:
        assert (ROOT / entry / "SKILL.md").is_file(), entry


# --- Folders, routing and rosters ------------------------------------------------------


def test_folder_defaults_and_layout_agents_exist():
    shipped = names()
    for row in read(ROOT / "setup/session-folders.json")["folders"]:
        assert row["default_agent"] is None or row["default_agent"] in shipped, row
    aws = CHECKOUT / "software-engineering-control" / "aws" / "agents" / "aws-operator-swe.json"
    for node in read(ROOT / "workspace/layout.v1.json")["nodes"]:
        if node["app"] == APP:
            assert node["agent"] in shipped, node
        else:
            assert node["app"] == "software-engineering-control" and node["agent"] == "aws-operator-swe", node
            assert aws.is_file(), aws
            assert read(aws)["name"] == "aws-operator-swe"


def _team(text: str, heading: str) -> dict[str, str]:
    """``- a, b: what`` lines of the first list under *heading*, as agent -> what (Venture 0.18.0: no folder)."""
    rows: dict[str, str] = {}
    started = False
    for line in text.split(heading, 1)[1].splitlines():
        match = re.match(r"^- (`?[a-z0-9-]+`?(?:, `?[a-z0-9-]+`?)*): (.+)$", line.strip())
        if not match:
            if started and (not line.strip() or not line.startswith(" ")):
                break  # the list ended
            continue
        started = True
        for agent in match.group(1).split(","):
            agent = agent.strip().strip("`")
            assert agent not in rows, f"{agent} listed twice under {heading!r}"
            rows[agent] = match.group(2).strip()
    return rows


def test_conductor_team_list_names_every_agent():
    prompt = specs()[CONDUCTOR]["prompt"]
    team = _team(prompt, "Your team")
    assert set(team) == names() - {CONDUCTOR}, {
        "missing": sorted(names() - {CONDUCTOR} - set(team)),
        "unknown": sorted(set(team) - names()),
    }
    # Venture 0.18.0: the list names no folder; tools/folder_for.py files each chat by its piece of work.
    assert not [what for what in team.values() if what.startswith("Venture/")]


def test_skill_routing_names_every_agent_the_conductor_names():
    routed: dict[str, str] = {}
    for skill in ROUTING_SKILLS:
        text = (ROOT / skill).read_text(encoding="utf-8")
        if ROUTING_HEADING in text:
            for agent, what in _team(text, ROUTING_HEADING).items():
                assert agent not in routed, f"{agent} routed twice"
                routed[agent] = what
    assert set(routed) == names(), {
        "missing": sorted(names() - set(routed)),
        "unknown": sorted(set(routed) - names()),
    }
    team = _team(specs()[CONDUCTOR]["prompt"], "Your team")
    assert set(routed) == set(team) | {CONDUCTOR}
    assert routed[CONDUCTOR].startswith("the front desk in Venture/Conductor")


def test_organization_roster_matches_the_agent_files():
    org = read(ROOT / "company/organization.v1.json")["organization"]
    agents = {a["id"]: a for a in org["agents"]}
    assert len(agents) == len(org["agents"]), "organization lists an agent twice"
    assert set(agents) == names(), {
        "missing": sorted(names() - set(agents)),
        "unknown": sorted(set(agents) - names()),
    }
    departments = {d["id"] for d in org["departments"]}
    index = {r["agentId"]: r for r in read(ROOT / "company/suite-display-index.v2.json")["agents"]}
    for name, row in agents.items():
        assert row["departmentId"] in departments, f"{name}: unknown department {row['departmentId']}"
        assert row["departmentId"] == index[name]["departmentId"], f"{name}: department differs from the display index"
    assert {r["departmentId"] for r in index.values()} <= departments
    capabilities = {c["id"] for c in org["capabilities"]}
    for row in org["agents"] + org["departments"]:
        assert set(row["capabilityIds"]) <= capabilities, f"{row['id']}: unknown capability"
    assert org["counts"]["agents"] == len(org["agents"])
    assert org["counts"]["departments"] == len(org["departments"])


def test_display_index_lists_every_agent_file_once():
    rows = read(ROOT / "company/suite-display-index.v2.json")["agents"]
    assert sorted(r["agentId"] for r in rows) == sorted(names())
    for row in rows:
        assert (ROOT / row["agentPath"]).is_file() and read(ROOT / row["agentPath"])["name"] == row["agentId"]


# The preserved operating index keeps the names it was written with (Venture 0.11.0 removed 14 of
# them); it is history, like the change log, and test_r20_apple_roles.HISTORY spares it the same way.
ROSTER_HISTORY = {"company/suite-operating-index.v1.json"}


def _roster_refs():
    """Every agent a roster, ledger, SOP or coverage row names, with where it was named."""
    refs: list[tuple[str, str]] = []
    for path in sorted(ROOT.glob("company/*.json")) + sorted(ROOT.glob("data/*.json")) + sorted(
        ROOT.glob("modules/*/company/*.json")) + sorted(ROOT.glob("modules/*/data/*.json")):
        if rel(path) in ROSTER_HISTORY:
            continue
        data = read(path)
        for key in ("agents", "roles", "roleSpecializations"):
            for row in data.get(key, []) if isinstance(data, dict) else []:
                if isinstance(row, dict) and isinstance(row.get("agentId"), str):
                    refs.append((rel(path), row["agentId"]))
    for sop in MANIFEST["sops"]:
        for owner in re.findall(r"owner_agent: (\S+)", (ROOT / sop).read_text(encoding="utf-8")):
            refs.append((sop, owner))
    for domain in read(ROOT / "workspace/coverage.v1.json")["domains"]:
        refs.append(("workspace/coverage.v1.json", domain["owner"]))
    return refs


def test_rosters_sops_and_coverage_name_only_shipped_agents():
    shipped = names()
    ghosts = sorted({(where, who) for where, who in _roster_refs() if who not in shipped and who != "aws-operator-swe"})
    assert not ghosts, f"names with no agent file: {ghosts}"


# Feature names no installed Core or app ships (a search of the installed 0.8.0.6 tree and
# every app.json displayName finds none), so an agent told to use one cannot (R14 V-55).
ABSENT_FEATURES = ("Research Desk",)


@pytest.mark.parametrize("path", AGENT_FILES + [ROOT / s / "SKILL.md" for s in MANIFEST["skills"]],
                         ids=IDS + [s + "/SKILL.md" for s in MANIFEST["skills"]])
def test_no_prompt_or_skill_sends_an_agent_to_a_feature_that_does_not_exist(path):
    text = path.read_text(encoding="utf-8")
    assert not [f for f in ABSENT_FEATURES if f in text]
