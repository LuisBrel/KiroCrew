import asyncio
import json
from types import SimpleNamespace
from unittest.mock import patch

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


def test_source_is_current_published_course_only():
    published = {"state": "ready", "course_id": "statistics", "source": "published",
                 "section": {"id": "s-1-3", "title": "Conditional probability"},
                 "html": "<h2>Use the conditioned population.</h2>"}
    with patch("backend.render_bridge.study_section", return_value=published) as read:
        assert local_tutor.current_section("python", {"section": "s-1-3"}) is None
        assert local_tutor.current_section("statistics", {"section": "foreign"}) is None
        source = local_tutor.current_section("statistics", {"section": "s-1-3"})
        read.assert_called_with("statistics", "s-1-3")
    assert source["source"] == "published" and "conditioned population" in source["text"]


def test_only_visible_same_conversation_history_is_forwarded():
    rows = [{"role": "user", "content": "Earlier question"},
            {"role": "tool", "content": "Internal tool data"},
            {"role": "assistant", "content": "Earlier answer"}]
    request = local_tutor.dialogue(rows, "Current question", None)
    assert [row["role"] for row in request] == ["system", "user", "assistant", "user"]
    assert request[-1]["content"] == "Current question"
    assert all("Internal tool data" not in row["content"] for row in request)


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
