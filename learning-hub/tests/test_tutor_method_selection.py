"""Cross-course method teaching follows the learner's request and source boundary."""
import pytest

from backend import gateway_routes, tutor_modes


def prompt(course, question, section='', mode='default'):
    return tutor_modes.coaching_frame(
        mode, 'manual', course_id=course, section_id=section, user_message=question,
        intent=gateway_routes._coaching_engine.turn_intent(question),
    )


@pytest.mark.parametrize(('course', 'question', 'topic'), [
    ('math-analysis', 'Make a choice guide for chain, product and quotient differentiation rules.', 'quotient'),
    ('statistics', 'Show how to choose between conditional probability and Bayes.', 'Bayes'),
    ('python', 'When should I use a shallow copy or deepcopy for a nested list?', 'shallow'),
    ('sql-databases', 'Compare INNER JOIN, LEFT JOIN, and EXISTS by purpose.', 'EXISTS'),
    ('german', 'Teach how to choose accusative or dative for two-way prepositions.', 'dative'),
    ('cloud-computing', 'Give a choice guide for IaaS, PaaS and serverless.', 'serverless'),
])
def test_method_selection_explains_validity_and_recovery(course, question, topic):
    result = prompt(course, question)
    assert tutor_modes.METHOD_SELECTION_CONTRACT in result
    assert 'what the learner needs to find or decide' in result
    assert 'one answer, multiple answers or an impossible case' in result
    assert topic.lower() in result.lower()
    assert 'course method context' in result


@pytest.mark.parametrize('question', [
    'Give a new series question. Do not name the intended test or solve it.',
    'Give me a problem on signed integrals. Leave the split and setup entirely to me.',
    'Give only the result for this arithmetic sequence. Find its fifth term.',
    'Using only the information in this message, make a formula guide for sequences.',
])
def test_method_reference_respects_withheld_work_and_source_only_requests(question):
    result = prompt('math-analysis', question, 's-1-2')
    assert tutor_modes.METHOD_SELECTION_CONTRACT not in result
    assert 'course method context' not in result
    assert 'For a sequence formula overview' not in result


def test_a_partial_sum_in_an_arithmetic_sequence_gets_its_own_reference():
    result = prompt('math-analysis', 'Which arithmetic sequence formula gives the partial sum?', 's-1-2')
    assert 'For a sequence formula overview' not in result
    assert 'course method context' in result


def test_scope_for_generic_method_map_uses_verified_section():
    q = 'Make a short reference of the formulas and when to use them.'
    result = prompt('statistics', q, 's-5-2')
    assert 'Law of large numbers' in result and 'Var(X̄)' in result
    assert 'Law of large numbers' not in prompt('python', q, 's-5-2')


def test_assessment_mode_does_not_add_methods_to_a_general_request():
    result = prompt('statistics', 'Make a method guide for choosing a binomial model.', 's-2-3', 'oral_defense')
    assert tutor_modes.METHOD_SELECTION_CONTRACT not in result
    assert 'course method context' not in result
