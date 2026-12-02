from playwright.sync_api import expect

from test_chat_tutor import assert_clean, boot


def test_sequence_practice_keeps_the_boundary_exact_without_a_model_reply(harness, tmp_path):
    visual = {'sim_id': 'sequence-tolerance', 'params': {
        'preset': 'alternating_reciprocal', 'practice': {'scale': 2, 'count': 9, 'bands': [[1, 2], [1, 3]]},
    }}
    rows = [
        {'role': 'user', 'seq': 1, 'content': 'Help me predict the first index.',
         'meta': {'learningHubWorkedVisual': visual}},
        {'role': 'error', 'seq': 2, 'content': 'The model timed out.'},
    ]
    context, page = boot(harness, tmp_path, {'initialRows': rows}, viewport=(390, 844), wait_for_reply=False)
    practice = page.locator('#lh-panel-tutor [data-role="activity"]')
    expect(practice).to_have_count(1)
    expect(practice.get_by_role('img')).to_have_attribute('aria-label', r'(−1)ⁿ·2/n, terms 1 to 9 and open tolerance band at ±1/2. Diamonds mark equality with the boundary. Exact values are in the table.')
    prediction = practice.get_by_role('spinbutton', name='Least starting index N')
    expect(prediction).to_have_value('')
    feedback = practice.get_by_role('status')
    expect(feedback).to_be_empty()
    practice.get_by_role('combobox', name='Tolerance').select_option(label='1/3')
    practice.get_by_text('View exact terms', exact=True).click()
    expect(practice.get_by_role('row', name='6 2/6 Boundary')).to_be_visible()
    expect(practice.get_by_role('row', name='7 −2/7 Inside')).to_be_visible()
    prediction.fill('6')
    prediction.press('Enter')
    expect(feedback).to_contain_text('on the boundary')
    prediction.fill('7')
    practice.get_by_role('button', name='Check').click()
    expect(feedback).to_contain_text('Correct. For all n ≥ 7, |aₙ| = 2/n ≤ 2/7 < 1/3.')
    assert practice.evaluate('node => node.scrollWidth <= node.clientWidth')
    expect(page.get_by_text('The model timed out.', exact=True)).to_be_visible()
    assert_clean(context)
