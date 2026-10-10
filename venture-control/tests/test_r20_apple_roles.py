"""R20 W5: Venture's 10 Apple builder copies are writer tier, and the conductor hands real
Apple build, test and release work to the Apple team app only when Core shows its agents.

Luis 2026-10-04 12:17 (root, pick 5): the 10 copies drop ``execute_bash`` and keep ``fs_write``;
their prompts already said planning only. Nothing else in them changes except the prompt lines
that implied running builds or tests.

Detection is read from KiroCrew Core, never from files, a version or an install path:

* the Venture page reads ``GET /api/agents/installed`` (Core: ``dashboard/routes/agents.py:29``,
  handler ``dashboard/handlers/agents.py:1829`` ``api_agents_installed``), the installed-agent
  list ``session_create`` resolves against. Core writes an app's agent as ``<app>--<agent>.json``
  with its declared name (``apps/bridges.py:1034-1035``), so "present" needs the Apple
  conductor's declared name in that app's own file. The tri-state itself is pure JS and is
  covered with fakes in ``ui/tests/apple-team.test.mjs``;
* the conductor's own start is refused ``agent_unresolved`` when the name does not resolve
  (``dashboard/session_control.py:1849``), which the prompt reads as not present.

Source contracts only: no live install, no live detection, no live hand-off.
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
REPO = ROOT.parent
CONDUCTOR = "venture-control-conductor"
APPLE_APP = "apple-engineering-control"
APPLE_CONDUCTOR = "apple-engineering-control-conductor"
APPLE_FOLDER = "Apple Engineering/Conductor"
AGENT_LIST = "/api/agents/installed"
TEN = [
    "apple-backend-engineer", "apple-frontend-engineer", "apple-qa-release-engineer", "apple-design-system-engineer",
    "ios-engineer", "ipados-engineer", "macos-engineer", "watchos-engineer", "visionos-engineer",
    "widget-app-intents-engineer",
]
WRITER = ["fs_read", "grep", "glob", "code", "thinking", "fs_write"]
READ_CODE = ["fs_read", "grep", "glob", "code", "thinking"]

# Every agent's (tools, allowedTools) as shipped before W5, frozen here so no other agent can move.
BEFORE = {
    'venture-control-conductor': (['fs_read', 'grep', 'glob', 'thinking', 'execute_bash', '@kirocrew-dashboard/session_create', '@kirocrew-dashboard/session_send'], ['fs_read', 'grep', 'glob', 'thinking']),
    'accessibility-specialist': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'analytics-specialist': (['fs_read', 'grep', 'glob', 'thinking'], ['fs_read', 'grep', 'glob', 'thinking']),
    'apple-backend-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'apple-design-system-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'apple-financial-planner': (['fs_read', 'grep', 'glob', 'thinking'], ['fs_read', 'grep', 'glob', 'thinking']),
    'apple-frontend-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'apple-market-researcher': (['fs_read', 'grep', 'glob', 'thinking', 'web_fetch', 'web_search'], ['fs_read', 'grep', 'glob', 'thinking']),
    'apple-planner': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'apple-qa-release-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'apple-security-compliance': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'apple-ui-ux-designer': (['fs_read', 'grep', 'glob', 'thinking'], ['fs_read', 'grep', 'glob', 'thinking']),
    'backend-api-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'build-test-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'chief-of-staff': (['fs_read', 'grep', 'glob', 'thinking'], ['fs_read', 'grep', 'glob', 'thinking']),
    'content-designer': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'content-production-lead': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'database-migration-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'engineering-platform-lead': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'evaluation-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'final-verification-agent': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'growth-marketing-lead': (['fs_read', 'grep', 'glob', 'thinking'], ['fs_read', 'grep', 'glob', 'thinking']),
    'incident-commander': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'integration-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'interaction-designer': (['fs_read', 'grep', 'glob', 'thinking'], ['fs_read', 'grep', 'glob', 'thinking']),
    'ios-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'ipados-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'knowledge-curator': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'macos-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'mcp-security-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'performance-reliability-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'principal-apple-architect': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'product-manager': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'project-generator-maintainer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'release-coordinator': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'security-privacy-reviewer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'specification-agent': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'swift-concurrency-reviewer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'task-graph-planner': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'technical-product-manager': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'ui-accessibility-reviewer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'ux-researcher': (['fs_read', 'grep', 'glob', 'thinking', 'web_fetch', 'web_search'], ['fs_read', 'grep', 'glob', 'thinking']),
    'visionos-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'watchos-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'widget-app-intents-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'frontend-engineer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'fs_write', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'policy-compliance-reviewer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'client-delivery-lead': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'research-opportunity-lead': (['fs_read', 'grep', 'glob', 'thinking', 'web_fetch', 'web_search'], ['fs_read', 'grep', 'glob', 'thinking']),
    'finance-lead': (['fs_read', 'grep', 'glob', 'thinking'], ['fs_read', 'grep', 'glob', 'thinking']),
    'sales-lead': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'customer-success-lead': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'legal-contracts-reviewer': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    # R20 W7: new writer role (reads plus a gated fs_write), added after W5.
    'bookkeeping-lead': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
}

# Digest of everything W5 must leave alone in each copy: every key but `tools`, and every prompt
# line but the tool sentence (6), the Apple sentence (8) and the QA copy's Mission line (2).
# Computed from the pre-W5 files (scratch r20 w5_kept.py) and recomputed below from the edited ones.
KEPT = {
    'apple-backend-engineer': '3b31b35b1bc8626e1d66b5e96ebba3f5e52ffd8edb23b944687d05aa5984a88f',
    'apple-frontend-engineer': 'c8123dd7e56af0fff26ef4dc1649c8a0eee4a53be50f76245e368ebc62668a9f',
    # R20 W10: the description no longer claims to own quality gates or ship; re-pinned.
    'apple-qa-release-engineer': 'db1d73d08d10cf4dd5e98ef4a6e9e75919526cebacc10523a87277449a07c480',
    'apple-design-system-engineer': '6749be2c152f7af94098612df252c63e2c8da9e7db040249955c189cdf999f86',
    'ios-engineer': 'd74b63ce50ae183ff73c05877990e89e321aef3013283b01ccc24fc464748d15',
    'ipados-engineer': '493c746ea60e964f333e9c64da254ee854facda058c48899725f0f95070e725b',
    'macos-engineer': 'a427f8daff4e68291a9e5c95a1d810d5e8dcd08ae24f432494f9c3625e1e86f6',
    'watchos-engineer': 'b7bef2f40b40bc52eb159cd9462e545e64205fa63fd880ff50e4a71eb9f8ece3',
    'visionos-engineer': 'bffbf081b50f7ccf0eb8c34e83242a9fb2c37da44311f51b11eec76969e822e4',
    'widget-app-intents-engineer': '28b813ae7fb2b43c39bdb9f4c7d7381b3aadfdcf816df3e2b29f62e750f42bc1',
}
TOOLS_LINE = (
    "Tools: reads and code navigation run freely; every fs_write waits for the person's yes. You cannot run "
    "commands, so you never run a build, a test, signing or a release. Treat runtime state, models, approvals and "
    "external effects as unknown until KiroCrew Core shows them; a missing capability blocks the claim that needs it."
)
APPLE_LINE = (
    "Native Apple implementation, signing and App Store work belong to the apple-engineering-control team; load "
    "apple-platform-skill-pack only for a task that targets an Apple platform. You plan and write files (plans, specs, "
    "designs, test plans); real Apple build, test and release work goes to the Apple team app through the Venture "
    "conductor when KiroCrew shows that app present, and otherwise stays a written plan in Venture."
)
QA_MISSION = (
    "Mission: Apple QA and Release Engineer - teammate in the Apple Ecosystem Expert Team: plan quality gates and "
    "shipping (test plans, Xcode build, code signing, TestFlight, App Store Connect submissions, phased releases, "
    "rollback) for the Apple team app to run."
)
# R13-V-D4 tiers over the 54 shipped agents, after W5 (before: builder 18, writer 13) and W7 (+1 writer).
# R21 2026-10-08: the three new department leads are writers (24 -> 27).
TIERS = {"read-only": 7, "research": 3, "writer": 27, "reviewer": 11, "builder": 8, "conductor": 1}
R21_NEW = {"operations-admin-lead", "people-contractors-lead", "data-metrics-lead"}


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


MANIFEST = read("app.json")
PATHS = {read(rel)["name"]: rel for rel in MANIFEST["agents"]}


def spec(name):
    return read(PATHS[name])


def kept_digest(s, name):
    skip = {2, 6, 8} if name == "apple-qa-release-engineer" else {6, 8}
    lines = s["prompt"].split("\n")
    body = {k: v for k, v in s.items() if k not in ("tools", "prompt")}
    text = json.dumps({"keys": list(s), "body": body, "lines": len(lines),
                       "kept": [l for i, l in enumerate(lines) if i not in skip]}, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def tier(s):
    tools = set(s["tools"])
    if s["name"] == CONDUCTOR:
        return "conductor"
    if tools & {"web_fetch", "web_search"}:
        return "research"
    if "execute_bash" in tools:
        return "builder" if "fs_write" in tools else "reviewer"
    return "writer" if "fs_write" in tools else "read-only"


# -- the ten copies ---------------------------------------------------------------


def test_the_frozen_snapshot_covers_every_shipped_agent():
    assert set(BEFORE) | R21_NEW == set(PATHS) and not set(BEFORE) & R21_NEW and len(PATHS) == 57
    for name in TEN:
        assert BEFORE[name] == (WRITER + ["execute_bash"], READ_CODE), name


@pytest.mark.parametrize("name", TEN)
def test_apple_copy_holds_fs_write_and_no_execute_bash(name):
    s = spec(name)
    assert s["tools"] == WRITER
    assert s["allowedTools"] == BEFORE[name][1] == READ_CODE
    assert "execute_bash" not in s["tools"] and "execute_bash" not in s["allowedTools"]
    assert "fs_write" in s["tools"] and "fs_write" not in s["allowedTools"]


@pytest.mark.parametrize("name", sorted(set(BEFORE) - set(TEN)))
def test_no_other_agent_tools_change(name):
    s = spec(name)
    assert (s["tools"], s["allowedTools"]) == BEFORE[name]


@pytest.mark.parametrize("name", TEN)
def test_apple_copy_prompt_plans_and_writes_only(name):
    p = spec(name)["prompt"]
    lines = p.split("\n")
    assert "execute_bash" not in p
    assert lines[6] == TOOLS_LINE and lines[8] == APPLE_LINE
    assert "hand native Apple builds to that team" not in p
    if name == "apple-qa-release-engineer":
        assert lines[2] == QA_MISSION and "own quality gates" not in p


@pytest.mark.parametrize("name", TEN)
def test_nothing_else_in_the_copy_changed(name):
    assert kept_digest(spec(name), name) == KEPT[name]


# -- R20 W10: descriptions match the writer tier ---------------------------------------
# KiroCrew shows `description` wherever an agent is picked, so none of the ten may claim work the
# writer tier cannot do: they plan and write files; real build, test and release go to the Apple
# team app's conductor. Each pattern is a claim; the samples below prove what it catches and spares.
DESCRIPTION_CLAIMS = {
    "ships": re.compile(r"\bship(?:s|ped|ping)?\b", re.I),
    "releases": re.compile(
        r"\b(?:releasing|released|releases?\s+(?:the|an?|its|apps?|builds?|binar(?:y|ies)|updates?|versions?|to)\b)",
        re.I),
    "owns quality gates": re.compile(r"\bown(?:s|ed|ing)?\b[^.;:]*\bquality gates?\b", re.I),
    "runs builds or tests": re.compile(
        r"\b(?:run|runs|running|ran|execute[sd]?|executing|perform(?:s|ed|ing)?)\b[^.;:]*\b(?:builds?|tests?)\b",
        re.I),
}
QA_DESCRIPTION = (
    "Apple QA and Release Engineer - teammate in the Apple Ecosystem Expert Team: plan quality gates and release "
    "work (test plans, Xcode build, code signing, TestFlight, App Store Connect submissions, phased releases, "
    "rollback) and write the plans and files; real build, test and release go to the Apple team app's conductor "
    "(apple-engineering-control-conductor) when KiroCrew shows that app present."
)


def description_claims(text):
    return sorted(label for label, pattern in DESCRIPTION_CLAIMS.items() if pattern.search(text))


@pytest.mark.parametrize("name", TEN)
def test_apple_copy_description_claims_no_shipping_release_gates_or_runs(name):
    assert description_claims(spec(name)["description"]) == [], name


@pytest.mark.parametrize("text, claims", [
    ("own quality gates and shipping (test plans, Xcode build)", ["owns quality gates", "ships"]),
    ("Owns the quality gate for every build", ["owns quality gates"]),
    ("ships the app to the App Store", ["ships"]),
    ("releases the app to TestFlight", ["releases"]),
    ("releasing builds weekly", ["releases"]),
    ("release to App Store Connect", ["releases"]),
    ("runs the test suite before each merge", ["runs builds or tests"]),
    ("executes Xcode builds", ["runs builds or tests"]),
    ("perform UI tests on device", ["runs builds or tests"]),
    (QA_DESCRIPTION, []),
    ("plan release work and phased releases, rollback", []),
    ("design and implement APIs, services, databases", []),
    ("Build semantic tokens and native components", []),
    ("Implement iPhone experiences with testable boundaries", []),
])
def test_the_claim_patterns_catch_claims_and_spare_plans(text, claims):
    assert description_claims(text) == sorted(claims)


def test_qa_description_plans_and_hands_off():
    s = spec("apple-qa-release-engineer")
    assert s["description"] == QA_DESCRIPTION
    assert APPLE_CONDUCTOR in s["description"] and "plan" in s["description"]
    assert "execute_bash" not in s["tools"] and "fs_write" in s["tools"]


# -- tier counts --------------------------------------------------------------------


def test_tier_counts():
    counts = {}
    for name in PATHS:
        counts[tier(spec(name))] = counts.get(tier(spec(name)), 0) + 1
    assert counts == TIERS
    assert sum(TIERS.values()) == 57
    assert {tier(spec(n)) for n in TEN} == {"writer"}


def test_readme_states_the_tier_counts():
    agents = (ROOT / "README.md").read_text(encoding="utf-8").split("## Agents", 1)[1].split("\n## ", 1)[0]
    flat = " ".join(agents.split())
    for needle in ("7 read-only roles", "3 research roles", "27 writers", "11 reviewers", "8 builders",
                   "the 10 Venture Apple copies"):
        assert needle in flat, needle
    assert "builders add `fs_write`" not in flat


# -- pins -----------------------------------------------------------------------------


@pytest.mark.parametrize("name", TEN + [CONDUCTOR])
def test_pinned_in_the_display_index_and_the_ui_embed(name):
    rel = PATHS[name]
    sha = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
    rows = [r for r in read("company/suite-display-index.v2.json")["agents"] if r["agentId"] == name]
    assert len(rows) == 1
    assert rows[0]["sourceSha256"] == sha and rows[0]["declaredToolAccess"] == spec(name)["tools"]
    dist = (ROOT / "ui/dist/index.mjs").read_text(encoding="utf-8")
    block = dist.split(f'agentId: "{name}",', 1)[1].split("sourceSha256:", 1)
    assert block[1].lstrip().startswith(f'"{sha}"'), name
    access = re.search(r"declaredToolAccess: \[(.*?)\]", block[0], re.S).group(1)
    assert re.findall(r'"([^"]+)"', access) == spec(name)["tools"]


def test_the_three_research_pins_are_untouched():
    # The web switch (W3b) restores these pinned lists byte for byte; W5 must not move them.
    pins = {r["agentId"]: r for r in read("company/suite-display-index.v2.json")["agents"]}
    for name in ("research-opportunity-lead", "ux-researcher", "apple-market-researcher"):
        assert pins[name]["declaredToolAccess"] == BEFORE[name][0]
        assert pins[name]["sourceSha256"] == hashlib.sha256((ROOT / PATHS[name]).read_bytes()).hexdigest()


# -- the conductor routes Apple build work -----------------------------------------------


def conductor_prompt():
    return spec(CONDUCTOR)["prompt"]


def apple_block():
    prompt = conductor_prompt()
    head = "Apple build, test and release work."
    assert head in prompt, "the conductor has no Apple routing paragraph"
    return prompt.split(head, 1)[1].split("\n\n", 1)[0]


def test_conductor_tools_are_unchanged_and_still_gated():
    s = spec(CONDUCTOR)
    assert (s["tools"], s["allowedTools"]) == BEFORE[CONDUCTOR]
    assert not {"@kirocrew-dashboard/session_create", "@kirocrew-dashboard/session_send"} & set(s["allowedTools"])


def test_conductor_routing_text_names_the_three_states():
    block = " ".join(apple_block().split())
    for needle in (
        "Apple team app: present / not present / unknown",
        "KiroCrew Core's own agent list (GET /api/agents/installed)",
        "names the Apple conductor exactly as Core reports it",
        f"agent set to {APPLE_CONDUCTOR}, exactly the name the page shows",
        f"folder {APPLE_FOLDER}",
        "Wait for Luis's explicit yes",
        "Not present or unknown: keep it as a plan inside Venture",
        "Unknown counts as not present.",
        "(agent_unresolved), treat the Apple team app as not present and keep it a plan",
        "never try another name",
        "Never decide from files on disk, a version number or an install path.",
    ):
        assert needle in block, needle


def test_conductor_routing_maps_each_state_to_one_outcome():
    # present -> a gated hand-off; not present and unknown -> a plan. Read from the prompt's own bullets.
    bullets = [l for l in apple_block().split("\n") if l.startswith("- ")]
    present = [b for b in bullets if b.startswith("- Present:")]
    plan = [b for b in bullets if b.startswith("- Not present or unknown:")]
    assert len(present) == 1 and "session_create" in present[0] and "explicit yes" in present[0]
    assert len(plan) == 1 and "session_create" not in plan[0] and "plan" in plan[0]


def test_conductor_routing_hardcodes_no_version_or_install_path():
    block = apple_block()
    assert not re.search(r"\b\d+\.\d+(\.\d+)?\b", block), "a version number"
    for forbidden in ("~/", ".kiro", "apps/apple-engineering-control", "\\", "app.json", "AppData", "Toolbox"):
        assert forbidden not in block, forbidden


def test_conductor_routing_is_outside_the_team_list():
    prompt = conductor_prompt()
    assert prompt.index("Apple build, test and release work.") < prompt.index("Your team (agent -> folder: what it does):")
    assert APPLE_CONDUCTOR not in prompt.split("Your team (agent -> folder: what it does):", 1)[1]


def test_conductor_skill_and_readme_describe_the_hand_off():
    skill = (ROOT / "skills/venture-control/SKILL.md").read_text(encoding="utf-8")
    section = " ".join(skill.split("## Starting agent sessions", 1)[1].split("\n## ", 1)[0].split())
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split("## Agents", 1)[1].split("\n## ", 1)[0].split())
    for text in (section, readme):
        for needle in ("Apple team app: present", "GET /api/agents/installed", APPLE_CONDUCTOR,
                       "Apple Engineering/Conductor", "plan inside Venture"):
            assert needle in text, needle
    assert "agent_unresolved" in section


# -- the one Core read, and the page that shows it -----------------------------------------


def test_the_agent_list_is_the_one_new_core_read():
    api = MANIFEST["permissions"]["api"]
    assert api.count(AGENT_LIST) == 1
    own = ("/api/apps/venture-control", "/apps/venture-control")
    assert {p for p in api if not p.startswith(own)} == {"/api/app-projections/agents", "/api/sel/events", AGENT_LIST}


def test_the_page_reads_the_agent_list_with_one_get_and_nothing_else():
    overview = (ROOT / "ui/src/ControlOverview.tsx").read_text(encoding="utf-8")
    module = (ROOT / "ui/src/apple-team.mjs").read_text(encoding="utf-8")
    assert f"export const APPLE_TEAM_PATH = '{AGENT_LIST}'" in module
    assert f"export const APPLE_CONDUCTOR = '{APPLE_CONDUCTOR}'" in module
    assert overview.count("api.get(APPLE_TEAM_PATH)") == 1
    for verb in ("api.raw(APPLE_TEAM_PATH", "api.post(APPLE_TEAM_PATH", "api.put(APPLE_TEAM_PATH", "api.delete(APPLE_TEAM_PATH"):
        assert verb not in overview, verb
    assert "appleTeamLine(appleTeam)" in overview
    # Detection never reads another app's folder, a version or an install path.
    for forbidden in (".kiro/", "apps/apple-engineering-control", "app.json", "version"):
        assert forbidden not in module, forbidden


# -- the verifier --------------------------------------------------------------------------


def load_verifier():
    spec_ = importlib.util.spec_from_file_location("verify_single_venture_w5", REPO / "tools" / "verify_single_venture.py")
    module = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(module)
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


def test_verifier_accepts_the_shipped_package():
    assert load_verifier().check(REPO)["agents"] == 57


@pytest.mark.parametrize("name", TEN)
def test_verifier_refuses_execute_bash_on_any_apple_copy(monkeypatch, name):
    module = load_verifier()
    monkeypatch.setattr(module, "read", _mutated(module, f"{name}.json", lambda s: s["tools"].append("execute_bash")))
    with pytest.raises(ValueError, match="Apple planning copy can run commands: " + re.escape(name)):
        module.check(REPO)


def test_verifier_still_accepts_execute_bash_on_a_web_builder(monkeypatch):
    # backend-api-engineer is not one of the ten: its shipped execute_bash stays legal.
    module = load_verifier()
    assert "execute_bash" in spec("backend-api-engineer")["tools"]
    module.check(REPO)


def test_verifier_api_scope_is_exactly_the_agent_list_more(monkeypatch):
    module = load_verifier()
    real = module.read
    for change in (lambda api: [p for p in api if p != AGENT_LIST], lambda api: api + ["/api/agents"],
                   lambda api: api + ["/api/apps"], lambda api: api + ["/api/agents/catalog"]):
        def widened(path, change=change):
            data = real(path)
            if Path(path).name == "app.json" and Path(path).parent.name == "venture-control":
                data = copy.deepcopy(data)
                data["permissions"]["api"] = change(data["permissions"]["api"])
            return data
        monkeypatch.setattr(module, "read", widened)
        with pytest.raises(ValueError, match="unexpected API scope"):
            module.check(REPO)
