from __future__ import annotations

import importlib.util
import io
import threading
import time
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
        patch.object(supervisor_module.time, "time", return_value=4000.0),
    ):
        supervisor.reap_once()
        stop.assert_called_once_with(model)


def test_proxy_connection_failure_releases_the_request_lease() -> None:
    handler = _handler()
    model = handler.supervisor.models["nemotron-3.5-bolt-74b-a9b"]
    model.state = "up"

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(handler.supervisor, "_route_loaded", return_value=True),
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


def test_shared_owner_does_not_claim_every_alias_is_loaded() -> None:
    supervisor = supervisor_module.Supervisor()
    facts = {
        "nemotron-3.5-lightning-30b-a3b-mtp": {
            "id": "nemotron-3.5-lightning-30b-a3b-mtp",
            "loaded": True,
            "is_loading": False,
            "last_access": 123.0,
        },
        "nemotron-3.5-bolt-74b-a9b": {
            "id": "nemotron-3.5-bolt-74b-a9b",
            "loaded": False,
            "is_loading": False,
        },
        "solstice-27b-oQ4e": {
            "id": "solstice-27b-oQ4e",
            "loaded": False,
            "is_loading": False,
        },
    }

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module, "_omlx_status", return_value=facts),
    ):
        status = supervisor.status()

    assert status["routes"]["nemotron-3.5-lightning-30b-a3b-mtp"]["state"] == "ready"
    assert status["routes"]["nemotron-3.5-lightning-30b-a3b"]["state"] == "ready"
    assert status["routes"]["qwen3.8-27b-solstice-oq4e"]["state"] == "unloaded"
    assert status["routes"]["nemotron-3.5-bolt-74b-a9b"]["state"] == "unloaded"


def test_one_route_unload_does_not_mark_sibling_routes_stopping() -> None:
    supervisor = supervisor_module.Supervisor()
    model = supervisor.models["nemotron-3.5-bolt-74b-a9b"]
    model.stopping_routes.add("qwen3.8-27b-solstice-oq4e")
    facts = {
        "nemotron-3.5-lightning-30b-a3b-mtp": {
            "id": "nemotron-3.5-lightning-30b-a3b-mtp",
            "loaded": True,
            "is_loading": False,
        },
        "solstice-27b-oQ4e": {
            "id": "solstice-27b-oQ4e",
            "loaded": True,
            "is_loading": False,
        },
        "nemotron-3.5-bolt-74b-a9b": {
            "id": "nemotron-3.5-bolt-74b-a9b",
            "loaded": False,
            "is_loading": False,
        },
    }

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module, "_omlx_status", return_value=facts),
    ):
        status = supervisor.status()

    assert status["routes"]["qwen3.8-27b-solstice-oq4e"]["state"] == "stopping"
    assert status["routes"]["nemotron-3.5-lightning-30b-a3b-mtp"]["state"] == "ready"


def test_ensure_loads_the_requested_omlx_route() -> None:
    supervisor = supervisor_module.Supervisor()
    state = {"loaded": False}
    load_paths = []

    def facts(_port):
        return {
            "solstice-27b-oQ4e": {
                "id": "solstice-27b-oQ4e",
                "loaded": state["loaded"],
                "is_loading": False,
            }
        }

    def post(_port, path, *, timeout):
        load_paths.append(path)
        state["loaded"] = True
        return 200, {"status": "ok"}

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module, "_omlx_status", side_effect=facts),
        patch.object(supervisor_module, "_http_post_json", side_effect=post),
    ):
        code, payload = supervisor.ensure("qwen3.8-27b-solstice-oq4e", 2)

    assert code == 200
    assert payload["state"] == "ready"
    assert load_paths == ["/v1/models/solstice-27b-oQ4e/load"]


def test_ensure_reports_the_actual_omlx_load_refusal() -> None:
    supervisor = supervisor_module.Supervisor()
    facts = {
        "solstice-27b-oQ4e": {
            "id": "solstice-27b-oQ4e",
            "loaded": False,
            "is_loading": False,
        }
    }

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module, "_omlx_status", return_value=facts),
        patch.object(
            supervisor_module,
            "_http_post_json",
            return_value=(507, {"detail": "insufficient model memory"}),
        ),
    ):
        code, payload = supervisor.ensure("qwen3.8-27b-solstice-oq4e", 1)

    assert code == 503
    assert payload["error"] == "load_failed"
    assert "insufficient model memory" in payload["detail"]


def test_unload_targets_one_omlx_route_without_stopping_the_owner() -> None:
    supervisor = supervisor_module.Supervisor()
    state = {"loaded": True}
    unload_paths = []

    def facts(_port):
        return {
            "solstice-27b-oQ4e": {
                "id": "solstice-27b-oQ4e",
                "loaded": state["loaded"],
                "is_loading": False,
            }
        }

    def post(_port, path, *, timeout):
        unload_paths.append(path)
        state["loaded"] = False
        return 200, {"status": "ok"}

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor, "_pid_for", return_value=None),
        patch.object(supervisor_module, "_omlx_status", side_effect=facts),
        patch.object(supervisor_module, "_http_post_json", side_effect=post),
        patch.object(supervisor, "_stop_model") as stop_owner,
    ):
        code, payload = supervisor.unload("qwen3.8-27b-solstice-oq4e")

    assert code == 200
    assert payload["unloaded"] is True
    assert unload_paths == ["/v1/models/solstice-27b-oQ4e/unload"]
    stop_owner.assert_not_called()


def test_owner_stops_are_serialized() -> None:
    supervisor = supervisor_module.Supervisor()
    active = 0
    maximum = 0
    guard = threading.Lock()

    def slow_stop(_model):
        nonlocal active, maximum
        with guard:
            active += 1
            maximum = max(maximum, active)
        time.sleep(0.05)
        with guard:
            active -= 1
        return True

    with (
        patch.object(supervisor, "_stop_model", side_effect=slow_stop),
        patch.object(supervisor_module, "_healthy", return_value=False),
    ):
        threads = [
            threading.Thread(
                target=supervisor.stop,
                args=("nemotron-3.5-bolt-74b-a9b",),
            )
            for _ in range(2)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

    assert maximum == 1


def test_stop_reports_a_failed_listener_teardown() -> None:
    supervisor = supervisor_module.Supervisor()
    with (
        patch.object(supervisor, "_stop_model", return_value=False),
        patch.object(supervisor_module, "_healthy", return_value=True),
    ):
        code, payload = supervisor.stop("nemotron-3.5-bolt-74b-a9b")

    assert code == 503
    assert payload["error"] == "stop_failed"
    assert payload["failed"] == ["nemotron-3.5-bolt-74b-a9b"]
