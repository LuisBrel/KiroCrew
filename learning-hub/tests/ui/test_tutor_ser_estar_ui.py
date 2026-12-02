"""Operate the native Spanish cards in the normal Tutor projection."""
from playwright.sync_api import expect

from backend.tutor_ser_estar import select
from test_chat_tutor import assert_clean, boot, calls


EXACT = ('Español A1. Haz dos tarjetas para completar: «El museo ___ al lado de la plaza» y «El museo ___ pequeño». '
         'Dame los botones «es» y «está». Quiero ver la corrección y una explicación breve solo cuando elija. Si aquí '
         'no puedes abrir un panel interactivo, dame un archivo HTML autónomo o un bloque de código HTML que pueda abrir localmente.')


def user(question, seq, **meta):
    return {'role': 'user', 'seq': seq, 'content': question,
            'meta': {'learningHubSerEstar': select('spanish', question, 'default', 'default'), **meta}}


def reply(seq, **meta):
    return {'role': 'assistant', 'seq': seq, 'content': 'Mensaje anterior.',
            'meta': {'turn_stats': {'stop_reason': 'stop'}, **meta}}


def test_exact_location_and_size_check_only_the_selected_card_on_phone(harness, tmp_path, shots_dir):
    def touch(**options):
        return harness(has_touch=True, **options)

    ctx, page = boot(touch, tmp_path, {'initialRows': [reply(1), user(EXACT, 2)]}, viewport=(390, 844))
    activity = page.get_by_role('region', name='Completa con es o está')
    expect(activity).to_be_visible()
    assert activity.evaluate('node => !node.parentElement.nextElementSibling')
    location, size = activity.get_by_role('group').all()
    expect(location).to_have_accessible_name('Tarjeta 1')
    expect(size).to_have_accessible_name('Tarjeta 2')
    for card in (location, size):
        expect(card.get_by_role('status')).to_be_empty()
        for control in card.get_by_role('button').all():
            expect(control).to_have_attribute('aria-pressed', 'false')
            assert control.evaluate('el => parseFloat(getComputedStyle(el).minHeight)') >= 44
    activity.screenshot(path=shots_dir/'ser-estar-initial-390.png')
    location.get_by_role('button', name='es', exact=True).focus()
    page.keyboard.press('Enter')
    expect(location.get_by_role('status')).to_have_text(
        'No es correcto. El museo está al lado de la plaza. Usamos «está» para decir dónde se encuentra un lugar.')
    expect(size.get_by_role('status')).to_be_empty()
    size.get_by_role('button', name='está', exact=True).tap()
    expect(size.get_by_role('status')).to_have_text(
        'No es correcto. El museo es pequeño. Usamos «es» para describir una característica, como el tamaño.')
    expect(location.get_by_role('status')).to_contain_text('No es correcto.')
    location.get_by_role('button', name='está', exact=True).tap()
    expect(location.get_by_role('status')).to_contain_text('Correcto. El museo está al lado de la plaza.')
    expect(location.get_by_role('button', name='está', exact=True)).to_have_attribute('aria-pressed', 'true')
    size.get_by_role('button', name='es', exact=True).focus()
    page.keyboard.press('Space')
    expect(size.get_by_role('status')).to_contain_text('Correcto. El museo es pequeño.')
    expect(location.get_by_role('status')).to_contain_text('Correcto. El museo está al lado de la plaza.')
    activity.screenshot(path=shots_dir/'ser-estar-graded-390.png')
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    assert not [call for call in calls(page, 'POST') if not call['path'].endswith(('/resume', '/render'))]
    assert_clean(ctx)


def test_only_current_signed_unambiguous_cards_mount(harness, tmp_path):
    proof = select('spanish', EXACT, 'default', 'default')
    alt = EXACT.replace('El museo ___ al lado de la plaza', 'La biblioteca ___ al lado del parque').replace(
        'El museo ___ pequeño', 'La biblioteca ___ amplia')
    ambiguous = EXACT.replace('El museo ___ al lado de la plaza', 'La exposición ___ en el museo')
    forged = {**proof, 'cards': ['La exposición ___ en el museo', 'El museo ___ pequeño']}
    rows = [user(EXACT, 1, learningHubSerEstar=None), reply(2, learningHubSerEstar=proof),
            user(alt, 3, learningHubSerEstar=proof), reply(4), user(ambiguous, 5, learningHubSerEstar=forged),
            reply(6), user(alt, 7), reply(8)]
    ctx, page = boot(harness, tmp_path, {'initialRows': rows})
    activities = page.get_by_role('region', name='Completa con es o está')
    expect(activities).to_have_count(1)
    first, second = activities.get_by_role('group').all()
    first.get_by_role('button', name='está', exact=True).click()
    second.get_by_role('button', name='es', exact=True).click()
    expect(first.get_by_role('status')).to_contain_text('Correcto. La biblioteca está al lado del parque.')
    expect(second.get_by_role('status')).to_contain_text('Correcto. La biblioteca es amplia.')
    assert_clean(ctx)
