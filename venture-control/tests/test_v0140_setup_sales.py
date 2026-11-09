"""Venture 0.14.0: the setup and sales kit (PLAN 13.2, decided by Luis on 2026-11-08).

Five skills (offer-design, proposal-writing, contracts-and-ndas, client-checks, client-communication), the
contract, sales and message templates in EN/DE/ES, seven new staged SOPs and four updated ones. Every price,
proposal, contract and message stays a draft: a step that records or sends anything waits for the person's word.
These pins were written from the plan before the first run of the suite.

Venture 0.15.0 (2026-11-08): the newest release test pins the version and the counts
(test_v0150_leads_pipeline.py), and outreach-planning and company-metrics moved past 1.1.0.
Venture 0.17.0 (2026-11-08): client-communication moved past 1.0.0 (the Approvals tab's sent-log line).
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
URI = re.compile(r"skill://~/\.kiro/crew/skills/venture-control/([a-z0-9-]+)/SKILL\.md")
VERSION = "0.14.0"
DISCLAIMER = "Draft for review. Not legal advice."
WEB_ROLES = {"research-opportunity-lead", "ux-researcher", "lead-researcher"}

# skill -> owner (front matter), all five new in 0.14.0.
NEW_SKILLS = {
    "offer-design": "sales-lead",
    "proposal-writing": "sales-lead",
    "contracts-and-ndas": "legal-contracts-reviewer",
    "client-checks": "policy-compliance-reviewer",
    "client-communication": "customer-success-lead",
}
# role -> the kit skills it gained in 0.14.0.
ADDED = {
    "sales-lead": ["offer-design", "proposal-writing", "contracts-and-ndas", "client-checks", "client-communication"],
    "finance-lead": ["offer-design"],
    "lead-researcher": ["offer-design", "client-checks"],
    "legal-contracts-reviewer": ["contracts-and-ndas"],
    "policy-compliance-reviewer": ["client-checks"],
    "client-delivery-lead": ["contracts-and-ndas", "client-communication"],
    "customer-success-lead": ["client-communication"],
    "product-lead": ["proposal-writing"],
    "final-verification-agent": ["proposal-writing", "contracts-and-ndas"],
    "people-contractors-lead": ["contracts-and-ndas"],
}
NEW_SOPS = {
    "sops/workflows/company-setup.md": "task:company_setup",
    "sops/workflows/offer-design.md": "task:offer_design",
    "sops/workflows/discovery-call.md": "task:discovery_call",
    "sops/workflows/proposal.md": "task:proposal",
    "sops/workflows/nda.md": "task:nda_request",
    "sops/workflows/client-onboarding.md": "task:client_onboarding",
    "sops/workflows/change-request.md": "task:change_request",
}
UPDATED_SOPS = [
    "sops/workflows/contract-review.md",
    "sops/workflows/customer-support.md",
    "sops/workflows/client-delivery.md",
    "sops/workflows/linkedin-publishing.md",
]
# (step_id, owner, capability, skill_ref, template_ref, execution_mode, approval, gates)
STEPS = {
    "sops/workflows/company-setup.md": [
        ("setup-questions", "operations-admin-lead", "knowledge-retrieval", "skills/company-setup/SKILL.md", None, "read_only", "none", []),
        ("setup-record", "operations-admin-lead", "artifact-authoring", "skills/company-setup/SKILL.md", None, "reversible_write", "none", []),
        ("setup-checklist", "operations-admin-lead", "decision-analysis", "skills/country-rules/SKILL.md", None, "read_only", "none", []),
        ("employer-check", "legal-contracts-reviewer", "decision-analysis", "skills/contracts-and-ndas/SKILL.md", None, "read_only", "none", []),
        ("money-check", "finance-lead", "financial-modeling", "skills/country-rules/SKILL.md", None, "read_only", "none", []),
        ("checklist-check", "final-verification-agent", "decision-analysis", "skills/rules-library/SKILL.md", None, "read_only", "none", []),
        ("setup-draft", "operations-admin-lead", "artifact-authoring", "skills/company-setup/SKILL.md", None, "reversible_write", "none", []),
    ],
    "sops/workflows/offer-design.md": [
        ("offer-brief", "sales-lead", "knowledge-retrieval", "skills/offer-design/SKILL.md", None, "read_only", "none", []),
        ("cost-floor", "finance-lead", "financial-modeling", "skills/offer-design/SKILL.md", "templates/business/pricing-scenarios.json", "read_only", "none", []),
        ("market-check", "lead-researcher", "browsing", "skills/offer-design/SKILL.md", None, "read_only", "none", []),
        ("tiers-draft", "sales-lead", "artifact-authoring", "skills/offer-design/SKILL.md", "templates/business/pricing-scenarios.json", "reversible_write", "none", []),
        ("terms-check", "legal-contracts-reviewer", "decision-analysis", "skills/contracts-and-ndas/SKILL.md", None, "read_only", "none", []),
        ("offer-record", "sales-lead", "project-tracking", "skills/offer-design/SKILL.md", None, "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
    ],
    "sops/workflows/discovery-call.md": [
        ("call-brief", "sales-lead", "knowledge-retrieval", "skills/proposal-writing/SKILL.md", None, "read_only", "none", []),
        ("company-research", "lead-researcher", "research-synthesis", "skills/client-checks/SKILL.md", None, "read_only", "none", []),
        ("question-sheet", "sales-lead", "content-drafting", "skills/proposal-writing/SKILL.md", "templates/sales/en/discovery-questions.md", "reversible_write", "none", []),
        ("call-notes", "sales-lead", "artifact-authoring", "skills/proposal-writing/SKILL.md", "templates/business/discovery-brief.json", "reversible_write", "none", []),
        ("follow-up-draft", "sales-lead", "content-drafting", "skills/client-communication/SKILL.md", None, "reversible_write", "none", []),
    ],
    "sops/workflows/proposal.md": [
        ("problem-brief", "sales-lead", "knowledge-retrieval", "skills/proposal-writing/SKILL.md", None, "read_only", "none", []),
        ("likely-causes", "product-lead", "decision-analysis", "skills/proposal-writing/SKILL.md", None, "read_only", "none", []),
        ("estimate-request", "product-lead", "project-tracking", "skills/swe-handoff/SKILL.md", "templates/clients/handoff.json", "reversible_write", "none", []),
        ("estimate-read", "product-lead", "knowledge-retrieval", "skills/swe-handoff/SKILL.md", None, "read_only", "none", []),
        ("proposal-draft", "sales-lead", "artifact-authoring", "skills/proposal-writing/SKILL.md", "templates/business/offer-proposal.json", "reversible_write", "none", []),
        ("price-check", "finance-lead", "financial-modeling", "skills/offer-design/SKILL.md", None, "read_only", "none", []),
        ("terms-check", "legal-contracts-reviewer", "decision-analysis", "skills/contracts-and-ndas/SKILL.md", None, "read_only", "none", []),
        ("proposal-check", "final-verification-agent", "decision-analysis", "skills/proposal-writing/SKILL.md", None, "read_only", "none", []),
        ("sent-record", "sales-lead", "project-tracking", "skills/client-communication/SKILL.md", None, "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
    ],
    "sops/workflows/nda.md": [
        ("nda-intake", "legal-contracts-reviewer", "knowledge-retrieval", "skills/contracts-and-ndas/SKILL.md", None, "read_only", "none", []),
        ("their-draft-review", "legal-contracts-reviewer", "decision-analysis", "skills/contracts-and-ndas/SKILL.md", None, "read_only", "none", []),
        ("nda-draft", "legal-contracts-reviewer", "artifact-authoring", "skills/contracts-and-ndas/SKILL.md", "templates/contracts/en/nda-mutual.md", "reversible_write", "none", []),
        ("data-check", "policy-compliance-reviewer", "security-review", "skills/venture-security-review/SKILL.md", None, "read_only", "none", []),
        ("nda-check", "final-verification-agent", "decision-analysis", "skills/contracts-and-ndas/SKILL.md", None, "read_only", "none", []),
        ("nda-record", "sales-lead", "project-tracking", "skills/client-communication/SKILL.md", None, "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
    ],
    "sops/workflows/client-onboarding.md": [
        ("client-intake", "sales-lead", "knowledge-retrieval", "skills/client-checks/SKILL.md", None, "read_only", "none", []),
        ("lookup", "lead-researcher", "browsing", "skills/client-checks/SKILL.md", None, "read_only", "none", []),
        ("checks-review", "policy-compliance-reviewer", "decision-analysis", "skills/client-checks/SKILL.md", None, "read_only", "none", []),
        ("status-risk", "legal-contracts-reviewer", "decision-analysis", "skills/contracts-and-ndas/SKILL.md", None, "read_only", "none", []),
        ("client-share", "data-metrics-lead", "metrics-analysis", "skills/company-metrics/SKILL.md", None, "read_only", "none", []),
        ("folder-setup", "client-delivery-lead", "artifact-authoring", "skills/client-folders/SKILL.md", "templates/clients/client.json", "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
        ("onboarding-note", "client-delivery-lead", "artifact-authoring", "skills/client-folders/SKILL.md", None, "reversible_write", "none", []),
    ],
    "sops/workflows/change-request.md": [
        ("change-intake", "client-delivery-lead", "knowledge-retrieval", "skills/contracts-and-ndas/SKILL.md", None, "read_only", "none", []),
        ("scope-compare", "product-lead", "decision-analysis", "skills/swe-handoff/SKILL.md", None, "read_only", "none", []),
        ("estimate-request", "product-lead", "project-tracking", "skills/swe-handoff/SKILL.md", None, "reversible_write", "none", []),
        ("change-draft", "client-delivery-lead", "artifact-authoring", "skills/contracts-and-ndas/SKILL.md", "templates/contracts/en/change-request.md", "reversible_write", "none", []),
        ("price-check", "finance-lead", "financial-modeling", "skills/offer-design/SKILL.md", None, "read_only", "none", []),
        ("change-check", "final-verification-agent", "decision-analysis", "skills/contracts-and-ndas/SKILL.md", None, "read_only", "none", []),
        ("change-record", "client-delivery-lead", "project-tracking", "skills/client-folders/SKILL.md", None, "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
        ("spec-update", "product-lead", "project-tracking", "skills/swe-handoff/SKILL.md", "templates/clients/handoff.json", "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
    ],
    "sops/workflows/contract-review.md": [
        ("intake", "legal-contracts-reviewer", "knowledge-retrieval", "skills/venture-workspace/SKILL.md", None, "read_only", "none", []),
        ("clause-review", "legal-contracts-reviewer", "decision-analysis", "skills/contracts-and-ndas/SKILL.md", None, "read_only", "none", []),
        ("status-risk-check", "legal-contracts-reviewer", "decision-analysis", "skills/contracts-and-ndas/SKILL.md", None, "read_only", "none", []),
        ("data-terms-check", "policy-compliance-reviewer", "security-review", "skills/venture-security-review/SKILL.md", None, "read_only", "none", []),
        ("commercial-terms-check", "finance-lead", "financial-modeling", "modules/finance/skills/financial-analysis/SKILL.md", None, "read_only", "none", []),
        ("redline-draft", "legal-contracts-reviewer", "artifact-authoring", "skills/contracts-and-ndas/SKILL.md", None, "reversible_write", "none", []),
        ("founder-decision-request", "legal-contracts-reviewer", "decision-analysis", "skills/venture-workspace/SKILL.md", None, "irreversible", "founder_required", ["P0_ACCEPTED", "FOUNDER_AUTHENTICATED"]),
    ],
    "sops/workflows/customer-support.md": [
        ("triage", "customer-success-lead", "knowledge-retrieval", "skills/venture-workspace/SKILL.md", None, "read_only", "none", []),
        ("approval-level", "customer-success-lead", "knowledge-retrieval", "skills/client-communication/SKILL.md", None, "read_only", "none", []),
        ("reply-draft", "customer-success-lead", "content-drafting", "skills/client-communication/SKILL.md", None, "reversible_write", "none", []),
        ("reply-request", "customer-success-lead", "external-communication", "skills/content-production/SKILL.md", None, "irreversible", "founder_required", ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED", "COMMUNICATION_CREDENTIALS_BROKERED"]),
        ("follow-up-record", "customer-success-lead", "project-tracking", "skills/venture-workspace/SKILL.md", None, "reversible_write", "none", []),
    ],
    "sops/workflows/client-delivery.md": [
        ("discovery", "client-delivery-lead", "knowledge-retrieval", "skills/venture-workspace/SKILL.md", "templates/business/discovery-brief.json", "read_only", "none", []),
        ("scope-proposal", "client-delivery-lead", "artifact-authoring", "skills/venture-workspace/SKILL.md", "templates/business/offer-proposal.json", "reversible_write", "none", []),
        ("pricing-check", "finance-lead", "financial-modeling", "modules/finance/skills/financial-analysis/SKILL.md", "templates/business/pricing-scenarios.json", "read_only", "none", []),
        ("contract-check", "legal-contracts-reviewer", "decision-analysis", "skills/venture-workspace/SKILL.md", None, "read_only", "none", []),
        ("status-read", "client-delivery-lead", "knowledge-retrieval", "skills/client-folders/SKILL.md", None, "read_only", "none", []),
        ("delivery-tracking", "client-delivery-lead", "project-tracking", "skills/venture-workspace/SKILL.md", None, "reversible_write", "none", []),
        ("status-report-draft", "client-delivery-lead", "content-drafting", "skills/client-communication/SKILL.md", None, "reversible_write", "none", []),
        ("acceptance-note-draft", "client-delivery-lead", "artifact-authoring", "skills/contracts-and-ndas/SKILL.md", "templates/contracts/en/acceptance-note.md", "reversible_write", "none", []),
        ("handover", "client-delivery-lead", "artifact-authoring", "skills/venture-workspace/SKILL.md", "templates/business/client-handover.json", "reversible_write", "none", []),
        ("case-study-draft", "client-delivery-lead", "content-drafting", "skills/venture-workspace/SKILL.md", "templates/business/case-study.json", "reversible_write", "none", []),
        ("acceptance-request", "client-delivery-lead", "external-communication", "skills/venture-workspace/SKILL.md", None, "irreversible", "founder_required", ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED", "COMMUNICATION_CREDENTIALS_BROKERED"]),
    ],
    "sops/workflows/linkedin-publishing.md": [
        ("research", "research-opportunity-lead", "research-synthesis", "modules/research/skills/opportunity-research/SKILL.md", None, "read_only", "none", []),
        ("draft", "content-production-lead", "content-drafting", "skills/content-production/SKILL.md", None, "reversible_write", "none", []),
        ("quality-gate", "growth-marketing-lead", "distribution-planning", "skills/outreach-planning/SKILL.md", None, "read_only", "none", []),
        ("profile-check", "growth-marketing-lead", "distribution-planning", "skills/outreach-planning/SKILL.md", None, "read_only", "none", []),
        ("publish-request", "growth-marketing-lead", "external-publish", "skills/outreach-planning/SKILL.md", None, "irreversible", "founder_required", ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED", "PUBLISHING_CREDENTIALS_BROKERED"]),
    ],
}
# Steps that write a record only after the person's word: founder_required, not irreversible.
RECORD_AFTER_YES = [
    ("sops/workflows/offer-design.md", "offer-record"),
    ("sops/workflows/proposal.md", "sent-record"),
    ("sops/workflows/nda.md", "nda-record"),
    ("sops/workflows/client-onboarding.md", "folder-setup"),
    ("sops/workflows/change-request.md", "change-record"),
    ("sops/workflows/change-request.md", "spec-update"),
]
IRREVERSIBLE = [
    ("sops/workflows/contract-review.md", "founder-decision-request"),
    ("sops/workflows/customer-support.md", "reply-request"),
    ("sops/workflows/client-delivery.md", "acceptance-request"),
    ("sops/workflows/linkedin-publishing.md", "publish-request"),
]
KIT = {
    "contracts": {
        "en": ["acceptance-note.md", "change-request.md", "contract-result.md", "contract-time.md", "dpa-annex.md", "nda-mutual.md", "nda-one-way.md", "retainer.md", "statement-of-work.md", "subcontractor.md", "trade-contract.md"],
        "de": ["acceptance-note.md", "change-request.md", "contract-result.md", "contract-time.md", "dpa-annex.md", "nda-mutual.md", "nda-one-way.md", "retainer.md", "statement-of-work.md", "subcontractor.md"],
        "es": ["acceptance-note.md", "change-request.md", "contract-result.md", "contract-time.md", "dpa-annex.md", "nda-mutual.md", "nda-one-way.md", "retainer.md", "statement-of-work.md", "subcontractor.md", "trade-contract.md"],
    },
    "sales": {
        "en": ["discovery-questions.md", "proposal.md"],
        "de": ["discovery-questions.md", "proposal.md"],
        "es": ["discovery-questions.md", "proposal.md"],
    },
    "communication": {
        "en": ["messages.md"],
        "de": ["messages.md"],
        "es": ["messages.md"],
    },
}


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


def test_changelog_keeps_the_0140_entry():
    assert VERSION in re.findall(r"^## (\S+)", text("CHANGELOG.md"), re.M)


# -- skills ----------------------------------------------------------------------------


# Skills a later release changed (Venture 0.17.0: client-communication 1.1.0).
MOVED_ON = {"client-communication"}


@pytest.mark.parametrize("skill", sorted(NEW_SKILLS))
def test_new_skill_is_declared_and_loaded_by_its_owner(skill):
    assert f"skills/{skill}" in manifest()["skills"]
    head = front(f"skills/{skill}/SKILL.md")
    version = r"^version: 1\.[1-9][0-9]*\.[0-9]+$" if skill in MOVED_ON else r"^version: 1\.0\.0$"
    assert re.search(rf"^name: {skill}$", head, re.M) and re.search(version, head, re.M)
    owner = NEW_SKILLS[skill]
    assert re.search(rf"^owner_agent: {owner}$", head, re.M)
    assert skill in skills_of(specs()[owner])


@pytest.mark.parametrize("role", sorted(ADDED))
def test_role_loads_the_kit_skills_it_gained(role):
    s = specs()[role]
    have = skills_of(s)
    assert set(ADDED[role]) <= set(have), role
    assert have[0] == "code-of-conduct"
    lines = [l for l in s["prompt"].split("\n") if l.startswith("App-local skill references:")]
    assert lines == ["App-local skill references: " + ", ".join(have) + "."]
    assert s["prompt"].index("Code of conduct:") > 0


def test_changed_skill_versions_and_sections():
    assert re.search(r"^version: 2\.0\.0$", front("skills/company-setup/SKILL.md"), re.M)
    setup = flat(text("skills/company-setup/SKILL.md"))
    for needle in ("employer check", "legal notice", "never register, file, buy, cancel or change access"):
        assert needle in setup, needle
    assert re.search(r"^version: 1\.[1-9][0-9]*\.[0-9]+$", front("skills/outreach-planning/SKILL.md"), re.M)
    assert "\n## Platform profiles\n" in text("skills/outreach-planning/SKILL.md")
    assert re.search(r"^version: 1\.[1-9][0-9]*\.[0-9]+$", front("skills/company-metrics/SKILL.md"), re.M)
    metrics = flat(text("skills/company-metrics/SKILL.md"))
    assert "`client-share`" in metrics and "A warning at 50 percent" in metrics and "an alarm at 70 percent" in metrics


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


def test_the_web_role_stays_read_only():
    tools = set(specs()["lead-researcher"]["tools"])
    assert {"web_fetch", "web_search"} <= tools and not {"fs_write", "execute_bash", "code"} & tools


def test_conductor_routes_setup_and_sales():
    p = specs()["venture-control-conductor"]["prompt"]
    lines = [l for l in p.split("\n") if l.startswith("Setup and sales.")]
    assert len(lines) == 1 and p.index("Setup and sales.") < p.index("Your team")
    for name in ("company-setup", "offer-design", "client-onboarding", "discovery-call", "proposal", "nda",
                 "contract-review", "change-request"):
        assert name in lines[0], name
    assert "stays a draft until Luis sends or signs it" in lines[0]


# -- templates -------------------------------------------------------------------------


def test_kit_template_sets():
    for kind, langs in KIT.items():
        assert (ROOT / "templates" / kind / "README.md").is_file(), kind
        for lang, files in langs.items():
            assert sorted(p.name for p in (ROOT / "templates" / kind / lang).iterdir()) == files, (kind, lang)
    assert "trade-contract.md" not in KIT["contracts"]["de"]
    assert {"trade-contract.md"} <= set(KIT["contracts"]["en"]) & set(KIT["contracts"]["es"])


def test_every_contract_template_opens_with_the_notice():
    for lang, files in KIT["contracts"].items():
        for name in files:
            assert text(f"templates/contracts/{lang}/{name}").startswith(DISCLAIMER + "\n"), (lang, name)
    for lang in ("en", "de", "es"):
        assert text(f"templates/sales/{lang}/proposal.md").startswith("Draft. Not sent.\n"), lang


def test_new_text_has_no_long_dashes():
    paths = [ROOT / "skills" / s / "SKILL.md" for s in [*NEW_SKILLS, "company-setup"]] + [ROOT / r for r in NEW_SOPS]
    paths += [p for kind in KIT for p in (ROOT / "templates" / kind).rglob("*.md")]
    bad = [p.relative_to(ROOT).as_posix() for p in paths if "\u2014" in p.read_text(encoding="utf-8")
           or "\u2013" in p.read_text(encoding="utf-8")]
    assert bad == []


def test_ui_embed_lists_the_new_sops():
    dist = text("ui/dist/index.mjs")
    for rel in NEW_SOPS:
        assert f'id: "{Path(rel).stem}",' in dist and f'sopPath: "{rel}",' in dist, rel
