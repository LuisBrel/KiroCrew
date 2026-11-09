"""R20 W5: Venture's Apple roles plan and write files, and the conductor hands real Apple build, test and
release work to the Apple team only when Core shows its agents.

R22 (2026-11-07): the apple-engineering-control app is gone (merged into software-engineering-control
0.11.0). The Apple team is now software-engineering-control's: its conductor software-engineering-lead-swe
and its seven -ap agents, all of which Core must list as that app's own before Venture hands work over
(Luis 2026-11-07, option 1). Signing, notarization, App Store submission and TestFlight distribution stay
the person's.

Venture 0.11.0 (2026-11-08): Venture's 14 Apple copies are gone: the 10 builder copies W5 had moved to the
writer tier, plus principal-apple-architect, swift-concurrency-reviewer, apple-security-compliance and
apple-ui-ux-designer. software-engineering-control's Apple team covers each of them (its 0.12.5 closed the
two gaps a role-by-role check found), and Luis asked for the copies to go so nothing is duplicated.
Venture keeps apple-planner, apple-market-researcher and apple-financial-planner. The checks on the ten
copies became checks that none of the 14 comes back.

Venture 0.12.0 (2026-11-08): apple-planner, apple-market-researcher and apple-financial-planner retire with
13 other roles; data/roster.v1.json names each duty's new owner. The product trio plans Apple targets now:
product-lead writes the plans, product-designer and ux-researcher add design and research notes, and all
three hand native Apple work to the same Apple team. The Apple folder and the apple-ecosystem department
are gone, and the checks that none of the 14 copies comes back now cover the 16 retired roles too.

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
APPLE_APP = "software-engineering-control"
APPLE_CONDUCTOR = "software-engineering-lead-swe"
APPLE_FOLDER = "Software Engineering/Conductor"
APPLE_AGENTS = ["architect-ap", "platform-engineer-ap", "backend-engineer-ap", "designer-ap", "builder-ap",
                "reviewer-ap", "product-release-ap"]
AGENT_LIST = "/api/agents/installed"
REMOVED = [
    "apple-backend-engineer", "apple-frontend-engineer", "apple-qa-release-engineer", "apple-design-system-engineer",
    "ios-engineer", "ipados-engineer", "macos-engineer", "watchos-engineer", "visionos-engineer",
    "widget-app-intents-engineer", "principal-apple-architect", "swift-concurrency-reviewer",
    "apple-security-compliance", "apple-ui-ux-designer",
]
# Venture 0.12.0: the 16 retired roles (data/roster.v1.json "retired"). None may come back.
RETIRED_0120 = [
    "product-manager", "technical-product-manager", "specification-agent", "task-graph-planner", "apple-planner",
    "apple-market-researcher", "interaction-designer", "content-designer", "accessibility-specialist",
    "analytics-specialist", "apple-financial-planner", "frontend-engineer", "backend-api-engineer",
    "build-test-engineer", "database-migration-engineer", "engineering-platform-lead",
]
# Venture 0.13.0: the last 7 engineering roles (data/roster.v1.json "retired"). None may come back.
RETIRED_0130 = [
    "integration-engineer", "evaluation-engineer", "performance-reliability-engineer", "release-coordinator",
    "mcp-security-engineer", "project-generator-maintainer", "ui-accessibility-reviewer",
]
# The roles that plan Apple targets since 0.12.0, in one folder (they replace the three kept Apple roles).
PRODUCT_TRIO = ["product-lead", "product-designer", "ux-researcher"]
PRODUCT_FOLDER = "Venture/product-lead"  # Venture 0.18.0: the kit's tree
PACK_URI_TAIL = "/apple-platform-skill-pack/SKILL.md"
# Files that keep the old names on purpose: the dated change log, the preserved operating index and the
# resource-provenance snapshots of the retired legacy layer.
HISTORY = {"CHANGELOG.md", "company/suite-operating-index.v1.json", "company/resource-provenance.v1.json",
           "modules/finance/company/resource-provenance.v1.json", "modules/research/company/resource-provenance.v1.json"}
# Files that also keep the 16 names retired in Venture 0.12.0: the migration ledger's dated rows, the decision
# register's dated entry and the roster, whose "retired" list names each role and its duties' new owners.
HISTORY_0120 = HISTORY | {"company/single-package-migration.v1.json", "data/decision-register.v1.json",
                          "data/roster.v1.json"}
TEXT_SUFFIXES = {".json", ".md", ".mjs", ".tsx", ".ts", ".py", ".html", ".yaml", ".yml", ".txt"}

# Every agent's (tools, allowedTools) as shipped, frozen here so no agent can move.
# Venture 0.18.0: the conductor adds the two tag verbs, in tools only (PLAN 17).
BEFORE = {
    'venture-control-conductor': (['fs_read', 'grep', 'glob', 'thinking', 'execute_bash', '@kirocrew-dashboard/session_create', '@kirocrew-dashboard/session_send', '@kirocrew-dashboard/chat_tag_assign', '@kirocrew-dashboard/chat_tag_create'], ['fs_read', 'grep', 'glob', 'thinking']),
    'chief-of-staff': (['fs_read', 'grep', 'glob', 'thinking'], ['fs_read', 'grep', 'glob', 'thinking']),
    'content-production-lead': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'final-verification-agent': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'growth-marketing-lead': (['fs_read', 'grep', 'glob', 'thinking'], ['fs_read', 'grep', 'glob', 'thinking']),
    'incident-commander': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'knowledge-curator': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'security-privacy-reviewer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'ux-researcher': (['fs_read', 'grep', 'glob', 'thinking', 'web_fetch', 'web_search'], ['fs_read', 'grep', 'glob', 'thinking']),
    'policy-compliance-reviewer': (['fs_read', 'grep', 'glob', 'code', 'thinking', 'execute_bash'], ['fs_read', 'grep', 'glob', 'code', 'thinking']),
    'client-delivery-lead': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'research-opportunity-lead': (['fs_read', 'grep', 'glob', 'thinking', 'web_fetch', 'web_search'], ['fs_read', 'grep', 'glob', 'thinking']),
    'finance-lead': (['fs_read', 'grep', 'glob', 'thinking'], ['fs_read', 'grep', 'glob', 'thinking']),
    'sales-lead': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'customer-success-lead': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'legal-contracts-reviewer': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    # R20 W7: new writer role (reads plus a gated fs_write), added after W5.
    'bookkeeping-lead': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    # Venture 0.12.0: the two merged product roles (writers) and the Sales lead researcher (reads plus web,
    # tools only).
    'product-lead': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'product-designer': (['fs_read', 'grep', 'glob', 'thinking', 'fs_write'], ['fs_read', 'grep', 'glob', 'thinking']),
    'lead-researcher': (['fs_read', 'grep', 'glob', 'thinking', 'web_fetch', 'web_search'], ['fs_read', 'grep', 'glob', 'thinking']),
}

# R13-V-D4 tiers over the shipped agents. W5 moved the ten builder copies to writer (builder 18 -> 8),
# W7 and R21 added writers (27). Venture 0.11.0 removed the 14 Apple copies (10 writers, 3 reviewers and
# 1 read-only role): 57 -> 43. Venture 0.12.0 retired 16 roles (3 read-only, 1 research, 6 writers, 1 reviewer
# and 5 builders) and added product-lead and product-designer (writers) and lead-researcher (research): 43 -> 30.
# Venture 0.13.0 retired 7 more (1 writer, 3 reviewers, 3 builders): 30 -> 23.
TIERS = {"read-only": 3, "research": 3, "writer": 12, "reviewer": 4, "conductor": 1}
R21_NEW = {"operations-admin-lead", "people-contractors-lead", "data-metrics-lead"}


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


MANIFEST = read("app.json")
PATHS = {read(rel)["name"]: rel for rel in MANIFEST["agents"]}


def spec(name):
    return read(PATHS[name])


def tier(s):
    tools = set(s["tools"])
    if s["name"] == CONDUCTOR:
        return "conductor"
    if tools & {"web_fetch", "web_search"}:
        return "research"
    if "execute_bash" in tools:
        return "builder" if "fs_write" in tools else "reviewer"
    return "writer" if "fs_write" in tools else "read-only"


def named(text, name):
    return re.search(r"(?<![a-z0-9-])" + re.escape(name) + r"(?![a-z0-9-])", text) is not None


def shipped_text_files(history=HISTORY):
    """Every text file the package carries, minus its tests and the history files."""
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        if {"node_modules", "__pycache__", "tests"} & set(rel.parts) or rel.as_posix() in history:
            continue
        yield rel.as_posix(), path.read_text(encoding="utf-8")


# -- the 14 copies are gone -----------------------------------------------------------


def test_the_frozen_snapshot_covers_every_shipped_agent():
    assert set(BEFORE) | R21_NEW == set(PATHS) and not set(BEFORE) & R21_NEW and len(PATHS) == 23
    assert not set(REMOVED) & set(BEFORE) and not set(RETIRED_0120) & set(BEFORE)


@pytest.mark.parametrize("name", sorted(BEFORE))
def test_no_agent_tools_change(name):
    s = spec(name)
    assert (s["tools"], s["allowedTools"]) == BEFORE[name]


@pytest.mark.parametrize("name", REMOVED)
def test_the_removed_copy_is_gone_from_every_roster(name):
    assert not (ROOT / "agents" / f"{name}.json").exists()
    assert name not in PATHS and f"agents/{name}.json" not in MANIFEST["agents"]
    assert name not in {r["agentId"] for r in read("company/suite-display-index.v2.json")["agents"]}
    assert name not in {r["agentId"] for r in read("company/agent-wiring.v1.json")["agents"]}
    assert name not in {a["id"] for a in read("company/organization.v1.json")["organization"]["agents"]}


def test_no_current_file_names_a_removed_copy():
    found = sorted((rel, name) for rel, text in shipped_text_files() for name in REMOVED if named(text, name))
    assert found == []


def test_the_name_check_spares_lookalikes():
    assert named("hand it to ios-engineer.", "ios-engineer")
    assert not named("ipados-engineer", "ios-engineer")
    assert not named("my-ios-engineer-notes", "ios-engineer")


# -- the 16 roles retired in 0.12.0 are gone ------------------------------------------------


@pytest.mark.parametrize("name", RETIRED_0120)
def test_the_retired_role_is_gone_from_every_roster(name):
    assert not (ROOT / "agents" / f"{name}.json").exists()
    assert name not in PATHS and f"agents/{name}.json" not in MANIFEST["agents"]
    assert name not in {r["agentId"] for r in read("company/suite-display-index.v2.json")["agents"]}
    assert name not in {r["agentId"] for r in read("company/agent-wiring.v1.json")["agents"]}
    assert name not in {r["agentId"] for r in read("company/workspace-extension.v1.json")["agents"]}
    assert name not in {a["id"] for a in read("company/organization.v1.json")["organization"]["agents"]}


def test_no_current_file_names_a_retired_role():
    # Venture 0.18.0 chain review: the seven 0.13.0 names are scanned too (the same history files keep them).
    found = sorted((rel, name) for rel, text in shipped_text_files(HISTORY_0120) for name in RETIRED_0120 + RETIRED_0130
                   if named(text, name))
    assert found == []


def test_the_roster_names_each_retired_role_once_and_an_owner_for_every_duty():
    roster = read("data/roster.v1.json")
    retired = [r["role"] for r in roster["retired"]]
    # Venture 0.13.0: seven more retired (RETIRED_0130), 16 -> 23 rows.
    assert sorted(retired) == sorted(RETIRED_0120 + RETIRED_0130) and len(set(retired)) == len(retired) == 23
    assert not set(retired) & {r["agentId"] for r in roster["roles"]}
    for row in roster["retired"]:
        release = "0.12.0" if row["role"] in RETIRED_0120 else "0.13.0"
        assert row["release"] == release and row["change"] in roster["changeWords"] and row["duties"], row["role"]
        for duty in row["duties"]:
            if duty["app"] == "venture-control":
                assert duty["newOwner"] in PATHS, (row["role"], duty["newOwner"])
            else:
                assert duty["app"] == APPLE_APP and duty["newOwner"].endswith("-swe"), (row["role"], duty)
                swe_owner_loads(duty)


def swe_owner_loads(duty):
    """Venture 0.18.0 chain review: an SWE duty owner is an agent file of that app and loads the named skill."""
    app = REPO / APPLE_APP
    if not (app / "app.json").is_file():
        return  # a checkout without the software-engineering-control folder
    files = [app / folder / (duty["newOwner"] + ".json") for folder in ("agents", "aws/agents", "apple/agents")]
    found = [path for path in files if path.is_file()]
    assert len(found) == 1, duty
    if duty.get("skill"):
        resources = json.loads(found[0].read_text(encoding="utf-8"))["resources"]
        assert any(r.endswith("/" + duty["skill"] + "/SKILL.md") for r in resources), duty


def test_the_product_trio_and_its_folder_replace_the_apple_folder():
    assert set(PRODUCT_TRIO) <= set(PATHS)
    folders = read("setup/session-folders.json")["folders"]
    # Venture 0.13.0: the trio works in the client's folder, whose default is client-delivery-lead.
    assert {"path": PRODUCT_FOLDER, "default_agent": "product-lead"} in folders
    assert [f["path"] for f in folders if "Apple" in f["path"]] == []
    assert [n["key"] for n in read("workspace/layout.v1.json")["nodes"] if "Apple" in n["name"]] == []
    org = read("company/organization.v1.json")["organization"]
    assert sorted(a["id"] for a in org["agents"] if a["departmentId"] == "product-design") == sorted(PRODUCT_TRIO)
    assert not {"apple-platform", "apple-ecosystem"} & {d["id"] for d in org["departments"]}
    assert org["counts"]["departments"] == len(org["departments"]) == 15
    assert org["counts"]["agents"] == len(org["agents"]) == 23


def test_the_product_design_department_matches_its_three_roles():
    org = read("company/organization.v1.json")["organization"]
    dept = [d for d in org["departments"] if d["id"] == "product-design"]
    assert len(dept) == 1
    used = {c for a in org["agents"] if a["departmentId"] == "product-design" for c in a["capabilityIds"]}
    assert set(dept[0]["capabilityIds"]) <= used
    assert APPLE_APP in dept[0]["mission"] and not re.search(r"\bship", dept[0]["mission"])


def test_the_page_shows_no_apple_department_card():
    overview = (ROOT / "ui/src/ControlOverview.tsx").read_text(encoding="utf-8")
    assert "id: 'apple-platform'" not in overview and "id: 'apple-ecosystem'" not in overview


def test_the_conductor_and_the_workspace_skill_route_the_product_trio():
    team = conductor_prompt().split("Your team (agent: what it does; folder_for.py picks the folder):", 1)[1]
    skill = (ROOT / "skills/venture-workspace/SKILL.md").read_text(encoding="utf-8")
    for text, q in ((team, ""), (skill, "`")):
        lines = [l for l in text.split("\n") if l.startswith("- ")]
        assert [l for l in lines if "Apple" in l.split(":", 1)[0]] == []
        assert len([l for l in lines if l.startswith(f"- {q}product-lead{q}: ")]) == 1
        pair = f"- {q}ux-researcher{q}, {q}product-designer{q}: "
        assert len([l for l in lines if l.startswith(pair)]) == 1


def test_the_skill_pack_lists_exactly_the_roles_that_load_it():
    text = (ROOT / "skills/apple-platform-skill-pack/SKILL.md").read_text(encoding="utf-8")
    owners = re.search(r"owner_agent: \[(.*?)\]", text).group(1).split(", ")
    loaders = {n for n, rel in PATHS.items() if any(u.endswith(PACK_URI_TAIL) for u in read(rel)["resources"])}
    assert set(owners) == loaders == set(PRODUCT_TRIO) and len(owners) == len(set(owners)) == 3
    flat = " ".join(text.split())
    assert "the 3 roles in `owner_agent`" in flat and "pack owner: `product-lead`" in flat


# -- descriptions claim no work the roles cannot do ----------------------------------------
# KiroCrew shows `description` wherever an agent is picked, so no role of the product trio (it plans Apple
# targets) may claim to ship, release, own quality gates or run builds and tests. Each pattern is a claim;
# the samples below prove what it catches and spares.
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
# The plan-only wording the retired QA copy used: a sample the patterns must spare.
PLAN_ONLY_SAMPLE = (
    "Apple QA and Release Engineer - teammate in the Apple Ecosystem Expert Team: plan quality gates and release "
    "work (test plans, Xcode build, code signing, TestFlight, App Store Connect submissions, phased releases, "
    "rollback) and write the plans and files; real build, test and release preparation go to the Apple team's "
    "conductor (software-engineering-lead-swe, in the software-engineering-control app) when KiroCrew shows that "
    "team present; signing and submission stay with the person."
)


def description_claims(text):
    return sorted(label for label, pattern in DESCRIPTION_CLAIMS.items() if pattern.search(text))


@pytest.mark.parametrize("name", PRODUCT_TRIO)
def test_product_role_description_claims_no_shipping_release_gates_or_runs(name):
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
    (PLAN_ONLY_SAMPLE, []),
    ("plan release work and phased releases, rollback", []),
    ("design and implement APIs, services, databases", []),
    ("Build semantic tokens and native components", []),
    ("Implement iPhone experiences with testable boundaries", []),
])
def test_the_claim_patterns_catch_claims_and_spare_plans(text, claims):
    assert description_claims(text) == sorted(claims)


# -- tier counts --------------------------------------------------------------------


def test_tier_counts():
    counts = {}
    for name in PATHS:
        counts[tier(spec(name))] = counts.get(tier(spec(name)), 0) + 1
    assert counts == TIERS
    assert sum(TIERS.values()) == len(PATHS) == 23
    assert [tier(spec(n)) for n in PRODUCT_TRIO] == ["writer", "writer", "research"]


def test_readme_states_the_tier_counts():
    agents = (ROOT / "README.md").read_text(encoding="utf-8").split("## Agents", 1)[1].split("\n## ", 1)[0]
    flat = " ".join(agents.split())
    # Venture 0.13.0: 12 writers, 4 reviewers and no builder (test_tier_counts).
    for needle in ("3 read-only roles", "3 research roles", "12 writers", "4 reviewers"):
        assert needle in flat, needle
    assert "builders" not in flat
    assert "builders add `fs_write`" not in flat
    assert "Venture Apple copies" not in flat


# -- pins -----------------------------------------------------------------------------


@pytest.mark.parametrize("name", PRODUCT_TRIO + ["lead-researcher", CONDUCTOR])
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


def test_the_ui_embed_carries_exactly_the_shipped_roster():
    dist = (ROOT / "ui/dist/index.mjs").read_text(encoding="utf-8")
    assert sorted(re.findall(r'agentId: "([a-z0-9-]+)"', dist)) == sorted(PATHS)


def test_the_three_research_pins_are_untouched():
    # The web switch (W3b) restores these pinned lists byte for byte; nothing here may move them.
    pins = {r["agentId"]: r for r in read("company/suite-display-index.v2.json")["agents"]}
    for name in ("research-opportunity-lead", "ux-researcher", "lead-researcher"):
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
        "Apple team: present / not present / unknown",
        "KiroCrew Core's own agent list (GET /api/agents/installed)",
        "names the Apple conductor exactly as Core reports it",
        f"agent set to {APPLE_CONDUCTOR}, exactly the name the page shows",
        f"folder {APPLE_FOLDER}",
        "Wait for Luis's explicit yes",
        "Not present or unknown: keep it as a plan inside Venture",
        "Unknown counts as not present.",
        "(agent_unresolved), treat the Apple team as not present and keep it a plan",
        f"Present needs {APPLE_CONDUCTOR} and all seven -ap agents, each listed as that app's own agent",
        "(" + ", ".join(APPLE_AGENTS) + ")",
        "Signing, notarization, App Store submission and TestFlight distribution stay Luis's own",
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
    for forbidden in ("~/", ".kiro", "apps/apple-engineering-control", "apps/software-engineering-control", "\\",
                      "app.json", "AppData", "Toolbox"):
        assert forbidden not in block, forbidden


def test_conductor_routing_is_outside_the_team_list():
    prompt = conductor_prompt()
    assert prompt.index("Apple build, test and release work.") < prompt.index("Your team (agent: what it does; folder_for.py picks the folder):")
    assert APPLE_CONDUCTOR not in prompt.split("Your team (agent: what it does; folder_for.py picks the folder):", 1)[1]


def test_conductor_skill_and_readme_describe_the_hand_off():
    skill = (ROOT / "skills/venture-control/SKILL.md").read_text(encoding="utf-8")
    section = " ".join(skill.split("## Starting agent sessions", 1)[1].split("\n## ", 1)[0].split())
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split("## Agents", 1)[1].split("\n## ", 1)[0].split())
    for text in (section, readme):
        for needle in ("Apple team: present", "GET /api/agents/installed", APPLE_CONDUCTOR,
                       APPLE_FOLDER, "plan inside Venture", "all seven -ap agents"):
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
    for forbidden in (".kiro/", "apps/apple-engineering-control", "apps/software-engineering-control", "app.json",
                      "version"):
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
    assert load_verifier().check(REPO)["agents"] == 23


def test_verifier_names_the_fourteen():
    module = load_verifier()
    assert module.RETIRED_APPLE_COPIES == frozenset(REMOVED) and not hasattr(module, "APPLE_PLANNERS")


@pytest.mark.parametrize("name", REMOVED)
def test_verifier_refuses_a_retired_copy_by_name(monkeypatch, name):
    module = load_verifier()
    monkeypatch.setattr(module, "read", _mutated(module, "product-lead.json", lambda s: s.update(name=name)))
    with pytest.raises(ValueError, match="retired Venture Apple copy is back: " + re.escape(name) + "$"):
        module.check(REPO)


def test_verifier_refuses_a_retired_copy_file(monkeypatch):
    module = load_verifier()
    real = Path.exists

    def exists(self, *args, **kwargs):
        if self.name == "ios-engineer.json" and self.parent.name == "agents":
            return True
        return real(self, *args, **kwargs)
    monkeypatch.setattr(Path, "exists", exists)
    with pytest.raises(ValueError, match=r"retired Venture Apple copy is back: agents/ios-engineer\.json"):
        module.check(REPO)


def test_verifier_names_the_sixteen_and_the_three_web_roles():
    module = load_verifier()
    assert module.RETIRED_0120 == frozenset(RETIRED_0120)
    assert module.RETIRED_0130 == frozenset(RETIRED_0130)
    assert module.WEB_ROLES == frozenset({"research-opportunity-lead", "ux-researcher", "lead-researcher"})


@pytest.mark.parametrize("name", RETIRED_0120 + RETIRED_0130)
def test_verifier_refuses_a_retired_role_by_name(monkeypatch, name):
    module = load_verifier()
    monkeypatch.setattr(module, "read", _mutated(module, "product-lead.json", lambda s: s.update(name=name)))
    with pytest.raises(ValueError, match="retired Venture role is back: " + re.escape(name) + "$"):
        module.check(REPO)


@pytest.mark.parametrize("name", RETIRED_0120)
def test_verifier_refuses_a_retired_role_file(monkeypatch, name):
    module = load_verifier()
    real = Path.exists

    def exists(self, *args, **kwargs):
        if self.name == f"{name}.json" and self.parent.name == "agents":
            return True
        return real(self, *args, **kwargs)
    monkeypatch.setattr(Path, "exists", exists)
    with pytest.raises(ValueError, match="retired Venture role is back: agents/" + re.escape(name) + r"\.json$"):
        module.check(REPO)


def test_verifier_still_accepts_execute_bash_on_a_reviewer(monkeypatch):
    # final-verification-agent is a reviewer: its shipped execute_bash stays legal (backend-api-engineer
    # and integration-engineer, the builders this test first named, retired in Venture 0.12.0 and 0.13.0).
    module = load_verifier()
    assert "execute_bash" in spec("final-verification-agent")["tools"]
    assert tier(spec("final-verification-agent")) == "reviewer"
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
