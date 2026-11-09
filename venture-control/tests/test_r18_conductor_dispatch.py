"""R18 V2: the Venture conductor starts its agents, and every start waits for a yes.

Route (Core 0.8.0.6, read-only): an app agent may declare per-tool
``@kirocrew-dashboard/<verb>`` refs in ``tools`` and Core materializes the host
server for them (``apps/bridges.py`` ``_materialize_managed_refs``); a verb that is
in ``tools`` but not ``allowedTools`` passes ``hooks.on_tool_call``, the approval
gate (``agent.py`` "Every withheld verb stays MOUNTED"). Only an App Kit slot
(``_app`` set) is refused ``app_scoped_caller``; the conductor runs in a chat the
person opens. ``permissions.spawn`` gates the app BACKEND, so ``app.json`` keeps it off.
Venture 0.18.2: ``permissions.mcpTools`` is NOT backend-only. KiroCrew 0.12.0.9
(``apps/permissions.py`` ``managed_tool_exclusion``, applied in ``apps/bridges_agents.py``)
withholds from every app agent each host-managed tool the list does not name, by bare
tool name, and an empty list withholds nothing. So it names exactly the conductor's four verbs.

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
# Venture 0.18.0: the two tag verbs that put the role tag on a chat the conductor starts.
TAG_TOOLS = ["@kirocrew-dashboard/chat_tag_assign", "@kirocrew-dashboard/chat_tag_create"]
READ_ONLY = {"fs_read", "grep", "glob", "code", "thinking"}
# Names that start or steer other work. None of them may ever be auto-approved, and
# only the conductor may hold the two session verbs and the two tag verbs.
DISPATCH = re.compile(r"session|spawn|subagent|dispatch|delegate|task_run|workflow|cron|@", re.I)
URI = re.compile(r"skill://~/\.kiro/crew/skills/venture-control/([a-z0-9-]+)/SKILL\.md")
TEAM_HEADER = "Your team (agent: what it does; folder_for.py picks the folder):\n"
# Venture 0.18.0: one chat folder per piece of work (data/roster.v1.json folderRule); the role is a tag, and
# the team list names no folder.
NEW_ROLES = {
    "sales-lead": "- sales-lead: the sales pipeline, discovery calls, proposals and outreach drafts.",
    "customer-success-lead": "- customer-success-lead: support, retainers and referrals.",
    "legal-contracts-reviewer": (
        "- legal-contracts-reviewer: drafts and reviews contracts and NDAs for Luis or a "
        "qualified lawyer; never signs, accepts or gives legal advice."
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
    agents, what = line[2:].split(": ", 1)
    return [a.strip() for a in agents.split(",")], what


# -- the chosen route ----------------------------------------------------------


def test_conductor_holds_exactly_the_session_and_tag_verbs_and_none_is_auto_approved():
    spec = conductor()
    dashboard = [t for t in spec["tools"] if t.startswith("@")]
    assert dashboard == SESSION_TOOLS + TAG_TOOLS
    assert set(spec["allowedTools"]) <= READ_ONLY
    assert not set(spec["allowedTools"]) & set(SESSION_TOOLS + TAG_TOOLS)
    assert "fs_write" not in spec["tools"] and spec["includeMcpJson"] is False


def test_app_manifest_does_not_widen_the_backend_for_this_route():
    perms = read("app.json")["permissions"]
    assert perms["spawn"] is False
    assert perms["mcpTools"] == sorted(t.split("/", 1)[1] for t in SESSION_TOOLS + TAG_TOOLS)
    assert perms.get("sessionApproval") is not True and perms.get("jobs") is not True


def test_conductor_prompt_describes_the_gated_start_and_the_refusal_fallback():
    prompt = conductor()["prompt"]
    for needle in (
        "session_create",
        "session_send",
        "Every start waits for Luis's explicit yes.",
        "never omit agent: an omitted agent inherits yours",
        "never type a folder by hand and never make a folder for a role, a goal or a task",
        "tools/folder_for.py --agent <agent> --client <client> --project <project> --json",
        "chat_tag_assign with the session key session_create returned and the tag that folder_for printed",
        "then chat_tag_assign with the id chat_tag_create returned, not with the name",
        "Never send to any other session.",
        "write a handoff instead (exact agent name, target folder, tag, seed text)",
        "kirocrew-conductor",
        "every execute_bash, session_create, session_send, chat_tag_assign and chat_tag_create call waits for "
        "the person's yes",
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


def test_team_list_names_no_folder_and_every_agent_has_its_declared_folder():
    # Venture 0.18.0: the declared tree is the session-folders kit's (one folder per agent, for opening a
    # specialist by hand); chats are filed by piece of work through tools/folder_for.py.
    folders = {f["path"]: f["default_agent"] for f in read("setup/session-folders.json")["folders"]}
    agents = sorted(set(agent_files()) - {CONDUCTOR})
    assert folders == {"Venture": None, "Venture/Conductor": CONDUCTOR, **{f"Venture/{a}": a for a in agents}}
    for line in team_lines():
        names, what = parse(line)
        assert what.strip() and " -> " not in line
        assert "Venture/" not in what or "Venture/{client}--{project}" in what, line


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
    (f"{CONDUCTOR}.json", lambda s: s["allowedTools"].append(TAG_TOOLS[0]), "session start auto-approved"),
    (f"{CONDUCTOR}.json", lambda s: s["allowedTools"].append(TAG_TOOLS[1]), "session start auto-approved"),
    (f"{CONDUCTOR}.json", lambda s: s["tools"].append("@kirocrew-dashboard/chat_tag_update"), "unexpected source grant"),
    (f"{CONDUCTOR}.json", lambda s: s["tools"].append("@kirocrew-dashboard/chat_folder_create"), "unexpected source grant"),
    (f"{CONDUCTOR}.json", lambda s: s["tools"].append("@kirocrew-dashboard/session_stop"), "unexpected source grant"),
    (f"{CONDUCTOR}.json", lambda s: s["tools"].append("@kirocrew-dashboard"), "unexpected source grant"),
    ("chief-of-staff.json", lambda s: s["tools"].append(SESSION_TOOLS[0]), "unexpected source grant"),
    ("finance-lead.json", lambda s: s["tools"].append(SESSION_TOOLS[1]), "unexpected source grant"),
    ("sales-lead.json", lambda s: s["tools"].append(TAG_TOOLS[0]), "unexpected source grant"),
])
def test_verifier_refuses_any_other_session_grant(monkeypatch, filename, change, message):
    module = _verifier()
    monkeypatch.setattr(module, "read", _mutated(module, filename, change))
    with pytest.raises(ValueError, match=message):
        module.check(CHECKOUT)
