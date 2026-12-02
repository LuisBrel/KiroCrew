"""Use deterministic keys only for exact, unambiguous Spanish place cards."""
import asyncio
from types import SimpleNamespace

import pytest

from backend import gateway_routes, tutor_ser_estar


EXACT = ('Español A1. Haz dos tarjetas para completar: «El museo ___ al lado de la plaza» y «El museo ___ pequeño». '
         'Dame los botones «es» y «está». Quiero ver la corrección y una explicación breve solo cuando elija. Si aquí '
         'no puedes abrir un panel interactivo, dame un archivo HTML autónomo o un bloque de código HTML que pueda abrir localmente.')
ALTERNATE = ('Haz dos tarjetas con huecos: «La biblioteca ___ junto al parque» y «La biblioteca ___ amplia». '
             'Pon los botones «está» o «es». Muestra la corrección tras elegir.')
CARDS = ['El museo ___ al lado de la plaza', 'El museo ___ pequeño']


def test_exact_sources_and_two_readings_bind_without_answer_keys_in_metadata():
    proof = tutor_ser_estar.select('spanish', EXACT, 'default', 'default')
    assert proof == {'cards': CARDS, 'request': 'tarjetas para completar', 'options': 'botones «es» y «está»',
                     'timing': 'solo cuando elija'}
    assert [tutor_ser_estar.cue(c) for c in proof['cards']] == ['location', 'size']
    assert tutor_ser_estar.select('spanish', ALTERNATE, 'auto', 'guided')['cards'] == [
        'La biblioteca ___ junto al parque', 'La biblioteca ___ amplia']
    assert tutor_ser_estar.cue('El hospital ___ detrás del parque.') == 'location'
    assert tutor_ser_estar.cue('La escuela ___ pequeña') == 'size'
    assert tutor_ser_estar.cue('El parque ___ enfrente de la biblioteca') == 'location'
    assert not tutor_ser_estar.select('german', EXACT, 'default', 'default')


@pytest.mark.parametrize('question', [
    EXACT.replace(CARDS[0], 'La exposición ___ en el museo'),
    EXACT.replace(CARDS[0], 'La inauguración ___ en el museo'),
    EXACT.replace(CARDS[0], 'La exposición ___ pequeña'),
    EXACT.replace(CARDS[0], 'El museo ___ al lado de la plaza por ahora'),
    EXACT.replace(CARDS[0], 'El museo ___ cerca del farmacia'),
    EXACT.replace(CARDS[1], 'El museo ___ pequeño hoy'),
    EXACT.replace(CARDS[1], 'El museo ___ cerrado'),
    EXACT.replace(CARDS[1], 'El museo ___ pequeña'),
    EXACT.replace(CARDS[1], CARDS[0]),
    EXACT.replace('dos tarjetas', 'tres tarjetas'),
    EXACT.replace('«es» y «está»', '«es» y «es»'),
    EXACT.replace('«es» y «está»', '«es» y «son»'),
    EXACT.replace('solo cuando elija', 'cuando envíe ambas'),
    EXACT + ' Corrige solo después de enviar las dos respuestas.',
    EXACT + ' Solo en el chat.',
    EXACT + ' Hoy hablamos de un evento.',
    'Usa solo este mensaje. ' + EXACT,
    EXACT.replace('«El museo ___ pequeño»', 'El museo ___ pequeño'),
    '```\n' + EXACT + '\n```',
])
def test_ambiguity_conflicting_controls_and_stale_scope_use_normal_fallback(question):
    assert not tutor_ser_estar.select('spanish', question, 'default', 'default')


@pytest.mark.parametrize('local', [False, True])
def test_native_and_unsupported_turns_keep_separate_prompt_contracts(monkeypatch, local):
    route = gateway_routes
    monkeypatch.setattr(route, 'course_outline', lambda *args, **kwargs: {})
    monkeypatch.setattr(route._coaching_engine, 'build_course_brief', lambda *args, **kwargs: {})
    monkeypatch.setattr(route._coaching_engine, 'choose_handoff', lambda *args, **kwargs: None)
    monkeypatch.setattr(route._tutor_engine, 'iu_guideline_context', lambda *args, **kwargs: None)
    selected = {'id': 'new', 'carry_context': False}
    slot = SimpleNamespace(key='offline-ser-estar-test', messages=[])
    record = {'course': {'title': 'Spanish'}}
    for question, mode, resource, mounts in [(EXACT, 'default', False, True), (EXACT, 'auto', False, True),
            (EXACT, 'coach', False, False), (EXACT, 'default', True, False),
            (EXACT.replace(CARDS[0], 'La exposición ___ en el museo'), 'default', False, False)]:
        metadata = {}
        prompt, *_ = asyncio.run(route._turn_prompt(None, 'spanish', record, selected, slot, mode, question,
                                                      resource=resource, local_source={} if local else None, reply_metadata=metadata))
        assert ('learningHubSerEstar' in metadata) is mounts
        assert ('The app provides the exact Spanish es/está cards' in prompt) is mounts
        if mounts:
            assert 'write one complete `html` code block' not in prompt
            assert 'El museo está al lado de la plaza' not in prompt and 'El museo es pequeño' not in prompt
        if 'exposición' in question:
            assert 'write one complete `html` code block' in prompt
