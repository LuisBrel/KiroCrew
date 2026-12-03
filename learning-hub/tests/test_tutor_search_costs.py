"""Keep required search assumptions in the signed answer without spilling into other turns."""
from backend.tutor_search_costs import complete, requested


COMPARE = 'Compare BFS and uniform-cost search on this directed graph.'
REFERENCE = [{'id': 'uniform-cost-search-goal'}]
PARTIAL = (
    'BFS finds the fewest-edge route. Equal positive edge costs guarantee this is cheapest. '
    'With unequal costs it can still be cheapest. UCS certifies the cheapest route when it pops the goal.'
)


def test_comparison_requires_matching_lesson_and_requested_scope():
    assert requested(COMPARE, REFERENCE)
    assert not requested(COMPARE, [])
    assert not requested('Give me an unaided exercise about BFS and UCS.', [])
    assert not requested(COMPARE + ' Only give the costs.', REFERENCE)
    assert not requested(COMPARE + ' Explain in Spanish.', REFERENCE)


def test_complete_only_the_missing_condition():
    expected = PARTIAL + '\n\nThe UCS cheapest-goal guarantee assumes nonnegative edge costs.'
    assert complete(PARTIAL) == expected
    assert complete(expected) == expected
    assert complete('BFS explores by layer.') == 'BFS explores by layer.'
    assert complete(PARTIAL + ' It requires c ≥ 0.') == PARTIAL + ' It requires c ≥ 0.'
