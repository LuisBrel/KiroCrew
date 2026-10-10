from tools.math_omml import normalize_math, math_nodes
from tools.math_literal_guard import protect_literals


def test_decimal_fraction_keeps_the_whole_denominator():
    assert normalize_math('1/0.05') == r'\frac{1}{0.05}'
    assert normalize_math('12.5/2.5') == r'\frac{12.5}{2.5}'


def test_denominator_script_is_not_moved_to_the_fraction():
    assert normalize_math('1/x^2') == '1/x^{2}'
    assert r'\frac{1}{x}' not in normalize_math('1/x^2')


def test_literal_prose_does_not_turn_into_math_operators():
    expression = r'\text{The sum is 5 and x is in the set} + sum_i x_i'
    result = normalize_math(expression)
    assert r'\text{The sum is 5 and x is in the set}' in result
    assert result.endswith(r'+ \sum_i x_i')
    assert math_nodes(result)


def test_nested_and_incomplete_text_blocks_are_preserved():
    source = r'\text{a {nested} sum} + \text{unfinished'
    protected, originals = protect_literals(source)
    for token, original in originals.items():
        protected = protected.replace(token, original)
    assert protected == source
