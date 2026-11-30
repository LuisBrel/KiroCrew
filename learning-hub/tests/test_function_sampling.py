"""Only draw the fixed function and starting inputs actually requested."""
import json

import pytest

from backend import render_sims, tutor_modes, tutor_worked_visual


REQUEST = ("For f(x) = x² − 2, I'd like an interactive graph comparing f(a) with f(a+h). "
           "Start at a = 1 and h = 0.5. I want to move h and see the difference in y-values without moving the whole curve.")
SIM = 'function-shift-explorer'


@pytest.mark.parametrize('question, preset, a, h', [
    (REQUEST, 'quadratic', 1, 0.5),
    (r'For \(f(x)=2\cdot x+1\), compare f ( a ) and f ( a + h ) on a slider with a=3.75 and h=-2.875.',
     'linear', 3.75, -2.875),
    (r'Graph f(a) and f(a+h) interactively for f(x)=\sqrt{x+3} at a=-4 and h=3 without shifting the graph.',
     'sqrt_shift', -4, 3),
])
def test_comparison_supplies_exact_worked_visual_and_teaching_contract(question, preset, a, h):
    assert tutor_modes.match_artifact_binding('math-analysis', question) == f'lh-sim:{SIM}'
    worked = tutor_worked_visual.select('math-analysis', question, 'default', 'default')
    assert worked == {'sim_id': SIM, 'params': {'preset': preset, 'a': a, 'h': h}}
    tools = {'simulators': [SIM]}
    assert tutor_modes.requested_explorer('math-analysis', question, tools, 'default') is None
    prompt = tutor_modes.coaching_frame('default', 'manual', {'available_tools': tools}, course_id='math-analysis',
                                        user_message=question, worked_visual=worked)
    assert 'changing h moves only B along the same curve' in prompt and '```lh-sim' not in prompt
    spec = render_sims.parse_sim(json.dumps(worked))
    assert spec['params'] == worked['params']


@pytest.mark.parametrize('question', [
    'Show an interactive translation of the vertex of f(x)=x²−2.',
    REQUEST.replace('x² − 2', 'sin(x)'),
    REQUEST.replace('x² − 2', 'x² − 2 + x'),
    REQUEST.replace('x² − 2', 'x² − 2.5'),
    REQUEST.replace('a = 1', 'a = 4.1'),
    REQUEST.replace('h = 0.5', 'h = 3.1'),
    REQUEST.replace('h = 0.5', 'h = 1/2'),
    REQUEST.replace(' and h = 0.5', ''),
    REQUEST + ' Then set a = 3.',
    REQUEST + ' Use the restricted domain x > 0.',
    REQUEST.replace('an interactive graph', 'a table with no interactive graph'),
    'Use only this message: ' + REQUEST,
])
def test_unrecognized_inputs_and_constraints_get_no_substitute_curve(question):
    assert tutor_worked_visual.select('math-analysis', question, 'default', 'default') is None
    assert tutor_modes.requested_explorer('math-analysis', question, {'simulators': [SIM]}, 'default') is None


def test_unknown_function_cannot_fall_through_to_the_default_preset():
    for raw in ({'sim_id': SIM, 'function': 'sin(x)'}, {'sim_id': SIM, 'params': {'function': 'sin(x)'}},
                {'sim_id': SIM, 'params': {'preset': 'sine'}}):
        assert render_sims.parse_sim(json.dumps(raw)) is None
