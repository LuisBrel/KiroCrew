"""Regression tests for the machine-local Anthropic compatibility router."""

from __future__ import annotations

import importlib.util
import os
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

    def test_local_default_requests_enable_high_thinking_and_preserve_tools(self) -> None:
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
        ROUTER._prepare_local_payload(
            payload,
            ROUTER.MODELS["claude-local-solstice"],
        )
        converted = ROUTER._anthropic_to_openai(payload, stream=True)

        self.assertEqual(payload["thinking"]["type"], "enabled")
        self.assertGreaterEqual(payload["thinking"]["budget_tokens"], 2_048)
        self.assertEqual(payload["output_config"], {"effort": "7"})
        self.assertEqual(converted["chat_template_kwargs"]["enable_thinking"], True)
        self.assertEqual(converted["chat_template_kwargs"]["reasoning_effort"], "7")
        self.assertEqual(converted["tools"][0]["function"]["name"], "status")
        self.assertEqual(converted["stream_options"], {"include_usage": True})

    def test_gemma_default_enables_its_boolean_reasoning(self) -> None:
        payload = {
            "model": "claude-gemma-4-12b-local",
            "messages": [{"role": "user", "content": "hello"}],
            "max_tokens": 3_000,
        }
        ROUTER._prepare_local_payload(
            payload,
            ROUTER.MODELS["claude-gemma-4-12b-local"],
        )

        self.assertEqual(payload["thinking"]["type"], "enabled")
        self.assertNotIn("output_config", payload)
        self.assertGreater(payload["max_tokens"], payload["thinking"]["budget_tokens"])

    def test_lfm_default_keeps_unsupported_thinking_off(self) -> None:
        payload = {
            "model": "claude-lfm2.5-2.6b-local",
            "messages": [{"role": "user", "content": "hello"}],
        }
        ROUTER._prepare_local_payload(
            payload,
            ROUTER.MODELS["claude-lfm2.5-2.6b-local"],
        )

        self.assertEqual(payload["thinking"], {"type": "disabled"})
        self.assertNotIn("output_config", payload)

    def test_bonsai_high_maps_to_its_xhigh_level(self) -> None:
        payload = {
            "model": "claude-local-bonsai",
            "messages": [{"role": "user", "content": "hello"}],
        }
        ROUTER._prepare_local_payload(
            payload,
            ROUTER.MODELS["claude-local-bonsai"],
        )
        converted = ROUTER._anthropic_to_openai(payload)

        self.assertEqual(payload["output_config"], {"effort": "xhigh"})
        self.assertEqual(converted["chat_template_kwargs"]["reasoning_effort"], "xhigh")

    def test_reasoning_can_be_disabled_without_editing_code(self) -> None:
        payload = {
            "model": "claude-local-nemotron-lightning",
            "messages": [{"role": "user", "content": "hello"}],
        }
        with mock.patch.object(ROUTER, "LOCAL_MODELS_REASONING_DEFAULT", "off"):
            ROUTER._prepare_local_payload(
                payload,
                ROUTER.MODELS["claude-local-nemotron-lightning"],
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
                return_value=_resident(("google/gemma-4-12b", 262_144)),
            ),
            mock.patch.object(ROUTER.subprocess, "run") as run,
        ):
            ROUTER._ensure_lmstudio_model("google/gemma-4-12b", 262_144)

        run.assert_not_called()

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

            rest_load.assert_called_once_with(model, 262_144)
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
