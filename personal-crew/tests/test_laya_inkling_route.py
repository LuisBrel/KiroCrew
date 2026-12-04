from __future__ import annotations

import io
import json
import sys
import urllib.error
from pathlib import Path
from unittest import mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/personal-crew/scripts'))
import laya_vision as vision


def _missing(message='unknown local model', model=None):
    body = json.dumps({'error': {'message': message, 'model': model or vision.MODEL}}).encode()
    return urllib.error.HTTPError(vision.URL, 404, 'Not Found', {}, io.BytesIO(body))


def test_fallback_only_for_exact_unknown_inkling_response():
    response = mock.MagicMock()
    seen = []
    def open_url(request, timeout):
        seen.append(request.full_url)
        if len(seen) == 1:
            raise _missing()
        return response
    with mock.patch.object(vision.urllib.request, 'urlopen', side_effect=open_url), \
         mock.patch.object(vision, '_read_json_bounded', return_value={'model': vision.MODEL, 'choices': []}):
        assert vision._request_model({'model': vision.MODEL})['model'] == vision.MODEL
    assert seen == [vision.URL, vision.DIRECT_INKLING_URL]


@pytest.mark.parametrize('error,payload', [(_missing('not found'), {'model': vision.MODEL}),
                                           (_missing(model='other'), {'model': vision.MODEL}),
                                           (_missing(), {'model': 'other'})])
def test_unrelated_404_does_not_trigger_fallback(error, payload):
    with mock.patch.object(vision.urllib.request, 'urlopen', side_effect=error) as open_url:
        with pytest.raises(urllib.error.HTTPError):
            vision._request_model(payload)
    assert open_url.call_count == 1


def test_direct_model_identity_must_match():
    response = mock.MagicMock()
    with mock.patch.object(vision.urllib.request, 'urlopen', side_effect=[_missing(), response]), \
         mock.patch.object(vision, '_read_json_bounded', return_value={'model': 'other'}):
        with pytest.raises(ValueError, match='identity mismatch'):
            vision._request_model({'model': vision.MODEL})


def test_reasoning_only_truncation_reserves_space_for_a_visible_answer():
    payload = {'model': vision.MODEL, 'max_tokens': 2048}
    replies = [{'choices': [{'message': {'content': ''}, 'finish_reason': 'length'}]},
               {'choices': [{'message': {'content': 'answer'}, 'finish_reason': 'stop'}]}]
    with mock.patch.object(vision, '_request_model', side_effect=replies) as request:
        assert vision._completion_content(payload) == 'answer'
    assert request.call_args_list[0].args[0] == payload
    assert request.call_args_list[1].args[0]['thinking_budget'] == 512
    assert request.call_args_list[1].args[0]['max_tokens'] == 4096
    assert 'thinking_budget' not in payload


def test_visible_truncation_keeps_original_reasoning_policy():
    replies = [{'choices': [{'message': {'content': 'partial'}, 'finish_reason': 'length'}]},
               {'choices': [{'message': {'content': 'complete'}, 'finish_reason': 'stop'}]}]
    with mock.patch.object(vision, '_request_model', side_effect=replies) as request:
        assert vision._completion_content({'model': vision.MODEL}) == 'complete'
    assert 'thinking_budget' not in request.call_args_list[1].args[0]


def test_advisory_accepts_only_a_bounded_exact_local_choice():
    response = mock.MagicMock()
    valid = {'model': vision.MODEL, 'choices': [{'finish_reason': 'stop', 'message': {'content': '{"choice": 2}'}}]}
    invalid = [
        {'model': 'different', 'choices': valid['choices']},
        {'model': vision.MODEL, 'choices': [{'finish_reason': 'length', 'message': {'content': '{"choice": 2}'}}]},
        {'model': vision.MODEL, 'choices': [{'finish_reason': 'stop', 'message': {'content': '{"choice": true}'}}]},
        {'model': vision.MODEL, 'choices': [{'finish_reason': 'stop', 'message': {'content': '{"choice": 3}'}}]},
        {'model': vision.MODEL, 'choices': [{'finish_reason': 'stop', 'message': {'content': '{"choice": 1, "choice": 2}'}}]},
        {'model': vision.MODEL, 'choices': [{'finish_reason': 'stop', 'message': {'content': '{"choice": 1, "url": "https://bad.example"}'}}]},
    ]
    with mock.patch.object(vision.urllib.request, 'urlopen', return_value=response) as opened, \
         mock.patch.object(vision, '_read_json_bounded', return_value=valid):
        assert vision.suggest_read_option('Find a paper', ['First', 'Second']) == 2
        assert opened.call_args.kwargs['timeout'] == vision.ADVISORY_TIMEOUT_SECONDS
        assert opened.call_args.args[0].full_url == vision.URL
    for envelope in invalid:
        with mock.patch.object(vision.urllib.request, 'urlopen', return_value=response), \
             mock.patch.object(vision, '_read_json_bounded', return_value=envelope):
            assert vision.suggest_read_option('Find a paper', ['First', 'Second']) is None
    with mock.patch.object(vision.urllib.request, 'urlopen', side_effect=TimeoutError):
        assert vision.suggest_read_option('Find a paper', ['First', 'Second']) is None
