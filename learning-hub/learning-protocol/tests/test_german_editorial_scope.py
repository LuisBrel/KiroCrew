"""Check source fidelity and qualifications in the current German programme."""

import json
from pathlib import Path

import pytest


PROTOCOL = Path(__file__).resolve().parents[1]
GENERAL = "input/german_a1_b2_researched/study_package.json"
SPECIALIST = "knowledge/learning-hub/programs/german-c1/study_package.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def section(package, number):
    course = read(PROTOCOL / package)
    return next(
        lesson for unit in course["units"] for lesson in unit["sections"]
        if str(lesson["number"]) == number
    )


@pytest.mark.parametrize(("package", "number"), [
    (GENERAL, "2.1"),
    (GENERAL, "4.1"),
    ("input/german_a1/study_package.json", "1.1"),
    ("input/german_a1/study_package.json", "3.1"),
])
def test_v2_is_finite_verb_placement_and_subject_can_follow_pronoun(package, number):
    lesson = section(package, number)
    explanation = lesson["explanation"]
    assert "finite or conjugated verb occupies the second constituent position" in explanation
    assert "Heute hat mir meine Nachbarin geholfen." in explanation
    assert "mir comes before the subject meine Nachbarin" in explanation
    assert "Heute bin ich müde" in explanation
    assert "or work as an auxiliary" in explanation


def test_native_a1_v2_foundation_teaches_the_same_counterexample():
    path = PROTOCOL.parent / "setup/unit0-german-foundations.json"
    lesson = next(topic for topic in read(path)["topics"] if topic["id"] == "DE0.2")
    assert "finite or conjugated verb occupies the second constituent position" in lesson["summary"]
    assert "Heute hat mir meine Nachbarin geholfen." in lesson["intuitive_explanation"]
    assert "action word" not in lesson["plain_english_hook"]


@pytest.mark.parametrize(("package", "number"), [
    (GENERAL, "16.2"),
    ("input/german_b1/study_package.json", "3.2"),
])
def test_passive_roles_depend_on_context_instead_of_person_or_thing(package, number):
    lesson = section(package, number)
    assert "direct agent" in lesson["summary"]
    assert "means, an intermediary or a cause" in lesson["summary"]
    result = lesson["practice_problems"][-1]["answer"]
    assert all(phrase in result for phrase in (
        "vom IT-Team", "durch die Koordinatorin", "mit einem Code", "durch einen Kurzschluss",
    ))
    assert "Person/organisation -> von" not in json.dumps(lesson, ensure_ascii=False)


@pytest.mark.parametrize(("package", "number"), [
    (GENERAL, "20.2"),
    ("input/german_b2/study_package.json", "1.2"),
])
def test_fvg_paraphrase_bank_preserves_the_phase_and_agent(package, number):
    lesson = section(package, number)
    phases = {row[0]: row[2] for row in lesson["paradigms"][0]["rows"]}
    assert "Start of operation" in phases["in Betrieb nehmen"]
    assert "Ongoing operational state" in phases["in Betrieb sein"]
    assert "Caused continuation" in phases["in Betrieb halten"]
    assert "in Betrieb nehmen" in lesson["practice_problems"][-1]["hint"]
    assert "and their simple-verb equivalent" not in json.dumps(lesson, ensure_ascii=False)


def test_specialist_negation_separates_claim_and_constituent_focus():
    lesson = section(SPECIALIST, "2.2")
    explanation = lesson["explanation"]
    assert "Die Bibliothek steht heute nicht zur Verfügung" in explanation
    assert "Nicht die Bibliothek, sondern das Archiv steht heute zur Verfügung" in explanation
    assert "keine Kritik geübt" in explanation
    assert "Akkusativ bare noun" not in json.dumps(lesson, ensure_ascii=False)
    unit = next(unit for unit in read(PROTOCOL / SPECIALIST)["units"] if str(unit["number"]) == "2")
    assert "indefinite bare nouns take" not in json.dumps(unit["unit_self_test"], ensure_ascii=False)


def test_specialist_pacing_uses_listener_evidence_across_lesson_and_unit_check():
    course = read(PROTOCOL / SPECIALIST)
    unit = next(unit for unit in course["units"] if str(unit["number"]) == "10")
    assert "0.5s" not in json.dumps(unit, ensure_ascii=False)
    assert "sounds authoritative" not in json.dumps(unit, ensure_ascii=False)
    assert any("audio sample" in item["answer"] for item in unit["unit_self_test"])
    assert "actual recording" in section(SPECIALIST, "10.3")["practice_problems"][-1]["answer"]


@pytest.mark.parametrize(("number", "fragments"), [
    ("2.1", ("Sinn machen as colloquial", "Das ergibt Sinn")),
    ("3.2", ("Daten erheben", "Daten sammeln", "Auswerten describes analysis")),
    ("4.1", ("mangels eines Nachweises", "mangels Nachweisen")),
    ("4.3", ("Gleichwohl unterstützt", "Wenngleich der Aufwand hoch ist")),
    ("6.1", ("Konjunktiv I often marks attributed speech", "whose voice")),
    ("6.3", ("source phrase", "Nach ihrer Einschätzung")),
    ("6.2", ("Der Film war ansprechend", "Name the acting or pacing only with source evidence")),
    ("8.2", ("verkürzt die Pendelzeit", "zu einer Isolation der Teams")),
    ("9.2", ("eine Entscheidung treffen", "entscheiden")),
    ("9.3", ("Aufgrund des Sturms", "Anhand der Messwerte")),
    ("11.1", ("provider and delivery version", "telc’s written and oral minima", "TestDaF’s separate TDN results")),
])
def test_specialist_correction_addresses_its_own_contrast(number, fragments):
    lesson = section(SPECIALIST, number)
    correction = lesson["misconceptions"][0]["correction"]
    assert all(fragment in correction for fragment in fragments)


def test_specialist_attribution_never_confuses_reported_mood_with_writer_rejection():
    body = json.dumps(read(PROTOCOL / SPECIALIST), ensure_ascii=False)
    assert "author is NOT endorsing the claim" not in body
    assert "every subsequent sentence summarizing her view stays in Konjunktiv" not in body


def test_specialist_formal_email_scores_only_observed_text_and_attachments():
    lesson = section(SPECIALIST, "7.1")
    assert "Missing learner text means insufficient evidence" in lesson["summary"]
    explanation = lesson["explanation"]
    assert "ich bitte um eine kurze Rückmeldung" in explanation
    assert "Ihre Antwort hilft mir bei der Planung" in explanation
    assert "State that a file is attached only when it is attached" in explanation
    assert "Die Bestätigung reiche ich bis Freitag nach" in explanation
