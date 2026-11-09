"""R20 W7: bookkeeping-lead, the data-subject-request and vendor-review SOPs, and SOP skill fit.

Luis 2026-10-04 12:17 (root, R18 picks 10-11):

* pick 10: a writer-tier ``bookkeeping-lead`` under Finance that reports to finance-lead. It
  drafts books, invoices and tax-prep notes; it never files, pays, submits or sends anything,
  and an accountant reviews its output before use. Reads plus a gated ``fs_write`` only.
* pick 11: a ``data-subject-request`` SOP (GDPR access, erasure or correction) with no new
  agent: customer-success-lead logs it, knowledge-curator searches, legal-contracts-reviewer
  checks, and the reply is founder-gated. A quarterly ``vendor-review`` SOP owned by
  finance-lead and legal-contracts-reviewer; any renewal, cancellation or payment is
  founder-gated.

VW (from W6): every SOP step's ``skill_ref`` names a skill its owner lists in ``resources``.

Source contracts only: they prove the files agree, not that Core mounted an agent or that a
workflow ran.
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
BOOK = "bookkeeping-lead"
BOOK_REL = f"agents/{BOOK}.json"
BOOK_FOLDER = f"Venture/{BOOK}"  # Venture 0.18.0: the kit's tree
KEYS = {"name", "description", "model", "prompt", "tools", "allowedTools", "resources", "includeMcpJson"}
WRITER = ["fs_read", "grep", "glob", "thinking", "fs_write"]
READS = ["fs_read", "grep", "glob", "thinking"]
URI = re.compile(r"skill://~/\.kiro/crew/skills/venture-control/([a-z0-9-]+)/SKILL\.md")
RESEARCH_WEB = {"research-opportunity-lead", "ux-researcher", "lead-researcher"}
DSR = "sops/workflows/data-subject-request.md"
VENDOR = "sops/workflows/vendor-review.md"
NEW_SOPS = {DSR: "task:data_subject_request", VENDOR: "schedule:quarterly"}
# R21 2026-10-08: +3 department leads (writers), +5 SOPs -1 folded ritual, +4 folders.
# Venture 0.11.0 (2026-11-08): -14 Venture Apple copies (10 writers, 3 reviewers, 1 read-only).
# Venture 0.12.0 (2026-11-08): -16 retired roles +3 (43 -> 30), 2 SOPs parked (20 -> 18), 3 folders gone (21 -> 18).
# Venture 0.13.0 (2026-11-08): -7 retired roles (30 -> 23: 1 writer, 3 reviewers, 3 builders), +2 SOPs
# (situation-advice, library-refresh: 18 -> 20), one folder per area (18 -> 9).
# Venture 0.14.0 (2026-11-08): the setup and sales kit, +7 SOPs (20 -> 27), no new role or folder.
# Venture 0.15.0 (2026-11-08): leads and pipeline, +2 SOPs (27 -> 29), no new role or folder.
# Venture 0.16.0 (2026-11-08): money, +5 SOPs (29 -> 34), no new role or folder.
COUNTS = {"agents": 23, "sops": 34, "folders": 24}
TIERS = {"read-only": 3, "research": 3, "writer": 12, "reviewer": 4, "conductor": 1}

# The W6 steps whose skill_ref the new owner did not list: (sop, step) -> (owner, skill, how fixed). Venture
# 0.12.0: 13 -> 10, since dream-mode-dry-run and youtube-production are parked (sops/parked/, off app.json),
# and founder-briefing and board-preparation are one skill, weekly-rituals.
SKILL_FIT = {
    ("sops/workflows/daily-operations.md", "prepare-brief"): ("content-production-lead", "weekly-rituals", "add"),
    ("sops/workflows/weekly-board.md", "packet"): ("content-production-lead", "weekly-rituals", "add"),
    ("sops/workflows/sales-pipeline.md", "economics"): ("sales-lead", "financial-analysis", "add"),
    ("modules/research/sops/workflows/opportunity-discovery.md", "synthesize"): ("knowledge-curator", "opportunity-research", "add"),
    ("modules/research/sops/workflows/research-brief.md", "author"): ("knowledge-curator", "opportunity-research", "add"),
    ("modules/research/sops/workflows/opportunity-discovery.md", "score"): ("knowledge-curator", "opportunity-scoring", "add"),
    ("modules/research/sops/workflows/venture-experiment.md", "define-hypothesis"): ("knowledge-curator", "opportunity-scoring", "add"),
    ("modules/research/sops/workflows/opportunity-discovery.md", "handoff"): ("knowledge-curator", "venture-workspace", "repoint"),
    ("modules/research/sops/workflows/venture-experiment.md", "record"): ("knowledge-curator", "venture-workspace", "repoint"),
    # R21 2026-10-08 (audit F16): cost-model moved to finance-lead, which lists financial-analysis.
    ("modules/research/sops/workflows/venture-experiment.md", "cost-model"): ("finance-lead", "financial-analysis", "r21-move"),
}
REPOINTED_SOPS = sorted({sop for (sop, _), (_, _, how) in SKILL_FIT.items() if how == "repoint"})
# Agents W7 edits or adds, so each one must be re-pinned everywhere it is pinned.
CHANGED = ["content-production-lead", "sales-lead", "knowledge-curator", "venture-control-conductor", BOOK]
# Venture 0.14.0: the roles that gained a kit skill or a note.
CHANGED += ["finance-lead", "lead-researcher", "legal-contracts-reviewer", "policy-compliance-reviewer",
            "client-delivery-lead", "customer-success-lead", "product-lead", "final-verification-agent",
            "people-contractors-lead", "operations-admin-lead"]
# Venture 0.15.0: the roles that gained lead-finding, outreach-planning or a pipeline note.
CHANGED += ["growth-marketing-lead", "data-metrics-lead", "chief-of-staff"]
# Venture 0.16.0: the one role that gained only a money note (the others are listed above).
CHANGED += ["security-privacy-reviewer"]


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def manifest():
    return read("app.json")


def paths():
    return {read(rel)["name"]: rel for rel in manifest()["agents"]}


def specs():
    return {name: read(rel) for name, rel in paths().items()}


def skills_of(spec):
    return [URI.fullmatch(u).group(1) for u in spec["resources"]]


def readers():
    return {name for name, s in specs().items() if "fs_write" not in s["tools"]}


def tier(s):
    tools = set(s["tools"])
    if s["name"] == "venture-control-conductor":
        return "conductor"
    if tools & {"web_fetch", "web_search"}:
        return "research"
    if "execute_bash" in tools:
        return "builder" if "fs_write" in tools else "reviewer"
    return "writer" if "fs_write" in tools else "read-only"


def steps(rel):
    """Ordered step rows of a SOP's yaml block; rituals have none."""
    parts = text(rel).split("```yaml", 1)
    if len(parts) == 1:
        return []
    block = parts[1].split("```", 1)[0]
    rows = []
    for chunk in block.split("\n- sequence: ")[1:]:
        field = lambda key: re.search(rf"^\s+{key}: (\S+)$", chunk, re.M).group(1)
        gates = re.search(r"^  gates:(.*?)^  on_denial:", chunk, re.M | re.S).group(1)
        rows.append({
            "sequence": int(chunk.split("\n", 1)[0]),
            "step_id": field("step_id"),
            "owner_agent": field("owner_agent"),
            "required_capability": field("required_capability"),
            "skill_ref": field("skill_ref"),
            "prompt_ref": field("prompt_ref"),
            "execution_mode": field("execution_mode"),
            "approval": field("approval"),
            "gates": [] if gates.strip() == "[]" else re.findall(r"^  - (\S+)$", gates, re.M),
        })
    return rows


def step(rel, step_id):
    rows = [r for r in steps(rel) if r["step_id"] == step_id]
    assert len(rows) == 1, (rel, step_id)
    return rows[0]


def team(prompt_or_text, heading):
    """``- a, b: what`` lines of the first list under *heading*, as agent -> what (Venture 0.18.0: no folder)."""
    out, started = {}, False
    for line in prompt_or_text.split(heading, 1)[1].splitlines():
        match = re.match(r"^- (`?[a-z0-9-]+`?(?:, `?[a-z0-9-]+`?)*): (.+)$", line.strip())
        if not match:
            if started and (not line.strip() or not line.startswith(" ")):
                break
            continue
        started = True
        for name in match.group(1).split(","):
            out[name.strip().strip("`")] = match.group(2).strip()
    return out


def sha(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


# -- bookkeeping-lead ------------------------------------------------------------------


def test_bookkeeping_lead_ships_with_exactly_the_writer_tools():
    assert paths().get(BOOK) == BOOK_REL, f"{BOOK_REL} is not in app.json agents"
    s = read(BOOK_REL)
    assert set(s) == KEYS and s["name"] == BOOK and s["model"] == "auto" and s["includeMcpJson"] is False
    assert s["tools"] == WRITER and s["allowedTools"] == READS
    for tool in ("execute_bash", "code", "web_fetch", "web_search"):
        assert tool not in s["tools"], tool
    assert not [t for t in s["tools"] if t.startswith("@")], "an MCP tool"
    assert tier(s) == "writer"


def test_bookkeeping_lead_allows_nothing_other_writers_do_not():
    writers = [s for n, s in specs().items() if tier(s) == "writer" and n != BOOK]
    assert writers and all(set(read(BOOK_REL)["allowedTools"]) <= set(w["allowedTools"]) for w in writers)


def test_bookkeeping_lead_prompt_never_files_pays_submits_or_sends_and_an_accountant_reviews():
    s = read(BOOK_REL)
    p = s["prompt"]
    for line in ("You report to finance-lead.",
                 "You never file anything",
                 "You never pay anything",
                 "You never submit anything",
                 "You never send an invoice",
                 "An accountant reviews your output before use",
                 "Draft for accountant review. Not tax or accounting advice.",
                 "every fs_write waits for the person's yes",
                 "You cannot run commands."):
        assert line in p, line
    for mode in ("Teach me", "Build with me", "Execute and report"):
        assert mode in p
    assert "never files, pays, submits or sends" in s["description"]
    for word in ("books", "invoices", "tax-prep notes"):
        assert word in s["description"], word


def test_bookkeeping_lead_skill_line_equals_its_resources():
    s = read(BOOK_REL)
    skills = skills_of(s)
    shipped = {Path(x).name for x in manifest()["skills"]}
    # Venture 0.16.0: invoicing-and-collections, owned by bookkeeping-lead.
    assert skills == ["code-of-conduct", "venture-workspace", "venture-finance", "rules-library", "country-rules",
                      "client-folders", "invoicing-and-collections"] and set(skills) <= shipped
    assert s["prompt"].rstrip().splitlines()[-1] == "App-local skill references: " + ", ".join(skills) + "."


def test_bookkeeping_lead_has_its_declared_folder_and_no_layout_node():
    folders = {f["path"]: f["default_agent"] for f in read("setup/session-folders.json")["folders"]}
    assert len(folders) == COUNTS["folders"]
    assert folders[BOOK_FOLDER] == BOOK
    assert BOOK not in {n["agent"] for n in read("workspace/layout.v1.json")["nodes"]}
    org = read("company/organization.v1.json")["organization"]
    assert [a["departmentId"] for a in org["agents"] if a["id"] == BOOK] == ["finance"]
    assert BOOK in team(read("agents/venture-control-conductor.json")["prompt"], "Your team")
    assert BOOK in team(text("skills/venture-workspace/SKILL.md"), "## Agent routing")


def test_conductor_and_routing_skill_describe_the_bookkeeping_limits():
    lines = [l for l in read("agents/venture-control-conductor.json")["prompt"].splitlines()
             if l.startswith(f"- {BOOK}: ")]  # Venture 0.18.0: team lines name no folder
    routed = [l for l in text("skills/venture-workspace/SKILL.md").splitlines() if l.startswith(f"- `{BOOK}`: ")]
    assert len(lines) == 1 and len(routed) == 1
    for line in lines + routed:
        assert "never files, pays, submits or sends" in line and "accountant" in line


def test_bookkeeping_lead_is_pinned_in_every_ledger():
    s = read(BOOK_REL)
    digest = sha(BOOK_REL)
    rows = [r for r in read("company/suite-display-index.v2.json")["agents"] if r["agentId"] == BOOK]
    assert len(rows) == 1
    row = rows[0]
    assert row["agentPath"] == BOOK_REL and row["sourceSha256"] == digest and row["skillRefs"] == skills_of(s)
    assert row["declaredToolAccess"] == WRITER and row["toolBindingState"] == "unbound"
    assert row["departmentId"] == "finance" and row["targetStatus"] == "staged"
    ext = [r for r in read("company/workspace-extension.v1.json")["agents"] if r["agentId"] == BOOK]
    assert len(ext) == 1 and ext[0]["skillRefs"] == skills_of(s) and ext[0]["declaredToolAccess"] == WRITER
    dist = text("ui/dist/index.mjs")
    block = dist.split(f'agentId: "{BOOK}",', 1)[1].split("sourceSha256:", 1)
    assert block[1].lstrip().startswith(f'"{digest}"')
    assert 'departmentId: "finance"' in block[0]


# -- the two SOPs ----------------------------------------------------------------------


@pytest.mark.parametrize("rel", sorted(NEW_SOPS))
def test_new_sop_is_staged_like_the_others(rel):
    sops = manifest()["sops"]
    assert rel in sops
    assert sops.index(rel) > sops.index("sops/workflows/contract-review.md")
    body = text(rel)
    for marker in ("Status: `staged-not-active`", "Invocation: manual KiroCrew task only",
                   f"Source trigger retained as context: `{NEW_SOPS[rel]}`", "Schedule state: `not-created`",
                   "\n## Objective\n", "\n## App-local instruction\n", "\n## Imported workflow contract\n",
                   "It is not a cron, does not create a session"):
        assert marker in body, marker
    wid = Path(rel).stem
    assert f"\nworkflow_id: {wid}\n" in body and f"\ntrigger: {NEW_SOPS[rel]}\n" in body
    assert "\nstate: STAGED_NOT_ACTIVATED\n" in body and "\nschema: company.workflow.v1\n" in body
    rows = steps(rel)
    assert [r["sequence"] for r in rows] == list(range(1, len(rows) + 1))
    names = paths()
    for r in rows:
        assert r["owner_agent"] in names, r["owner_agent"]
        assert (ROOT / r["skill_ref"]).is_file(), r["skill_ref"]
        assert r["prompt_ref"] == rel + "#app-local-instruction"
        assert r["execution_mode"] in {"read_only", "reversible_write", "irreversible"}
        if r["execution_mode"] == "irreversible":
            assert r["approval"] == "founder_required" and "P0_ACCEPTED" in r["gates"]
        else:
            assert r["approval"] == "none" and r["gates"] == []
    staged = {w["sopPath"]: w for w in read("company/suite-display-index.v2.json")["workflows"]}
    assert staged[rel]["id"] == wid and staged[rel]["targetStatus"] == "staged"
    assert staged[rel]["scheduleState"] == "not-created" and staged[rel]["sourceTrigger"] == NEW_SOPS[rel]
    catalog = {w["sopPath"]: w for w in read("company/workflow-catalog.v1.json")["workflows"]}
    assert catalog[rel]["id"] == wid and catalog[rel]["scheduleState"] == "not-created"
    org = read("company/organization.v1.json")["organization"]
    assert wid in {w["id"] for w in org["workflows"]} and org["counts"]["workflows"] == len(org["workflows"])
    dist = text("ui/dist/index.mjs")
    assert f'id: "{wid}",' in dist and f'sopPath: "{rel}",' in dist


@pytest.mark.parametrize("rel", sorted(NEW_SOPS))
def test_new_sop_parses_as_yaml_when_pyyaml_is_present(rel):
    yaml = pytest.importorskip("yaml")
    block = text(rel).split("```yaml", 1)[1].split("```", 1)[0]
    doc = yaml.safe_load(block)
    assert doc["workflow_id"] == Path(rel).stem and doc["state"] == "STAGED_NOT_ACTIVATED"
    assert [s["step_id"] for s in doc["steps"]] == [r["step_id"] for r in steps(rel)]


@pytest.mark.parametrize("rel", sorted(NEW_SOPS))
def test_no_read_only_role_owns_a_write_in_a_new_sop(rel):
    for r in steps(rel):
        if r["execution_mode"] == "reversible_write":
            assert r["owner_agent"] not in readers(), r
        if r["owner_agent"] in readers():
            # A read-only role may only read, or carry the one founder-gated request.
            assert r["execution_mode"] == "read_only" or (
                r["execution_mode"] == "irreversible" and r["approval"] == "founder_required"), r


def test_data_subject_request_owners_and_gate():
    rows = steps(DSR)
    owners = {r["owner_agent"] for r in rows}
    assert owners == {"customer-success-lead", "knowledge-curator", "legal-contracts-reviewer"}
    assert not owners & readers()
    assert step(DSR, "intake")["owner_agent"] == "customer-success-lead"
    log = step(DSR, "request-log")
    assert log["owner_agent"] == "customer-success-lead" and log["execution_mode"] == "reversible_write"
    search = step(DSR, "data-search")
    assert search["owner_agent"] == "knowledge-curator" and search["execution_mode"] == "read_only"
    legal = step(DSR, "legal-check")
    assert legal["owner_agent"] == "legal-contracts-reviewer" and legal["execution_mode"] == "read_only"
    reply = step(DSR, "reply-request")
    assert reply["required_capability"] == "external-communication"
    assert reply["execution_mode"] == "irreversible" and reply["approval"] == "founder_required"
    assert reply["gates"] == ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED", "COMMUNICATION_CREDENTIALS_BROKERED"]
    # The reply is the only external effect, and no step before it can send.
    assert [r["step_id"] for r in rows if r["execution_mode"] == "irreversible"] == ["reply-request"]
    assert [r["step_id"] for r in rows if r["required_capability"] == "external-communication"] == ["reply-request"]
    body = " ".join(text(DSR).split())
    for needle in ("access, erasure or correction", "one month", "No agent sends the reply",
                   "Draft for review. Not legal advice.", "does not delete, edit or export anything"):
        assert needle in body, needle


def test_vendor_review_owners_and_gate():
    rows = steps(VENDOR)
    assert {r["owner_agent"] for r in rows} == {"finance-lead", "legal-contracts-reviewer"}
    caps = {r["step_id"]: r["required_capability"] for r in rows}
    assert {"vendor-inventory", "cost-review", "terms-review", "risk-review", "review-record",
            "commitment-request"} == set(caps)
    request = step(VENDOR, "commitment-request")
    assert request["owner_agent"] == "finance-lead" and request["required_capability"] == "financial-commitment"
    assert request["execution_mode"] == "irreversible" and request["approval"] == "founder_required"
    assert request["gates"] == ["P0_ACCEPTED", "FOUNDER_AUTHENTICATED"]
    # Renewal, cancellation and payment happen only through the founder-gated request.
    assert [r["step_id"] for r in rows if r["required_capability"] == "financial-commitment"] == ["commitment-request"]
    assert [r["step_id"] for r in rows if r["execution_mode"] == "irreversible"] == ["commitment-request"]
    assert step(VENDOR, "review-record")["owner_agent"] == "legal-contracts-reviewer"
    body = " ".join(text(VENDOR).split())
    for needle in ("quarter", "renewal", "cancel", "No agent renews, cancels, pays or accepts terms",
                   "Draft for review. Not legal advice."):
        assert needle in body, needle


# -- skill fit -------------------------------------------------------------------------


def all_steps():
    return [(sop, r) for sop in manifest()["sops"] for r in steps(sop)]


def test_every_sop_step_skill_is_listed_by_its_owner():
    have = {name: set(skills_of(s)) for name, s in specs().items()}
    bad = [(sop, r["step_id"], r["owner_agent"], Path(r["skill_ref"]).parent.name)
           for sop, r in all_steps() if Path(r["skill_ref"]).parent.name not in have[r["owner_agent"]]]
    assert not bad, bad
    assert len(all_steps()) > 60


@pytest.mark.parametrize("key", sorted(SKILL_FIT), ids=[k[0].split("/")[-1][:-3] + ":" + k[1] for k in sorted(SKILL_FIT)])
def test_each_skill_fit_decision(key):
    sop, step_id = key
    owner, skill, how = SKILL_FIT[key]
    row = step(sop, step_id)
    assert row["owner_agent"] == owner
    assert Path(row["skill_ref"]).parent.name == skill
    assert skill in skills_of(specs()[owner])
    if how == "repoint":
        assert row["skill_ref"] == "skills/venture-workspace/SKILL.md"
    if how == "r21-move":
        assert row["skill_ref"] == "modules/finance/skills/financial-analysis/SKILL.md"


@pytest.mark.parametrize("name", ["content-production-lead", "sales-lead", "knowledge-curator"])
def test_changed_owner_skill_line_equals_resources_and_tools_did_not_move(name):
    s = specs()[name]
    line = re.search(r"App-local skill references: ([a-z0-9, -]+)\.", s["prompt"])
    assert line and [x.strip() for x in line.group(1).split(",")] == skills_of(s)
    assert s["tools"] == WRITER and s["allowedTools"] == READS
    if name == "knowledge-curator":
        # Venture 0.13.0: code-of-conduct first; the Apple pack is the product trio's only.
        assert skills_of(s)[:2] == ["code-of-conduct", "venture-workspace"]
        assert "apple-platform-skill-pack" not in skills_of(s)


@pytest.mark.parametrize("rel", REPOINTED_SOPS)
def test_migration_ledger_newest_row_is_each_repointed_research_sop(rel):
    edits = [r for r in read("company/single-package-migration.v1.json")["post_migration_edits"]
             if r["path"] == "venture-control/" + rel]
    # R21 2026-10-08 edited venture-experiment.md again (cost-model, F16), and Venture 0.12.0 once more (its
    # retired owners and the swe-handoff rename), so its newest row is 0.12.0's.
    newest = "Venture 0.12.0" if rel == "modules/research/sops/workflows/venture-experiment.md" else "W7"
    assert edits and edits[-1]["sha256_after"] == sha(rel) and newest in edits[-1]["reason"]


# -- counts and pins -------------------------------------------------------------------


def test_counts():
    m = manifest()
    assert len(m["agents"]) == COUNTS["agents"] and len(m["sops"]) == COUNTS["sops"]
    counts = {}
    for s in specs().values():
        counts[tier(s)] = counts.get(tier(s), 0) + 1
    assert counts == TIERS and sum(TIERS.values()) == COUNTS["agents"]
    org = read("company/organization.v1.json")["organization"]
    assert org["counts"]["agents"] == len(org["agents"]) == COUNTS["agents"]


def test_readme_counts():
    head = " ".join(text("README.md").split("## Agents", 1)[0].split())
    assert "ships 23 agents" in head and "plus 22 specialist roles" in head and "and 34 SOP documents" in head
    agents = " ".join(text("README.md").split("## Agents", 1)[1].split("\n## ", 1)[0].split())
    assert "12 writers add `fs_write`" in agents


@pytest.mark.parametrize("name", CHANGED)
def test_changed_agent_is_re_pinned(name):
    rel = paths()[name]
    s = specs()[name]
    rows = [r for r in read("company/suite-display-index.v2.json")["agents"] if r["agentId"] == name]
    assert len(rows) == 1
    assert rows[0]["sourceSha256"] == sha(rel) and rows[0]["skillRefs"] == skills_of(s)
    assert rows[0]["declaredToolAccess"] == s["tools"]
    dist = text("ui/dist/index.mjs")
    block = dist.split(f'agentId: "{name}",', 1)[1].split("sourceSha256:", 1)
    assert block[1].lstrip().startswith(f'"{sha(rel)}"'), name
    embedded = re.search(r"skillRefs: \[(.*?)\]", block[0], re.S).group(1)
    assert re.findall(r'"([^"]+)"', embedded) == skills_of(s)
    for ext in read("company/workspace-extension.v1.json")["agents"]:
        if ext["agentId"] == name:
            assert ext["skillRefs"] == skills_of(s) and ext["declaredToolAccess"] == s["tools"]


def test_every_display_row_matches_its_agent_file():
    for r in read("company/suite-display-index.v2.json")["agents"]:
        s = read(r["agentPath"])
        assert r["sourceSha256"] == sha(r["agentPath"]), r["agentId"]
        assert r["skillRefs"] == skills_of(s), r["agentId"]


def test_no_new_web_tool():
    for name, s in specs().items():
        if name not in RESEARCH_WEB:
            assert not {"web_fetch", "web_search"} & set(s["tools"]), name


# -- the verifier ----------------------------------------------------------------------


def load_verifier():
    spec_ = importlib.util.spec_from_file_location("verify_single_venture_w7", REPO / "tools" / "verify_single_venture.py")
    module = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(module)
    return module


def test_verifier_reports_the_new_counts():
    result = load_verifier().check(REPO)
    assert result["agents"] == COUNTS["agents"] and result["sops"] == COUNTS["sops"]


@pytest.mark.parametrize("extra", ["execute_bash", "code"])
def test_verifier_refuses_a_bookkeeper_that_can_run_or_code(monkeypatch, extra):
    module = load_verifier()
    real = module.read

    def fake(path):
        data = real(path)
        if Path(path).name == f"{BOOK}.json":
            data = copy.deepcopy(data)
            data["tools"].append(extra)
        return data
    monkeypatch.setattr(module, "read", fake)
    with pytest.raises(ValueError, match="bookkeeping role must hold reads and a gated fs_write only"):
        module.check(REPO)
