"""Regression tests for the machine-local Anthropic compatibility router."""

from __future__ import annotations

import importlib.util
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROUTER_PATH = ROOT / "tools" / "model-router.py"


def _load_router():
    spec = importlib.util.spec_from_file_location("model_router_under_test", ROUTER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ROUTER = _load_router()


def _thread_named(name: str) -> threading.Thread | None:
    return next((thread for thread in threading.enumerate() if thread.name == name), None)


class _EndlessResponse:
    def __init__(self, payload: bytes) -> None:
        self.payload = payload
        self.closed = False

    def read(self, _size: int) -> bytes:
        return self.payload

    def readline(self) -> bytes:
        return self.payload

    def close(self) -> None:
        self.closed = True


class _BlockingConnection:
    def __init__(self) -> None:
        self.release = threading.Event()
        self.closed = False
        self.sock = None

    def request(self, *_args, **_kwargs) -> None:
        return None

    def getresponse(self):
        self.release.wait(5)
        if self.closed:
            raise ConnectionError("connection closed")
        return object()

    def close(self) -> None:
        self.closed = True
        self.release.set()


class ModelRouterTests(unittest.TestCase):
    def test_context_suffix_is_removed_without_changing_the_model(self) -> None:
        self.assertEqual(ROUTER._strip_context_suffix("claude-local-solstice[1m]"), "claude-local-solstice")
        self.assertEqual(ROUTER._strip_context_suffix("claude-local-solstice"), "claude-local-solstice")

    def test_local_routes_expose_the_operator_windows(self) -> None:
        expected = {
            "claude-local-qwen3.8-flash": 262_144,
            "claude-local-nemotron-bolt": 262_144,
            "claude-local-nemotron-lightning": 1_048_576,
            "claude-local-solstice": 1_048_576,
            "claude-local-bonsai": 262_144,
        }
        self.assertEqual(
            {model: ROUTER.MODELS[model]["context_length"] for model in expected},
            expected,
        )
        self.assertEqual(
            ROUTER.MODELS["claude-local-nemotron-lightning"]["max_output_tokens"],
            131_072,
        )

    def test_local_requests_disable_model_thinking_and_preserve_tools(self) -> None:
        payload = {
            "model": "claude-local-solstice",
            "messages": [{"role": "user", "content": "hello"}],
            "thinking": {"type": "enabled", "budget_tokens": 4096},
            "output_config": {"effort": "high"},
            "tools": [
                {
                    "name": "status",
                    "description": "Read status",
                    "input_schema": {"type": "object", "properties": {}},
                }
            ],
        }
        ROUTER._prepare_local_payload(payload)
        converted = ROUTER._anthropic_to_openai(payload, stream=True)

        self.assertEqual(payload["thinking"], {"type": "disabled"})
        self.assertNotIn("output_config", payload)
        self.assertEqual(converted["chat_template_kwargs"]["enable_thinking"], False)
        self.assertEqual(converted["tools"][0]["function"]["name"], "status")
        self.assertEqual(converted["stream_options"], {"include_usage": True})

    def test_tool_use_and_tool_result_round_trip(self) -> None:
        request = {
            "model": "claude-local-solstice",
            "messages": [
                {
                    "role": "assistant",
                    "content": [
                        {
                            "type": "tool_use",
                            "id": "toolu_1",
                            "name": "status",
                            "input": {"detail": True},
                        }
                    ],
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": "toolu_1",
                            "content": [{"type": "text", "text": "ready"}],
                        }
                    ],
                },
            ],
        }
        converted = ROUTER._anthropic_to_openai(request)
        self.assertEqual(converted["messages"][0]["tool_calls"][0]["id"], "toolu_1")
        self.assertEqual(converted["messages"][1]["role"], "tool")
        self.assertEqual(converted["messages"][1]["content"], "ready")

        body = ROUTER._json_bytes(
            {
                "id": "response-1",
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "id": "toolu_2",
                                    "function": {"name": "status", "arguments": '{"detail":true}'},
                                }
                            ]
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
                "usage": {"prompt_tokens": 12, "completion_tokens": 3},
            }
        )
        status, response = ROUTER._openai_to_anthropic(body, "claude-local-solstice")
        self.assertEqual(status, 200)
        self.assertEqual(response["stop_reason"], "tool_use")
        self.assertEqual(response["content"][0]["name"], "status")
        self.assertEqual(response["content"][0]["input"], {"detail": True})

    def test_byte_stream_stops_its_reader_when_the_consumer_closes(self) -> None:
        handler = object.__new__(ROUTER.RouterHandler)
        handler._client_disconnected = lambda: False
        response = _EndlessResponse(b"x" * 1024)

        stream = handler._iter_upstream(response)
        self.assertEqual(next(stream), b"x" * 1024)
        stream.close()

        reader = _thread_named("model-router-upstream")
        if reader is not None:
            reader.join(timeout=2)
        self.assertFalse(reader and reader.is_alive())
        self.assertTrue(response.closed)

    def test_line_stream_stops_its_reader_when_the_consumer_closes(self) -> None:
        handler = object.__new__(ROUTER.RouterHandler)
        handler._client_disconnected = lambda: False
        response = _EndlessResponse(b"data: {}\n")

        stream = handler._iter_upstream_lines(response)
        self.assertEqual(next(stream), b"data: {}\n")
        stream.close()

        reader = _thread_named("model-router-upstream-lines")
        if reader is not None:
            reader.join(timeout=2)
        self.assertFalse(reader and reader.is_alive())
        self.assertTrue(response.closed)

    def test_header_wait_stops_its_reader_when_the_client_disconnects(self) -> None:
        handler = object.__new__(ROUTER.RouterHandler)
        handler._client_disconnected = lambda: True
        connection = _BlockingConnection()

        with self.assertRaises(ConnectionResetError):
            handler._open_http_response(connection, "/v1/messages", b"{}", {})

        reader = _thread_named("model-router-upstream-open")
        if reader is not None:
            reader.join(timeout=2)
        self.assertFalse(reader and reader.is_alive())
        self.assertTrue(connection.closed)


if __name__ == "__main__":
    unittest.main()
