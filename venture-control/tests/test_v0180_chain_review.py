"""Venture 0.18.0: the chain review of 0.11.0 to 0.17.0 (six read-only reviewers, 2026-11-08).

Each rule below was written two ways in the shipped text; these pins keep one:

* a lead keeps its files with the lead until it is won, and client-onboarding runs on the win, before the first
  contract for work (the 6-month lead deletion keeps applying to a lead that only had a call);
* `client_share` is the client's share of business income over 12 months;
* a library entry nobody has read (`checked: null`) has status `pending`;
* reminder 3 takes interest and compensation from the law the contract chose, not from the client's country;
* a follow-up never pitches after a connection note, and a yes on a call becomes a consent by the double opt-in click;
* an erasure request also gets a do-not-contact entry.

Source contracts only: they prove the files agree, not that a workflow ran.
"""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LEAD_DIR = "`Business/Pipeline/leads/{slug}/`"
LANG_NOTE = "the file of the same name in the client's language folder"
LIBRARY = ROOT / "skills" / "country-rules" / "library"


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def flat(value):
    return " ".join(value.split())


def instruction(rel):
    return flat(text(rel).split("## App-local instruction", 1)[1].split("## Imported workflow contract", 1)[0])


# -- a lead until it is won -----------------------------------------------------------------------------------


@pytest.mark.parametrize("rel", ["sops/workflows/discovery-call.md", "sops/workflows/proposal.md",
                                 "sops/workflows/nda.md", "sops/workflows/client-onboarding.md"])
def test_lead_files_stay_with_the_lead_until_it_is_won(rel):
    body = instruction(rel)
    assert LEAD_DIR in body
    assert "goes through the client-onboarding SOP first" not in body


def test_onboarding_runs_on_the_win_and_moves_the_lead_folder():
    assert "once the lead is won and before the first contract for work" in flat(text("sops/workflows/client-onboarding.md"))
    body = instruction("sops/workflows/client-onboarding.md")
    assert "as it is into `01-sales/lead/`" in body and "into `02-contracts/`" in body
    folders = flat(text("skills/client-folders/SKILL.md"))
    assert "Until it is won, its discovery notes, proposal versions, NDA drafts and sent log live in its folder" in folders
    assert "A lost lead and its folder are deleted" in folders
    checks = flat(text("skills/client-checks/SKILL.md"))
    assert "Before the first contract for work" in checks and "once the person confirms a lead is won" in checks
    pipeline = instruction("sops/workflows/sales-pipeline.md")
    assert "a won lead goes to the client-onboarding SOP" in pipeline
    assert "those lead records and their folders deleted" in pipeline
    assert "the lead record is cut to that" not in pipeline


def test_a_lead_never_contacted_still_has_a_deletion_date():
    assert "6 months after it was created" in instruction("sops/workflows/lead-finding.md")
    assert "a lead never contacted 6 months after its record was created" in flat(text("skills/lead-finding/SKILL.md"))
    assert "or after `created` while there is none" in flat(text("templates/pipeline/README.md"))


@pytest.mark.parametrize("rel", ["templates/sales/en/proposal.md", "templates/sales/de/proposal.md",
                                 "templates/sales/es/proposal.md", "templates/sales/README.md",
                                 "templates/contracts/README.md", "templates/communication/README.md"])
def test_the_templates_name_the_lead_folder(rel):
    assert "`Business/Pipeline/leads/{slug}/" in flat(text(rel))


def test_a_lead_keeps_its_sent_log_and_its_proof_in_its_folder():
    assert "For a draft in a lead's folder `Business/Pipeline/leads/{slug}/` the app adds no line" in flat(
        text("skills/client-communication/SKILL.md"))
    assert "or for a lead in `sent-log.md` in the lead's folder" in instruction("sops/workflows/nda.md")
    assert "NDA drafts and sent log live in the folder" in flat(text("skills/lead-finding/SKILL.md"))
    assert "proof filed in the lead's folder `Business/Pipeline/leads/{slug}/`" in flat(
        text("skills/outreach-planning/SKILL.md"))
    assert "the proof in the lead's folder (outreach-planning)" in instruction("sops/workflows/outreach-campaign.md")


@pytest.mark.parametrize("rel", ["sops/workflows/discovery-call.md", "sops/workflows/nda.md",
                                 "sops/workflows/change-request.md", "sops/workflows/client-delivery.md"])
def test_an_english_template_ref_names_the_language_folder(rel):
    assert re.search(r"^  template_ref: templates/[a-z]+/en/", text(rel), re.M)
    assert LANG_NOTE in instruction(rel)


def test_client_share_is_the_income_share():
    body = flat(text("skills/client-folders/SKILL.md"))
    assert "`client_share` (the client's share of business income over the last 12 months" in body
    assert "who brought the client" not in body


# -- one status rule for the library --------------------------------------------------------------------------


def test_an_entry_nobody_has_read_is_pending():
    entries = sorted(LIBRARY.glob("[A-Z][A-Z]/*.yaml"))
    assert entries
    for path in entries:
        body = path.read_text(encoding="utf-8")
        if re.search(r"^checked: null$", body, re.M):
            assert re.search(r"^status: pending$", body, re.M), path.stem
    curator = json.loads(text("agents/knowledge-curator.json"))["prompt"]
    assert "(checked: null) has status pending" in curator and "stays pending and says so" not in curator
    assert "its status is `pending`" in flat(text("skills/rules-library/SKILL.md"))
    assert "has status `pending`" in flat(text("skills/country-rules/SKILL.md"))


# -- money and outreach ---------------------------------------------------------------------------------------


def test_reminder_3_takes_interest_from_the_law_the_contract_chose():
    for rel in ("skills/invoicing-and-collections/SKILL.md", "sops/workflows/collections.md"):
        body = flat(text(rel))
        assert "the law the contract chose" in body and "client's country" not in body, rel
    for lang, words in (("en", "whose law the contract chose"), ("de", "dessen Recht der Vertrag gewählt hat"),
                        ("es", "cuya ley eligió el contrato")):
        assert words in flat(text(f"templates/finance/{lang}/reminder-3.md")), lang


@pytest.mark.parametrize("lang,words", [
    ("en", "A connection note without a pitch gets no follow-up pitch"),
    ("de", "Nach einer Kontaktanfrage ohne Angebot wird nicht mit einem Angebot nachgefasst"),
    ("es", "Tras una solicitud de conexión sin oferta no se hace un seguimiento con oferta"),
])
def test_no_follow_up_pitch_after_a_connection_note(lang, words):
    body = flat(text(f"templates/outreach/{lang}/follow-ups.md"))
    assert words in body
    assert "/ note]" not in body and "/ meine Nachricht]" not in body and "/ nota]" not in body


@pytest.mark.parametrize("lang", ["en", "de", "es"])
def test_a_yes_on_a_call_becomes_a_consent_by_the_double_opt_in_click(lang):
    assert "`double-opt-in-email.md`" in text(f"templates/outreach/{lang}/call-script.md")


def test_an_erasure_request_also_gets_the_do_not_contact_entry():
    sop = text("sops/workflows/data-subject-request.md")
    assert "an erasure request gets the same entry" in instruction("sops/workflows/data-subject-request.md")
    assert "for any other request the step returns" not in sop
    assert "when the person objects or asks for erasure" in flat(sop)
