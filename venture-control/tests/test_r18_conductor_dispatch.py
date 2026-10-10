"""R18 V2: the Venture conductor starts its agents, and every start waits for a yes.

Route (Core 0.8.0.6, read-only): an app agent may declare per-tool
``@kirocrew-dashboard/<verb>`` refs in ``tools`` and Core materializes the host
server for them (``apps/bridges.py`` ``_materialize_managed_refs``); a verb that is
in ``tools`` but not ``allowedTools`` passes ``hooks.on_tool_call``, the approval
gate (``agent.py`` "Every withheld verb stays MOUNTED"). Only an App Kit slot
(``_app`` set) is refused ``app_scoped_caller``; the conductor runs in a chat the
person opens. ``permissions.spawn`` and ``mcpTools`` gate the app BACKEND, not an
agent's tools, so ``app.json`` keeps both off.

Source contracts only: they prove the files agree, not that Core mounted a tool,
that an approval prompt appeared, or that a session was started.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECKOUT = ROOT.parent
CONDUCTOR = "venture-control-conductor"
SESSION_TOOLS = ["@kirocrew-dashboard/session_create", "@kirocrew-dashboard/session_send"]
READ_ONLY = {"fs_read", "grep", "glob", "code", "thinking"}
# Names that start or steer other work. None of them may ever be auto-approved, and
# only the conductor may hold the two session verbs.
DISPATCH = re.compile(r"session|spawn|subagent|dispatch|delegate|task_run|workflow|cron|@", re.I)
URI = re.compile(r"skill://~/\.kiro/crew/skills/venture-control/([a-z0-9-]+)/SKILL\.md")
TEAM_HEADER = "Your team (agent -> folder: what it does):\n"
NEW_ROLES = {
    "sales-lead": "- sales-lead -> Venture/Business & Clients/Sales: sales pipeline.",
    "customer-success-lead": (
        "- customer-success-lead -> Venture/Business & Clients/Customer Success: "
        "support and customer success."
    ),
    "legal-contracts-reviewer": (
        "- legal-contracts-reviewer -> Venture/Control/Legal & Contracts: drafts and reviews "
        "contracts for Luis or a lawyer; never signs, accepts or gives legal advice."
    ),
}


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def agent_files():
    """Every agent file on disk, read from the directories rather than a fixed list."""
    paths = sorted(ROOT.glob("agents/*.json")) + sorted(ROOT.glob("modules/*/agents/*.json"))
    return {json.loads(p.read_text(encoding="utf-8"))["name"]: p for p in paths}


def conductor():
    return read(f"agents/{CONDUCTOR}.json")


def team_lines():
    prompt = conductor()["prompt"]
    assert TEAM_HEADER in prompt, "the conductor prompt has no team list"
    block = prompt.split(TEAM_HEADER, 1)[1].split("\n\n", 1)[0]
    lines = block.splitlines()
    assert lines and all(line.startswith("- ") for line in lines), block
    return lines


def parse(line):
    agents, rest = line[2:].split(" -> ", 1)
    folder, what = rest.split(": ", 1)
    return [a.strip() for a in agents.split(",")], folder, what


# -- the chosen route ----------------------------------------------------------


def test_conductor_holds_exactly_the_two_session_verbs_and_none_is_auto_approved():
    spec = conductor()
    dashboard = [t for t in spec["tools"] if t.startswith("@")]
    assert dashboard == SESSION_TOOLS
    assert set(spec["allowedTools"]) <= READ_ONLY
    assert not set(spec["allowedTools"]) & set(SESSION_TOOLS)
    assert "fs_write" not in spec["tools"] and spec["includeMcpJson"] is False


def test_app_manifest_does_not_widen_the_backend_for_this_route():
    perms = read("app.json")["permissions"]
    assert perms["spawn"] is False and perms["mcpTools"] == []
    assert perms.get("sessionApproval") is not True and perms.get("jobs") is not True


def test_conductor_prompt_describes_the_gated_start_and_the_refusal_fallback():
    prompt = conductor()["prompt"]
    for needle in (
        "session_create",
        "session_send",
        "Every start waits for Luis's explicit yes.",
        "never omit agent: an omitted agent inherits yours",
        "Use only folder paths from setup/session-folders.json",
        "Never send to any other session.",
        "write a handoff instead (exact agent name, target folder, seed text)",
        "kirocrew-conductor",
        "every execute_bash, session_create and session_send call waits for the person's yes",
    ):
        assert needle in prompt, needle
    for stale in ("no spawn permission, so you cannot dispatch sessions", "and it spawns nothing"):
        assert stale not in prompt, stale


def test_conductor_skill_line_equals_its_resources():
    spec = conductor()
    last = spec["prompt"].rstrip().splitlines()[-1]
    skills = [URI.fullmatch(u).group(1) for u in spec["resources"]]
    assert last == "App-local skill references: " + ", ".join(skills) + "."


# -- no session or dispatch tool is auto-approved, and no other agent gained one ----


@pytest.mark.parametrize("name", sorted(agent_files()))
def test_no_agent_auto_approves_a_session_or_dispatch_tool(name):
    spec = json.loads(agent_files()[name].read_text(encoding="utf-8"))
    assert not [t for t in spec["allowedTools"] if DISPATCH.search(t)], name
    assert "mcpServers" not in spec and "toolsSettings" not in spec and "hooks" not in spec


@pytest.mark.parametrize("name", sorted(set(agent_files()) - {CONDUCTOR}))
def test_no_other_agent_holds_a_session_or_dispatch_tool(name):
    spec = json.loads(agent_files()[name].read_text(encoding="utf-8"))
    assert not [t for t in spec["tools"] if DISPATCH.search(t)], name


# -- the team list --------------------------------------------------------------


def test_team_list_names_every_agent_file_once():
    named = [a for line in team_lines() for a in parse(line)[0]]
    assert len(named) == len(set(named)), "an agent is listed twice"
    assert set(named) == set(agent_files()) - {CONDUCTOR}


def test_team_folders_are_declared_session_folders_and_match_folder_defaults():
    folders = {f["path"]: f["default_agent"] for f in read("setup/session-folders.json")["folders"]}
    by_agent = {}
    for line in team_lines():
        agents, folder, what = parse(line)
        assert folder in folders, f"{folder} is not in setup/session-folders.json"
        assert folder.startswith("Venture/") and what.strip()
        for agent in agents:
            by_agent[agent] = folder
    for path, agent in folders.items():
        if agent and agent != CONDUCTOR:
            assert by_agent.get(agent) == path, f"{agent} owns {path} but the team list files it elsewhere"


@pytest.mark.parametrize("name", sorted(NEW_ROLES))
def test_each_new_role_has_its_own_line(name):
    assert NEW_ROLES[name] in team_lines()


# -- ledgers pin the conductor ----------------------------------------------------


def test_conductor_is_re_pinned_in_every_ledger():
    rel = f"agents/{CONDUCTOR}.json"
    spec = conductor()
    sha = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
    index = [r for r in read("company/suite-display-index.v2.json")["agents"] if r["agentId"] == CONDUCTOR]
    assert len(index) == 1
    assert index[0]["sourceSha256"] == sha and index[0]["declaredToolAccess"] == spec["tools"]
    assert index[0]["toolBindingState"] == "unbound"
    ext = [r for r in read("company/workspace-extension.v1.json")["agents"] if r["agentId"] == CONDUCTOR]
    assert len(ext) == 1 and ext[0]["declaredToolAccess"] == spec["tools"]
    dist = text("ui/dist/index.mjs")
    block = dist.split(f'agentId: "{CONDUCTOR}",', 1)[1].split("sourceSha256:", 1)
    assert block[1].lstrip().startswith(f'"{sha}"')
    access = re.search(r"declaredToolAccess: \[(.*?)\]", block[0], re.S).group(1)
    assert re.findall(r'"([^"]+)"', access) == spec["tools"]


# -- docs ---------------------------------------------------------------------------


def test_readme_agents_paragraph_describes_gated_starts():
    agents = text("README.md").split("## Agents", 1)[1].split("\n## ", 1)[0]
    flat = " ".join(agents.split())
    for needle in ("session_create", "session_send", "never auto-approved", "kirocrew-conductor"):
        assert needle in flat, needle
    assert "never dispatches sessions itself" not in flat
    assert "No agent has a network, MCP or AWS tool" not in flat


def test_venture_control_skill_documents_the_start_procedure():
    skill = text("skills/venture-control/SKILL.md")
    section = skill.split("## Starting agent sessions", 1)
    assert len(section) == 2, "the skill has no start procedure"
    body = " ".join(section[1].split("\n## ", 1)[0].split())
    for needle in ("session_create", "session_send", "explicit yes", "setup/session-folders.json",
                   "kirocrew-conductor", "app_scoped_caller"):
        assert needle in body, needle


# -- the repository verifier accepts this route and only this route ----------------


def _verifier():
    spec = importlib.util.spec_from_file_location("v2_verify_single_venture", CHECKOUT / "tools/verify_single_venture.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mutated(module, filename, change):
    real = module.read

    def fake(path):
        data = real(path)
        if Path(path).name == filename:
            data = copy.deepcopy(data)
            change(data)
        return data
    return fake


def test_verifier_accepts_the_shipped_conductor():
    _verifier().check(CHECKOUT)


@pytest.mark.parametrize("filename, change, message", [
    (f"{CONDUCTOR}.json", lambda s: s["allowedTools"].append(SESSION_TOOLS[0]), "session start auto-approved"),
    (f"{CONDUCTOR}.json", lambda s: s["allowedTools"].append(SESSION_TOOLS[1]), "session start auto-approved"),
    (f"{CONDUCTOR}.json", lambda s: s["tools"].append("@kirocrew-dashboard/chat_folder_create"), "unexpected source grant"),
    (f"{CONDUCTOR}.json", lambda s: s["tools"].append("@kirocrew-dashboard/session_stop"), "unexpected source grant"),
    (f"{CONDUCTOR}.json", lambda s: s["tools"].append("@kirocrew-dashboard"), "unexpected source grant"),
    ("chief-of-staff.json", lambda s: s["tools"].append(SESSION_TOOLS[0]), "unexpected source grant"),
    ("finance-lead.json", lambda s: s["tools"].append(SESSION_TOOLS[1]), "unexpected source grant"),
])
def test_verifier_refuses_any_other_session_grant(monkeypatch, filename, change, message):
    module = _verifier()
    monkeypatch.setattr(module, "read", _mutated(module, filename, change))
    with pytest.raises(ValueError, match=message):
        module.check(CHECKOUT)
