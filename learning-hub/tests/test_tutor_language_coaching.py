"""Regressions for learner-controlled language practice and corrections."""
import asyncio
from collections import Counter
import json
from types import SimpleNamespace

import pytest

from backend import gateway_routes, tutor_modes


TICKET = ('Deutsch A1. Übe mit mir am Fahrkartenschalter. Zeig zwei Schaltflächen, „einfach“ und „hin und zurück“. '
          'Egal welche ich wähle, stell danach genau eine kurze Frage auf Deutsch nach meinem Ziel. Schreib die Antwort '
          'des Lernenden nicht vor. Falls hier kein interaktives Fenster möglich ist, gib mir eine eigenständige '
          'HTML-Datei oder einen HTML-Block, den ich lokal öffnen kann.')
STATION = ('Mein Ziel ist Graz. Jetzt möchte ich zur Haltestelle gehen. Ich sage: „Ich gehe an der Haltestelle.“ '
           'Korrigiere den Satz für mein Ziel und stell „Wohin?“ und „Wo?“ mit je einem kurzen Satz aus derselben Szene nebeneinander.')
ORDER = ('Deutsch B1. Bau eine Satzkarten-Übung mit den Teilen „weil“, „ich“, „morgen“, „den Termin“, „verschieben“, '
         '„muss“. Der weil-Satz gehört hinter „Ich rufe an, …“. Ich möchte die Karten selbst ordnen. Zeig vor meiner '
         'Eingabe weder einen Beispielsatz noch die Lösung. Eine Prüfung und ein getrenntes Aufdecken wären gut. '
         'Falls hier kein interaktives Fenster möglich ist, gib mir eine eigenständige HTML-Datei oder einen HTML-Block, den ich lokal öffnen kann.')
SPANISH_CARDS = ('Español A1. Haz dos tarjetas para completar: «El museo ___ al lado de la plaza» y «El museo ___ pequeño». '
                 'Dame los botones «es» y «está». Quiero ver la corrección y una explicación breve solo cuando elija. Si aquí '
                 'no puedes abrir un panel interactivo, dame un archivo HTML autónomo o un bloque de código HTML que pueda abrir localmente.')
SPANISH_VENUE = ('Sigo en la plaza. Corrige «La exposición está en el museo» solo si hace falta. Después dame una pareja '
                 'de frases con el mismo lugar que distinga dónde se celebra la inauguración y dónde están las obras, con una regla breve.')
SPANISH_ASPECT = ('Español B1. Haz una línea de tiempo para «Mientras Clara preparaba la sala, se fue la luz». Marca la actividad en curso '
                  'y el suceso puntual. Después usa la misma línea para un ejercicio con «Cuando llegué, Clara ___ la sala (preparar)». '
                  'Mi intención es que su actividad ya estaba en marcha. Que la solución y el motivo queden ocultos hasta que yo compruebe '
                  'mi respuesta. Si aquí no puedes abrir un panel interactivo, dame un archivo HTML autónomo o un bloque de código HTML '
                  'que pueda abrir localmente.')


def coach(course, question, turn=1, **kwargs):
    return tutor_modes.coaching_frame('default', 'manual', course_id=course, turn_count=turn, user_message=question, **kwargs)


def learner(text):
    return {'role': 'user', 'content': text}


def test_original_modal_card_list_does_not_preload_the_correct_order():
    expected = ['weil', 'ich', 'morgen', 'den Termin', 'verschieben', 'muss']
    mixed = tutor_modes.german_order_cards(ORDER)
    assert Counter(expected) == Counter(mixed)
    assert mixed[0].lower() != 'weil' and mixed != expected
    assert tutor_modes.withholds_teaching_reference(ORDER, course_id='german')
    auto = coach('german', ORDER, brief={'available_tools': {'simulators': ['german-syntax-builder']}})
    assert json.dumps(mixed, ensure_ascii=False) in auto
    assert 'Start the sentence-building area empty' in auto and 'until the learner uses Reveal' in auto
    assert 'write one complete `html` code block' in auto
    assert 'Use the installed german-syntax-builder simulator' not in auto
    other = 'Übung mit den Karten „obwohl“, „du“, „heute“ und „arbeitest“. Ich möchte die Karten selbst ordnen.'
    assert tutor_modes.german_order_cards(other) == ['arbeitest', 'du', 'heute', 'obwohl']
    assert not tutor_modes.german_order_cards(other.replace('Ich möchte die Karten selbst ordnen.', 'Zeig mir den richtigen Satz.'))


def test_ticket_chooser_preserves_selection_and_location_does_not_invent_subject_order():
    first = coach('german', TICKET)
    assert 'pass the distinct selected fare value to the click handler' in first
    assert 'one short German destination question' in first and 'leave the learner\'s destination blank' in first
    assert 'write one complete `html` code block' in first
    correction = coach('german', STATION, 2)
    assert 'Contrast direction to the learner\'s stated landmark with position at that same landmark' in correction
    assert 'the accusative for direction and the dative for location' in correction
    assert 'Leave out unrelated verb-position commentary' in correction
    v2 = coach('german', 'Erkläre die Verbzweitstellung in „Heute fahre ich“ und „Ich fahre heute“.')
    assert 'The first constituent can be the subject or another phrase' in v2
    assert 'In an Ich + finite verb example the subject precedes that verb' in v2


@pytest.mark.parametrize('local', [False, True])
def test_gateway_elicits_only_missing_ticket_field_from_real_learner_turns(monkeypatch, local):
    route = gateway_routes
    monkeypatch.setattr(route, 'course_outline', lambda *args, **kwargs: {})
    monkeypatch.setattr(route._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {})
    monkeypatch.setattr(route._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(route._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)
    selected = {'id': 'new', 'carry_context': False}
    record = {'course': {'title': 'German'}}

    def prompt(question, rows):
        slot = SimpleNamespace(key='offline-ticket-test', messages=rows)
        content, *_ = asyncio.run(route._turn_prompt(None, 'german', record, selected, slot, 'default', question,
                                                      local_source={} if local else None, reply_metadata={}))
        return content

    assert '<tutor_coaching>' in prompt('Rollenspiel. ' + TICKET, [])
    assert not tutor_modes.german_ticket_request('Kein Rollenspiel. ' + TICKET)
    opening = [learner(TICKET), {'role': 'assistant', 'content': 'Einfach.'}]
    fare = prompt('Mein Ziel ist Graz.', opening)
    assert '"selected_fare": null, "destination": "Graz"' in fare
    assert 'one short German question about the fare choice' in fare and '<tutor_coaching>' not in fare
    destination = prompt('Hin und zurück, bitte.', opening)
    assert '"selected_fare": "Hin und zurück", "destination": null' in destination
    assert 'one short German question about the destination' in destination
    both = prompt('Nach Graz, bitte.', opening + [learner('Einfach.')])
    assert '"selected_fare": "Einfach", "destination": "Graz"' in both and 'with no further question' in both
    updated = prompt('Nach Graz, bitte.', opening + [learner('Einfach.'), learner('Hin und zurück.')])
    assert '"selected_fare": "Hin und zurück", "destination": "Graz"' in updated
    combined = prompt('Ich möchte einfach nach Frankfurt am Main fahren.', opening)
    assert '"selected_fare": "einfach", "destination": "Frankfurt am Main"' in combined
    assert 'Recorded learner inputs' not in prompt('Einfach.', opening + [learner('Erkläre mir V2.')])
    assert 'Contrast direction to' in prompt(STATION, opening)


@pytest.mark.parametrize('question', [SPANISH_CARDS, SPANISH_ASPECT])
def test_spanish_local_feedback_waits_for_the_requested_action(question):
    assert tutor_modes.withholds_teaching_reference(question, course_id='spanish')
    guide = coach('spanish', question)
    assert 'write one complete `html` code block' in guide
    assert 'Give per-card feedback on a choice when the learner asked for that trigger, or wait for Check when requested' in guide
    assert 'actually specifies chat submission' in guide
    assert 'Keep any worked example the learner supplied and asked you to illustrate separate from the new blank' in guide
    assert 'write one complete `html` code block' not in coach('spanish', question + ' No quiero un bloque de código HTML.')


def test_current_exhibition_correction_distinguishes_event_and_display():
    assert not tutor_modes.withholds_teaching_reference(SPANISH_VENUE, course_id='spanish')
    guide = coach('spanish', SPANISH_VENUE, 2)
    assert 'A noun such as exposición can have either sense' in guide
    assert 'accept estar for a display located there' in guide
    assert 'Resume a previous exercise only if the learner asks' in guide
    assert 'If the learner requested several blanks' not in guide
    assert 'A noun such as exposición' not in coach('spanish', '¿Cómo se forma el pretérito de tener?')
