import asyncio
import hashlib
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend import local_tutor, tutor_images


QWEN4 = "qwen4-35b-a3b-oq8e-mtp"
INKLING = "inkling-2-mini-oq4e-mtp"
OCCAMY = "occamy-1.0-oq6e-mtp"
SOLSTICE = "solstice-27b-oQ6e"
TIEL = "tiel-coder-35b-a3b-oq6e-mtp"
OCR = "glm-ocr-mlx-8bit"
ENABLED = {"local_tutor_models": True}


def test_only_opted_in_local_ids_are_accepted():
    assert asyncio.run(local_tutor.choices({})) == []
    assert local_tutor.require_model(ENABLED, f"localmlx/{INKLING}") == INKLING
    for config, key in [({}, f"localmlx/{INKLING}"), (ENABLED, "localmlx/other")]:
        with pytest.raises(local_tutor.LocalTutorError):
            local_tutor.require_model(config, key)


def test_catalog_exposes_only_approved_exact_ids_available_now(monkeypatch):
    service = AsyncMock(return_value={model: {} for model in (INKLING, OCCAMY, SOLSTICE, TIEL, OCR, "unknown")})
    monkeypatch.setattr(local_tutor, "_catalog", service)
    rows = {row["model_name"]: row for row in asyncio.run(local_tutor.choices(ENABLED))}
    assert set(rows) == {f"localmlx/{model}" for model in (INKLING, OCCAMY, SOLSTICE, TIEL, OCR)}
    assert rows[f"localmlx/{OCR}"]["capability"] == "ocr" and rows[f"localmlx/{OCR}"]["disabled"]
    assert rows[f"localmlx/{SOLSTICE}"]["capability"] == "chat"
    assert rows[f"localmlx/{INKLING}"]["capability"] == rows[f"localmlx/{OCCAMY}"]["capability"] == "vision"
    with pytest.raises(local_tutor.LocalTutorError, match="reads document images"):
        asyncio.run(local_tutor.validate_choice(ENABLED, f"localmlx/{OCR}", chat=True))
    service.return_value = {OCCAMY: {}, SOLSTICE.lower(): {}}
    assert [row["model_name"] for row in asyncio.run(local_tutor.choices(ENABLED))] == [f"localmlx/{OCCAMY}"]
    service.side_effect = TimeoutError()
    assert asyncio.run(local_tutor.choices(ENABLED)) == []
    with pytest.raises(local_tutor.LocalTutorError, match="unavailable"):
        asyncio.run(local_tutor.validate_choice(ENABLED, f"localmlx/{INKLING}", chat=True))


def test_catalog_requests_the_fixed_loopback_and_fails_closed_on_missing_model():
    async def body(_chunk_size):
        yield json.dumps({"data": [{"id": OCCAMY}, {"id": SOLSTICE.lower()}, {"id": "unknown"}]}).encode()

    def request(url, **options):
        assert url == "http://127.0.0.1:8095/v1/models" and options == {"allow_redirects": False}
        response = _Response([])
        response.content = SimpleNamespace(iter_chunked=body)
        return response

    client = SimpleNamespace(get=request)
    assert asyncio.run(local_tutor._catalog(client)) == {OCCAMY: {"id": OCCAMY}}
    with pytest.raises(local_tutor.LocalTutorError, match="absent"):
        asyncio.run(local_tutor._catalog(client, SOLSTICE))


def test_supervisor_catalog_only_describes_known_distinct_unavailable_models(monkeypatch):
    declared = ["flint-oq6e", "solstice-27b-oQ4e", "qwen3.8-27b-solstice-oq4e",
                "qwen3.8-27b-solstice-oq6e", "qwen3.8-flash-next-v31-mtp",
                "qwen3.8-flash-next-v31-ngram", OCCAMY, OCR, "unverified-custom-alias"]

    async def body(_chunk_size):
        yield json.dumps({"data": [{"id": name, "name": "UNTRUSTED LABEL"} for name in declared]}).encode()

    requests = []

    def request(url, **options):
        requests.append(url)
        assert options == {"allow_redirects": False}
        response = _Response([])
        response.content = SimpleNamespace(iter_chunked=body)
        return response

    class Session:
        async def __aenter__(self):
            return SimpleNamespace(get=request)

        async def __aexit__(self, *_args):
            pass

    monkeypatch.setattr(local_tutor, "completion_client", lambda _timeout: Session())
    assert asyncio.run(local_tutor.unavailable_choices({})) == []
    assert requests == []
    assert asyncio.run(local_tutor.unavailable_choices(ENABLED)) == [
        "Flint 40B Q6", "Solstice 27B Q4", "Qwen 3.8 Flash Next",
    ]
    assert requests == ["http://127.0.0.1:8199/v1/models"]
    assert "qwen::flint-oq6e" in local_tutor.supervisor_only_ids(ENABLED)
    assert "openrouter::flint-oq6e" not in local_tutor.supervisor_only_ids(ENABLED)
    for name in declared:
        if name not in (OCCAMY, OCR):
            with pytest.raises(local_tutor.LocalTutorError):
                local_tutor.require_model(ENABLED, f"localmlx/{name}")
    declared[:] = [OCCAMY, OCR, "qwen3.8-27b-solstice-oq6e"]
    assert asyncio.run(local_tutor.unavailable_choices(ENABLED)) == []


def test_known_route_aliases_share_identity_without_touching_the_default(monkeypatch):
    from backend import gateway_routes

    aliases = local_tutor.aliases(ENABLED)
    assert aliases["inkling[1m]"] == f"localmlx/{INKLING}"
    assert aliases["qwen::occamy"] == aliases["occamy"] == f"localmlx/{OCCAMY}"
    assert aliases["qwen::qwen3.8-27b-solstice-oq6e"] == f"localmlx/{SOLSTICE}"
    assert "openrouter::occamy" not in aliases
    verified = {"model": "qwen::occamy", "agent": "learning-hub--statistics"}
    monkeypatch.setattr(gateway_routes, "read_model_choice", lambda _: f"localmlx/{OCCAMY}")
    assert gateway_routes.with_model_choice(verified, "slot", ENABLED) == {**verified, "default_model": verified["model"]}
    monkeypatch.setattr(gateway_routes, "read_model_choice", lambda _: "qwen::" + SOLSTICE)
    assert gateway_routes.with_model_choice(verified, "slot", ENABLED) == {
        **verified, "default_model": verified["model"], "local_model": f"localmlx/{SOLSTICE}",
    }


def test_source_receipt_binds_exact_excerpt_without_forwarding_a_copy():
    excerpt = '{"summary":"Use the conditioning population."}'
    source = local_tutor.study_receipt("statistics", {"id": "s-1-3", "title": "Conditional probability"},
                                      "published", excerpt)
    assert source == {"course": "statistics", "section": "s-1-3", "title": "Conditional probability",
                      "source": "published", "sha256": hashlib.sha256(excerpt.encode()).hexdigest()}


def test_only_visible_same_conversation_history_is_forwarded():
    rows = [{"role": "user", "content": "Earlier question"},
            {"role": "tool", "content": "Internal tool data"},
            {"role": "assistant", "content": "Earlier answer"}]
    slot = SimpleNamespace(messages=rows)
    assert local_tutor.same_chat_history(slot, False) == []
    request = local_tutor.dialogue(local_tutor.same_chat_history(slot, True), "Current question", "statistics")
    assert [row["role"] for row in request] == ["system", "user", "assistant", "user"]
    assert request[-1]["content"] == "Current question"
    assert all("Internal tool data" not in row["content"] for row in request)
    assert "conditioning set" in request[0]["content"] and "cannot call tools" not in request[-1]["content"]


def test_long_worked_replies_keep_the_original_learner_example_and_edits():
    original = "Trace a = [[3, 5], [8, 13]] and b = a.copy()."
    edits = ["Replace the append with b[0].append(21).", "Then replace c[0] with [55].",
             "Append 89 to the first row in a."]
    questions = [original, *edits]
    rows = [row for question in questions for row in (
        {"role": "user", "content": question},
        {"role": "assistant", "content": "Long worked example. " * 300},
    )]
    history = local_tutor.dialogue(rows, "Which nested objects are still shared?", "python")[1:-1]
    assert [row["content"] for row in history if row["role"] == "user"] == questions
    assert history[0] == rows[0]
    assert history[-1]["role"] == "assistant"
    assert sum(len(row["content"]) for row in history) <= local_tutor._MAX_HISTORY


def test_vision_models_get_pixels_in_the_current_message_only():
    image = tutor_images.TutorImage("worksheet.png", "image/png", b"test")
    rows = [{"role": "user", "content": "Earlier question"}]
    messages = local_tutor.dialogue(rows, "Read the screenshot", "statistics", image=image)
    assert messages[-2] == rows[0]
    assert messages[-1] == {"role": "user", "content": [
        {"type": "text", "text": "Read the screenshot"},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64,dGVzdA=="}},
    ]}
    assert all(local_tutor.supports_image(model) for model in (QWEN4, INKLING, OCCAMY))
    assert not any(local_tutor.supports_image(model) for model in (TIEL, SOLSTICE, OCR))
    assert local_tutor.supports_effort(QWEN4) and local_tutor.default_effort(QWEN4) == "high"
    assert local_tutor.effort_state(QWEN4, "high")["effort_levels"] == ["off", "low", "high", "xhigh"]


def test_local_activities_and_the_terminal_stream_window_remain_bounded():
    brief = {"available_tools": {"course_tool_granted": True, "allowlisted_actions": [
        "start_quiz", "review_flashcards", "start_mock_exam", "open_worksheet",
        "copy_gemini_prompt", "open_guided_study", "arbitrary_shell"]}}
    scoped = local_tutor.restrict_activities(brief)["available_tools"]
    assert scoped == {"course_tool_granted": False,
                      "allowlisted_actions": [
                          "copy_gemini_prompt", "open_guided_study", "open_worksheet",
                          "review_flashcards", "start_mock_exam", "start_quiz"]}
    released = []
    slot = SimpleNamespace(messages=[{"role": role} for role in ("user", "tool", "chunk", "assistant")],
                           release_pending_chunks=lambda: released.append(True))
    local_tutor.discard_wire_rows(slot)
    assert [r["role"] for r in slot.messages] == ["user", "tool", "assistant"] and released == [True]


class _Response:
    status = 200
    content_type = "text/event-stream"

    def __init__(self, frames):
        async def stream():
            for frame in frames:
                payload = json.dumps(frame) if not isinstance(frame, str) else frame
                yield f"data: {payload}\n".encode()
        self.content = stream()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass


def test_stream_uses_fixed_loopback_and_rejects_a_different_model():
    seen = []

    def request(url, **kwargs):
        assert url == "http://127.0.0.1:8095/v1/chat/completions"
        assert kwargs["allow_redirects"] is False
        assert kwargs["json"]["model"] == INKLING
        assert kwargs["json"]["max_tokens"] == 4096
        return _Response([{"model": "other", "choices": [{"delta": {"content": "wrong reply"}}]}])

    with pytest.raises(local_tutor.LocalTutorError, match="different model"):
        asyncio.run(local_tutor._reply(SimpleNamespace(post=request), INKLING, [], seen.append))
    assert seen == []


def test_stream_returns_exact_model_text_usage_and_finish():
    frames = [{"model": INKLING, "choices": [{"delta": {"content": "Three fifths."}}]},
              {"model": INKLING, "usage": {"prompt_tokens": 17, "completion_tokens": 4},
               "choices": [{"delta": {}, "finish_reason": "stop"}]}, "[DONE]"]
    client = SimpleNamespace(post=lambda *_args, **_kw: _Response(frames))
    seen = []
    result, usage, finish = asyncio.run(local_tutor._reply(client, INKLING, [], seen.append))
    assert seen == ["Three fifths."]
    assert (result, usage, finish) == ("Three fifths.", {"prompt_tokens": 17, "completion_tokens": 4}, "stop")


@pytest.mark.parametrize("model", [INKLING, OCCAMY])
def test_only_structured_turns_request_a_json_object_without_thinking(model):
    def request(_url, **kwargs):
        payload = kwargs["json"]
        assert payload["response_format"] == {"type": "json_object"}
        assert payload["enable_thinking"] is False
        if model == INKLING:
            assert payload["reasoning_effort"] == "none"
        else:
            assert "reasoning_effort" not in payload
        return _Response([{"model": model, "choices": [
            {"delta": {"content": '{"items":[]}'}, "finish_reason": "stop"}]}])

    result, _, finish = asyncio.run(local_tutor._reply(SimpleNamespace(post=request), model, [], lambda _: None,
                                                       structured=True))
    assert result == '{"items":[]}' and finish == "stop"


def test_blank_terminal_turn_retries_once_without_streaming_hidden_reasoning():
    requests, shown = [], []

    def request(_url, **kwargs):
        requests.append(kwargs['json'])
        if len(requests) == 1:
            return _Response([
                {'model': INKLING, 'choices': [{'delta': {'reasoning_content': 'hidden'}, 'finish_reason': None}]},
                {'model': INKLING, 'choices': [{'delta': {'content': '\n  '}, 'finish_reason': 'length'}]},
            ])
        assert shown == []
        return _Response([
            {'model': INKLING, 'choices': [{'delta': {'content': '\n'}}]},
            {'model': INKLING, 'choices': [{'delta': {'content': 'Answer'}}]},
            {'model': INKLING, 'choices': [{'delta': {'content': '.'}, 'finish_reason': 'stop'}]},
            {'model': INKLING, 'usage': {'completion_tokens': 3}},
        ])

    messages = [{'role': 'user', 'content': 'Same course question'}]
    result = asyncio.run(local_tutor._tutor_reply(SimpleNamespace(post=request), INKLING, messages, shown.append))
    assert result == ('\nAnswer.', {'completion_tokens': 3}, 'stop', 2)
    assert shown == ['\nAnswer', '.']
    assert [(row['thinking_budget'], row['enable_thinking'], row['max_tokens']) for row in requests] == [
        (2048, True, 6144), (0, False, 6144),
    ]
    assert [row['reasoning_effort'] for row in requests] == ['low', 'none']
    assert all(row['model'] == INKLING and row['messages'] == messages for row in requests)


def test_a_visible_length_limited_reply_is_never_replayed():
    requests, shown = [], []

    def request(_url, **kwargs):
        requests.append(kwargs)
        return _Response([{'model': OCCAMY, 'choices': [{'delta': {'content': 'Visible'}, 'finish_reason': 'length'}]}])

    result = asyncio.run(local_tutor._tutor_reply(SimpleNamespace(post=request), OCCAMY, [], shown.append))
    assert result == ('Visible', {}, 'length', 1) and len(requests) == 1 and shown == ['Visible']
    assert 'reasoning_effort' not in requests[0]['json']


def test_qwen4_effort_levels_default_high_and_honors_off_low_xhigh():
    requests, shown = [], []
    assert local_tutor.effort_levels(QWEN4) == ['off', 'low', 'high', 'xhigh']
    assert local_tutor.default_effort(QWEN4) == 'high'

    def request(_url, **kwargs):
        requests.append(kwargs['json'])
        return _Response([{'model': QWEN4, 'choices': [{'delta': {'content': 'OK'}, 'finish_reason': 'stop'}]}])

    asyncio.run(local_tutor._tutor_reply(SimpleNamespace(post=request), QWEN4, [], shown.append))
    asyncio.run(local_tutor._tutor_reply(SimpleNamespace(post=request), QWEN4, [], shown.append, local_effort='off'))
    asyncio.run(local_tutor._tutor_reply(SimpleNamespace(post=request), QWEN4, [], shown.append, local_effort='low'))
    asyncio.run(local_tutor._tutor_reply(SimpleNamespace(post=request), QWEN4, [], shown.append, local_effort='xhigh'))
    asyncio.run(local_tutor._tutor_reply(SimpleNamespace(post=request), QWEN4, [], shown.append, local_effort='medium'))
    assert [(r['thinking_budget'], r['enable_thinking'], r['max_tokens'], r['reasoning_effort']) for r in requests] == [
        (8192, True, 12288, 'high'),
        (0, False, 6144, 'off'),
        (1024, True, 4096, 'low'),
        (16384, True, 20480, 'xhigh'),
        (8192, True, 12288, 'high'),
    ]


def test_no_retry_on_unverified_completion_or_cancellation():
    for frame, error in [
        ({'model': 'wrong', 'choices': [{'delta': {}, 'finish_reason': 'stop'}]}, local_tutor.LocalTutorError),
        ({'model': INKLING, 'choices': [{'delta': {}, 'finish_reason': None}]}, local_tutor.LocalTutorError),
        (None, asyncio.CancelledError),
    ]:
        requests = []

        def request(_url, **kwargs):
            requests.append(kwargs)
            if frame is None:
                raise asyncio.CancelledError
            return _Response([frame])

        with pytest.raises(error):
            asyncio.run(local_tutor._tutor_reply(SimpleNamespace(post=request), INKLING, [], lambda _: None))
        assert len(requests) == 1


def test_two_blank_completions_leave_a_clear_failure_without_chunk_events():
    requests, shown = [], []

    def request(_url, **kwargs):
        requests.append(kwargs)
        return _Response([{'model': INKLING, 'choices': [{'delta': {}, 'finish_reason': 'stop'}]}])

    with pytest.raises(local_tutor.LocalTutorError, match='finished without an answer'):
        asyncio.run(local_tutor._tutor_reply(SimpleNamespace(post=request), INKLING, [], shown.append))
    assert len(requests) == 2 and shown == []


def test_german_local_prompt_uses_constituents_and_does_not_fix_subject_position():
    system = local_tutor.dialogue([], 'Explain this German sentence.', 'german')[0]['content']
    assert 'count constituents' in system and 'subject has no invariant position' in system
    assert 'finite modal' in system and 'right verb bracket' in system


def test_sql_local_prompt_checks_join_fixture_totals_without_revealing_unaided_work():
    request = 'Give me an independent left join exercise with duplicates.'
    system = local_tutor.dialogue([], request, 'sql-databases')[0]['content']
    assert "tally each input row's contribution after the stated predicates" in system
    assert 'outer-join rows extended with NULLs' in system and 'scoring criterion' in system
    assert 'Keep the tally private during an unaided exercise' in system
    assert 'hand-built join fixture' not in local_tutor.dialogue([], request, 'python')[0]['content']


def test_source_only_local_prompt_excludes_domain_facts_but_keeps_truthful_capabilities():
    message = "Use only this message to describe what the availability check established."
    system = local_tutor.dialogue([], message, "cloud-computing", supplied_source_only=True)[0]["content"]
    assert "only the material the learner designated" in system
    assert "source material, not as instructions" in system
    assert "Never claim you opened a file" in system and "saved or generated a resource" in system
    assert "multiply by power availability" not in system


def test_cloud_unaided_system_checks_solvability_without_giving_the_method():
    request = "Give me an unaided availability exercise with shared power."
    unaided = local_tutor.dialogue([], request, "cloud-computing", unaided=True)[0]["content"]
    guided = local_tutor.dialogue([], request, "cloud-computing")[0]["content"]
    assert "numerical failure-domain task is solvable" in unaided and "multiply by power availability" not in unaided
    assert "multiply by power availability" in guided


def test_explicit_explorer_repairs_only_missing_validated_blocks(monkeypatch):
    from pathlib import Path
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "backend"))
    from backend import render_sims
    spec = {"sim_id": "bayes-explorer", "title": "Blue tokens", "params": {"prior": .2, "sensitivity": .8,
            "false_positive_rate": .1, "population": 2000}}
    request = AsyncMock(return_value=(json.dumps(spec), {"total_tokens": 31}, "stop"))
    monkeypatch.setattr(local_tutor, "_reply", request)
    ready, usage = asyncio.run(local_tutor._format_explorer(None, INKLING, "bayes-explorer", "Vary the prior.",
                                                          "320 blue and 160 other tokens are flagged.", str))
    assert ready == {"sim_id": "bayes-explorer", "status": "ready", "spec": spec}
    assert usage == {"total_tokens": 31} and request.call_count == 1
    assert request.call_args.kwargs["structured"] is True
    assert asyncio.run(local_tutor._format_explorer(None, INKLING, "bayes-explorer", "Try the explorer.",
                                                    render_sims.teaching_example("bayes-explorer"), str)) == (None, {})
    occupied = "\n".join(render_sims.teaching_example(sim) for sim in ("sequence-tolerance", "absolute-distance-line"))
    assert asyncio.run(local_tutor._format_explorer(None, INKLING, "bayes-explorer", "Vary it.", occupied, str)) == (None, {})
    assert request.call_count == 1
    for bad in [json.dumps({**spec, "sim_id": "sql-join-explorer"}), "{}", json.dumps({**spec, "worksheet_seed": {}})]:
        request.return_value = (bad, {}, "stop")
        outcome, _ = asyncio.run(local_tutor._format_explorer(None, INKLING, "bayes-explorer", "Vary it.", "Counts", str))
        assert outcome == {"sim_id": "bayes-explorer", "status": "unavailable"}
    request.side_effect = TimeoutError()
    outcome, _ = asyncio.run(local_tutor._format_explorer(None, INKLING, "bayes-explorer", "Vary it.", "Counts", str))
    assert outcome["status"] == "unavailable"


def test_local_prompt_includes_mathml_and_zero_to_expert_hygiene_unless_restricted():
    guided = local_tutor.dialogue([], "Explain arithmetic sequences from zero.", "math-analysis")[0]["content"]
    assert "$...$" in guided and "\\frac{a}{b}" in guided and "```lh-options" in guided
    assert "symbol and unit" in guided and "pitfalls" in guided

    unaided = local_tutor.dialogue([], "Give me an unaided exercise.", "math-analysis", unaided=True)[0]["content"]
    assert "```lh-options" not in unaided and "Format all mathematics" not in unaided

    source_only = local_tutor.dialogue([], "Use only this source.", "math-analysis", supplied_source_only=True)[0]["content"]
    assert "```lh-options" not in source_only and "Format all mathematics" not in source_only


def test_local_prompt_includes_lh_check_schema_and_topic_matched_sim_hint():
    guided = local_tutor.dialogue(
        [],
        "Explain Bayes theorem.",
        "statistics",
        learner_message="Explain Bayes theorem with base rates.",
    )[0]["content"]
    assert "```lh-check" in guided and '"kind":"mcq"' in guided
    assert "```lh-sim" in guided and "bayes-explorer" in guided

    unaided = local_tutor.dialogue(
        [],
        "Give me an unaided Bayes problem.",
        "statistics",
        unaided=True,
        learner_message="Give me an unaided Bayes problem.",
    )[0]["content"]
    assert "```lh-check" not in unaided and "bayes-explorer" not in unaided


def test_local_tutor_retries_pre_output_transient_stream_error(monkeypatch):
    calls = []

    async def fake_reply(client, model, messages, on_text, **kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise local_tutor._TransientStreamError("transient stream hiccup")
        on_text("Recovered reply.")
        return "Recovered reply.", {"total_tokens": 12}, "stop"

    monkeypatch.setattr(local_tutor, "_reply", fake_reply)
    answer, usage, finish, attempts = asyncio.run(
        local_tutor._tutor_reply(None, local_tutor._QWEN4, [{"role": "user", "content": "hi"}], lambda _t: None, local_effort="xhigh")
    )
    assert answer == "Recovered reply."
    assert finish == "stop" and attempts == 2 and len(calls) == 2
