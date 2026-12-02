from pathlib import Path
from unittest.mock import patch

import pytest

from backend import gateway_routes, tutor_antigravity as ag

FAMILY = 'gemini-4-hydrogen'
MODEL = f'antigravity-cli::{FAMILY}'
SLUG = FAMILY + '-high'


@pytest.fixture
def configured(tmp_path):
    tmp_path.chmod(0o700)
    settings = tmp_path / '.gemini/config/config.json'
    settings.parent.mkdir(parents=True)
    settings.write_text('{"plugins":{"swarm":{"enabled":false}}}')
    return {'antigravity_tutor': {'home': str(tmp_path), 'binary': '/bin/sh',
                                 'models': [FAMILY, 'unapproved-model']}}


def test_choices_require_the_private_profile_without_ambient_tools(configured):
    [row] = ag.choices(configured)
    assert row['model_name'] == MODEL
    assert row['effort_levels'] == ['low', 'medium', 'high', 'xhigh']
    assert row['default_reasoning_effort'] == 'medium'
    home = Path(configured['antigravity_tutor']['home'])
    mcp = home / '.gemini/config/mcp_config.json'
    mcp.write_text('')
    assert ag.choices(configured) == [row]
    mcp.write_text('{"mcpServers":{"ambient":{"command":"ambient"}}}')
    assert ag.choices(configured) == []
    with pytest.raises(ag.AntigravityTutorError):
        ag.require_model(configured, MODEL)


def test_tutor_transport_leaves_the_native_pin_as_the_default(configured):
    verified = {'model': 'occamy', 'agent': 'course-agent'}
    with patch.object(gateway_routes, 'read_model_choice', return_value=MODEL):
        bound = gateway_routes.with_model_choice(verified, 'learning-math-analysis-test', configured)
    assert bound == {**verified, 'local_model': MODEL, 'default_model': 'occamy'}


def completed_turn():
    return [
        {'event': 'init', 'conversation_id': 'test-chat', 'init': {'model': SLUG}},
        {'event': 'result', 'result': {'conversation_id': 'test-chat', 'status': 'SUCCESS',
                                      'num_turns': 1, 'response': 'One worked step.',
                                      'usage': {'input_tokens': 100, 'output_tokens': 11,
                                                'thinking_tokens': 23, 'total_tokens': 111}}},
    ]


def test_reconciles_real_model_and_usage():
    assert ag.model_slug(FAMILY, '') == FAMILY + '-medium'
    assert ag.parse_response(completed_turn(), SLUG) == (
        'One worked step.', {'input_tokens': 100, 'output_tokens': 11, 'thinking_tokens': 23, 'total_tokens': 111})


@pytest.mark.parametrize('fault', ['model', 'tool', 'multiple', 'turns', 'error'])
def test_fails_closed_on_provider_mismatch(fault):
    rows = completed_turn()
    if fault == 'model':
        rows[0]['init']['model'] = FAMILY + '-low'
    elif fault == 'tool':
        rows.insert(1, {'event': 'step_update', 'step_update': {'step_type': 'tool'}})
    elif fault == 'multiple':
        rows.append(rows[-1])
    elif fault == 'turns':
        rows[-1]['result']['num_turns'] = 2
    else:
        rows[-1]['result']['status'] = 'ERROR'
    with pytest.raises(ag.AntigravityTutorError):
        ag.parse_response(rows, SLUG)
