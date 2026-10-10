"""R16 H5: the app's Study reader shows a lesson's "Key points" card with its math as MathML and
no stray glossary highlight (the surface of Luis's screenshot, Statistics 1.4).

The section goes through the real path: the course contract -> A3's learner view (the published
``learner_view.json`` shape) -> ``render_bridge.study_section`` -> A3's ``render_section``.
``LH_H5_LP_ROOT`` points the test at another Learning Protocol root (used for the red-before run).
"""
import json
import os
import pathlib
import re
import sys

import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(LH / 'backend'))
import render_bridge as rb  # noqa: E402

LP = pathlib.Path(os.environ.get('LH_H5_LP_ROOT') or LH / 'learning-protocol')


@pytest.fixture(scope='module')
def section(tmp_path_factory):
    eng = rb.load_engines(LP)
    assert eng.get('render') and eng.get('learner_view') and eng.get('mathml'), sorted(eng)
    contract = json.loads((LP / 'input' / 'statistics' / 'study_package.json').read_text(encoding='utf-8'))
    data = tmp_path_factory.mktemp('h5-data')
    (data / 'guides' / 'statistics').mkdir(parents=True)
    view = eng['learner_view'].learner_view(contract)
    (data / 'guides' / 'statistics' / 'learner_view.json').write_text(json.dumps(view, ensure_ascii=False), encoding='utf-8')
    return rb.study_section('statistics', 's-1-4', root=LP, data_root=data, engines=eng)


def card(result):
    m = re.search(r'<aside class="focus".*?</aside>', result['html'], re.S)
    assert m, 'no focus card in the section'
    return m.group(0)


def test_study_section_is_ready_and_safe(section):
    assert section['state'] == 'ready' and section['source'] == 'published'
    assert rb.safe_fragment(section['html'])


def test_key_points_card_shows_math_not_raw_markup(section):
    c = card(section)
    assert '<h5>Key points</h5>' in c
    items = dict(re.findall(r'<li class="item" data-atom="key_points/(\d)">(.*?)</li>', c, re.S))
    for k in ('1', '2', '3'):
        assert '<math' in items[k], (k, items[k][:160])
    seen = re.sub(r'<[^>]+>', '', re.sub(r'<math\b.*?</math>', ' ', c, flags=re.S))
    for raw in ('\u03a3 P(', 'A^c', '|Ai', '{A, A', '$', '\\'):
        assert raw not in seen, (raw, seen[:300])


def test_key_points_card_has_no_stray_highlight_and_the_lesson_keeps_it(section):
    c = card(section)
    assert '<mark' not in c, re.findall(r'<mark>(.*?)</mark>', c)
    rest = section['html'].replace(c, '')
    marked = {m.casefold() for m in re.findall(r'<mark>(.*?)</mark>', rest)}
    assert {'likelihood', 'law of total probability'} <= marked, marked
    terms = {v['term'].casefold() for v in section['glossary'].values()}
    assert {'likelihood', 'law of total probability'} <= terms, terms
