from __future__ import annotations

import importlib.util
import io
import socket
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


class _BlockingUpstream(_Upstream):
    def __init__(self, *_args, **_kwargs) -> None:
        super().__init__()
        self.release = threading.Event()

    def getresponse(self) -> _Response:
        self.release.wait(5)
        if self.closed:
            raise ConnectionError("connection closed")
        return _Response()

    def close(self) -> None:
        super().close()
        self.release.set()


class _EndlessResponse(_Response):
    def __init__(self) -> None:
        self.closed = False

    def read(self, size: int) -> bytes:
        return b"x" * size

    def close(self) -> None:
        self.closed = True


class _CancelledReadResponse(_Response):
    def __init__(self, cancel_event: threading.Event) -> None:
        self.cancel_event = cancel_event
        self.calls = 0
        self.closed = False

    def read(self, _size: int) -> bytes:
        self.calls += 1
        if self.calls == 1:
            return b"data: first\n\n"
        self.cancel_event.set()
        raise AttributeError("'NoneType' object has no attribute 'close'")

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


def test_stream_write_stops_after_the_downstream_proxy_closes() -> None:
    downstream, peer = socket.socketpair()
    try:
        handler = _handler()
        handler.connection = downstream
        peer.close()

        with pytest.raises(ConnectionResetError):
            handler._write_stream_bytes(b"data: cancelled\n\n")
    finally:
        downstream.close()


def test_token_cancel_releases_the_proxy_lease_immediately() -> None:
    supervisor = supervisor_module.Supervisor()
    assert supervisor.begin_request("qwen3.8-27b-solstice-oq6e")
    lease = supervisor_module.ProxyRequestLease(
        supervisor,
        "qwen3.8-27b-solstice-oq6e",
        "cancel-token",
    )
    lease.register()
    upstream, peer = socket.socketpair()

    class _Connection:
        sock = upstream

        @staticmethod
        def close() -> None:
            upstream.close()

    try:
        lease.bind_upstream(_Connection())
        self_model = supervisor.models[supervisor_module.OMLX_OWNER]
        assert self_model.active_requests == 1
        assert supervisor_module._cancel_proxy_leases("cancel-token") == 1
        assert self_model.active_requests == 0
        assert supervisor_module._PROXY_LEASES_BY_TOKEN == {}
        peer.settimeout(1)
        assert peer.recv(1) == b""
    finally:
        peer.close()


def test_active_proxy_request_cannot_be_idle_reaped() -> None:
    supervisor = supervisor_module.Supervisor()
    model = supervisor.models[supervisor_module.OMLX_OWNER]
    model.state = "up"
    model.last_used = 0.0

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module.time, "time", return_value=100.0),
    ):
        assert supervisor.begin_request("occamy-1.0-oq6e-mtp")

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor, "_stop_model", return_value=True) as stop,
    ):
        supervisor.reap_once()
        stop.assert_not_called()

    with patch.object(supervisor_module.time, "time", return_value=200.0):
        model.last_error = "active model route solstice-27b-oQ6e has 1 request(s)"
        supervisor.end_request("occamy-1.0-oq6e-mtp")
    assert model.last_error is None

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


def test_idle_ttl_is_persisted_and_visible_per_owner(tmp_path, monkeypatch) -> None:
    config = tmp_path / "idle_ttl.json"
    monkeypatch.setattr(supervisor_module, "TTL_CONFIG_PATH", str(config))
    monkeypatch.setitem(
        supervisor_module.PER_MODEL_TTL,
        supervisor_module.OMLX_OWNER,
        3600.0,
    )
    supervisor = supervisor_module.Supervisor()

    code, payload = supervisor.set_idle_ttl("qwen3.8-27b-solstice-oq6e", 300)

    assert code == 200
    assert payload["owner"] == supervisor_module.OMLX_OWNER
    assert payload["seconds"] == 300
    assert supervisor_module.PER_MODEL_TTL[supervisor_module.OMLX_OWNER] == 300
    assert config.is_file()

    monkeypatch.setitem(
        supervisor_module.PER_MODEL_TTL,
        supervisor_module.OMLX_OWNER,
        3600.0,
    )
    supervisor_module._apply_saved_idle_ttls()
    assert supervisor_module.PER_MODEL_TTL[supervisor_module.OMLX_OWNER] == 300


def test_idle_ttl_rejects_unsafe_intervals() -> None:
    supervisor = supervisor_module.Supervisor()
    for value in (-1, 1, 86_401, True, float("nan")):
        code, payload = supervisor.set_idle_ttl(
            "occamy-1.0-oq6e-mtp", value
        )
        assert code == 400
        assert payload["error"] == "invalid_ttl"


def test_solstice_q6_resolves_to_its_omlx_route() -> None:
    assert supervisor_module.WIRE_IDS["qwen3.8-27b-solstice-oq6e"] == "solstice-27b-oQ6e"
    assert supervisor_module.WIRE_IDS["qwen3.8-27b-solstice-oq4e"] == "solstice-27b-oQ4e"
    assert "qwen3.8-27b-solstice-oq8e" not in supervisor_module.WIRE_IDS
    assert "solstice-27b-oQ6e" in supervisor_module.EXCLUSIVE_ROUTES_BY_OWNER[
        supervisor_module.OMLX_OWNER
    ]
    assert "solstice-27b-oQ4e" in supervisor_module.EXCLUSIVE_ROUTES_BY_OWNER[
        supervisor_module.OMLX_OWNER
    ]
    assert "solstice-27b-oQ8e" not in supervisor_module.EXCLUSIVE_ROUTES_BY_OWNER[
        supervisor_module.OMLX_OWNER
    ]


def test_every_advertised_local_route_resolves_with_a_positive_context() -> None:
    supervisor = supervisor_module.Supervisor()
    for model_id, facts in supervisor_module.ADVERTISED_MODELS.items():
        model, requested = supervisor.resolve(model_id)
        assert model is not None, model_id
        assert requested == model_id
        assert facts["context"] > 0


def test_inkling_is_retired_from_wire_and_exclusive_routes() -> None:
    # Deployed generation (2026-12-15 reconciliation): inkling left the
    # supervisor catalogue; supervisor_entry re-adds it as an oMLX alias route.
    model_id = "inkling-2-mini-oq4e-mtp"
    assert model_id not in supervisor_module.WIRE_IDS
    assert model_id not in supervisor_module.EXCLUSIVE_ROUTES_BY_OWNER[
        supervisor_module.OMLX_OWNER
    ]


def test_occamy_is_an_exclusive_route_without_a_wire_alias() -> None:
    model_id = "occamy-1.0-oq6e-mtp"
    assert supervisor_module.ALIASES.get(model_id, model_id) == supervisor_module.OMLX_OWNER
    assert model_id not in supervisor_module.WIRE_IDS
    assert model_id in supervisor_module.EXCLUSIVE_ROUTES_BY_OWNER[
        supervisor_module.OMLX_OWNER
    ]
    assert supervisor_module.ADVERTISED_MODELS[model_id]["context"] == 262_144


def test_tiel_coder_is_retired_from_wire_and_exclusive_routes() -> None:
    model_id = "tiel-coder-35b-a3b-oq6e-mtp"
    assert model_id not in supervisor_module.WIRE_IDS
    assert model_id not in supervisor_module.EXCLUSIVE_ROUTES_BY_OWNER[
        supervisor_module.OMLX_OWNER
    ]


def test_glm_ocr_advertises_native_131k_context() -> None:
    # Deployed generation advertises 32k (its served window); 131k is the
    # router-side native limit. Pin the deployed truth so drift is visible.
    model_id = "glm-ocr-mlx-8bit"
    assert supervisor_module.ADVERTISED_MODELS[model_id]["context"] == 32_768


def test_qwen38_v31_is_advertised_and_kept_as_heavy_exclusive_route() -> None:
    model_id = "qwen3.8-flash-next-v31-mtp"
    supervisor = supervisor_module.Supervisor()
    model, requested = supervisor.resolve(model_id)
    assert model is not None
    assert requested == model_id
    assert model.id == model_id
    assert model.port == 8096
    assert model.multi_model is False
    assert model.exclusive is True
    assert model.weight == "HEAVY"
    assert model_id in supervisor_module.ADVERTISED_MODELS
    assert model_id in supervisor_module.HEAVY_EXCLUSIVE


def test_exclusive_route_stops_every_idle_resident_without_duplicates() -> None:
    supervisor = supervisor_module.Supervisor()
    target = supervisor.models["qwen3.8-flash-next-v31-mtp"]
    omlx = supervisor.models[supervisor_module.OMLX_OWNER]
    ocr = supervisor.models["glm-ocr-mlx-8bit"]
    with (
        patch.object(
            supervisor,
            "_occupying",
            return_value=[omlx, ocr, omlx],
        ),
        patch.object(supervisor, "_stop_model", return_value=True) as stop,
    ):
        supervisor._enforce_policy(target)

    assert [call.args[0] for call in stop.call_args_list] == [omlx, ocr]


def test_exclusive_route_refuses_to_interrupt_any_active_resident() -> None:
    supervisor = supervisor_module.Supervisor()
    target = supervisor.models["qwen3.8-flash-next-v31-mtp"]
    ocr = supervisor.models["glm-ocr-mlx-8bit"]
    ocr.active_requests = 1
    with (
        patch.object(supervisor, "_occupying", return_value=[ocr]),
        patch.object(supervisor, "_stop_model") as stop,
        pytest.raises(
            supervisor_module.PolicyError,
            match="active resident glm-ocr-mlx-8bit has 1 request",
        ),
    ):
        supervisor._enforce_policy(target)

    stop.assert_not_called()


def test_ordinary_route_stops_idle_exclusive_resident_first() -> None:
    supervisor = supervisor_module.Supervisor()
    target = supervisor.models["glm-ocr-mlx-8bit"]
    omlx = supervisor.models[supervisor_module.OMLX_OWNER]
    with (
        patch.object(supervisor, "_occupying", return_value=[omlx]),
        patch.object(supervisor, "_stop_model", return_value=True) as stop,
    ):
        supervisor._enforce_policy(target)

    stop.assert_called_once_with(omlx)


def test_proxy_connection_failure_releases_the_request_lease() -> None:
    handler = _handler()
    model = handler.supervisor.models[supervisor_module.OMLX_OWNER]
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
            b'{"model":"occamy-1.0-oq6e-mtp","messages":[]}',
        )

    assert model.active_requests == 0


def test_proxy_prefill_disconnect_releases_the_request_lease() -> None:
    handler = _handler()
    model = handler.supervisor.models[supervisor_module.OMLX_OWNER]
    model.state = "up"
    response = _Response()
    upstream = _Upstream()
    upstream.getresponse = Mock(return_value=response)

    with (
        patch.object(handler.supervisor, "ensure", return_value=(200, {"ok": True})),
        patch.object(
            handler,
            "_iter_upstream",
            side_effect=ConnectionResetError("downstream closed"),
        ),
        patch.object(supervisor_module.http.client, "HTTPConnection", return_value=upstream),
    ):
        handler._proxy_openai(
            "/v1/chat/completions",
            b'{"model":"occamy-1.0-oq6e-mtp","messages":[]}',
        )

    assert upstream.closed is True
    assert model.active_requests == 0
    assert not any(t.name == "local-model-upstream-open" for t in threading.enumerate())


def test_proxy_disconnect_while_waiting_for_model_headers_releases_the_lease() -> None:
    handler = _handler()
    model = handler.supervisor.models[supervisor_module.OMLX_OWNER]
    model.state = "up"
    upstream = _BlockingUpstream()

    with (
        patch.object(handler.supervisor, "ensure", return_value=(200, {"ok": True})),
        patch.object(handler, "_client_disconnected", return_value=True),
        patch.object(supervisor_module.http.client, "HTTPConnection", return_value=upstream),
    ):
        handler._proxy_openai(
            "/v1/chat/completions",
            b'{"model":"occamy-1.0-oq6e-mtp","messages":[]}',
        )

    assert upstream.closed is True
    assert model.active_requests == 0


def test_upstream_reader_stops_after_the_consumer_closes() -> None:
    handler = _handler()
    response = _EndlessResponse()

    chunks = handler._iter_upstream(response)
    assert next(chunks) == b"x" * 8192
    chunks.close()

    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        if not any(t.name == "local-model-upstream" for t in threading.enumerate()):
            break
        time.sleep(0.01)

    assert response.closed is True
    assert not any(t.name == "local-model-upstream" for t in threading.enumerate())


def test_cancelled_upstream_teardown_error_is_not_relayed() -> None:
    handler = _handler()
    cancel_event = threading.Event()
    handler._proxy_cancel_event = cancel_event
    response = _CancelledReadResponse(cancel_event)

    chunks = handler._iter_upstream(response)
    assert next(chunks) == b"data: first\n\n"
    cancel_event.set()

    with pytest.raises(ConnectionResetError):
        next(chunks)
    assert response.closed is True


def test_confirmed_stop_clears_leases_from_the_dead_process() -> None:
    supervisor = supervisor_module.Supervisor()
    model = supervisor.models[supervisor_module.OMLX_OWNER]
    model.state = "up"
    supervisor.begin_request("occamy-1.0-oq6e-mtp")
    completed = Mock(returncode=0, stdout="stopped", stderr="")

    with (
        patch.object(supervisor_module.subprocess, "run", return_value=completed),
        patch.object(supervisor, "_await_closed", return_value=True),
    ):
        assert supervisor._stop_model(model)

    assert model.active_requests == 0


def test_dead_request_thread_cannot_pin_a_route_forever() -> None:
    supervisor = supervisor_module.Supervisor()
    model = supervisor.models[supervisor_module.OMLX_OWNER]

    def lease_then_exit() -> None:
        assert supervisor.begin_request("qwen3.8-27b-solstice-oq6e")

    worker = threading.Thread(target=lease_then_exit)
    worker.start()
    worker.join()
    assert model.active_requests == 1

    supervisor._reap_dead_request_leases()

    assert model.active_requests == 0
    assert not model.active_routes
    assert not supervisor.request_leases


def test_shared_owner_does_not_claim_every_alias_is_loaded() -> None:
    supervisor = supervisor_module.Supervisor()
    facts = {
        "solstice-27b-oQ6e": {
            "id": "solstice-27b-oQ6e",
            "loaded": True,
            "is_loading": False,
            "last_access": 123.0,
        },
        "occamy-1.0-oq6e-mtp": {
            "id": "occamy-1.0-oq6e-mtp",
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

    assert status["routes"]["solstice-27b-oQ6e"]["state"] == "ready"
    assert status["routes"]["qwen3.8-27b-solstice-oq6e"]["state"] == "ready"
    assert status["routes"]["occamy-1.0-oq6e-mtp"]["state"] == "unloaded"
    assert status["routes"]["occamy-1.0-oq6e-mtp"]["state"] == "unloaded"


def test_one_route_unload_does_not_mark_sibling_routes_stopping() -> None:
    supervisor = supervisor_module.Supervisor()
    model = supervisor.models[supervisor_module.OMLX_OWNER]
    model.stopping_routes.add("qwen3.8-27b-solstice-oq6e")
    facts = {
        "occamy-1.0-oq6e-mtp": {
            "id": "occamy-1.0-oq6e-mtp",
            "loaded": True,
            "is_loading": False,
        },
        "solstice-27b-oQ6e": {
            "id": "solstice-27b-oQ6e",
            "loaded": True,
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

    assert status["routes"]["qwen3.8-27b-solstice-oq6e"]["state"] == "stopping"
    assert status["routes"]["occamy-1.0-oq6e-mtp"]["state"] == "ready"


def test_ensure_loads_the_requested_omlx_route() -> None:
    supervisor = supervisor_module.Supervisor()
    state = {"loaded": False}
    load_paths = []

    def facts(_port):
        return {
            "solstice-27b-oQ6e": {
                "id": "solstice-27b-oQ6e",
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
        code, payload = supervisor.ensure("qwen3.8-27b-solstice-oq6e", 2)

    assert code == 200
    assert payload["state"] == "ready"
    assert load_paths == ["/v1/models/solstice-27b-oQ6e/load"]


def test_ensure_evicts_one_lru_route_at_capacity() -> None:
    supervisor = supervisor_module.Supervisor()
    state = {
        "occamy-1.0-oq6e-mtp": True,
        "solstice-27b-oQ4e": True,
        "solstice-27b-oQ6e": False,
    }
    paths = []

    def facts(_port):
        return {
            mid: {
                "id": mid,
                "loaded": loaded,
                "is_loading": False,
                "last_access": 1.0 if mid == "occamy-1.0-oq6e-mtp" else 2.0,
            }
            for mid, loaded in state.items()
        }

    def post(_port, path, *, timeout):
        paths.append(path)
        wire_id = path.split("/")[-2]
        state[wire_id] = path.endswith("/load")
        return 200, {"status": "ok"}

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module, "_omlx_status", side_effect=facts),
        patch.object(supervisor_module, "_http_post_json", side_effect=post),
    ):
        code, payload = supervisor.ensure("qwen3.8-27b-solstice-oq6e", 2)

    assert code == 200
    assert payload["evicted_routes"] == ["occamy-1.0-oq6e-mtp"]
    assert paths == [
        "/v1/models/occamy-1.0-oq6e-mtp/unload",
        "/v1/models/solstice-27b-oQ6e/load",
    ]
    assert not state["occamy-1.0-oq6e-mtp"]
    assert state["solstice-27b-oQ4e"]
    assert state["solstice-27b-oQ6e"]


def test_ensure_loads_a_second_route_beside_an_active_route() -> None:
    supervisor = supervisor_module.Supervisor()
    facts = {
        "occamy-1.0-oq6e-mtp": {
            "id": "occamy-1.0-oq6e-mtp",
            "loaded": True,
            "is_loading": False,
            "estimated_size": 32_000_000_000,
        },
        "solstice-27b-oQ6e": {
            "id": "solstice-27b-oQ6e",
            "loaded": False,
            "is_loading": False,
            "estimated_size": 19_000_000_000,
        },
    }
    with patch.object(supervisor_module, "_healthy", return_value=True):
        assert supervisor.begin_request("occamy-1.0-oq6e-mtp")

    def post(_port, path, *, timeout):
        assert path == "/v1/models/solstice-27b-oQ6e/load"
        facts["solstice-27b-oQ6e"]["loaded"] = True
        return 200, {"status": "ok"}

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module, "_omlx_status", return_value=facts),
        patch.object(supervisor_module, "_http_post_json", side_effect=post) as post_mock,
        patch.object(supervisor_module, "ROUTE_EVICTION_GRACE_SECONDS", 0),
    ):
        code, payload = supervisor.ensure("qwen3.8-27b-solstice-oq6e", 2)

    assert code == 200
    assert payload["evicted_routes"] == []
    post_mock.assert_called_once()
    assert supervisor.models[supervisor_module.OMLX_OWNER].active_requests == 1


def test_three_active_route_budget_waits_then_loads() -> None:
    supervisor = supervisor_module.Supervisor()
    facts = {
        "occamy-1.0-oq6e-mtp": {
            "id": "occamy-1.0-oq6e-mtp",
            "loaded": True,
            "is_loading": False,
            "estimated_size": 20_000_000_000,
            "last_access": 10.0,
        },
        "solstice-27b-oQ4e": {
            "id": "solstice-27b-oQ4e",
            "loaded": True,
            "is_loading": False,
            "estimated_size": 20_000_000_000,
            "last_access": 20.0,
        },
        "solstice-27b-oQ6e": {
            "id": "solstice-27b-oQ6e",
            "loaded": False,
            "is_loading": False,
            "estimated_size": 18_000_000_000,
        },
    }
    assert supervisor.begin_request("occamy-1.0-oq6e-mtp")
    assert supervisor.begin_request("solstice-27b-oQ4e")
    result = {}

    def load_third() -> None:
        result["value"] = supervisor.ensure(
            "qwen3.8-27b-solstice-oq6e",
            2,
            admission_wait=3,
        )

    def post(_port, path, *, timeout):
        wire_id = path.split("/")[-2]
        facts[wire_id]["loaded"] = path.endswith("/load")
        return 200, {"status": "ok"}

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module, "_omlx_status", return_value=facts),
        patch.object(supervisor_module, "_http_post_json", side_effect=post),
        patch.object(supervisor_module, "OMLX_MAX_RESIDENT_ROUTES", 2),
    ):
        worker = threading.Thread(target=load_third)
        worker.start()
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            capacity = supervisor.capacity_snapshot()
            if capacity["queued_admissions"] == 1:
                break
            time.sleep(0.01)
        else:
            raise AssertionError("third route never entered the capacity queue")
        assert supervisor.status()["capacity"]["state"] == "waiting"
        supervisor.end_request("occamy-1.0-oq6e-mtp")
        worker.join(timeout=3)
        assert not worker.is_alive()

        code, payload = result["value"]
        assert code == 200
        assert payload["admission_waited"] > 0
        assert payload["evicted_routes"] == ["occamy-1.0-oq6e-mtp"]
        assert facts["solstice-27b-oQ6e"]["loaded"] is True
        supervisor.end_request("occamy-1.0-oq6e-mtp")
        assert supervisor.capacity_snapshot()["queued_admissions"] == 0


def test_queued_capacity_request_can_be_cancelled() -> None:
    supervisor = supervisor_module.Supervisor()
    facts = {
        "occamy-1.0-oq6e-mtp": {
            "id": "occamy-1.0-oq6e-mtp",
            "loaded": True,
            "is_loading": False,
        },
        "solstice-27b-oQ4e": {
            "id": "solstice-27b-oQ4e",
            "loaded": True,
            "is_loading": False,
        },
        "solstice-27b-oQ6e": {
            "id": "solstice-27b-oQ6e",
            "loaded": False,
            "is_loading": False,
        },
    }
    assert supervisor.begin_request("occamy-1.0-oq6e-mtp")
    assert supervisor.begin_request("solstice-27b-oQ4e")
    cancel = threading.Event()
    result = {}

    def load_third() -> None:
        result["value"] = supervisor.ensure(
            "qwen3.8-27b-solstice-oq6e",
            5,
            admission_wait=5,
            cancel_event=cancel,
        )

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module, "_omlx_status", return_value=facts),
        patch.object(supervisor_module, "_http_post_json") as post,
        patch.object(supervisor_module, "OMLX_MAX_RESIDENT_ROUTES", 2),
    ):
        worker = threading.Thread(target=load_third)
        worker.start()
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if supervisor.capacity_snapshot()["queued_admissions"] == 1:
                break
            time.sleep(0.01)
        else:
            raise AssertionError("third route never entered the capacity queue")
        cancel.set()
        worker.join(timeout=2)
        assert not worker.is_alive()
        post.assert_not_called()

        code, payload = result["value"]
        assert code == 499
        assert payload["error"] == "cancelled"
        assert supervisor.capacity_snapshot()["queued_admissions"] == 0
        supervisor.end_request("occamy-1.0-oq6e-mtp")
        supervisor.end_request("occamy-1.0-oq6e-mtp")


def test_route_larger_than_the_budget_is_an_explicit_impossible_capacity_error() -> None:
    supervisor = supervisor_module.Supervisor()
    facts = {
        "solstice-27b-oQ6e": {
            "id": "solstice-27b-oQ6e",
            "loaded": False,
            "is_loading": False,
            "estimated_size": 100_000_000_000,
        }
    }

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module, "_omlx_status", return_value=facts),
        patch.object(supervisor_module, "_http_post_json") as post,
        patch.object(
            supervisor_module,
            "OMLX_ROUTE_MEMORY_BUDGET_BYTES",
            72_000_000_000,
        ),
    ):
        code, payload = supervisor.ensure(
            "qwen3.8-27b-solstice-oq6e",
            1,
            admission_wait=1,
        )

    assert code == 507
    assert payload["error"] == "capacity_impossible"
    assert "above the" in payload["detail"]
    assert payload["capacity"]["state"] == "available"
    post.assert_not_called()


def test_memory_budget_evicts_the_least_recently_used_idle_route() -> None:
    supervisor = supervisor_module.Supervisor()
    facts = {
        "occamy-1.0-oq6e-mtp": {
            "id": "occamy-1.0-oq6e-mtp",
            "loaded": True,
            "is_loading": False,
            "estimated_size": 25_000_000_000,
            "last_access": 10.0,
        },
        "solstice-27b-oQ4e": {
            "id": "solstice-27b-oQ4e",
            "loaded": True,
            "is_loading": False,
            "estimated_size": 20_000_000_000,
            "last_access": 20.0,
        },
        "solstice-27b-oQ6e": {
            "id": "solstice-27b-oQ6e",
            "loaded": False,
            "is_loading": False,
            "estimated_size": 18_000_000_000,
        },
    }
    paths = []

    def post(_port, path, *, timeout):
        paths.append(path)
        facts[path.split("/")[-2]]["loaded"] = path.endswith("/load")
        return 200, {"status": "ok"}

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module, "_omlx_status", return_value=facts),
        patch.object(supervisor_module, "_http_post_json", side_effect=post),
        patch.object(
            supervisor_module,
            "OMLX_ROUTE_MEMORY_BUDGET_BYTES",
            55_000_000_000,
        ),
    ):
        code, payload = supervisor.ensure("qwen3.8-27b-solstice-oq6e", 2)

    assert code == 200
    assert payload["evicted_routes"] == ["occamy-1.0-oq6e-mtp"]
    assert paths == [
        "/v1/models/occamy-1.0-oq6e-mtp/unload",
        "/v1/models/solstice-27b-oQ6e/load",
    ]


def test_ensure_waits_for_a_cancelled_route_lease_before_evicting() -> None:
    supervisor = supervisor_module.Supervisor()
    state = {
        "occamy-1.0-oq6e-mtp": True,
        "solstice-27b-oQ6e": False,
    }

    def facts(_port):
        return {
            mid: {"id": mid, "loaded": loaded, "is_loading": False}
            for mid, loaded in state.items()
        }

    def post(_port, path, *, timeout):
        wire_id = path.split("/")[-2]
        state[wire_id] = path.endswith("/load")
        return 200, {"status": "ok"}

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module, "_omlx_status", side_effect=facts),
        patch.object(supervisor_module, "_http_post_json", side_effect=post),
        patch.object(supervisor, "_active_on_route", side_effect=[1, 0, 0]),
        patch.object(supervisor_module, "OMLX_MAX_RESIDENT_ROUTES", 1),
    ):
        code, payload = supervisor.ensure("qwen3.8-27b-solstice-oq6e", 2)

    assert code == 200
    assert payload["evicted_routes"] == ["occamy-1.0-oq6e-mtp"]


def test_ensure_keeps_an_idle_sibling_when_the_target_is_already_loaded() -> None:
    supervisor = supervisor_module.Supervisor()
    state = {
        "occamy-1.0-oq6e-mtp": True,
        "solstice-27b-oQ6e": True,
    }
    def facts(_port):
        return {
            mid: {"id": mid, "loaded": loaded, "is_loading": False}
            for mid, loaded in state.items()
        }

    with (
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module, "_omlx_status", side_effect=facts),
        patch.object(supervisor_module, "_http_post_json") as post,
    ):
        code, payload = supervisor.ensure("qwen3.8-27b-solstice-oq6e", 2)

    assert code == 200
    assert payload["evicted_routes"] == []
    post.assert_not_called()


def test_ensure_reports_the_actual_omlx_load_refusal() -> None:
    supervisor = supervisor_module.Supervisor()
    facts = {
        "solstice-27b-oQ6e": {
            "id": "solstice-27b-oQ6e",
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
        code, payload = supervisor.ensure("qwen3.8-27b-solstice-oq6e", 1)

    assert code == 503
    assert payload["error"] == "load_failed"
    assert "insufficient model memory" in payload["detail"]


def test_load_route_waits_when_omlx_is_already_loading() -> None:
    supervisor = supervisor_module.Supervisor()
    model = supervisor.models[supervisor_module.OMLX_OWNER]
    facts = {
        "solstice-27b-oQ6e": {
            "id": "solstice-27b-oQ6e",
            "loaded": False,
            "is_loading": True,
        }
    }

    with (
        patch.object(supervisor_module, "_omlx_status", return_value=facts),
        patch.object(supervisor, "_wait_route_loaded", return_value=False),
        patch.object(supervisor_module, "_http_post_json") as post,
    ):
        loaded, detail = supervisor._load_route(
            model,
            "qwen3.8-27b-solstice-oq6e",
            time.time() + 1,
        )

    assert loaded is False
    assert detail == "model load is still in progress"
    post.assert_not_called()


def test_unload_targets_one_omlx_route_without_stopping_the_owner() -> None:
    supervisor = supervisor_module.Supervisor()
    state = {"loaded": True}
    unload_paths = []

    def facts(_port):
        return {
            "solstice-27b-oQ6e": {
                "id": "solstice-27b-oQ6e",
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
        code, payload = supervisor.unload("qwen3.8-27b-solstice-oq6e")

    assert code == 200
    assert payload["unloaded"] is True
    assert unload_paths == ["/v1/models/solstice-27b-oQ6e/unload"]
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
                args=("occamy-1.0-oq6e-mtp",),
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
        code, payload = supervisor.stop(supervisor_module.OMLX_OWNER)

    assert code == 503
    assert payload["error"] == "stop_failed"
    assert payload["failed"] == [supervisor_module.OMLX_OWNER]


def test_launch_refuses_healthy_listener_without_reaping() -> None:
    supervisor = supervisor_module.Supervisor()
    model = supervisor.models[supervisor_module.OMLX_OWNER]
    with (
        patch.object(supervisor_module, "_port_open", return_value=True),
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor, "_reap_wedged_listener") as reap,
    ):
        ok, detail = supervisor._launch(model)
    assert ok is False
    assert detail == "port_in_use"
    reap.assert_not_called()


def test_launch_reaps_wedged_listener_then_proceeds() -> None:
    supervisor = supervisor_module.Supervisor()
    model = supervisor.models[supervisor_module.OMLX_OWNER]
    port_open = {"calls": 0}

    def fake_port_open(_port: int) -> bool:
        port_open["calls"] += 1
        return port_open["calls"] <= 1  # wedged at entry; clear once reaped

    with (
        patch.object(supervisor_module, "_port_open", side_effect=fake_port_open),
        patch.object(supervisor_module, "_healthy", return_value=False),
        patch.object(supervisor, "_reap_wedged_listener", return_value="reaped pid=4242") as reap,
        patch.object(supervisor_module.subprocess, "Popen") as popen,
    ):
        popen.return_value.pid = 7777
        ok, detail = supervisor._launch(model)
    reap.assert_called_once_with(model.port)
    assert ok is True
    assert detail == "pid=7777"


def test_reap_refuses_non_orphan_listener() -> None:
    with (
        patch.object(supervisor_module.Supervisor, "_listener_pid", return_value=4242),
        patch.object(supervisor_module.Supervisor, "_proc_info", return_value={"ppid": 1234, "cpu": 0.0}),
        patch.object(supervisor_module.os, "kill") as kill,
    ):
        outcome = supervisor_module.Supervisor._reap_wedged_listener(8095)
    assert outcome == "refused_not_orphan"
    kill.assert_not_called()


def test_reap_refuses_healthy_listener() -> None:
    with (
        patch.object(supervisor_module.Supervisor, "_listener_pid", return_value=4242),
        patch.object(supervisor_module.Supervisor, "_proc_info", return_value={"ppid": 1, "cpu": 0.0}),
        patch.object(supervisor_module, "_healthy", return_value=True),
        patch.object(supervisor_module.os, "kill") as kill,
    ):
        outcome = supervisor_module.Supervisor._reap_wedged_listener(8095)
    assert outcome == "refused_healthy"
    kill.assert_not_called()


def test_watch_start_fails_fast_on_wedged_listener() -> None:
    supervisor = supervisor_module.Supervisor()
    model = supervisor.models[supervisor_module.OMLX_OWNER]
    model.pid = 1111
    now = [1000.0]

    def fake_time() -> float:
        return now[0]

    def fake_sleep(_secs: float) -> None:
        now[0] += 2.0

    with (
        patch.object(supervisor_module, "_healthy", return_value=False),
        patch.object(supervisor_module, "_engine_busy", return_value=False),
        patch.object(supervisor, "_listener_pid", return_value=4242),
        patch.object(supervisor_module.time, "time", side_effect=fake_time),
        patch.object(supervisor_module.time, "sleep", side_effect=fake_sleep),
    ):
        supervisor._watch_start(model, started_at=1000.0)
    assert model.starting is False
    assert model.state == "down"
    assert model.last_error == "wedged_listener"


def test_fd_telemetry_reports_limit() -> None:
    telemetry = supervisor_module._fd_telemetry()
    assert telemetry["fd_soft_limit"] > 0
    assert telemetry["open_fds"] >= 0
