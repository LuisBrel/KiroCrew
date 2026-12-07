"""Regression tests for the machine-local Anthropic compatibility router."""

from __future__ import annotations

import importlib.util
import contextlib
import http.client
import http.server
import json
import os
import socket
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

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


def _resident(*models: tuple[str, int]) -> dict[str, list[dict[str, object]]]:
    return {
        model: [{"id": model, "context_length": context_length}]
        for model, context_length in models
    }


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


class _JsonResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = ROUTER._json_bytes(payload)

    def __enter__(self):
        return self

    def __exit__(self, *_args) -> None:
        return None

    def read(self, _size: int) -> bytes:
        return self.payload


class ModelRouterTests(unittest.TestCase):
    def test_context_suffix_is_removed_without_changing_the_model(self) -> None:
        self.assertEqual(ROUTER._strip_context_suffix("claude-local-solstice[1m]"), "claude-local-solstice")
        self.assertEqual(ROUTER._strip_context_suffix("claude-local-solstice"), "claude-local-solstice")

    def test_local_routes_expose_the_operator_windows(self) -> None:
        expected = {
            "glm-ocr": 131_072,
            "solstice": 250_000,
            "occamy": 262_144,
            "inkling[1m]": 1_048_576,
            "tiel": 262_144,
        }
        self.assertEqual(
            {model: ROUTER.MODELS[model]["context_length"] for model in expected},
            expected,
        )
        self.assertEqual(
            ROUTER.MODELS["inkling[1m]"]["max_output_tokens"],
            65_536,
        )

    def test_occamy_route_targets_the_exact_mlx_checkpoint(self) -> None:
        model = ROUTER.MODELS["occamy"]
        self.assertEqual(model["provider"], "local")
        self.assertEqual(model["target"], "occamy-1.0-oq6e-mtp")
        self.assertEqual(model["reasoning"], {"kind": "toggle"})
        self.assertEqual(model["max_output_tokens"], 65_536)
        self.assertTrue(model["preserve_thinking"])

    def test_inkling_aliases_resolve_to_the_local_route(self) -> None:
        canonical = ROUTER.MODELS["inkling[1m]"]
        self.assertEqual(canonical["provider"], "local")
        self.assertEqual(canonical["target"], "inkling-2-mini-oq4e-mtp")
        self.assertTrue(canonical["preserve_thinking"])
        for alias in ("inkling", "claude-local-inkling", "claude-local-inkling[1m]"):
            with self.subTest(alias=alias):
                self.assertEqual(ROUTER.MODELS[alias]["target"], canonical["target"])
                self.assertFalse(ROUTER.MODELS[alias]["advertise"])

    def test_occamy_preserves_native_thinking_in_follow_up_turns(self) -> None:
        payload = {
            "model": "occamy",
            "messages": [{"role": "user", "content": "hello"}],
        }
        ROUTER._prepare_local_payload(
            payload,
            ROUTER.MODELS["occamy"],
        )
        converted = ROUTER._anthropic_to_openai(payload)
        self.assertTrue(converted["chat_template_kwargs"]["enable_thinking"])
        self.assertTrue(converted["chat_template_kwargs"]["preserve_thinking"])
        self.assertEqual(converted["thinking_budget"], 2_048)

    def test_cancel_token_releases_only_its_own_in_flight_requests(self) -> None:
        with (
            ROUTER._local_cancel_lease("session-a") as first,
            ROUTER._local_cancel_lease("session-a") as second,
            ROUTER._local_cancel_lease("session-b") as other,
        ):
            self.assertEqual(ROUTER._cancel_local_requests("session-a"), 2)
            self.assertTrue(first.is_set())
            self.assertTrue(second.is_set())
            self.assertFalse(other.is_set())
        self.assertEqual(ROUTER._LOCAL_CANCEL_REQUESTS, {})

    def test_retired_flash_next_route_is_not_advertised(self) -> None:
        self.assertNotIn("claude-qwen3.8-flash-next-local", ROUTER.MODELS)

    def test_flash_next_uses_system_first_openai_translation(self) -> None:
        payload = {
            "model": "claude-qwen3.8-flash-next-local",
            "system": "System stays first.",
            "messages": [
                {
                    "role": "user",
                    "content": "Return the status.",
                },
                {
                    "role": "assistant",
                    "content": [
                        {
                            "type": "tool_use",
                            "id": "toolu_1",
                            "name": "status",
                            "input": {},
                        }
                    ],
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": "toolu_1",
                            "content": [{"type": "text", "text": "ok"}],
                        }
                    ],
                },
                {
                    "role": "system",
                    "content": [{"type": "text", "text": "Late system context."}],
                },
            ],
        }
        converted = ROUTER._anthropic_to_openai(payload, stream=True)
        self.assertEqual(
            converted["messages"][0],
            {"role": "system", "content": "System stays first.\n\nLate system context."},
        )
        self.assertNotIn("system", [message["role"] for message in converted["messages"][1:]])

    def test_flash_next_releases_idle_local_models_before_loading(self) -> None:
        responses = [
            _JsonResponse(
                {
                    "ok": True,
                    "models": {
                        "nemotron-3.5-bolt-74b-a9b": {
                            "state": "up",
                            "active_requests": 0,
                        }
                    },
                }
            ),
            _JsonResponse({"ok": True, "stopped": ["nemotron-3.5-bolt-74b-a9b"]}),
        ]
        with mock.patch.object(ROUTER, "urlopen", side_effect=responses) as opened:
            ROUTER._release_local_models_for_lmstudio()

        self.assertEqual(opened.call_count, 2)
        stop_request = opened.call_args_list[1].args[0]
        self.assertEqual(stop_request.full_url, ROUTER.LOCAL_MODELS_STOP)
        self.assertEqual(stop_request.data, b'{"model":"all"}')

    def test_flash_next_waits_for_active_local_requests_then_releases_them(self) -> None:
        responses = [
            _JsonResponse(
                {
                    "ok": True,
                    "models": {
                        "nemotron-3.5-bolt-74b-a9b": {
                            "state": "up",
                            "active_requests": 2,
                        }
                    },
                }
            ),
            _JsonResponse({"ok": True, "models": {}, "capacity": {"active_requests": 0}}),
            _JsonResponse({"ok": True, "stopped": ["nemotron-3.5-bolt-74b-a9b"]}),
        ]
        with (
            mock.patch.object(ROUTER, "urlopen", side_effect=responses) as opened,
            mock.patch.object(ROUTER.time, "sleep"),
        ):
            ROUTER._release_local_models_for_lmstudio(timeout_seconds=2)

        self.assertEqual(opened.call_count, 3)
        self.assertEqual(opened.call_args_list[-1].args[0].full_url, ROUTER.LOCAL_MODELS_STOP)

    def test_flash_next_times_out_with_an_actionable_local_request_count(self) -> None:
        response = _JsonResponse(
            {
                "ok": True,
                "models": {
                    "nemotron-3.5-bolt-74b-a9b": {
                        "state": "up",
                        "active_requests": 2,
                    }
                },
            }
        )
        with (
            mock.patch.object(ROUTER, "urlopen", return_value=response) as opened,
            self.assertRaisesRegex(RuntimeError, "2 Local Models request"),
        ):
            ROUTER._release_local_models_for_lmstudio(timeout_seconds=0)

        self.assertEqual(opened.call_count, 1)

    def test_local_models_wait_while_flash_next_holds_exclusive_memory(self) -> None:
        entered = threading.Event()

        def local_request() -> None:
            with ROUTER._local_model_memory_request():
                entered.set()

        with ROUTER._local_model_memory_request(
            exclusive_model="qwen3.8-flash-next-ud@q3_k_xl"
        ):
            worker = threading.Thread(target=local_request)
            worker.start()
            self.assertFalse(entered.wait(0.1))

        self.assertTrue(entered.wait(2))
        worker.join(timeout=2)
        self.assertFalse(worker.is_alive())

    def test_flash_next_waits_for_an_active_local_models_request(self) -> None:
        entered = threading.Event()

        def flash_request() -> None:
            with ROUTER._local_model_memory_request(
                exclusive_model="qwen3.8-flash-next-ud@q3_k_xl"
            ):
                entered.set()

        with ROUTER._local_model_memory_request():
            worker = threading.Thread(target=flash_request)
            worker.start()
            self.assertFalse(entered.wait(0.1))

        self.assertTrue(entered.wait(2))
        worker.join(timeout=2)
        self.assertFalse(worker.is_alive())

    def test_client_disconnect_detects_the_session_cancel_signal(self) -> None:
        handler = object.__new__(ROUTER.RouterHandler)
        handler._local_cancel_event = threading.Event()
        handler._local_cancel_event.set()

        self.assertTrue(handler._client_disconnected())

    def test_background_request_is_preempted_by_a_foreground_request(self) -> None:
        foreground_entered = threading.Event()

        def foreground() -> None:
            with ROUTER._request_priority(False):
                foreground_entered.set()

        with ROUTER._request_priority(True) as preempt:
            worker = threading.Thread(target=foreground)
            worker.start()
            self.assertTrue(preempt.wait(2))
            self.assertFalse(foreground_entered.wait(0.1))

        self.assertTrue(foreground_entered.wait(2))
        worker.join(timeout=2)
        self.assertFalse(worker.is_alive())

    def test_background_request_waits_for_the_foreground_request(self) -> None:
        background_entered = threading.Event()

        def background() -> None:
            with ROUTER._request_priority(True):
                background_entered.set()

        with ROUTER._request_priority(False):
            worker = threading.Thread(target=background)
            worker.start()
            self.assertFalse(background_entered.wait(0.1))

        self.assertTrue(background_entered.wait(2))
        worker.join(timeout=2)
        self.assertFalse(worker.is_alive())

    def test_background_preemption_is_reported_as_a_disconnect(self) -> None:
        handler = object.__new__(ROUTER.RouterHandler)
        handler._local_cancel_event = None
        handler._background_preempt_event = threading.Event()
        handler._background_preempt_event.set()

        self.assertTrue(handler._client_disconnected())

    def test_request_priority_snapshot_is_idle_after_contexts_exit(self) -> None:
        with ROUTER._request_priority(True):
            snapshot = ROUTER._request_priority_snapshot()
            self.assertEqual(snapshot["background_requests"], 1)
            self.assertEqual(snapshot["foreground_requests"], 0)

        self.assertEqual(
            ROUTER._request_priority_snapshot(),
            {
                "foreground_requests": 0,
                "background_requests": 0,
                "background_preempted": False,
            },
        )

    def test_cancel_shuts_down_the_registered_upstream_socket(self) -> None:
        upstream, peer = socket.socketpair()
        try:
            with ROUTER._local_cancel_lease("session-a") as lease:
                lease.attach(upstream)
                self.assertEqual(ROUTER._cancel_local_requests("session-a"), 1)
                peer.settimeout(1)
                self.assertEqual(peer.recv(1), b"")
        finally:
            upstream.close()
            peer.close()

    def test_stream_write_stops_when_the_session_is_cancelled(self) -> None:
        handler_socket, peer = socket.socketpair()
        try:
            handler = object.__new__(ROUTER.RouterHandler)
            handler.connection = handler_socket
            handler._stream_lock = threading.RLock()
            handler._local_cancel_event = threading.Event()
            handler._local_cancel_event.set()

            with self.assertRaises(ConnectionResetError):
                handler._write_stream_bytes(b"data: cancelled\n\n")
        finally:
            handler_socket.close()
            peer.close()

    def test_local_default_requests_keep_auto_reasoning_and_preserve_tools(self) -> None:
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
        with mock.patch.object(ROUTER, "LOCAL_MODELS_REASONING_DEFAULT", "auto"):
            ROUTER._prepare_local_payload(payload, ROUTER.MODELS["claude-local-solstice"])
        converted = ROUTER._anthropic_to_openai(payload, stream=True)

        self.assertEqual(payload["thinking"]["type"], "enabled")
        self.assertEqual(payload["thinking"]["budget_tokens"], 2_048)
        self.assertNotIn("output_config", payload)
        self.assertEqual(converted["chat_template_kwargs"]["enable_thinking"], True)
        self.assertNotIn("reasoning_effort", converted["chat_template_kwargs"])
        self.assertEqual(converted["thinking_budget"], 2_048)
        self.assertEqual(converted["tools"][0]["function"]["name"], "status")
        self.assertEqual(converted["stream_options"], {"include_usage": True})

    def test_explicit_high_reasoning_profile_remains_available(self) -> None:
        payload = {
            "model": "claude-local-solstice",
            "messages": [{"role": "user", "content": "hello"}],
            "max_tokens": 16_000,
        }
        with mock.patch.object(ROUTER, "LOCAL_MODELS_REASONING_DEFAULT", "high"):
            ROUTER._prepare_local_payload(
                payload,
                ROUTER.MODELS["claude-local-solstice"],
            )
        converted = ROUTER._anthropic_to_openai(payload)

        self.assertEqual(payload["thinking"]["budget_tokens"], 8_000)
        self.assertEqual(payload["output_config"], {"effort": "7"})
        self.assertEqual(converted["thinking_budget"], 8_000)
        self.assertEqual(converted["chat_template_kwargs"]["reasoning_effort"], "7")

    def test_toggle_profile_enables_boolean_reasoning(self) -> None:
        payload = {
            "model": "synthetic-toggle",
            "messages": [{"role": "user", "content": "hello"}],
            "max_tokens": 3_000,
        }
        ROUTER._prepare_local_payload(
            payload,
            {"reasoning": {"kind": "toggle"}},
        )

        self.assertEqual(payload["thinking"]["type"], "enabled")
        self.assertNotIn("output_config", payload)
        self.assertGreater(payload["max_tokens"], payload["thinking"]["budget_tokens"])

    def test_unsupported_profile_keeps_thinking_off(self) -> None:
        payload = {
            "model": "synthetic-unsupported",
            "messages": [{"role": "user", "content": "hello"}],
        }
        ROUTER._prepare_local_payload(
            payload,
            {},
        )

        self.assertEqual(payload["thinking"], {"type": "disabled"})
        self.assertNotIn("output_config", payload)

    def test_profile_can_omit_incompatible_tool_choice(self) -> None:
        payload = {
            "model": "synthetic-tool-choice",
            "messages": [{"role": "user", "content": "hello"}],
            "tool_choice": {"type": "auto"},
        }
        ROUTER._prepare_local_payload(
            payload,
            {"omit_tool_choice": True},
        )

        self.assertNotIn("tool_choice", payload)

    def test_level_profile_high_maps_to_its_configured_level(self) -> None:
        payload = {
            "model": "synthetic-levels",
            "messages": [{"role": "user", "content": "hello"}],
        }
        with mock.patch.object(ROUTER, "LOCAL_MODELS_REASONING_DEFAULT", "high"):
            ROUTER._prepare_local_payload(
                payload,
                {"reasoning": {"kind": "levels", "high": "xhigh"}},
            )
        converted = ROUTER._anthropic_to_openai(payload)

        self.assertEqual(payload["output_config"], {"effort": "xhigh"})
        self.assertEqual(converted["chat_template_kwargs"]["reasoning_effort"], "xhigh")

    def test_reasoning_can_be_disabled_without_editing_code(self) -> None:
        payload = {
            "model": "inkling[1m]",
            "messages": [{"role": "user", "content": "hello"}],
        }
        with mock.patch.object(ROUTER, "LOCAL_MODELS_REASONING_DEFAULT", "off"):
            ROUTER._prepare_local_payload(
                payload,
                ROUTER.MODELS["inkling[1m]"],
            )

        self.assertEqual(payload["thinking"], {"type": "disabled"})
        self.assertNotIn("output_config", payload)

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

    def test_assistant_thinking_round_trips_as_reasoning_content(self) -> None:
        request = {
            "model": "claude-local-solstice",
            "messages": [
                {
                    "role": "assistant",
                    "content": [
                        {"type": "thinking", "thinking": "verified reasoning", "signature": ""},
                        {"type": "text", "text": "final"},
                    ],
                }
            ],
        }

        converted = ROUTER._anthropic_to_openai(request)

        self.assertEqual(converted["messages"][0]["reasoning_content"], "verified reasoning")
        self.assertEqual(converted["messages"][0]["content"], "final")

    def test_nonstream_reasoning_becomes_a_thinking_block(self) -> None:
        body = ROUTER._json_bytes(
            {
                "choices": [
                    {
                        "message": {
                            "reasoning_content": "private reasoning",
                            "content": "answer",
                        },
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 3, "completion_tokens": 2},
            }
        )

        status, response = ROUTER._openai_to_anthropic(body, "claude-local-solstice")

        self.assertEqual(status, 200)
        self.assertEqual(
            response["content"][:2],
            [
                {"type": "thinking", "thinking": "private reasoning", "signature": ""},
                {"type": "text", "text": "answer"},
            ],
        )

    def test_stream_reasoning_is_forwarded_before_text(self) -> None:
        handler = object.__new__(ROUTER.RouterHandler)
        events: list[tuple[str, dict]] = []
        lines = [
            b'data: {"choices":[{"delta":{"reasoning_content":"think"},"finish_reason":null}]}\n',
            b'data: {"choices":[{"delta":{"content":"answer"},"finish_reason":"stop"}],'
            b'"usage":{"prompt_tokens":3,"completion_tokens":2}}\n',
            b"data: [DONE]\n",
        ]
        handler._start_stream = mock.Mock()
        handler._write_sse = lambda event, payload: events.append((event, payload))
        handler._iter_upstream_lines = lambda _response: iter(lines)

        handler._relay_openai_stream(object(), "claude-local-solstice")

        starts = [payload["content_block"]["type"] for name, payload in events if name == "content_block_start"]
        deltas = [payload["delta"]["type"] for name, payload in events if name == "content_block_delta"]
        self.assertEqual(starts, ["thinking", "text"])
        self.assertEqual(deltas, ["thinking_delta", "signature_delta", "text_delta"])

    def _relay(self, lines: list[bytes]) -> list[tuple[str, dict]]:
        handler = object.__new__(ROUTER.RouterHandler)
        events: list[tuple[str, dict]] = []
        handler._start_stream = mock.Mock()
        handler._write_sse = lambda event, payload: events.append((event, payload))
        handler._iter_upstream_lines = lambda _response: iter(lines)
        handler._relay_openai_stream(object(), "claude-local-occamy")
        return events

    def test_stream_error_finish_is_not_a_successful_turn(self) -> None:
        events = self._relay([
            b'data: {"choices":[{"delta":{"content":"[Error: memory limit]"},"finish_reason":null}]}\n',
            b'data: {"choices":[{"delta":{},"finish_reason":"error"}]}\n',
            b'data: [DONE]\n',
        ])
        self.assertIn("error", [name for name, _ in events])
        self.assertNotIn("message_stop", [name for name, _ in events])
        self.assertNotIn("message_delta", [name for name, _ in events])

    def test_stream_error_object_is_not_silently_discarded(self) -> None:
        events = self._relay([
            b'data: {"error":{"message":"upstream unavailable"}}\n',
            b'data: [DONE]\n',
        ])
        error = next(payload for name, payload in events if name == "error")
        self.assertEqual(error["error"]["message"], "upstream unavailable")
        self.assertNotIn("message_stop", [name for name, _ in events])

    def test_stream_prefill_memory_code_is_not_retryable(self) -> None:
        for key in ("code", "omlx_code"):
            for code in ("prefill_memory_aborted", "prefill_memory_exceeded"):
                with self.subTest(key=key, code=code):
                    event = {"type": "error", "error": {"message": "memory guard", key: code}}
                    events = self._relay([b"data: " + ROUTER._json_bytes(event) + b"\n"])
                    error = next(payload for name, payload in events if name == "error")
                    self.assertEqual(error["error"]["type"], "invalid_request_error")
                    self.assertEqual(error["error"]["message"], "memory guard")
                    self.assertNotIn("message_stop", [name for name, _ in events])

    def test_unstructured_memory_words_do_not_change_error_class(self) -> None:
        for error in ({"message": "prefill_memory_aborted"},
                      {"message": "other error", "code": []},
                      {"message": "other error", "code": "different"}):
            with self.subTest(error=error):
                events = self._relay([b"data: " + ROUTER._json_bytes({"error": error}) + b"\n"])
                payload = next(payload for name, payload in events if name == "error")
                self.assertEqual(payload["error"]["type"], "api_error")

    def test_http_stream_error_crosses_router_wire_as_failure(self) -> None:
        class FakeModel(http.server.BaseHTTPRequestHandler):
            payload = (
                b'data: {"choices":[{"delta":{"content":"[Error: memory limit]"},"finish_reason":null}]}\n\n'
                b'data: {"choices":[{"delta":{},"finish_reason":"error"}]}\n\n'
                b'data: [DONE]\n\n'
            )

            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(self.payload)

            def log_message(self, *_args):
                pass

        upstream = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeModel)
        router = ROUTER.ThreadingHTTPServer(("127.0.0.1", 0), ROUTER.RouterHandler)
        threads = [threading.Thread(target=server.serve_forever, daemon=True)
                   for server in (upstream, router)]
        real_connection = http.client.HTTPConnection
        for thread in threads:
            thread.start()
        try:
            def connect_to_fake(_host, _port, **kwargs):
                return real_connection("127.0.0.1", upstream.server_port, **kwargs)

            with (mock.patch.object(ROUTER.http.client, "HTTPConnection", side_effect=connect_to_fake),
                  mock.patch.object(ROUTER, "_local_model_memory_request",
                                    side_effect=lambda **_kwargs: contextlib.nullcontext())):
                for payload, expected_type in (
                    (FakeModel.payload, "api_error"),
                    (b'data: {"type":"error","error":{"code":"prefill_memory_aborted",'
                     b'"omlx_code":"prefill_memory_aborted","message":"memory guard"}}\n\n'
                     b'data: [DONE]\n\n', "invalid_request_error"),
                ):
                    with self.subTest(expected_type=expected_type):
                        FakeModel.payload = payload
                        client = real_connection("127.0.0.1", router.server_port, timeout=5)
                        try:
                            client.request("POST", "/v1/messages", body=json.dumps({
                                "model": "inkling[1m]", "max_tokens": 32, "stream": True,
                                "messages": [{"role": "user", "content": "synthetic"}],
                            }), headers={"Content-Type": "application/json"})
                            response = client.getresponse()
                            body = response.read().decode()
                        finally:
                            client.close()
                        self.assertEqual(response.status, 200)
                        self.assertIn("event: error\n", body)
                        self.assertIn('"type":"' + expected_type + '"', body)
                        self.assertNotIn("event: message_stop\n", body)
                        self.assertNotIn('"stop_reason":"end_turn"', body)
        finally:
            for server in (upstream, router):
                server.shutdown()
                server.server_close()
            for thread in threads:
                thread.join(timeout=3)

    def test_nonstream_error_finish_is_not_a_successful_turn(self) -> None:
        status, response = ROUTER._openai_to_anthropic(
            ROUTER._json_bytes({"choices": [{"message": {"content": "[Error: memory limit]"},
                                            "finish_reason": "error"}]}),
            "claude-local-occamy",
        )
        self.assertEqual(status, 502)
        self.assertEqual(response["type"], "error")

    def test_stream_tool_call_with_stop_finish_reports_tool_use(self) -> None:
        events = self._relay(
            [
                b'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"c1",'
                b'"function":{"name":"Bash","arguments":"{}"}}]},"finish_reason":"stop"}]}\n',
                b"data: [DONE]\n",
            ]
        )
        delta = next(p for n, p in events if n == "message_delta")
        self.assertEqual(delta["delta"]["stop_reason"], "tool_use")

    def test_stream_parallel_tool_calls_without_index_stay_separate(self) -> None:
        events = self._relay(
            [
                b'data: {"choices":[{"delta":{"tool_calls":[{"id":"a","function":'
                b'{"name":"Read","arguments":"{\\"x\\":1}"}}]}}]}\n',
                b'data: {"choices":[{"delta":{"tool_calls":[{"id":"b","function":'
                b'{"name":"Read","arguments":"{\\"x\\":2}"}}]}}]}\n',
                b"data: [DONE]\n",
            ]
        )
        starts = [p for n, p in events if n == "content_block_start"]
        self.assertEqual([s["content_block"]["id"] for s in starts], ["a", "b"])
        self.assertEqual([s["index"] for s in starts], [0, 1])

    def test_stream_empty_reply_emits_an_empty_text_block(self) -> None:
        events = self._relay([b"data: [DONE]\n"])
        starts = [p["content_block"]["type"] for n, p in events if n == "content_block_start"]
        self.assertEqual(starts, ["text"])

    def test_nonstream_tool_call_with_stop_finish_reports_tool_use(self) -> None:
        body = json.dumps(
            {"choices": [{"message": {"tool_calls": [{"id": "c", "function": {
                "name": "Bash", "arguments": "{}"}}]}, "finish_reason": "stop"}]}
        ).encode()
        _status, response = ROUTER._openai_to_anthropic(body, "claude-local-occamy")
        self.assertEqual(response["stop_reason"], "tool_use")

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

    def test_client_reset_before_request_line_closes_without_traceback(self) -> None:
        handler = object.__new__(ROUTER.RouterHandler)
        handler.close_connection = False

        with mock.patch.object(
            ROUTER.BaseHTTPRequestHandler,
            "handle_one_request",
            side_effect=ConnectionResetError,
        ):
            handler.handle_one_request()

        self.assertTrue(handler.close_connection)

    def test_lmstudio_switch_unloads_siblings_and_creates_private_temp_dir(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            lms_bin = root / "lms"
            lms_bin.touch()
            temp_dir = root / ".lmstudio" / ".internal" / "temp"
            completed = subprocess.CompletedProcess([], 0, "", "")

            with (
                mock.patch.dict(os.environ, {"LMSTUDIO_LMS_BIN": str(lms_bin)}),
                mock.patch.object(
                    ROUTER,
                    "_lmstudio_loaded_instances",
                    side_effect=[
                        _resident(("google/gemma-4-12b", 262_144)),
                        {},
                        {},
                        {},
                        _resident(("lfm2.5-24b-a2b-mlx", 131_072)),
                    ],
                ),
                mock.patch.object(ROUTER, "_lmstudio_temp_dir", return_value=temp_dir),
                mock.patch.object(
                    ROUTER.subprocess, "run", return_value=completed
                ) as run,
            ):
                ROUTER._ensure_lmstudio_model("lfm2.5-24b-a2b-mlx", 131_072)

            self.assertEqual(
                [call.args[0] for call in run.call_args_list],
                [
                    [str(lms_bin), "unload", "google/gemma-4-12b"],
                    [
                        str(lms_bin),
                        "load",
                        "lfm2.5-24b-a2b-mlx",
                        "--context-length",
                        "131072",
                        "--ttl",
                        str(ROUTER.LMSTUDIO_LOAD_TTL_SECONDS),
                        "--yes",
                    ],
                ],
            )
            self.assertTrue(temp_dir.is_dir())
            self.assertEqual(temp_dir.stat().st_mode & 0o777, 0o700)

    def test_lmstudio_reloads_target_after_sibling_unload_evicts_it(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            lms_bin = root / "lms"
            lms_bin.touch()
            temp_dir = root / "temp"
            completed = subprocess.CompletedProcess([], 0, "", "")

            with (
                mock.patch.dict(os.environ, {"LMSTUDIO_LMS_BIN": str(lms_bin)}),
                mock.patch.object(
                    ROUTER,
                    "_lmstudio_loaded_instances",
                    side_effect=[
                        _resident(
                            ("google/gemma-4-12b", 262_144),
                            ("lfm2.5-24b-a2b-mlx", 131_072),
                        ),
                        {},
                        {},
                        {},
                        _resident(("google/gemma-4-12b", 262_144)),
                    ],
                ),
                mock.patch.object(ROUTER, "_lmstudio_temp_dir", return_value=temp_dir),
                mock.patch.object(
                    ROUTER.subprocess, "run", return_value=completed
                ) as run,
            ):
                ROUTER._ensure_lmstudio_model("google/gemma-4-12b", 262_144)

            self.assertEqual(
                run.call_args_list[0].args[0],
                [str(lms_bin), "unload", "lfm2.5-24b-a2b-mlx"],
            )
            self.assertEqual(
                run.call_args_list[1].args[0][:3],
                [str(lms_bin), "load", "google/gemma-4-12b"],
            )

    def test_lmstudio_different_model_waits_for_active_request(self) -> None:
        entered_b = threading.Event()
        finished_b = threading.Event()

        def use_b() -> None:
            with ROUTER._lmstudio_model_request("lfm2.5-24b-a2b-mlx", 131_072):
                entered_b.set()
            finished_b.set()

        with mock.patch.object(ROUTER, "_ensure_lmstudio_model"):
            with ROUTER._lmstudio_model_request("google/gemma-4-12b", 262_144):
                worker = threading.Thread(target=use_b)
                worker.start()
                self.assertFalse(entered_b.wait(0.1))

            self.assertTrue(entered_b.wait(2))
            self.assertTrue(finished_b.wait(2))
        worker.join(timeout=2)
        self.assertFalse(worker.is_alive())
        self.assertEqual(ROUTER._LMSTUDIO_ACTIVE_MODELS, {})

    def test_lmstudio_same_model_requests_can_run_in_parallel(self) -> None:
        entered = threading.Event()
        finished = threading.Event()

        def use_same_model() -> None:
            with ROUTER._lmstudio_model_request("google/gemma-4-12b", 262_144):
                entered.set()
            finished.set()

        with (
            mock.patch.object(ROUTER, "_ensure_lmstudio_model"),
            ROUTER._lmstudio_model_request("google/gemma-4-12b", 262_144),
        ):
            worker = threading.Thread(target=use_same_model)
            worker.start()
            self.assertTrue(entered.wait(2))

        self.assertTrue(finished.wait(2))
        worker.join(timeout=2)
        self.assertFalse(worker.is_alive())
        self.assertEqual(ROUTER._LMSTUDIO_ACTIVE_MODELS, {})

    def test_lmstudio_already_ready_model_is_not_unloaded_or_reloaded(self) -> None:
        with (
            mock.patch.object(
                ROUTER,
                "_lmstudio_loaded_instances",
                return_value=_resident(
                    ("google/gemma-4-12b", 262_144),
                    (ROUTER.LMSTUDIO_BACKGROUND_MODEL, 131_072),
                ),
            ),
            mock.patch.object(ROUTER.subprocess, "run") as run,
        ):
            ROUTER._ensure_lmstudio_model("google/gemma-4-12b", 262_144)

        run.assert_not_called()

    def test_background_model_loads_beside_one_foreground_model(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            lms_bin = root / "lms"
            lms_bin.touch()
            completed = subprocess.CompletedProcess([], 0, "", "")
            foreground = "lfm2.5-24b-a2b-mlx"

            with (
                mock.patch.dict(os.environ, {"LMSTUDIO_LMS_BIN": str(lms_bin)}),
                mock.patch.object(
                    ROUTER,
                    "_lmstudio_loaded_instances",
                    side_effect=[
                        _resident((foreground, 131_072)),
                        _resident((foreground, 131_072)),
                        _resident(
                            (foreground, 131_072),
                            (ROUTER.LMSTUDIO_BACKGROUND_MODEL, 131_072),
                        ),
                    ],
                ),
                mock.patch.object(ROUTER, "_lmstudio_temp_dir", return_value=root / "temp"),
                mock.patch.object(ROUTER.subprocess, "run", return_value=completed) as run,
            ):
                ROUTER._ensure_lmstudio_model(ROUTER.LMSTUDIO_BACKGROUND_MODEL, 131_072)

            self.assertEqual(
                run.call_args_list[0].args[0][:4],
                [
                    str(lms_bin),
                    "load",
                    ROUTER.LMSTUDIO_BACKGROUND_MODEL,
                    "--context-length",
                ],
            )
            self.assertNotIn(
                [str(lms_bin), "unload", foreground],
                [call.args[0] for call in run.call_args_list],
            )

    def test_lmstudio_reloads_same_model_when_context_is_too_small(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            lms_bin = root / "lms"
            lms_bin.touch()
            temp_dir = root / "temp"
            completed = subprocess.CompletedProcess([], 0, "", "")

            with (
                mock.patch.dict(os.environ, {"LMSTUDIO_LMS_BIN": str(lms_bin)}),
                mock.patch.object(
                    ROUTER,
                    "_lmstudio_loaded_instances",
                    side_effect=[
                        _resident(("google/gemma-4-12b", 32_768)),
                        _resident(("google/gemma-4-12b", 32_768)),
                        {},
                        {},
                        _resident(("google/gemma-4-12b", 262_144)),
                    ],
                ),
                mock.patch.object(ROUTER, "_lmstudio_temp_dir", return_value=temp_dir),
                mock.patch.object(
                    ROUTER.subprocess, "run", return_value=completed
                ) as run,
            ):
                ROUTER._ensure_lmstudio_model("google/gemma-4-12b", 262_144)

            self.assertEqual(run.call_count, 2)
            self.assertEqual(
                run.call_args_list[0].args[0],
                [str(lms_bin), "unload", "google/gemma-4-12b"],
            )

    def test_lmstudio_duplicate_instances_are_unloaded_before_reload(self) -> None:
        model = "lfm2.5-2.6b"
        duplicate = {"id": f"{model}:2", "context_length": 131_072}
        duplicate_state = {model: [{"id": model, "context_length": 131_072}, duplicate]}
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            lms_bin = root / "lms"
            lms_bin.touch()
            temp_dir = root / "temp"
            completed = subprocess.CompletedProcess([], 0, "", "")
            rest_unload = mock.Mock()

            with (
                mock.patch.dict(os.environ, {"LMSTUDIO_LMS_BIN": str(lms_bin)}),
                mock.patch.object(
                    ROUTER,
                    "_lmstudio_loaded_instances",
                    side_effect=[
                        duplicate_state,
                        duplicate_state,
                        {model: [duplicate]},
                        {},
                        _resident((model, 131_072)),
                    ],
                ),
                mock.patch.object(ROUTER, "_lmstudio_rest_unload", rest_unload),
                mock.patch.object(ROUTER, "_lmstudio_temp_dir", return_value=temp_dir),
                mock.patch.object(
                    ROUTER.subprocess,
                    "run",
                    side_effect=[completed, completed],
                ) as run,
            ):
                ROUTER._ensure_lmstudio_model(model, 131_072)

            rest_unload.assert_called_once_with(f"{model}:2")
            self.assertEqual(
                [call.args[0][:2] for call in run.call_args_list],
                [[str(lms_bin), "unload"], [str(lms_bin), "load"]],
            )

    def test_lmstudio_load_uses_rest_when_cli_authentication_fails(self) -> None:
        model = "google/gemma-4-12b"
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            lms_bin = root / "lms"
            lms_bin.touch()
            temp_dir = root / "temp"
            failed = subprocess.CompletedProcess([], 1, "", "invalid passkey")
            rest_loaded: set[str] = set()

            with (
                mock.patch.dict(os.environ, {"LMSTUDIO_LMS_BIN": str(lms_bin)}),
                mock.patch.object(ROUTER, "_LMSTUDIO_REST_LOADED", rest_loaded),
                mock.patch.object(
                    ROUTER,
                    "_lmstudio_loaded_instances",
                    side_effect=[
                        {},
                        {},
                        {},
                        _resident((model, 262_144)),
                    ],
                ),
                mock.patch.object(ROUTER, "_lmstudio_rest_load") as rest_load,
                mock.patch.object(ROUTER, "_lmstudio_temp_dir", return_value=temp_dir),
                mock.patch.object(ROUTER.subprocess, "run", return_value=failed),
            ):
                ROUTER._ensure_lmstudio_model(model, 262_144)

        rest_load.assert_called_once_with(model, 262_144, timeout=180)
        self.assertEqual(rest_loaded, {model})

    def test_rest_fallback_model_is_released_after_its_last_request(self) -> None:
        model = "lfm2.5-2.6b"
        rest_loaded = {model}
        state = _resident((model, 131_072))

        with (
            mock.patch.object(ROUTER, "_LMSTUDIO_REST_LOADED", rest_loaded),
            mock.patch.object(ROUTER, "_ensure_lmstudio_model"),
            mock.patch.object(
                ROUTER, "_lmstudio_loaded_instances", return_value=state
            ),
            mock.patch.object(ROUTER, "_unload_lmstudio_model") as unload,
            ROUTER._lmstudio_model_request(model, 131_072),
        ):
            self.assertEqual(rest_loaded, {model})

        unload.assert_called_once_with(model, state[model], mock.ANY)
        self.assertEqual(rest_loaded, set())


if __name__ == "__main__":
    unittest.main()
