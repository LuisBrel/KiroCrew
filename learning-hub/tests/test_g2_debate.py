"""R17 K9 (gap G2): ``lh-debate`` blocks in tutor replies and the tutor mode list.

``render_bridge`` lifts one fenced ``lh-debate`` JSON block out of a reply and draws it as
position / counter / "your turn" (or verdict) cards. Every field goes through the same
markdown engine and ``safe_fragment`` check as the rest of the reply; an invalid block is
shown escaped, never raw; a reply without a block renders exactly as before.
"""
import json
import pathlib
import re
import sys

LH = pathlib.Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(LH / 'backend'))
import render_bridge as rb  # noqa: E402
import tutor_modes  # noqa: E402

ENG = rb.load_engines()
TURN = {'claim': 'No: bounded is not enough.', 'position': 'Take $a_n = (-1)^n$: bounded, no limit.',
        'counter': 'A bounded **monotone** sequence converges.', 'your_turn': 'Which condition is missing?'}


def fence(obj, lang='lh-debate'):
    body = obj if isinstance(obj, str) else json.dumps(obj)
    return f'```{lang}\n{body}\n```'


def html_of(text, engines=None):
    out = rb.render_text(text, engines=ENG if engines is None else engines)
    assert rb.safe_fragment(out['html'])
    return out


def test_debate_stays_available_alongside_the_other_modes():
    assert tutor_modes.CORE_MODES == ('default', 'debate', 'coach', 'apply', 'guided')
    assert tutor_modes.MODES == (tutor_modes.AUTO, *tutor_modes.CORE_MODES, *tutor_modes.ASSESSMENT_MODES)
    assert len(tutor_modes.MODES) == 11 and tutor_modes.DEFAULT == 'default'
    assert tutor_modes.frame('default') == ''
    framed = tutor_modes.frame('debate')
    assert tutor_modes.DEBATE_CONTRACT in framed and framed.endswith('\n')
    for good in tutor_modes.MODES:
        assert tutor_modes.is_mode(good)
    for bad in ('bogus', 'Debate', '', None, 1, ['debate'], {'mode': 'debate'}):
        assert not tutor_modes.is_mode(bad), bad


def test_a_debate_block_becomes_position_counter_and_turn_cards():
    out = html_of('Let us argue.\n\n' + fence(TURN))
    h = out['html']
    assert out['engine'] == 'markdown'
    assert h.count('class="lh-debate-card"') == 2
    assert re.findall(r'data-side="(\w+)"', h) == ['position', 'counter']
    assert 'data-part="debate-turn"' in h and 'data-part="debate-verdict"' not in h
    assert '<math' in h and '<strong>monotone</strong>' in h and 'No: bounded is not enough.' in h
    assert 'lh-debate\n' not in h and '"claim"' not in h and '&quot;claim&quot;' not in h and '<p>Let us argue.</p>' in h


def test_a_verdict_closes_the_debate_with_its_rating():
    final = {**{k: v for k, v in TURN.items() if k != 'your_turn'},
             'verdict': {'rating': 'partial', 'text': 'You found the subsequence idea but not *monotone*.'}}
    h = html_of(fence(final))['html']
    assert 'data-part="debate-verdict"' in h and 'data-rating="partial"' in h and 'data-part="debate-turn"' not in h
    assert 'Partly sound' in h and '<em>monotone</em>' in h


def test_invalid_blocks_show_escaped_never_raw():
    bad = ['{not json', json.dumps([TURN]), json.dumps({**TURN, 'html': '<b>x</b>'}), json.dumps({'counter': 'only'}),
           json.dumps({**TURN, 'position': ''}), json.dumps({**TURN, 'verdict': {'rating': 'great', 'text': 'x'}}),
           json.dumps({**TURN, 'verdict': 1}), '{"position": "a", "position": "b"}',
           json.dumps({**TURN, 'position': 'x' * (rb.MAX_DEBATE_TEXT + 1)}), json.dumps({**TURN, 'claim': 'x' * (rb.MAX_DEBATE_CLAIM + 1)})]
    for body in bad:
        h = html_of('Intro.\n\n' + fence(body))['html']
        assert 'lh-debate-error' in h and 'lh-debate-card' not in h, body[:60]
        assert '<b>x</b>' not in h


def test_hostile_fields_stay_text():
    hostile = {'claim': '<script>alert(1)</script>', 'position': '<img src=x onerror=alert(1)> [x](javascript:alert(1))',
               'counter': '<iframe src=https://example.com></iframe>', 'your_turn': '$\\href{javascript:alert(1)}{x}$'}
    h = html_of(fence(hostile))['html']
    assert h.count('class="lh-debate-card"') == 2
    for tag in ('<script', '<img', '<iframe'):
        assert tag not in h.lower()
    assert 'javascript:' not in re.sub(r'>[^<]*<', '><', h).lower(), 'no javascript: URL in any attribute'


def test_fences_inside_code_unclosed_blocks_and_missing_engines():
    inside = '````markdown\n' + fence(TURN) + '\n````'
    assert 'lh-debate-card' not in html_of(inside)['html']
    unclosed = html_of('Start.\n\n```lh-debate\n' + json.dumps(TURN))['html']
    assert 'lh-debate-card' not in unclosed
    escaped = html_of(fence(TURN), engines={})
    assert escaped['engine'] == 'escaped' and 'lh-debate-card' not in escaped['html'] and '&quot;position&quot;' in escaped['html']


def test_at_most_three_blocks_and_no_block_renders_as_before():
    h = html_of('\n\n'.join(fence(TURN) for _ in range(4)))['html']
    assert h.count('data-part="debate"') == rb.MAX_DEBATES == 3
    plain = 'Plain $x^2$ answer with a table:\n\n| a | b |\n|---|---|\n| 1 | 2 |'
    assert rb.render_text(plain, engines=ENG)['html'] == rb._markdown_html(ENG, plain)
