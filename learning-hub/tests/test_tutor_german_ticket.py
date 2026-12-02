"""Bind only the gated, learner-owned ticket-counter task to native practice."""

import asyncio
from types import SimpleNamespace

import pytest

from backend import gateway_routes, tutor_german_ticket


EXACT = ('Deutsch A1. Übe mit mir am Fahrkartenschalter. Zeig zwei Schaltflächen, „einfach“ und „hin und zurück“. '
         'Egal welche ich wähle, stell danach genau eine kurze Frage auf Deutsch nach meinem Ziel. Schreib die Antwort '
         'des Lernenden nicht vor. Falls hier kein interaktives Fenster möglich ist, gib mir eine eigenständige '
         'HTML-Datei oder einen HTML-Block, den ich lokal öffnen kann.')
STATION = ('Mein Ziel ist Graz. Jetzt möchte ich zur Haltestelle gehen. Ich sage: „Ich gehe an der Haltestelle.“ '
           'Korrigiere den Satz für mein Ziel und stell „Wohin?“ und „Wo?“ mit je einem kurzen Satz aus derselben Szene nebeneinander.')


def test_exact_opener_and_other_supported_form_have_proof_with_no_question_or_destination():
    bound = tutor_german_ticket.select('german', EXACT, 'default', 'default')
    assert bound == {'scene': 'Fahrkartenschalter', 'fares': 'Schaltflächen, „einfach“ und „hin und zurück“',
                     'ask': 'danach genau eine kurze Frage auf Deutsch nach meinem Ziel',
                     'learner': 'Schreib die Antwort des Lernenden nicht vor'}
    other = ('Rollenspiel am Ticketschalter. Zeig Schaltflächen: «hin und zurück» oder «einfach». '
             'Stell mir nach der Wahl eine kurze Frage nach dem Ziel. Lass mich selbst antworten.')
    assert tutor_german_ticket.select('german', other, 'auto', 'guided')['fares'].startswith('Schaltflächen: «hin')
    assert not tutor_german_ticket.select('german-c1', EXACT, 'default', 'default')


@pytest.mark.parametrize('question', [
    EXACT.replace('danach genau ', 'sofort '),
    EXACT.replace('eine kurze Frage', 'zwei Fragen'),
    EXACT.replace('nach meinem Ziel.', 'nach meinem Ziel und nach der Uhrzeit.'),
    EXACT.replace('nach meinem Ziel', 'nach meinem Preislimit'),
    EXACT.replace('Schreib die Antwort des Lernenden nicht vor.', 'Gib eine Musterantwort.'),
    EXACT.replace('„einfach“ und „hin und zurück“', '„Erwachsene“ und „Kinder“'),
    EXACT + ' Nur Text.',
    EXACT + ' Üben wir manuell.',
    EXACT + ' Ohne Artefakte.',
    EXACT + ' Kein interaktives Fenster.',
    EXACT + ' Nur den HTML-Code.',
    EXACT + ' Übersetze die Frage.',
    'Use only this message. ' + EXACT,
    '```\n' + EXACT + '\n```',
    STATION,
])
def test_unrelated_or_explicitly_out_of_scope_requests_stay_in_regular_tutor(question):
    assert not tutor_german_ticket.select('german', question, 'default', 'default')


@pytest.mark.parametrize('local', [False, True])
def test_gateway_attaches_only_eligible_opener_and_leaves_other_turns_ordinary(monkeypatch, local):
    route = gateway_routes
    monkeypatch.setattr(route, 'course_outline', lambda *args, **kwargs: {})
    monkeypatch.setattr(route._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {})
    monkeypatch.setattr(route._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(route._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)
    slot = SimpleNamespace(key='offline-german-ticket-test', messages=[{'role': 'user', 'content': EXACT}])
    record = {'course': {'title': 'German'}}
    selected = {'id': 'new', 'carry_context': False}
    for question, mode, resource, mounts in [(EXACT, 'default', False, True), (EXACT, 'auto', False, True),
            (EXACT, 'coach', False, False), (EXACT, 'apply', False, False), (EXACT, 'default', True, False),
            (STATION, 'default', False, False)]:
        metadata = {}
        prompt, *_ = asyncio.run(route._turn_prompt(None, 'german', record, selected, slot, mode, question,
                                                      resource=resource, local_source={} if local else None, reply_metadata=metadata))
        assert ('learningHubGermanTicket' in metadata) is mounts
        assert ('Keep the question out of your reply' in prompt) is mounts
        if mounts:
            assert 'write one complete `html` code block' not in prompt
            assert 'pass the distinct selected fare value to the click handler' not in prompt
        if question == STATION:
            assert 'Contrast direction to the learner\'s stated landmark' in prompt
        if mode == 'coach':
            assert 'write one complete `html` code block' in prompt
