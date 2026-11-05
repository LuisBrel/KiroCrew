"""R20 W5: Venture's 10 Apple builder copies are writer tier.

Luis 2026-10-04 12:17 (root, pick 5): the 10 copies drop ``execute_bash`` and keep ``fs_write``;
their prompts already said planning only. Nothing else in them changes except the prompt lines
that implied running builds or tests.

The separate Apple Engineering app is retired. These roles keep Apple-platform planning
inside Venture and do not create, advertise or route to that old app surface.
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
RETIRED_APP = "apple-engineering-control"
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
    'apple-qa-release-engineer': 'e52e10f0a4f0089559e8ace806cd3c5cbe3425e7007f1fd51685b6ebefecbddb',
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
    "Native Apple implementation, signing and App Store work stay written plans inside Venture; load "
    "apple-platform-skill-pack only for a task that targets an Apple platform. You plan and write files "
    "(plans, specs, designs, test plans); no separate Apple team app is installed."
)
QA_MISSION = (
    "Mission: Apple QA and Release Engineer - teammate in the Apple Ecosystem Expert Team: plan quality gates and "
    "shipping (test plans, Xcode build, code signing, TestFlight, App Store Connect submissions, phased releases, "
    "rollback) as written plans for Venture planning and owner review."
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
    "rollback) and write the plans and files; real build, test and release stay written plans inside Venture; "
    "no separate Apple team app is installed."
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


def test_qa_description_plans_inside_venture():
    s = spec("apple-qa-release-engineer")
    assert s["description"] == QA_DESCRIPTION
    assert "plan" in s["description"] and RETIRED_APP not in s["description"]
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


def test_conductor_tools_are_unchanged_and_still_gated():
    s = spec(CONDUCTOR)
    assert (s["tools"], s["allowedTools"]) == BEFORE[CONDUCTOR]
    assert not {"@kirocrew-dashboard/session_create", "@kirocrew-dashboard/session_send"} & set(s["allowedTools"])


def test_conductor_keeps_apple_work_inside_venture():
    prompt = spec(CONDUCTOR)["prompt"]
    assert "no separate Apple team app is installed" in prompt
    assert "Apple work is not delegated to another app." in prompt
    assert "That work stays a written plan inside Venture" in prompt
    assert RETIRED_APP not in prompt
    assert AGENT_LIST not in prompt


# -- the one Core read, and the page that shows it -----------------------------------------


def test_the_retired_apple_app_api_and_detection_are_gone():
    assert AGENT_LIST not in MANIFEST["permissions"]["api"]
    assert not (ROOT / "ui/src/apple-team.mjs").exists()
    assert not (ROOT / "ui/tests/apple-team.test.mjs").exists()
    overview = (ROOT / "ui/src/ControlOverview.tsx").read_text(encoding="utf-8")
    assert "APPLE_TEAM_PATH" not in overview
    assert "appleTeamLine" not in overview
    assert RETIRED_APP not in overview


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


def test_verifier_api_scope_is_exact_and_excludes_the_retired_agent_list(monkeypatch):
    module = load_verifier()
    real = module.read
    for change in (lambda api: api + [AGENT_LIST], lambda api: api + ["/api/agents"],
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
