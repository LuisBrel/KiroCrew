"""Venture 0.15.0: leads and pipeline (PLAN 13.3, decided by Luis on 2026-11-08).

A new lead-finding skill and SOP (open public sources, the legal gate, a minimal lead record after the person's
yes), outreach-planning 1.2.0 with the outreach-campaign SOP (digital first, drafts per allowed route, the person
sends), a sales-pipeline rewritten for services (objections on the do-not-contact list at once, consents only from
proof, deletion only after a yes), the outreach and pipeline templates, and the pipeline in the daily brief, the
weekly board and the monthly metrics. No agent sends, posts, uploads, calls or connects.
These pins were written from the plan before the first run of the suite.

Venture 0.16.0 (2026-11-08): the newest release test pins the version and the counts
(test_v0160_money.py; from 0.17.0, test_v0170_views.py).
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
URI = re.compile(r"skill://~/\.kiro/crew/skills/venture-control/([a-z0-9-]+)/SKILL\.md")
VERSION = "0.15.0"
DISCLAIMER = "Draft for review. Not legal advice."
NOT_SENT = "Draft. Not sent."
WEB_ROLES = {"research-opportunity-lead", "ux-researcher", "lead-researcher"}
RESULT = "Return one structured step result with evidence, claim types, confidence, and next transition."

NEW_SKILLS = {"lead-finding": "lead-researcher"}
# role -> the skills it gained in 0.15.0.
ADDED = {
    "lead-researcher": ["lead-finding"],
    "sales-lead": ["lead-finding"],
    "policy-compliance-reviewer": ["outreach-planning"],
}
# role -> how its 0.15.0 prompt note starts.
NOTES = {
    "lead-researcher": "Lead finding:",
    "sales-lead": "Leads and pipeline:",
    "policy-compliance-reviewer": "Legal gate:",
    "growth-marketing-lead": "Outreach:",
    "content-production-lead": "Outreach posts:",
    "data-metrics-lead": "Channel numbers:",
    "chief-of-staff": "Pipeline in the brief:",
}
NEW_SOPS = {
    "sops/workflows/lead-finding.md": "task:lead_finding",
    "sops/workflows/outreach-campaign.md": "task:outreach_campaign",
}
# (step_id, owner, capability, skill_ref, template_ref, execution_mode, approval, gates)
STEPS = {
    "sops/workflows/lead-finding.md": [
        ("search-brief", "sales-lead", "knowledge-retrieval", "skills/lead-finding/SKILL.md", None, "read_only", "none", []),
        ("find", "lead-researcher", "browsing", "skills/lead-finding/SKILL.md", None, "read_only", "none", []),
        ("verify", "lead-researcher", "browsing", "skills/lead-finding/SKILL.md", None, "read_only", "none", []),
        ("website-check", "lead-researcher", "research-synthesis", "skills/lead-finding/SKILL.md", None, "read_only", "none", []),
        ("score", "sales-lead", "metrics-analysis", "skills/lead-finding/SKILL.md", None, "read_only", "none", []),
        ("legal-gate", "policy-compliance-reviewer", "decision-analysis", "skills/outreach-planning/SKILL.md", None, "read_only", "none", []),
        ("lead-records", "sales-lead", "project-tracking", "skills/lead-finding/SKILL.md", "templates/pipeline/lead.json", "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
    ],
    "sops/workflows/outreach-campaign.md": [
        ("campaign-brief", "sales-lead", "knowledge-retrieval", "skills/outreach-planning/SKILL.md", None, "read_only", "none", []),
        ("weekly-plan", "sales-lead", "project-tracking", "skills/outreach-planning/SKILL.md", "templates/pipeline/weekly-plan.json", "reversible_write", "none", []),
        ("website-check-drafts", "sales-lead", "content-drafting", "skills/lead-finding/SKILL.md", "templates/outreach/en/website-check.md", "reversible_write", "none", []),
        ("message-drafts", "sales-lead", "content-drafting", "skills/outreach-planning/SKILL.md", "templates/outreach/en/letter.md", "reversible_write", "none", []),
        ("post-drafts", "content-production-lead", "content-drafting", "skills/content-production/SKILL.md", None, "reversible_write", "none", []),
        ("letter-batch", "sales-lead", "artifact-authoring", "skills/outreach-planning/SKILL.md", None, "reversible_write", "none", []),
        ("gate-check", "policy-compliance-reviewer", "decision-analysis", "skills/outreach-planning/SKILL.md", None, "read_only", "none", []),
        ("send-request", "sales-lead", "external-communication", "skills/outreach-planning/SKILL.md", None, "irreversible", "founder_required", ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED", "COMMUNICATION_CREDENTIALS_BROKERED"]),
        ("contact-record", "sales-lead", "project-tracking", "skills/lead-finding/SKILL.md", None, "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
    ],
    "sops/workflows/sales-pipeline.md": [
        ("pipeline-read", "sales-lead", "knowledge-retrieval", "skills/lead-finding/SKILL.md", None, "read_only", "none", []),
        ("objections", "sales-lead", "project-tracking", "skills/outreach-planning/SKILL.md", None, "reversible_write", "none", []),
        ("consent-record", "sales-lead", "project-tracking", "skills/outreach-planning/SKILL.md", None, "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
        ("stage-update", "sales-lead", "project-tracking", "skills/lead-finding/SKILL.md", None, "reversible_write", "none", []),
        ("economics", "sales-lead", "financial-modeling", "modules/finance/skills/financial-analysis/SKILL.md", "templates/business/pricing-scenarios.json", "reversible_write", "none", []),
        ("retention-check", "sales-lead", "knowledge-retrieval", "skills/outreach-planning/SKILL.md", None, "read_only", "none", []),
        ("deletion-request", "sales-lead", "project-tracking", "skills/outreach-planning/SKILL.md", None, "irreversible", "founder_required", ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED"]),
        ("communication-request", "sales-lead", "external-communication", "skills/outreach-planning/SKILL.md", None, "irreversible", "founder_required", ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED", "COMMUNICATION_CREDENTIALS_BROKERED"]),
        ("commitment-request", "finance-lead", "financial-commitment", "modules/finance/skills/financial-analysis/SKILL.md", None, "irreversible", "founder_required", ["P0_ACCEPTED", "FOUNDER_AUTHENTICATED"]),
    ],
    "sops/workflows/daily-operations.md": [
        ("collect-status", "chief-of-staff", "knowledge-retrieval", "skills/weekly-rituals/SKILL.md", None, "read_only", "none", []),
        ("pipeline-tasks", "sales-lead", "knowledge-retrieval", "skills/outreach-planning/SKILL.md", None, "read_only", "none", []),
        ("identify-blockers", "chief-of-staff", "decision-analysis", "skills/goal-decomposition/SKILL.md", None, "read_only", "none", []),
        ("prepare-brief", "content-production-lead", "artifact-authoring", "skills/weekly-rituals/SKILL.md", None, "reversible_write", "none", []),
    ],
    "sops/workflows/weekly-board.md": [
        ("portfolio", "chief-of-staff", "portfolio-analysis", "skills/weekly-rituals/SKILL.md", None, "read_only", "none", []),
        ("financials", "finance-lead", "financial-modeling", "modules/finance/skills/financial-analysis/SKILL.md", None, "read_only", "none", []),
        ("pipeline", "sales-lead", "metrics-analysis", "skills/outreach-planning/SKILL.md", None, "read_only", "none", []),
        ("opportunities", "research-opportunity-lead", "opportunity-scoring", "modules/research/skills/opportunity-scoring/SKILL.md", None, "read_only", "none", []),
        ("risks", "security-privacy-reviewer", "security-review", "skills/venture-security-review/SKILL.md", None, "read_only", "none", []),
        ("packet", "content-production-lead", "board-preparation", "skills/weekly-rituals/SKILL.md", None, "reversible_write", "none", []),
        ("decision-queue", "content-production-lead", "board-preparation", "skills/weekly-rituals/SKILL.md", None, "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
    ],
}
# Steps that write a record only after the person's word: founder_required, not irreversible.
RECORD_AFTER_YES = [
    ("sops/workflows/lead-finding.md", "lead-records"),
    ("sops/workflows/outreach-campaign.md", "contact-record"),
    ("sops/workflows/sales-pipeline.md", "consent-record"),
    ("sops/workflows/weekly-board.md", "decision-queue"),
]
IRREVERSIBLE = [
    ("sops/workflows/outreach-campaign.md", "send-request"),
    ("sops/workflows/sales-pipeline.md", "deletion-request"),
    ("sops/workflows/sales-pipeline.md", "communication-request"),
    ("sops/workflows/sales-pipeline.md", "commitment-request"),
]
OUTREACH = {
    "en": ["art14-notice.md", "call-script.md", "connection-note.md", "double-opt-in-email.md", "follow-ups.md", "letter.md", "newsletter.md", "opt-in-page.md", "reply-card.md", "website-check.md"],
    "de": ["art14-notice.md", "call-script.md", "connection-note.md", "double-opt-in-email.md", "follow-ups.md", "letter.md", "newsletter.md", "opt-in-page.md", "reply-card.md", "website-check.md"],
    "es": ["art14-notice.md", "call-script.md", "connection-note.md", "double-opt-in-email.md", "follow-ups.md", "letter.md", "newsletter.md", "opt-in-page.md", "reply-card.md", "website-check.md"],
}
WITH_DISCLAIMER = {"art14-notice.md", "opt-in-page.md"}
PIPELINE = ["consent-log.json", "do-not-contact.json", "lead.json", "weekly-plan.json"]
PLANNING_SECTIONS = ["## Platform profiles", "## Legal gate", "## Digital first", "## Consent log and do-not-contact",
                     "## Letters through a print-and-post service", "## Weekly plan", "## Numbers per channel",
                     "## Output contract"]
CHANNEL_KPIS = ["`channel-funnel`", "`revenue-per-source`", "`cost-per-reply`", "`cost-per-win`"]


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def flat(s):
    return " ".join(s.split())


def manifest():
    return read("app.json")


def specs():
    return {read(rel)["name"]: read(rel) for rel in manifest()["agents"]}


def skills_of(spec):
    return [URI.fullmatch(u).group(1) for u in spec["resources"]]


def front(rel):
    return text(rel).split("---\n", 2)[1]


def section(rel, title):
    return flat(text(rel).split(f"\n{title}\n", 1)[1].split("\n## ", 1)[0])


def instruction(rel):
    return flat(text(rel).split("## App-local instruction", 1)[1].split("## Imported workflow contract", 1)[0])


def steps(rel):
    """Ordered step rows of a SOP's yaml block, as STEPS tuples."""
    block = text(rel).split("```yaml", 1)[1].split("```", 1)[0]
    rows = []
    for chunk in block.split("\n- sequence: ")[1:]:
        field = lambda key: re.search(rf"^\s+{key}: (\S+)$", chunk, re.M).group(1)
        template = re.search(r"^  template_ref: (\S+)$", chunk, re.M)
        gates = re.search(r"^  gates:(.*?)^  on_denial:", chunk, re.M | re.S).group(1)
        rows.append((field("step_id"), field("owner_agent"), field("required_capability"), field("skill_ref"),
                     template.group(1) if template else None, field("execution_mode"), field("approval"),
                     [] if gates.strip() == "[]" else re.findall(r"^  - (\S+)$", gates, re.M)))
    return rows


# -- version and counts ----------------------------------------------------------------


def test_changelog_keeps_the_0150_entry():
    assert VERSION in re.findall(r"^## (\S+)", text("CHANGELOG.md"), re.M)


# -- skills ----------------------------------------------------------------------------


def test_lead_finding_is_declared_and_loaded_by_its_owner():
    assert "skills/lead-finding" in manifest()["skills"]
    head = front("skills/lead-finding/SKILL.md")
    assert re.search(r"^name: lead-finding$", head, re.M) and re.search(r"^version: 1\.0\.0$", head, re.M)
    assert re.search(r"^owner_agent: lead-researcher$", head, re.M)
    caps = re.search(r"^required_capabilities:\n((?:- \S+\n)+)", head, re.M).group(1)
    assert re.findall(r"^- (\S+)$", caps, re.M) == ["browsing", "research-synthesis"]
    assert "lead-finding" in skills_of(specs()["lead-researcher"])


def test_lead_finding_keeps_to_open_sources_and_a_minimal_record():
    body = flat(text("skills/lead-finding/SKILL.md").split("---\n", 2)[2])
    for needle in ("Overpass API", "\u00a9 OpenStreetMap contributors", "PageSpeed Insights", "## Score and the shortlist",
                   "## Personal data", "## The lead record", "## A country without a checked pack", "## Output contract"):
        assert needle in body, needle
    desc = re.search(r"^description: (.*)$", front("skills/lead-finding/SKILL.md"), re.M).group(1)
    assert "never contacts anyone, logs in, submits a form or scrapes a social network" in desc


@pytest.mark.parametrize("role", sorted(ADDED))
def test_role_loads_the_skills_it_gained(role):
    s = specs()[role]
    have = skills_of(s)
    assert set(ADDED[role]) <= set(have), role
    assert have[0] == "code-of-conduct"
    lines = [l for l in s["prompt"].split("\n") if l.startswith("App-local skill references:")]
    assert lines == ["App-local skill references: " + ", ".join(have) + "."]


@pytest.mark.parametrize("role", sorted(NOTES))
def test_role_note_sits_before_the_code_of_conduct(role):
    p = specs()[role]["prompt"]
    lines = [l for l in p.split("\n") if l.startswith(NOTES[role])]
    assert len(lines) == 1, role
    assert p.index(lines[0]) < p.index("Code of conduct:")


def test_outreach_planning_1_2_0_sections_in_order():
    rel = "skills/outreach-planning/SKILL.md"
    head = front(rel)
    assert re.search(r"^version: 1\.2\.0$", head, re.M)
    assert re.search(r"^owner_agent: growth-marketing-lead$", head, re.M)
    body = text(rel)
    positions = [body.index(f"\n{s}\n") for s in PLANNING_SECTIONS]
    assert positions == sorted(positions)
    gate = section(rel, "## Legal gate")
    assert "the stricter one wins" in gate
    assert "de-side-job" in section(rel, "## Weekly plan")
    assert "outreach-planning" in skills_of(specs()["policy-compliance-reviewer"])


def test_company_metrics_1_2_0_channel_kpis():
    rel = "skills/company-metrics/SKILL.md"
    assert re.search(r"^version: 1\.2\.0$", front(rel), re.M)
    kpis = flat(text(rel).split("## Standard KPI set", 1)[1].split("## Monthly snapshot method", 1)[0])
    for kpi in CHANNEL_KPIS + ["`client-share`"]:
        assert kpi in kpis, kpi
    assert "- `cost-per-reply` and `cost-per-win`:" in kpis


# -- SOPs ------------------------------------------------------------------------------


@pytest.mark.parametrize("rel", sorted(NEW_SOPS))
def test_new_sop_is_staged_and_registered(rel):
    assert rel in manifest()["sops"]
    body = text(rel)
    for marker in ("Status: `staged-not-active`", "Invocation: manual KiroCrew task only",
                   f"Source trigger retained as context: `{NEW_SOPS[rel]}`", "Schedule state: `not-created`",
                   "\n## Objective\n", "\n## App-local instruction\n", "\n## Imported workflow contract\n",
                   "It is not a cron, does not create a session", "\nstate: STAGED_NOT_ACTIVATED\n",
                   "\nschema: company.workflow.v1\n", f"\ntrigger: {NEW_SOPS[rel]}\n"):
        assert marker in body, marker
    wid = Path(rel).stem
    staged = {w["sopPath"]: w for w in read("company/suite-display-index.v2.json")["workflows"]}
    assert staged[rel]["id"] == wid and staged[rel]["scheduleState"] == "not-created"
    catalog = {w["sopPath"]: w for w in read("company/workflow-catalog.v1.json")["workflows"]}
    assert catalog[rel]["id"] == wid
    org = read("company/organization.v1.json")["organization"]
    assert wid in {w["id"] for w in org["workflows"]} and org["counts"]["workflows"] == len(org["workflows"])


def test_sales_pipeline_keeps_its_title_and_trigger():
    body = text("sops/workflows/sales-pipeline.md")
    assert body.split("\n", 1)[0] == "# Sales Pipeline"
    assert "Source trigger retained as context: `task:approved_offer_work`" in body
    assert "\ntrigger: task:approved_offer_work\n" in body


@pytest.mark.parametrize("rel", sorted(STEPS))
def test_steps_are_the_pinned_rows(rel):
    assert steps(rel) == STEPS[rel]


@pytest.mark.parametrize("rel", sorted(STEPS))
def test_each_step_fits_its_owner(rel):
    s = specs()
    caps = {a["id"]: set(a["capabilityIds"]) for a in read("company/organization.v1.json")["organization"]["agents"]}
    for sid, owner, cap, skill, template, mode, approval, gates in steps(rel):
        tools = set(s[owner]["tools"])
        assert (ROOT / skill).is_file() and Path(skill).parent.name in skills_of(s[owner]), (sid, owner, skill)
        assert cap in caps[owner], (sid, owner, cap)
        if mode != "read_only":
            assert "fs_write" in tools or approval == "founder_required", (sid, owner)
        if mode == "irreversible":
            assert approval == "founder_required" and "P0_ACCEPTED" in gates, sid
        if owner in WEB_ROLES:
            assert mode == "read_only", (sid, owner)
        if template:
            assert (ROOT / template).is_file(), template


def test_records_wait_for_the_persons_word():
    found = [(rel, r[0]) for rel in STEPS for r in steps(rel) if r[6] == "founder_required" and r[5] != "irreversible"]
    assert found == RECORD_AFTER_YES
    for rel, sid in RECORD_AFTER_YES:
        row = [r for r in steps(rel) if r[0] == sid][0]
        assert "APPROVAL_ROUTER_ACCEPTED" in row[7], (rel, sid)
    assert [(rel, r[0]) for rel in STEPS for r in steps(rel) if r[5] == "irreversible"] == IRREVERSIBLE


def test_an_objection_is_recorded_at_once_and_a_deletion_waits_for_a_yes():
    rows = {r[0]: r for r in steps("sops/workflows/sales-pipeline.md")}
    ids = list(rows)
    assert ids.index("objections") < ids.index("consent-record") < ids.index("stage-update")
    assert rows["objections"][5:] == ("reversible_write", "none", [])
    assert rows["deletion-request"][5:] == ("irreversible", "founder_required", ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED"])
    text_ = instruction("sops/workflows/sales-pipeline.md")
    for needle in ("it needs no approval and no agent undoes it", "no agent invents or infers a consent",
                   "never a do-not-contact entry"):
        assert needle in text_, needle


def test_lead_researcher_writes_nothing_in_the_lead_steps():
    for rel in STEPS:
        for r in steps(rel):
            if r[1] == "lead-researcher":
                assert r[2] in {"browsing", "research-synthesis"} and r[5] == "read_only", (rel, r[0])
    owners = [r[1] for r in steps("sops/workflows/lead-finding.md")]
    assert owners.count("lead-researcher") == 3


@pytest.mark.parametrize("rel,needles", [
    ("sops/workflows/lead-finding.md", ("\u00a9 OpenStreetMap contributors", "unknown means blocked",
                                        "No agent contacts a lead")),
    ("sops/workflows/outreach-campaign.md", ("(rules library `de-side-job`)",
                                             "without the agreement on file the batch stays a draft",
                                             "No agent sends, posts, uploads, calls or connects; the person does.")),
    ("sops/workflows/sales-pipeline.md", ("found, verified, checked, route chosen, contacted, replied",
                                          "`templates/business/pricing-scenarios.json`")),
])
def test_sop_instruction_contract(rel, needles):
    text_ = instruction(rel)
    assert RESULT in text_ and "stop with `DENIED`" in text_
    for needle in needles:
        assert needle in text_, needle


def test_pipeline_in_the_brief_the_board_and_the_metrics():
    assert "the pipeline tasks due today" in flat(text("sops/workflows/daily-operations.md").split("## Objective", 1)[1])
    assert "The pipeline step lists today's tasks and follow-ups" in instruction("sops/workflows/daily-operations.md")
    assert "the largest client share against its warning at 50 percent" in instruction("sops/workflows/weekly-board.md")
    metrics = instruction("sops/workflows/metrics-review.md")
    for kpi in CHANNEL_KPIS:
        assert kpi in metrics, kpi
    assert "numbers per channel and lead source" in flat(text("sops/workflows/metrics-review.md").split("## Objective", 1)[1])


def test_the_web_role_stays_read_only():
    tools = set(specs()["lead-researcher"]["tools"])
    assert {"web_fetch", "web_search"} <= tools and not {"fs_write", "execute_bash", "code"} & tools


def test_conductor_routes_leads_and_pipeline():
    p = specs()["venture-control-conductor"]["prompt"]
    lines = [l for l in p.split("\n") if l.startswith("Leads and pipeline.")]
    assert len(lines) == 1 and p.index("Setup and sales.") < p.index("Leads and pipeline.") < p.index("Your team")
    for name in ("Venture/Company", "lead-finding SOP", "outreach-campaign SOP", "sales-pipeline SOP",
                 "policy-compliance-reviewer", "lead-researcher"):
        assert name in lines[0], name
    assert "every letter, call, email and message is sent by Luis" in lines[0]


# -- templates -------------------------------------------------------------------------


def test_outreach_template_sets_and_notices():
    assert (ROOT / "templates/outreach/README.md").is_file()
    for lang, files in OUTREACH.items():
        assert sorted(p.name for p in (ROOT / "templates/outreach" / lang).iterdir()) == files, lang
        for name in files:
            head = DISCLAIMER if name in WITH_DISCLAIMER else NOT_SENT
            assert text(f"templates/outreach/{lang}/{name}").startswith(head + "\n"), (lang, name)


@pytest.mark.parametrize("name", PIPELINE)
def test_pipeline_record_is_a_blank_template(name):
    doc = read(f"templates/pipeline/{name}")
    assert doc["template"] == Path(name).stem
    assert doc["schema"] == f"venture.{Path(name).stem}-template.v1"
    assert doc["status"] == "blank-template-not-pipeline-evidence"
    assert doc["external_effects_authorized"] is False
    assert (ROOT / "templates/pipeline/README.md").is_file()


def test_new_text_has_no_long_dashes():
    paths = [ROOT / "skills" / s / "SKILL.md" for s in ("lead-finding", "outreach-planning")]
    paths += [ROOT / r for r in STEPS]
    paths += [p for kind in ("outreach", "pipeline") for p in (ROOT / "templates" / kind).rglob("*") if p.is_file()]
    bad = [p.relative_to(ROOT).as_posix() for p in paths if "\u2014" in p.read_text(encoding="utf-8")
           or "\u2013" in p.read_text(encoding="utf-8")]
    assert bad == []


def test_ui_embed_lists_the_new_sops():
    dist = text("ui/dist/index.mjs")
    for rel in NEW_SOPS:
        assert f'id: "{Path(rel).stem}",' in dist and f'sopPath: "{rel}",' in dist, rel
