"""Venture 0.16.0: money (PLAN section 10 and 13.4, decided by Luis on 2026-11-08).

A new invoicing-and-collections skill (the invoice rules per home country, the register, reminders at 3, 14 and 30
days, the tax calendar, time and expenses, the adviser export), the tax-calendar entries of the rules library, five
new SOPs (tax-calendar, acceptance-and-invoice, collections, retainers-and-referrals, client-offboarding), the
finance templates in English, German and Spanish, and the money parts of monthly-close, operations-review, the
weekly board and the morning brief. No agent sends an invoice or a reminder, pays, files or deletes on its own.
These pins were written from the plan before the first run of the suite.

Venture 0.17.0 (2026-11-08): the newest release test pins the version and the counts
(test_v0170_views.py).
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
URI = re.compile(r"skill://~/\.kiro/crew/skills/venture-control/([a-z0-9-]+)/SKILL\.md")
VERSION = "0.16.0"
COUNTS = {"agents": 23, "skills": 30, "sops": 34}
ACCOUNTANT = "Draft for accountant review. Not tax or accounting advice."
DISCLAIMER = "Draft for review. Not legal advice."
NOT_SENT = "Draft. Not sent."
WEB_ROLES = {"research-opportunity-lead", "ux-researcher", "lead-researcher"}
RESULT = "Return one structured step result with evidence, claim types, confidence, and next transition."
IC = "skills/invoicing-and-collections/SKILL.md"
LIB = ROOT / "skills/country-rules/library"

# role -> the skills it gained in 0.16.0.
ADDED = {
    "bookkeeping-lead": ["invoicing-and-collections"],
    "finance-lead": ["invoicing-and-collections"],
    "customer-success-lead": ["invoicing-and-collections"],
    "client-delivery-lead": ["invoicing-and-collections"],
    "operations-admin-lead": ["invoicing-and-collections"],
}
# role -> how its 0.16.0 prompt note starts.
NOTES = {
    "bookkeeping-lead": "Money:",
    "finance-lead": "Money checks:",
    "customer-success-lead": "Retainers and referrals:",
    "client-delivery-lead": "Acceptance and offboarding:",
    "operations-admin-lead": "Tax calendar:",
    "security-privacy-reviewer": "Offboarding:",
}
NEW_SOPS = {
    "sops/workflows/tax-calendar.md": "schedule:monthly",
    "sops/workflows/acceptance-and-invoice.md": "task:acceptance_and_invoice",
    "sops/workflows/collections.md": "schedule:weekly",
    "sops/workflows/retainers-and-referrals.md": "schedule:monthly",
    "sops/workflows/client-offboarding.md": "task:client_offboarding",
}
# (step_id, owner, capability, skill_ref, template_ref, execution_mode, approval, gates)
STEPS = {
    "sops/workflows/tax-calendar.md": [
        ("calendar-read", "operations-admin-lead", "knowledge-retrieval", "skills/country-rules/SKILL.md", None, "read_only", "none", []),
        ("calendar-update", "operations-admin-lead", "project-tracking", "skills/invoicing-and-collections/SKILL.md", "templates/operations/tax-calendar.json", "reversible_write", "none", []),
        ("filing-notes", "bookkeeping-lead", "artifact-authoring", "skills/invoicing-and-collections/SKILL.md", None, "reversible_write", "none", []),
        ("cash-check", "finance-lead", "financial-modeling", "modules/finance/skills/financial-analysis/SKILL.md", None, "read_only", "none", []),
    ],
    "sops/workflows/acceptance-and-invoice.md": [
        ("acceptance-check", "client-delivery-lead", "knowledge-retrieval", "skills/contracts-and-ndas/SKILL.md", None, "read_only", "none", []),
        ("vat-check", "lead-researcher", "browsing", "skills/client-checks/SKILL.md", None, "read_only", "none", []),
        ("invoice-draft", "bookkeeping-lead", "artifact-authoring", "skills/invoicing-and-collections/SKILL.md", None, "reversible_write", "none", []),
        ("invoice-check", "finance-lead", "financial-modeling", "modules/finance/skills/financial-analysis/SKILL.md", None, "read_only", "none", []),
        ("register-entry", "bookkeeping-lead", "project-tracking", "skills/invoicing-and-collections/SKILL.md", "templates/finance/invoice-register.json", "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
        ("send-request", "bookkeeping-lead", "external-communication", "skills/invoicing-and-collections/SKILL.md", None, "irreversible", "founder_required", ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED", "COMMUNICATION_CREDENTIALS_BROKERED"]),
        ("sent-record", "bookkeeping-lead", "project-tracking", "skills/invoicing-and-collections/SKILL.md", None, "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
    ],
    "sops/workflows/collections.md": [
        ("register-read", "bookkeeping-lead", "knowledge-retrieval", "skills/invoicing-and-collections/SKILL.md", None, "read_only", "none", []),
        ("payment-match", "bookkeeping-lead", "financial-modeling", "skills/invoicing-and-collections/SKILL.md", None, "read_only", "none", []),
        ("dispute-check", "customer-success-lead", "knowledge-retrieval", "skills/invoicing-and-collections/SKILL.md", None, "read_only", "none", []),
        ("reminder-drafts", "bookkeeping-lead", "artifact-authoring", "skills/invoicing-and-collections/SKILL.md", None, "reversible_write", "none", []),
        ("cash-check", "finance-lead", "financial-modeling", "modules/finance/skills/financial-analysis/SKILL.md", None, "read_only", "none", []),
        ("send-request", "bookkeeping-lead", "external-communication", "skills/invoicing-and-collections/SKILL.md", None, "irreversible", "founder_required", ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED", "COMMUNICATION_CREDENTIALS_BROKERED"]),
        ("register-update", "bookkeeping-lead", "project-tracking", "skills/invoicing-and-collections/SKILL.md", "templates/finance/invoice-register.json", "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
    ],
    "sops/workflows/retainers-and-referrals.md": [
        ("client-read", "customer-success-lead", "knowledge-retrieval", "skills/client-folders/SKILL.md", None, "read_only", "none", []),
        ("hours-check", "bookkeeping-lead", "financial-modeling", "skills/invoicing-and-collections/SKILL.md", None, "read_only", "none", []),
        ("retainer-report", "customer-success-lead", "artifact-authoring", "skills/client-communication/SKILL.md", "templates/business/retainer-report.json", "reversible_write", "none", []),
        ("referral-draft", "customer-success-lead", "content-drafting", "skills/client-communication/SKILL.md", None, "reversible_write", "none", []),
        ("send-request", "customer-success-lead", "external-communication", "skills/client-communication/SKILL.md", None, "irreversible", "founder_required", ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED", "COMMUNICATION_CREDENTIALS_BROKERED"]),
        ("sent-record", "customer-success-lead", "project-tracking", "skills/client-communication/SKILL.md", None, "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
    ],
    "sops/workflows/client-offboarding.md": [
        ("offboarding-read", "client-delivery-lead", "knowledge-retrieval", "skills/client-folders/SKILL.md", None, "read_only", "none", []),
        ("invoice-check", "bookkeeping-lead", "knowledge-retrieval", "skills/invoicing-and-collections/SKILL.md", None, "read_only", "none", []),
        ("handover-draft", "client-delivery-lead", "artifact-authoring", "skills/client-folders/SKILL.md", "templates/business/client-handover.json", "reversible_write", "none", []),
        ("access-list", "client-delivery-lead", "project-tracking", "skills/client-folders/SKILL.md", None, "reversible_write", "none", []),
        ("retention-check", "security-privacy-reviewer", "security-review", "skills/client-folders/SKILL.md", None, "read_only", "none", []),
        ("send-request", "client-delivery-lead", "external-communication", "skills/client-communication/SKILL.md", None, "irreversible", "founder_required", ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED", "COMMUNICATION_CREDENTIALS_BROKERED"]),
        ("offboarding-record", "client-delivery-lead", "project-tracking", "skills/client-folders/SKILL.md", "templates/clients/offboarding.json", "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
        ("deletion-request", "client-delivery-lead", "project-tracking", "skills/client-folders/SKILL.md", None, "irreversible", "founder_required", ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED"]),
    ],
}
# Steps that write a record only after the person's word: founder_required, not irreversible.
RECORD_AFTER_YES = [
    ("sops/workflows/acceptance-and-invoice.md", "register-entry"),
    ("sops/workflows/acceptance-and-invoice.md", "sent-record"),
    ("sops/workflows/collections.md", "register-update"),
    ("sops/workflows/retainers-and-referrals.md", "sent-record"),
    ("sops/workflows/client-offboarding.md", "offboarding-record"),
]
IRREVERSIBLE = [
    ("sops/workflows/acceptance-and-invoice.md", "send-request"),
    ("sops/workflows/collections.md", "send-request"),
    ("sops/workflows/retainers-and-referrals.md", "send-request"),
    ("sops/workflows/client-offboarding.md", "send-request"),
    ("sops/workflows/client-offboarding.md", "deletion-request"),
]
FINANCE_LANGS = {
    "en": ["invoice-de.md", "invoice-es.md", "invoice-outside-eu.md", "invoice-reverse-charge.md", "reminder-1.md", "reminder-2.md", "reminder-3.md"],
    "de": ["invoice-de.md", "invoice-es.md", "invoice-outside-eu.md", "invoice-reverse-charge.md", "reminder-1.md", "reminder-2.md", "reminder-3.md"],
    "es": ["invoice-de.md", "invoice-es.md", "invoice-outside-eu.md", "invoice-reverse-charge.md", "reminder-1.md", "reminder-2.md", "reminder-3.md"],
}
FINANCE_RECORDS = ["adviser-export.json", "expenses.json", "invoice-register.json", "time-log.json"]
IC_SECTIONS = ["## Which rules apply", "## What every invoice shows", "## The notes by case",
               "## Deposits and milestones", "## The invoice register", "## Reminders", "## Tax calendar",
               "## Time and expenses", "## The monthly export for the adviser", "## Foreign clients and fees",
               "## Templates", "## Hard limits", "## Output contract"]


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


def instruction(rel):
    return flat(text(rel).split("## App-local instruction", 1)[1].split("## Imported workflow contract", 1)[0])


def objective(rel):
    return flat(text(rel).split("## Objective", 1)[1].split("## App-local instruction", 1)[0])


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


def ids(rel):
    return [r[0] for r in steps(rel)]


# -- version and counts ----------------------------------------------------------------


def test_changelog_keeps_the_0160_entry():
    assert VERSION in re.findall(r"^## (\S+)", text("CHANGELOG.md"), re.M)


# -- skills ----------------------------------------------------------------------------


def test_invoicing_skill_is_declared_and_loaded_by_its_owner():
    assert "skills/invoicing-and-collections" in manifest()["skills"]
    head = front(IC)
    assert re.search(r"^name: invoicing-and-collections$", head, re.M) and re.search(r"^version: 1\.0\.0$", head, re.M)
    assert re.search(r"^owner_agent: bookkeeping-lead$", head, re.M)
    caps = re.search(r"^required_capabilities:\n((?:- \S+\n)+)", head, re.M).group(1)
    assert re.findall(r"^- (\S+)$", caps, re.M) == ["artifact-authoring", "financial-modeling", "knowledge-retrieval"]
    assert "invoicing-and-collections" in skills_of(specs()["bookkeeping-lead"])
    desc = re.search(r"^description: (.*)$", head, re.M).group(1)
    assert "no agent sends, pays or files" in desc


def test_invoicing_skill_sections_in_order_and_its_limits():
    body = text(IC)
    positions = [body.index(f"\n{s}\n") for s in IC_SECTIONS]
    assert positions == sorted(positions)
    rest = flat(body.split("---\n", 2)[2])
    for needle in (ACCOUNTANT, NOT_SENT, DISCLAIMER, "section 19 UStG", "IRPF", "VIES",
                   "A number is given only when the person agrees the invoice goes out, so the series has no gaps.",
                   "a credit note cancels it and a new invoice replaces it",
                   "customer-success-lead checks for an open complaint or a disputed delivery",
                   "No agent sends an invoice or a reminder, pays, files a return or submits anything",
                   "Never ask for, hold or store bank, card, tax-portal or payment credentials."):
        assert needle in rest, needle


def test_every_library_entry_the_skill_names_exists():
    named = set(re.findall(r"`((?:de|es|eu)-[a-z0-9-]+)`", text(IC)))
    assert {"de-tax-calendar", "es-tax-calendar", "de-late-payment", "eu-reverse-charge-vies"} <= named
    on_disk = {p.stem for p in LIB.glob("*/*.yaml")}
    assert named <= on_disk, sorted(named - on_disk)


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


def test_finance_lead_stays_read_only():
    tools = set(specs()["finance-lead"]["tools"])
    assert "fs_write" not in tools and "execute_bash" not in tools


def test_country_rules_1_1_0_has_the_tax_calendar_topic():
    rel = "skills/country-rules/SKILL.md"
    assert re.search(r"^version: 1\.1\.0$", front(rel), re.M)
    body = text(rel)
    assert "\n| tax-calendar | the filing and payment dates for VAT, income-tax prepayments, EU sales lists and the " \
           "annual returns |\n" in body
    assert "`Business/Company/setup.md`" in body and "setup.json" not in body


def test_client_folders_1_1_0_points_offboarding_at_its_sop():
    rel = "skills/client-folders/SKILL.md"
    # Venture 0.18.0: client-folders 1.2.0 (the chat folder section); a later release may move it on.
    assert re.search(r"^version: 1\.[1-9][0-9]*\.[0-9]+$", front(rel), re.M)
    offboarding = flat(text(rel).split("\n## Offboarding\n", 1)[1].split("\n## ", 1)[0])
    for needle in ("The client-offboarding SOP runs these steps.", "`templates/clients/offboarding.json`",
                   "personal data is deleted only after the person's yes"):
        assert needle in offboarding, needle


# -- rules library ---------------------------------------------------------------------


def test_tax_calendar_entries_are_on_file_and_cited_honestly():
    yaml = pytest.importorskip("yaml")
    de = yaml.safe_load((LIB / "DE/de-tax-calendar.yaml").read_text(encoding="utf-8"))
    es = yaml.safe_load((LIB / "ES/es-tax-calendar.yaml").read_text(encoding="utf-8"))
    tpl = yaml.safe_load((LIB / "_template/xx-tax-calendar.yaml").read_text(encoding="utf-8"))
    assert de["id"] == "de-tax-calendar" and de["country"] == "DE" and de["topic"] == "tax-calendar"
    assert len(de["official"]) == 4 and all(u.startswith("https://www.gesetze-im-internet.de/") for u in de["official"])
    assert es["id"] == "es-tax-calendar" and es["official"] == [] and es["explainer"] and es["to_verify"]
    assert all(u.startswith("https://sede.agenciatributaria.gob.es/") for u in es["to_verify"])
    for doc in (de, es):
        assert str(doc["checked"]) == "2026-11-08" and doc["owner"] == "knowledge-curator"
        assert {"invoicing-and-collections", "tax-calendar"} <= set(doc["used_by"])
    assert tpl["id"] == "xx-tax-calendar" and tpl["checked"] is None and tpl["official"] == []


def test_library_readme_counts_match_the_entries():
    yaml = pytest.importorskip("yaml")
    table = dict(re.findall(r"^\| (EU|DE|ES) \| (\d+ \| \d+ \| \d+ \| \d+) \|$",
                            (LIB / "README.md").read_text(encoding="utf-8"), re.M))
    for layer in ("EU", "DE", "ES"):
        docs = [yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted((LIB / layer).glob("*.yaml"))]
        got = (len(docs), sum(1 for d in docs if d["official"]),
               sum(1 for d in docs if not d["official"] and d["explainer"]), sum(1 for d in docs if not d["checked"]))
        assert table[layer] == " | ".join(map(str, got)), layer
    assert len(list((LIB / "_template").glob("*.yaml"))) == 16
    assert "(16 files)" in (LIB / "README.md").read_text(encoding="utf-8")


def test_watch_list_names_the_end_of_the_new_business_rule():
    rows = [l for l in (LIB / "watch-list.md").read_text(encoding="utf-8").splitlines() if "`de-tax-calendar`" in l]
    assert len(rows) == 1 and "2021 to 2026" in rows[0]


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
        if owner == "finance-lead":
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


def test_an_invoice_gets_its_number_only_after_the_yes_and_before_it_goes_out():
    rel = "sops/workflows/acceptance-and-invoice.md"
    order = ids(rel)
    assert order[0] == "acceptance-check"
    assert order.index("invoice-check") < order.index("register-entry") < order.index("send-request") \
        < order.index("sent-record")
    assert "it gives the next number of the series, so the series has no gaps" in instruction(rel)


def test_the_dispute_check_comes_before_any_reminder():
    rel = "sops/workflows/collections.md"
    rows = {r[0]: r for r in steps(rel)}
    order = ids(rel)
    assert order.index("payment-match") < order.index("dispute-check") < order.index("reminder-drafts")
    assert rows["dispute-check"][1] == "customer-success-lead" and rows["dispute-check"][5] == "read_only"
    assert "a payment is never assumed" in instruction(rel)


def test_offboarding_deletes_only_after_the_yes():
    rel = "sops/workflows/client-offboarding.md"
    rows = {r[0]: r for r in steps(rel)}
    assert ids(rel)[-1] == "deletion-request"
    assert rows["deletion-request"][5:] == ("irreversible", "founder_required", ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED"])
    assert rows["retention-check"][1] == "security-privacy-reviewer" and rows["retention-check"][5] == "read_only"
    assert "no agent changes an access" in instruction(rel)


def test_the_vat_check_is_the_only_web_step_and_writes_nothing():
    web = [(rel, r[0]) for rel in STEPS for r in steps(rel) if r[1] in WEB_ROLES]
    assert web == [("sops/workflows/acceptance-and-invoice.md", "vat-check")]


@pytest.mark.parametrize("rel,needles", [
    ("sops/workflows/tax-calendar.md", (ACCOUNTANT, "a country without a checked pack gets no tax calendar",
                                        "No agent files a return, pays a tax, asks for an extension or signs in to a "
                                        "tax portal")),
    ("sops/workflows/acceptance-and-invoice.md", (ACCOUNTANT, "without that evidence the flow stops",
                                                  "a number VIES does not confirm means no reverse charge",
                                                  "No agent sends, pays or files; the person does.")),
    ("sops/workflows/collections.md", (DISCLAIMER, NOT_SENT, "`de-late-payment`", "`eu-cross-border-claims`",
                                       "no agent starts one")),
    ("sops/workflows/retainers-and-referrals.md", ("`templates/business/retainer-report.json`",
                                                   "no reward unless the person set one",
                                                   "which nobody contacts before the person decides")),
    ("sops/workflows/client-offboarding.md", ("`templates/clients/offboarding.json`",
                                              "invoices and books stay for their retention period",
                                              "without the person's yes")),
])
def test_sop_instruction_contract(rel, needles):
    text_ = instruction(rel)
    assert RESULT in text_ and "stop with `DENIED`" in text_
    for needle in needles:
        assert needle in text_, needle


def test_monthly_close_gains_time_expenses_and_the_adviser_export():
    rel = "sops/workflows/monthly-close.md"
    rows = {r[0]: r for r in steps(rel)}
    order = ids(rel)
    assert order.index("reconcile") < order.index("time-expenses") < order.index("invoice-drafts")
    assert order.index("close-record") < order.index("adviser-export") < order.index("finance-review")
    assert order[-1] == "accountant-review-request"
    assert rows["time-expenses"][3:6] == (IC, "templates/finance/time-log.json", "read_only")
    assert rows["adviser-export"][3:6] == (IC, "templates/finance/adviser-export.json", "reversible_write")
    assert "time and expenses" in objective(rel) and "the adviser export" in objective(rel)
    assert "a milestone without its acceptance on file gets no invoice" in instruction(rel)


def test_the_tax_calendar_reaches_the_review_the_board_and_the_brief():
    assert "which the tax-calendar SOP keeps" in instruction("sops/workflows/operations-review.md")
    assert "the tax dates due within 30 days" in instruction("sops/workflows/weekly-board.md")
    brief = flat(text("sops/rituals/morning-brief.md"))
    assert "every tax date due within 30 days" in brief and "every invoice past its due date" in brief


def test_conductor_routes_money():
    p = specs()["venture-control-conductor"]["prompt"]
    lines = [l for l in p.split("\n") if l.startswith("Money.")]
    assert len(lines) == 1 and p.index("Leads and pipeline.") < p.index("Money.") < p.index("Your team")
    for name in ("acceptance-and-invoice SOP", "collections SOP", "tax-calendar SOP", "retainers-and-referrals SOP",
                 "client-offboarding SOP", "bookkeeping-lead", "customer-success-lead"):
        assert name in lines[0], name
    assert "Luis sends every invoice and reminder" in lines[0]


# -- templates -------------------------------------------------------------------------


def test_finance_template_sets_and_notices():
    assert (ROOT / "templates/finance/README.md").is_file()
    for lang, files in FINANCE_LANGS.items():
        assert sorted(p.name for p in (ROOT / "templates/finance" / lang).iterdir()) == files, lang
        for name in files:
            head = ACCOUNTANT if name.startswith("invoice-") else DISCLAIMER if name == "reminder-3.md" else NOT_SENT
            assert text(f"templates/finance/{lang}/{name}").startswith(head + "\n"), (lang, name)


@pytest.mark.parametrize("name", FINANCE_RECORDS)
def test_finance_record_is_a_blank_template(name):
    doc = read(f"templates/finance/{name}")
    stem = Path(name).stem
    assert doc["schema"] == "venture.finance-template.v1" and doc["template"] == stem
    assert doc["status"] == "blank-template-not-finance-evidence" and doc["record_schema"] == f"venture.{stem}.v1"
    assert doc["external_effects_authorized"] is False


def test_the_other_new_templates_are_blank():
    tax = read("templates/operations/tax-calendar.json")
    assert tax == {"schema": "venture.operations-template.v1", "template": "tax-calendar",
                   "status": "blank-template-not-company-evidence", "data": {"deadlines": [], "row": dict.fromkeys(
                       ["country", "form", "what", "period", "due_date", "payment_due", "library_entry", "checked",
                        "status"])}, "external_effects_authorized": False}
    for rel, schema in (("templates/business/retainer-report.json", "venture.business-template.v1"),
                        ("templates/clients/offboarding.json", "venture.client-template.v1")):
        doc = read(rel)
        assert doc["schema"] == schema and doc["template"] == Path(rel).stem, rel
        assert doc["status"] == "blank-template-not-client-evidence" and doc["external_effects_authorized"] is False


def test_new_text_has_no_long_dashes():
    paths = [ROOT / IC, ROOT / "skills/country-rules/SKILL.md", ROOT / "skills/client-folders/SKILL.md"]
    paths += [ROOT / r for r in STEPS]
    paths += [p for p in (ROOT / "templates/finance").rglob("*") if p.is_file()]
    paths += [LIB / "DE/de-tax-calendar.yaml", LIB / "ES/es-tax-calendar.yaml", LIB / "_template/xx-tax-calendar.yaml"]
    bad = [p.relative_to(ROOT).as_posix() for p in paths if "\u2014" in p.read_text(encoding="utf-8")
           or "\u2013" in p.read_text(encoding="utf-8")]
    assert bad == []


def test_ui_embed_lists_the_new_sops():
    dist = text("ui/dist/index.mjs")
    for rel in NEW_SOPS:
        assert f'id: "{Path(rel).stem}",' in dist and f'sopPath: "{rel}",' in dist, rel
