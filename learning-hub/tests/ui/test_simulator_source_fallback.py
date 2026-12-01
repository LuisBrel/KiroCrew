"""Only unsupported simulator source in a completed teaching reply is folded."""
import json

from playwright.sync_api import expect

from test_chat_tutor import assert_clean, boot


def test_unsupported_simulator_text_discloses_exactly_without_touching_code_or_live_controls(harness, tmp_path):
    xml = ('<lh-sim simulator="absolute-distance-line">\n  <function>f(x) = |x - 1|</function>\n'
           '  <interval>-1, 2</interval>\n</lh-sim>')
    bad_inner = '<lh-sim><control>Broken settings</lh-sim>'
    bare_widget = '<simulator>\n{"code":"a = [[1], [2]]\\nb = a[:]", "description":"Trace the alias"}\n</simulator>'
    good = {"sim_id": "sequence-tolerance", "params": {"preset": "reciprocal", "epsilon": .10}}
    source_fence = f'```xml\n{xml}\n```'
    html_fence = '```html\n<html><body><p>Plain source</p></body></html>\n```'
    pairs = [
        ('Can you show me a visual example?',
         f'Check the two regions.\n\n{xml}\n\n{bad_inner}\n\n{bare_widget}\n\nOther explanation.\n\n```lh-sim\n{json.dumps(good)}\n```',
         'stop'),
        ('Show me the XML and HTML source examples.', f'{xml}\n\n{html_fence}', 'stop'),
        ('Explain the visual.', f'Here is a literal markup example.\n\n{xml}\n\n{source_fence}', 'stop'),
        ('Explain it once more.', '> ' + xml.replace('\n', '\n> '), 'stop'),
        ('Show me an interactive sketch.', xml, 'length'),
    ]
    rows = []
    for index, (question, answer, reason) in enumerate(pairs):
        seq = index * 3
        rows.extend([
            {'role': 'user', 'seq': seq + 1, 'content': question},
            {'role': 'assistant', 'seq': seq + 2, 'content': answer, 'meta': {'turn_stats': {'stop_reason': reason}}},
            {'role': 'done', 'seq': seq + 3},
        ])
    init = "Object.defineProperty(navigator, 'clipboard', {value: {writeText: async t => {window.__copied=t}}});"
    context,page = boot(harness,tmp_path,{'initialRows':rows},viewport=(390,844),init=init)
    replies = page.locator('#lh-panel-tutor .lh-log li[data-role="assistant"]')
    keep = replies.nth(0)
    expect(keep.get_by_role('note').filter(has_text='This simulator block could not be displayed.')).to_have_count(3)
    disclosures = keep.locator('[data-part="worked-visual-source"]')
    expect(disclosures).to_have_count(3)
    assert '<lh-sim' not in keep.inner_text() and '<simulator>' not in keep.inner_text()
    assert 'Other explanation.' in keep.inner_text()
    for index, original in enumerate((xml, bad_inner, bare_widget)):
        disclosure = disclosures.nth(index)
        disclosure.get_by_text('Generated simulator source',exact=True).press('Enter')
        assert disclosure.locator('pre code').text_content() == original
        disclosure.get_by_role('button',name='Copy this code').press('Enter')
        assert page.evaluate('window.__copied') == original
        disclosure.get_by_text('Generated simulator source',exact=True).press('Enter')
    card = keep.locator('.lh-sim-host[data-sim-mounted="true"]')
    expect(card).to_have_count(1)
    card.get_by_role('slider',name='Tolerance in hundredths').press('ArrowLeft')
    expect(card.locator('.lh-sim-readout')).to_contain_text('From N = 12')
    for pos in range(1,5):
        intact = replies.nth(pos)
        expect(intact.locator('[data-part="worked-visual-source"]')).to_have_count(0)
        assert '<lh-sim' in intact.inner_text()
    expect(replies.nth(1).locator('pre[data-lang="html"]')).to_be_visible()
    expect(replies.nth(2).locator('pre[data-lang="xml"]')).to_be_visible()
    assert_clean(context)
