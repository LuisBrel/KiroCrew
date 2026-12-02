import pytest

from backend.tutor_sequence_foundations import select


EXACT = ("I've never studied limits. With 2/n, could you show what happens when n is 1, 2, 4 and 10? "
         "Explain ‘gets close to zero’ without Greek letters.")


def test_plain_reciprocal_example_binds_only_the_learner_supplied_expression_and_inputs():
    assert select('math-analysis', EXACT, 'auto', 'guided', 'foundations') == {
        'expression': 'With 2/n', 'inputs': 'n is 1, 2, 4 and 10',
    }
    alternate = 'I have never studied limits. Explain 6/n in plain words when n = 2, 6, and 100.'
    assert select('math-analysis', alternate, 'default', 'default', 'foundations') == {
        'expression': 'Explain 6/n', 'inputs': 'n = 2, 6, and 100',
    }


@pytest.mark.parametrize('question', [
    EXACT.replace('2/n', '-2/n'), EXACT.replace('4 and 10', '4 and 4'),
    EXACT.replace('4 and 10', '4 and 10 or 20'), EXACT.replace('and 10', 'and 10.1'),
    EXACT + ' Show me the threshold.', EXACT + ' Use only the text in this message.',
    EXACT + ' Show it as plain text with no table.',
])
def test_declines_more_advanced_ambiguous_or_restricted_requests(question):
    assert select('math-analysis', question, 'auto', 'guided', 'foundations') is None
