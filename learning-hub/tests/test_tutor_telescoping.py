"""Keep the chart bound to the exact worked example and reveal boundary."""
import pytest

from backend.tutor_telescoping import select


SERIES = 'Σ 1/[n(n+1)] for n≥1'
QUESTION = f'Compare the terms and partial sums of {SERIES}. Derive the partial sum, find the limit and explain why terms approaching zero alone would not have proved it.'


def test_select_exact_partial_sums():
    assert select('math-analysis', QUESTION, 'auto', 'guided') == SERIES


@pytest.mark.parametrize('question', [
    QUESTION.replace('n≥1', 'n≥2'),
    QUESTION.replace('n(n+1)', 'n(n+2)'),
    QUESTION.replace('Σ 1/', 'Σ 2 * 1/'),
    QUESTION + ' Compare it with Σ 1/n.',
    QUESTION + ' No chart.',
    QUESTION + ' Only use the material in my message.',
    f'Give me one exercise to work through unaided on the partial sums of {SERIES}.',
])
def test_preserve_other_series_or_no_chart_requests(question):
    assert select('math-analysis', question, 'default', 'default') is None
