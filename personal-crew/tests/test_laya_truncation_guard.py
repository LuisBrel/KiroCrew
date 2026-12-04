"""Model-reported incomplete inputs must not authorize browser choices."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/personal-crew/scripts'
sys.path.insert(0, str(SCRIPTS))
import laya_driver as driver


class Agent:
    temperature_raw = [1.0, 1.0, 1.0]
    temperature = [1.0, 1.0, 1.0]
    temperature_by_options_raw = {}
    temperature_by_options = {}

    def __init__(self, usage):
        self.usage = usage

    def predict(self, state, questions):
        name, question = next(iter(questions.items()))
        result = {'answers': {name: {'choice': question['criteria'][0], 'answer_confidence': 0.9}}}
        if self.usage is not None:
            result['usage'] = self.usage
        return result


class Tokenizer:
    cls_token_id, sep_token_id, mask_token_id = 1, 2, 3
    mask_token = '[MASK]'

    def __call__(self, text, *, add_special_tokens):
        assert not add_special_tokens
        return {'input_ids': [ord(character) for character in text]}


class PreparedAgent(Agent):
    tok = Tokenizer()

    def __init__(self, truncated=None):
        super().__init__({'state_tokens_dropped': 0})
        self.truncated = truncated
        self.predicted = False

    def prepare(self, state, questions):
        assert state == ''
        question = questions['next_action']
        instruction = question['instructions']
        if self.truncated == 'instruction':
            instruction = instruction[:14]
        ids = [self.tok.cls_token_id, *map(ord, f'choice question: {instruction}'), self.tok.sep_token_id]
        markers = []
        for index, choice in enumerate(question['criteria']):
            markers.append(len(ids))
            if self.truncated == 'option' and index == 1:
                # The numbered prefix survives, but everything identifying the target is gone.
                choice = choice.split('visible page link')[0] + 'visible page link'
            ids.extend([self.tok.mask_token_id, *map(ord, ' ' + choice)])
        ids.extend([self.tok.sep_token_id, self.tok.sep_token_id])
        return [{'ids': ids, 'markers': markers}], [question]

    def predict(self, state, questions):
        self.predicted = True
        return super().predict(state, questions)


class TruncationGuardTests(unittest.TestCase):
    def test_long_context_reaches_runtime_without_silent_prefix(self):
        class Capture(Agent):
            def predict(self, state, questions):
                self.state = state
                return super().predict(state, questions)

        agent = Capture({'truncated': True, 'state_tokens_dropped': 1})
        marker = 'end of page evidence'
        result = driver.decide_ego_step('Choose a landmark.', 'context ' * 300 + marker,
                                         ['Eiffel Tower', 'Blue Whale', 'stop_and_ask_human'], agent=agent)
        self.assertIn(marker, agent.state)
        self.assertEqual(result['action'], 'stop_and_ask_human')
        self.assertEqual(result['model_input_issue'], 'truncated_state')

    def test_unusually_large_context_stops_without_model_call(self):
        class NoCall(Agent):
            def predict(self, state, questions):
                raise AssertionError('large context must not reach model')

        result = driver.decide_ego_step('Choose a landmark.', 'x' * 40_001,
                                         ['Eiffel Tower', 'Blue Whale', 'stop_and_ask_human'], agent=NoCall(None))
        self.assertEqual(result['action'], 'stop_and_ask_human')
        self.assertEqual(result['model_input_issue'], 'state_too_large')

    def test_browser_choice_stops_for_truncated_or_collapsed_input(self):
        candidates = ['[1: open visible page link Eiffel Tower]',
                      '[2: open visible page link Blue Whale]', '[stop_and_ask_human]']
        for usage, issue in [({'truncated': True, 'state_tokens_dropped': 11}, 'truncated_state'),
                             ({'truncated': 2}, 'truncated_state'),
                             ({'truncated_questions': ['next_action']}, 'truncated_state'),
                             ({'options': {'next_action': {'total': 3, 'distinct': 2}}}, 'collapsed_options'),
                             ({'truncated': 'unknown'}, 'invalid_usage')]:
            with self.subTest(usage=usage):
                result = driver.decide_ego_step('Choose a landmark.', 'Page content', candidates, agent=Agent(usage))
                self.assertEqual(result['action'], '[stop_and_ask_human]')
                self.assertEqual(result['decision_source'], 'rule:incomplete_model_input')
                self.assertEqual(result['model_input_issue'], issue)
                self.assertTrue(result['escalate_to_llm'])

    def test_complete_or_legacy_usage_keeps_existing_choice_behavior(self):
        candidates = ['[1: open visible page link Eiffel Tower]',
                      '[2: open visible page link Blue Whale]', '[stop_and_ask_human]']
        for usage in (None, {'truncated': False, 'state_tokens_dropped': 0}):
            with self.subTest(usage=usage):
                result = driver.decide_ego_step('Choose a landmark.', 'Page content', candidates, agent=Agent(usage))
                self.assertEqual(result['action'], candidates[0])
                self.assertFalse(result['escalate_to_llm'])

    def test_browser_choice_never_predicts_from_a_clipped_question(self):
        choices = ['[1: open visible page link Eiffel Tower]',
                   '[2: open visible page link Blue Whale]', '[stop_and_ask_human]']
        for field in ('option', 'instruction'):
            with self.subTest(field=field):
                agent = PreparedAgent(truncated=field)
                with patch.object(driver, 'get_laya_agent', return_value=agent):
                    result = driver.decide_ego_step('Choose a landmark.', 'Page content', choices)
                self.assertFalse(agent.predicted)
                self.assertEqual(result['action'], '[stop_and_ask_human]')
                self.assertEqual(result['model_input_issue'], 'truncated_question')

    def test_local_runtime_requires_question_encoding_evidence(self):
        agent = Agent({'state_tokens_dropped': 0})
        with patch.object(driver, 'get_laya_agent', return_value=agent), \
                patch.object(agent, 'predict', side_effect=AssertionError('unverified inputs must stop')):
            result = driver.decide_ego_step('Choose a landmark.', 'Page content',
                                             ['Eiffel Tower', '[stop_and_ask_human]'])
        self.assertEqual(result['action'], '[stop_and_ask_human]')
        self.assertEqual(result['model_input_issue'], 'question_encoding_unverified')

    def test_prepare_failure_or_wrong_markers_stop_without_prediction(self):
        choices = ['[1: open visible page link Eiffel Tower]', '[stop_and_ask_human]']
        agent = PreparedAgent()
        prepared, questions = agent.prepare('', {'next_action': {'instructions':
            'Pick the single best next browser action to achieve: Choose a landmark.', 'criteria': choices}})
        prepared[0]['markers'].reverse()
        for kwargs in ({'side_effect': RuntimeError('tokenizer unavailable')}, {'return_value': (prepared, questions)}):
            with self.subTest(kwargs=kwargs), patch.object(agent, 'prepare', **kwargs):
                result = driver.decide_ego_step('Choose a landmark.', 'Page content', choices, agent=agent)
                self.assertEqual(result['action'], '[stop_and_ask_human]')
                self.assertEqual(result['model_input_issue'], 'question_encoding_unverified')
                self.assertFalse(agent.predicted)

    def test_explicit_target_and_legacy_predictor_keep_their_contracts(self):
        choices = ['[1: open visible page link Eiffel Tower]', '[stop_and_ask_human]']
        agent = Agent({'state_tokens_dropped': 0})
        with patch.object(driver, 'get_laya_agent', side_effect=AssertionError('exact targets need no model')):
            result = driver.decide_ego_step('Find the Eiffel Tower.', 'Page content', choices)
        self.assertEqual(result['action'], choices[0])
        self.assertEqual(result['decision_source'], 'rule:exact_target')

        with patch.object(agent, 'prepare', create=True, side_effect=AssertionError('unrelated adapter method')):
            result = driver.decide_ego_step('Choose a landmark.', 'Page content', choices, agent=agent)
        self.assertEqual(result['action'], choices[0])

    def test_complete_question_still_checks_prediction_diagnostics(self):
        choices = ['[1: open visible page link Eiffel Tower]', '[stop_and_ask_human]']
        agent = PreparedAgent()
        result = driver.decide_ego_step('Choose a landmark.', 'Page content', choices, agent=agent)
        self.assertTrue(agent.predicted)
        self.assertEqual(result['action'], choices[0])

        agent.usage = {'state_tokens_dropped': 1}
        result = driver.decide_ego_step('Choose a landmark.', 'Page content', choices, agent=agent)
        self.assertEqual(result['action'], choices[-1])
        self.assertEqual(result['model_input_issue'], 'truncated_state')

    def test_site_router_falls_back_when_model_input_is_incomplete(self):
        for usage, reason in [({'truncated': True}, 'truncated_state'),
                              ({'options': {'site_pack': {'total': 20, 'distinct': 10}}}, 'collapsed_options')]:
            with self.subTest(usage=usage):
                result = driver.route_site_pack('Resolve the unspecified objective', agent=Agent(usage))
                self.assertEqual(result['site_pack'], 'generic-site')
                self.assertEqual(result['fallback_reason'], reason)


if __name__ == '__main__':
    unittest.main()
