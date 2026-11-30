"""Use the renderer and transcript hydrate path with real native controls."""
from copy import deepcopy

from playwright.sync_api import expect

from test_chat_tutor import assert_clean, boot, calls
from test_tutor_scenarios_ui import turn


CONTOUR = {'mode': 'proportion', 'title': 'Contour gradients', 'operation': 'constant-over-input',
           'input': {'label': 'Hill A horizontal run', 'unit': 'm', 'min': 100, 'max': 800, 'step': 25, 'value': 200},
           'constant': {'label': 'Vertical rise', 'unit': 'm', 'value': 60},
           'result': {'label': 'Hill A gradient', 'unit': '%', 'format': 'percent'},
           'reference': {'label': 'Hill B gradient', 'value': 0.1}}
LEVER = {'mode': 'proportion', 'title': 'Lever torque', 'operation': 'multiply',
         'input': {'label': 'Right arm distance', 'unit': 'm', 'min': 0.1, 'max': 0.9, 'step': 0.05, 'value': 0.3},
         'constant': {'label': 'Right force', 'unit': 'N', 'value': 2},
         'result': {'label': 'Right torque', 'unit': 'N·m', 'format': 'decimal'},
         'reference': {'label': 'Left torque', 'value': 1.2},
         'prediction': {'target': 'result', 'prompt': 'What torque do you expect at this distance?'}}


def test_mobile_changes_only_the_authorized_transcript_widget(harness, tmp_path):
    rows = turn(1, CONTOUR) + turn(3, CONTOUR, allowed=False) + turn(5, CONTOUR, finish='length') + turn(7, CONTOUR)

    def mobile(**options):
        return harness(has_touch=True, **options)

    ctx, page = boot(mobile, tmp_path, {'initialRows': rows}, viewport=(390, 844))
    cards = page.get_by_role('region', name='Contour gradients')
    expect(cards).to_have_count(2)
    one, two = cards.first, cards.last
    result = one.get_by_role('status').filter(has_text='Hill A gradient')
    slider = one.get_by_role('slider', name='Hill A horizontal run (m)', exact=True)
    entry = one.get_by_role('spinbutton', name='Set Hill A horizontal run (m)', exact=True)
    plot = one.get_by_role('figure', name='Shared comparison scale')
    marker = plot.locator('[data-part="proportion-value-marker"]')
    reference = plot.locator('[data-part="proportion-reference-marker"]')
    axes = plot.locator('.lh-proportion-axis span')
    expect(result).to_have_text('Hill A gradient: 30%. Hill A gradient is higher than Hill B gradient (10%).')
    assert 'null' not in one.inner_text() and 'undefined' not in one.inner_text()
    expect(axes).to_have_text(['0%', '60%'])
    origin = marker.bounding_box()['x']
    fixed = reference.bounding_box()['x']
    assert origin > fixed
    expect(slider).to_have_attribute('aria-valuetext', '200 m')
    assert slider.bounding_box()['height'] >= 44 and entry.bounding_box()['height'] >= 44
    slider.press('ArrowRight')
    expect(entry).to_have_value('225')
    expect(result).to_contain_text('≈ 26.666667%')
    entry.fill('223')
    expect(entry).to_have_attribute('aria-invalid', 'true')
    expect(result).to_contain_text('≈ 26.666667%')
    entry.fill('600')
    assert entry.get_attribute('aria-invalid') is None
    expect(slider).to_have_value('600')
    expect(result).to_have_text('Hill A gradient: 10%. Hill A gradient equals Hill B gradient (10%).')
    expect(axes).to_have_text(['0%', '60%'])
    assert abs(reference.bounding_box()['x'] - fixed) < 1
    assert abs(marker.bounding_box()['x'] - fixed) < 1
    expect(two.get_by_text('Hill A gradient: 30%.', exact=False)).to_be_visible()
    assert page.evaluate('innerWidth === 390 && document.documentElement.scrollWidth === innerWidth')
    assert not [item for item in calls(page, 'POST') if not item['path'].endswith(('/render', '/resume'))]
    assert_clean(ctx)


def test_keyboard_prediction_requires_a_learner_reveal_and_resets_when_the_input_moves(harness, tmp_path):
    ctx, page = boot(harness, tmp_path, {'initialRows': turn(1, LEVER)})
    card = page.get_by_role('region', name='Lever torque')
    result = card.locator('[data-part="proportion-result"]')
    plot = card.locator('[data-part="proportion-chart"]')
    reveal = card.get_by_role('button', name='Reveal result')
    guess = card.get_by_role('spinbutton', name='Your prediction (N·m)')
    entry = card.get_by_role('spinbutton', name='Set Right arm distance (m)')
    expect(card.get_by_text('Right force: 2 N.')).to_be_visible()
    expect(card.get_by_text('Left torque (fixed): 1.2 N·m.')).to_be_visible()
    expect(result).to_be_hidden()
    expect(plot).to_be_hidden()
    expect(result).to_have_text('')
    expect(reveal).to_be_disabled()
    guess.fill('0.6')
    reveal.focus()
    reveal.press('Enter')
    expect(result).to_contain_text('Right torque: 0.6 N·m. Right torque is lower than Left torque (1.2 N·m).')
    expect(result).to_be_focused()
    expect(plot).to_be_visible()
    expect(card.get_by_text('Left torque (fixed): 1.2 N·m.')).to_be_hidden()
    entry.fill('0.6')
    expect(guess).to_have_value('')
    expect(result).to_be_hidden()
    expect(plot).to_be_hidden()
    expect(result).to_have_text('')
    guess.fill('1.2')
    reveal.press('Space')
    expect(result).to_contain_text('Right torque equals Left torque (1.2 N·m). Your prediction: 1.2 N·m.')
    expect(plot).to_be_visible()
    assert_clean(ctx)


def test_exact_product_and_negative_division_compare_the_named_reference(harness, tmp_path):
    price = deepcopy(LEVER)
    price.update(title='Bookstall', operation='multiply',
                 input={'label':'Quantity','unit':'items','min':1,'max':8,'step':1,'value':3},
                 constant={'label':'Unit price','unit':'€ per item','value':0.1},
                 result={'label':'Total cost','unit':'€','format':'decimal'},
                 reference={'label':'Budget','value':0.3})
    del price['prediction']
    speed = {**price, 'title':'Signed displacement', 'operation':'input-over-constant',
             'input':{'label':'Displacement','unit':'m','min':-8,'max':-2,'step':2,'value':-6},
             'constant':{'label':'Elapsed time','unit':'s','value':2},
             'result':{'label':'Velocity','unit':'m/s','format':'decimal'},
             'reference':{'label':'Reference velocity','value':-3}}
    ctx, page = boot(harness, tmp_path, {'initialRows': turn(1, price) + turn(3, speed)})
    one = page.get_by_role('region', name='Bookstall')
    two = page.get_by_role('region', name='Signed displacement')
    expect(one.get_by_text('Total cost: 0.3 €. Total cost equals Budget (0.3 €).', exact=True)).to_be_visible()
    expect(two.get_by_text('Velocity: −3 m/s. Velocity equals Reference velocity (−3 m/s).', exact=True)).to_be_visible()
    plot = two.get_by_role('figure', name='Shared comparison scale')
    marker = plot.locator('[data-part="proportion-value-marker"]')
    reference = plot.locator('[data-part="proportion-reference-marker"]')
    expect(plot.locator('.lh-proportion-axis span')).to_have_text(['−4 m/s', '0 m/s'])
    assert abs(marker.bounding_box()['x'] - reference.bounding_box()['x']) < 1
    two.get_by_role('slider', name='Displacement (m)').press('ArrowRight')
    expect(two.get_by_text('Velocity: −2 m/s. Velocity is higher than Reference velocity (−3 m/s).', exact=True)).to_be_visible()
    assert marker.bounding_box()['x'] > reference.bounding_box()['x']
    assert_clean(ctx)


def test_input_prediction_checks_the_guessed_setting_with_matching_units(harness, tmp_path):
    data = deepcopy(LEVER)
    data['constant']['value'] = 3
    data['reference']['value'] = 2.25
    data['prediction'] = {'target': 'input', 'prompt': 'What right arm distance gives equal torque?'}
    ctx, page = boot(harness, tmp_path, {'initialRows': turn(1, data)}, viewport=(390, 844))
    card = page.get_by_role('region', name='Lever torque')
    guess = card.get_by_role('spinbutton', name='Your predicted setting (m)')
    entry = card.get_by_role('spinbutton', name='Set Right arm distance (m)')
    slider = card.get_by_role('slider', name='Right arm distance (m)')
    output = card.locator('[data-part="proportion-result"]')
    plot = card.locator('[data-part="proportion-chart"]')
    reveal = card.get_by_role('button', name='Reveal result')
    expect(output).to_be_hidden()
    expect(plot).to_be_hidden()
    guess.fill('0.72')
    expect(reveal).to_be_disabled()
    expect(guess).to_have_attribute('aria-invalid', 'true')
    expect(slider).to_have_value('0.3')
    guess.fill('0.5')
    assert guess.get_attribute('aria-invalid') is None
    reveal.press('Enter')
    expect(entry).to_have_value('0.5')
    expect(output).to_contain_text('Right torque: 1.5 N·m. Right torque is lower than Left torque (2.25 N·m). Your predicted setting: 0.5 m.')
    guess.fill('0.75')
    expect(output).to_be_hidden()
    expect(plot).to_be_hidden()
    expect(entry).to_have_value('0.5')
    reveal.press('Space')
    expect(entry).to_have_value('0.75')
    expect(slider).to_have_attribute('aria-valuetext', '0.75 m')
    expect(output).to_contain_text('Right torque: 2.25 N·m. Right torque equals Left torque (2.25 N·m). Your predicted setting: 0.75 m.')
    expect(guess).to_have_value('0.75')
    assert_clean(ctx)


def test_legacy_untyped_prediction_remains_unit_neutral(harness, tmp_path):
    data = {**LEVER, 'prediction': 'How far to the right of the pivot should you place the force?'}
    ctx, page = boot(harness, tmp_path, {'initialRows': turn(1, data)})
    card = page.get_by_role('region', name='Lever torque')
    guess = card.get_by_role('spinbutton', name='Your prediction', exact=True)
    guess.fill('0.6')
    card.get_by_role('button', name='Reveal result').click()
    expect(card.locator('[data-part="proportion-result"]')).to_contain_text('Your prediction: 0.6.')
    expect(card.get_by_role('slider')).to_have_value('0.3')
    assert_clean(ctx)


def test_changing_input_updates_a_prediction_that_named_the_initial_setting(harness, tmp_path):
    data = {**LEVER, 'prediction': 'What is the turning effect at 0.3 m?'}
    ctx, page = boot(harness, tmp_path, {'initialRows': turn(1, data)})
    card = page.get_by_role('region', name='Lever torque')
    original = card.get_by_text(data['prediction'], exact=True)
    expect(original).to_be_visible()
    control = card.get_by_role('spinbutton', name='Set Right arm distance (m)')
    control.fill('0.6')
    expect(original).to_have_count(0)
    expect(card.get_by_text('Make a new prediction for Right arm distance = 0.6 m.')).to_be_visible()
    control.fill('0.3')
    expect(original).to_be_visible()
    assert_clean(ctx)
