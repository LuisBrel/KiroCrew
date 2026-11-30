import asyncio
import hashlib
import json
from types import SimpleNamespace

import pytest

from backend import local_tutor


INKLING = "inkling-2-mini-oq4e-mtp"


def test_only_opted_in_local_ids_are_accepted():
    assert local_tutor.choices({}) == []
    assert len(local_tutor.choices({"local_tutor_models": True})) == 2
    assert local_tutor.require_model({"local_tutor_models": True}, f"localmlx/{INKLING}") == INKLING
    for config, key in [({}, f"localmlx/{INKLING}"), ({"local_tutor_models": True}, "localmlx/other")]:
        with pytest.raises(local_tutor.LocalTutorError):
            local_tutor.require_model(config, key)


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


def test_local_activities_and_the_terminal_stream_window_remain_bounded():
    brief = {"available_tools": {"course_tool_granted": True, "allowlisted_actions": [
        "start_quiz", "review_flashcards", "start_mock_exam", "open_worksheet", "copy_gemini_prompt"]}}
    scoped = local_tutor.restrict_activities(brief)["available_tools"]
    assert scoped == {"course_tool_granted": False,
                      "allowlisted_actions": ["review_flashcards", "start_mock_exam", "start_quiz"]}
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
