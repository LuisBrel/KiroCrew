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


@pytest.mark.parametrize(('course', 'section', 'question', 'checks'), [
    ('german', 's-6-2', 'Zeig mir beide vollständigen Sätze und erkläre, warum sich die Artikel unterscheiden.',
     ('the place where the action happens takes dative', 'Movement alone does not determine the case', 'change only their blanks')),
    ('german', 's-12-2', 'Verbinde „Wir bleiben heute im Büro. Die Heizung zu Hause ist kaputt“ mit weil. Stelle den Nebensatz dann voran.',
     ('which event explains the other', 'reason in the weil-clause', 'causal direction', 'original agents and time words',
      'join a separable prefix to the inflected verb')),
    ('german', 's-12-2', 'Verbinde „Die Straße ist gesperrt. Wir fahren einen Umweg“ mit denn.',
     ('which event explains the other', 'put the reason in the following main clause', 'keep verb-second order')),
    ('german', 's-3-2', 'Ergänze und erkläre kurz „Ich ___ mit dabei, und meine Nachbarn ___ schon im Park“.',
     ('grammatical subject\'s person and number', 'pair each supplied subject', 'haben for possession')),
    ('german', 's-4-1', 'Wie sage ich 09:50 in einem Fahrplan und im Alltagsgespräch? Gib zwei Sätze.',
     ('write the words', 'hour + Uhr', 'same time', 'regional alternative only when the learner asks')),
    ('german', 's-5-2', 'Warum heißt es „einen roten Mantel“ und „eine Mütze“? Erklär mir die Artikel.',
     ('case with the noun\'s gender and number', 'Objekt and Akkusativobjekt are neuter')),
    ('german', 's-10-2', 'Formuliere „Bleib doch etwas länger“ mit könnte als freundlichen Vorschlag und erkläre den Satzbau.',
     ('preserve the original form of address', 'keep informal du', 'infinitive goes to the end')),
    ('german', 's-20-2', 'Formuliere „Der Betriebsrat bringt den Antrag zur Abstimmung“ im Verbalstil.',
     ('preserve who starts, carries out or approves', 'über etwas abstimmen lassen', 'dem Antrag zustimmen')),
    ('german', 's-30-1', 'Entferne die indirekte Wertung aus „Für dein Alter ist dein Bericht erstaunlich klar“.',
     ('keep the original evaluative adjective and scope', 'newly added qualities or judgments')),
    ('german-c1', 's-3-3', 'Das Archiv darf erst öffnen und nur dann, wenn die Prüfung abgeschlossen ist. Formuliere die notwendige Bedingung um.',
     ('Without B the action is forbidden', 'this prerequisite is met', 'final permission open', 'does not impose an obligation')),
    ('german-c1', 's-1-3', 'Formuliere eine Bildbeschreibung zum Besucherrückgang im Mai zweier Jahre. Begrenze die Deutung.',
     ('need not be consecutive', 'does not establish a trend or its cause')),
    ('german-c1', 's-6-1', 'Entferne die mögliche Ironie aus der zitierten Rezension, ohne neue Filmfakten zu behaupten.',
     ('possible implied evaluation', 'Attribute that evaluation to the reviewer', 'not independent evidence')),
    ('spanish', 's-7-1', '¿Por qué digo «A Nacho le gustan las fiestas» aunque Nacho es singular?',
     ('is the grammatical subject', 'experiencer is an indirect object', 'replace le with les', 'and negation')),
    ('spanish', 's-10-1', 'Completa con el indefinido de tener y explica la raíz irregular, la sílaba tónica y la tilde.',
     ('person and number', 'Distinguish spoken stress from a written accent', 'stress within the ending')),
    ('spanish', 's-11-2', 'Describe con soler lo que hacía cada domingo de pequeña. ¿Podría usar solí?',
     ('solía + infinitive', 'lists solí as the first-person singular simple preterite', 'It is uncommon')),
    ('spanish', 's-18-2', 'Transforma «Irene llega esta tarde» con «Nos alegra que» y justifica el modo.',
     ('unstressed experiencer object pronoun', 'que-clause is the subject of alegra', 'Different participants do not by themselves determine the mood')),
    ('spanish', 's-23-1', 'Completa «Mando las fotos ___ mensajería y son ___ Marta» y explica las preposiciones.',
     ('intended recipient of an object use para', 'channel or means', 'Keep the original sender, recipient and active clause')),
    ('spanish', 's-24-3', 'Explica por qué el aumento en una escuela no implica que toda la región cambie. Dame una pregunta neutra.',
     ('leave what happened elsewhere open', 'data from other groups')),
    ('spanish', 's-28-3', 'Pasa «Te llamaré mañana desde aquí» a estilo indirecto. La persona que lo relata está en otra ciudad.',
     ('original speaker, time and place separately', 'reporter\'s point of view', 'A motion destination',
      'without a claim that the action happened')),
    ('spanish', 's-29-3', 'Compara «se puso alegre» con «se volvió arisca» sin cambiar los ejemplos.',
     ('before swapping them', 'avoid absolute time rules', 'Check grammatical agreement')),
])
def test_language_course_methods_check_form_meaning_and_learner_scope(course, section, question, checks):
    guide = coach(course, question, section_id=section, intent=gateway_routes._coaching_engine.turn_intent(question))
    assert [phrase for phrase in checks if phrase not in guide] == []


def test_article_feedback_uses_verified_location_and_preserves_unaided_clozes():
    feedback = 'Erkläre in zwei Sätzen, warum sich die Artikel unterscheiden.'
    assert 'Movement alone does not determine the case' in coach('german', feedback, section_id='6.2')
    assert 'Movement alone does not determine the case' not in coach('german', feedback, section_id='s-4-1')
    assert 'Movement alone does not determine the case' not in coach('spanish', feedback, section_id='s-6-2')
    solo = 'Gib mir eine Artikellücke mit einer Wechselpräposition. Ich möchte alleine raten. Keine Lösung und keine Hinweise.'
    assert tutor_modes.withholds_teaching_reference(solo, course_id='german')
    assert 'Movement alone does not determine the case' not in coach('german', solo, section_id='s-6-2')
    assert 'RAE–ASALE dictionary' not in coach('spanish', 'Usa solo el fragmento proporcionado: soler.', section_id='s-11-2')


@pytest.mark.parametrize('local', [False, True])
def test_gateway_reveals_two_way_case_feedback_after_unaided_turns(monkeypatch, local):
    route = gateway_routes
    section = 's-6-2'
    monkeypatch.setattr(route, 'course_outline', lambda *args, **kwargs: {
        'units': [{'id': 'u6', 'title': 'Wohnung', 'sections': [{'id': section, 'title': 'Wechselpräpositionen'}]}],
    })
    monkeypatch.setattr(route._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {})
    monkeypatch.setattr(route._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(route._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)
    monkeypatch.setattr(route._render_bridge, 'teaching_reference', lambda *args, **kwargs: None)
    monkeypatch.setattr(route._tutor_references, 'select', lambda *args, **kwargs: [])
    selected = {'id': 'new', 'carry_context': False, 'guide_location': {'unit': 'u6', 'section': section}}
    record = {'course': {'title': 'German'}}
    exercise = 'Gib mir eine Artikellücke mit „neben“. Nur der Artikel soll fehlen. Keine Lösung, keine Hinweise.'
    feedback = 'Jetzt zeig mir beide vollständigen Sätze und erkläre in höchstens zwei Sätzen, warum sich die Artikel unterscheiden.'
    prior = [learner(exercise), {'role': 'assistant', 'content': 'Ich stelle die Tasche neben ___ Schrank.'}]

    def prompt(question, rows):
        slot = SimpleNamespace(key='offline-case-feedback', messages=rows)
        content, *_ = asyncio.run(route._turn_prompt(None, 'german', record, selected, slot, 'default', question,
                                                      local_source={} if local else None, reply_metadata={}))
        return content

    assert 'Movement alone does not determine the case' not in prompt(exercise, [])
    reviewed = prompt(feedback, prior)
    assert 'Movement alone does not determine the case' in reviewed
    assert 'Restore both exact sentences' in reviewed
    assert reviewed.endswith('Learner message:\n' + feedback)


@pytest.mark.parametrize("question", (
    "Gib mir genau einen natürlichen deutschen Satz mit einer Lücke für den bestimmten Artikel vor dem Wort "
    "Schrank. Verwende die Präposition neben. Nur der Artikel soll fehlen; ich möchte alleine raten. "
    "Keine Lösung, keine Hinweise und keine grammatischen Angaben.",
    "Gib mir noch genau einen Satz mit neben und Schrank, in dem der andere Artikel richtig ist. Wieder nur "
    "den neuen Satz mit der Artikellücke, ohne Hinweise oder Lösung.",
))
def test_unaided_german_blank_is_governed_by_the_requested_preposition(question):
    guidance = tutor_modes.coaching_frame("default", "manual", course_id="german", user_message=question)
    assert "preposition first, then the blank, then the noun" in guidance
    assert "choose the other use of the same preposition" in guidance
    assert "Leave solutions, grammatical labels and instructions out" in guidance
