from __future__ import annotations

import importlib.util
import io
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

APP_ROOT = Path(__file__).resolve().parent.parent
SUPERVISOR_PATH = APP_ROOT / "runtime" / "qwen" / "qwen_supervisor.py"

spec = importlib.util.spec_from_file_location("local_models_qwen_supervisor", SUPERVISOR_PATH)
assert spec is not None and spec.loader is not None
supervisor_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(supervisor_module)


class _Response:
    status = 200

    def getheader(self, _name: str) -> str | None:
        return None

    def read(self, _size: int) -> bytes:
        return b'{"ok":true}'


class _Upstream:
    def __init__(self, *_args, **_kwargs) -> None:
        self.closed = False

    def request(self, *_args, **_kwargs) -> None:
        return None

    def getresponse(self) -> _Response:
        return _Response()

    def close(self) -> None:
        self.closed = True


def _handler() -> object:
    handler = object.__new__(supervisor_module.Handler)
    handler.supervisor = supervisor_module.Supervisor()
    handler.headers = {}
    handler.wfile = io.BytesIO()
    handler.close_connection = False
    handler.send_response = Mock()
    handler.send_header = Mock()
    handler.end_headers = Mock()
    return handler


def test_active_proxy_request_cannot_be_idle_reaped() -> None:
    supervisor = supervisor_module.Supervisor()
    model = supervisor.models["nemotron-3.5-bolt-74b-a9b"]
    model.state = "up"
    model.last_used = 0.0

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module.time, "time", return_value=100.0),
    ):
        assert supervisor.begin_request("nemotron-3.5-lightning-30b-a3b-mtp")

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor, "_stop_model", return_value=True) as stop,
    ):
        supervisor.reap_once()
        stop.assert_not_called()

    with patch.object(supervisor_module.time, "time", return_value=200.0):
        supervisor.end_request("nemotron-3.5-lightning-30b-a3b-mtp")

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor, "_stop_model", return_value=True) as stop,
        patch.object(supervisor_module.time, "time", return_value=250.0),
    ):
        supervisor.reap_once()
        stop.assert_not_called()

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor, "_stop_model", return_value=True) as stop,
        patch.object(supervisor_module.time, "time", return_value=901.0),
    ):
        supervisor.reap_once()
        stop.assert_called_once_with(model)


def test_proxy_connection_failure_releases_the_request_lease() -> None:
    handler = _handler()
    model = handler.supervisor.models["nemotron-3.5-bolt-74b-a9b"]
    model.state = "up"

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(
            supervisor_module.http.client,
            "HTTPConnection",
            side_effect=OSError("connection refused"),
        ),
    ):
        handler._proxy_openai(
            "/v1/chat/completions",
            b'{"model":"nemotron-3.5-lightning-30b-a3b-mtp","messages":[]}',
        )

    assert model.active_requests == 0


def test_confirmed_stop_clears_leases_from_the_dead_process() -> None:
    supervisor = supervisor_module.Supervisor()
    model = supervisor.models["nemotron-3.5-bolt-74b-a9b"]
    model.state = "up"
    supervisor.begin_request("nemotron-3.5-lightning-30b-a3b-mtp")
    completed = Mock(returncode=0, stdout="stopped", stderr="")

    with (
        patch.object(supervisor_module.subprocess, "run", return_value=completed),
        patch.object(supervisor, "_await_closed", return_value=True),
    ):
        assert supervisor._stop_model(model)

    assert model.active_requests == 0


def test_active_heavy_request_cannot_be_evicted_by_a_competing_heavy_start() -> None:
    supervisor = supervisor_module.Supervisor()
    bolt = supervisor.models["nemotron-3.5-bolt-74b-a9b"]
    flash = supervisor.models["qwen3.8-flash-next"]
    bolt.state = "up"
    bolt.active_requests = 1
    flash.state = "starting"

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor, "_stop_model", return_value=True) as stop,
        pytest.raises(supervisor_module.PolicyError, match="active heavy model"),
    ):
        supervisor._enforce_policy(flash)

    stop.assert_not_called()
