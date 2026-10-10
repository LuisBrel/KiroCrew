"""R16 H4: the tutor settings route of the hook contract.

GET /tutor/settings answers the full object with defaults; POST takes any subset and
answers the full object; unknown keys and bad values are refused (400 = ValueError).
Stored under <app data>/tutor/settings.json with an atomic replace under a lock.
Offline: a temp app data root, no hub needed by the route itself.
"""
from __future__ import annotations

import json
import sys
import threading
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import server  # noqa: E402
import study_timer  # noqa: E402
import tutor_routes  # noqa: E402

DEFAULTS = {"offers": "ask", "pack": "ask", "pack_on_idle": False, "idle_minutes": 20}


@pytest.fixture
def data(monkeypatch, tmp_path):
    root = tmp_path / "data"
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    return root


def call(method, target, payload=None):
    parsed = urlsplit(target)
    parts = [unquote(x) for x in parsed.path.split("/") if x]
    if parts and parts[0] == "api":
        parts.pop(0)
    assert tutor_routes.handles(parts), target
    return tutor_routes.dispatch_tutor(None, method, parts, payload if payload is not None else {}, parsed.query)


def settings_file(root):
    return root / "tutor" / "settings.json"


def test_get_answers_the_defaults_and_writes_nothing(data):
    assert call("GET", "/api/tutor/settings") == DEFAULTS
    assert not settings_file(data).exists()


def test_post_merges_a_partial_update_and_answers_the_full_object(data):
    assert call("POST", "/api/tutor/settings", {"pack": "auto"}) == {**DEFAULTS, "pack": "auto"}
    out = call("POST", "/api/tutor/settings", {"pack_on_idle": True, "idle_minutes": 45})
    assert out == {**DEFAULTS, "pack": "auto", "pack_on_idle": True, "idle_minutes": 45}
    assert call("POST", "/api/tutor/settings", {"offers": "off"})["offers"] == "off"
    assert call("GET", "/api/tutor/settings") == {"offers": "off", "pack": "auto", "pack_on_idle": True, "idle_minutes": 45}
    raw = settings_file(data).read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf") and b"\r\n" not in raw
    assert json.loads(raw)["settings"]["idle_minutes"] == 45
    # An empty subset is a no-op that still answers the full object.
    assert call("POST", "/api/tutor/settings", {}) == call("GET", "/api/tutor/settings")


@pytest.mark.parametrize("payload", [
    {"colour": "blue"}, {"offers": "sometimes"}, {"offers": True}, {"pack": "off"}, {"pack": None},
    {"pack_on_idle": "yes"}, {"pack_on_idle": 1}, {"idle_minutes": 4}, {"idle_minutes": 121},
    {"idle_minutes": 20.0}, {"idle_minutes": True}, {"idle_minutes": "20"}, {"pack": "auto", "extra": 1}])
def test_bad_values_and_unknown_keys_are_refused_and_change_nothing(data, payload):
    call("POST", "/api/tutor/settings", {"idle_minutes": 30})
    before = settings_file(data).read_bytes()
    with pytest.raises(ValueError):
        call("POST", "/api/tutor/settings", payload)
    assert settings_file(data).read_bytes() == before


def test_route_shape_is_strict(data):
    with pytest.raises(ValueError):
        call("GET", "/api/tutor/settings?x=1")
    with pytest.raises(ValueError):
        call("POST", "/api/tutor/settings?x=1", {"pack": "ask"})
    with pytest.raises(ValueError):
        tutor_routes.dispatch_tutor(None, "POST", ["tutor", "settings"], ["pack"], "")
    with pytest.raises(KeyError):
        call("DELETE", "/api/tutor/settings")
    with pytest.raises(KeyError):
        call("GET", "/api/tutor/settings/pack")


def test_a_broken_or_oversized_file_reads_as_defaults_and_a_write_repairs_it(data):
    path = settings_file(data)
    path.parent.mkdir(parents=True)
    path.write_text("{not json", encoding="utf-8")
    assert call("GET", "/api/tutor/settings") == DEFAULTS
    path.write_text(json.dumps({"settings": {"pack": "auto", "idle_minutes": 999, "offers": "auto"}}), encoding="utf-8")
    assert call("GET", "/api/tutor/settings") == {**DEFAULTS, "pack": "auto", "offers": "auto"}
    path.write_bytes(b'{"settings": {"pack": "auto"}, "pad": "' + b"x" * (32 * 1024) + b'"}')
    assert call("GET", "/api/tutor/settings") == DEFAULTS
    assert call("POST", "/api/tutor/settings", {"pack_on_idle": True}) == {**DEFAULTS, "pack_on_idle": True}
    assert path.stat().st_size < 1024


def test_concurrent_writes_and_reads_never_fail_or_lose_a_key(data):
    errors, barrier = [], threading.Barrier(8)
    plan = [("offers", ["off", "ask", "auto"]), ("pack", ["auto", "ask"]),
            ("pack_on_idle", [True, False]), ("idle_minutes", [5, 60, 120])]

    def writer(i):
        key, values = plan[i % len(plan)]
        barrier.wait()
        try:
            for n in range(25):
                out = call("POST", "/api/tutor/settings", {key: values[n % len(values)]})
                assert set(out) == set(DEFAULTS)
        except Exception as exc:  # noqa: BLE001 -- collected and asserted below
            errors.append(repr(exc))

    def reader():
        barrier.wait()
        try:
            for _ in range(50):
                assert set(call("GET", "/api/tutor/settings")) == set(DEFAULTS)
        except Exception as exc:  # noqa: BLE001
            errors.append(repr(exc))

    threads = [threading.Thread(target=writer, args=(i,)) for i in range(6)] + [threading.Thread(target=reader) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    assert not errors, errors[:3]
    final = json.loads(settings_file(data).read_text(encoding="utf-8"))["settings"]
    assert set(final) == set(DEFAULTS)
    # Each key holds the last value its writers wrote (write 25 is values[24 % len]).
    assert final["offers"] == "off" and final["pack"] == "auto" and final["pack_on_idle"] is True and final["idle_minutes"] == 5
    assert not list(settings_file(data).parent.glob("*.tmp"))


def test_server_dispatch_reaches_the_route(data):
    assert server.dispatch(object(), "GET", "/api/tutor/settings", {}) == DEFAULTS
    assert server.dispatch(object(), "POST", "/api/tutor/settings", {"pack": "auto"})["pack"] == "auto"


def test_settings_answer_over_signed_http_without_a_configured_protocol(data):
    """needs_hub: the settings never read the Learning Protocol, so they must not 503 before it is set up."""
    import hashlib
    import hmac
    import os
    import time
    from http.server import ThreadingHTTPServer
    from unittest.mock import patch
    from urllib.request import Request, urlopen

    assert server.needs_hub(["tutor", "settings"]) is False
    assert server.needs_hub(["tutor", "settings", "x"]) is True
    assert server.needs_hub(["courses", "math-analysis", "practice", "pack"]) is True
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    worker = threading.Thread(target=httpd.serve_forever, daemon=True)
    worker.start()

    def signed(method, path, body=b""):
        stamp = str(int(time.time()))
        message = f"{stamp}:{method}:{path}:{hashlib.sha256(body).hexdigest()}"
        digest = hmac.new(b"fixture", message.encode(), hashlib.sha256).hexdigest()
        return Request(f"http://127.0.0.1:{httpd.server_port}{path}", data=body or None, method=method,
                       headers={"X-KiroCrew-Proxy": f"{stamp}:{digest}", "Content-Type": "application/json"})

    try:
        with patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": "fixture"}), \
                patch("server.load_hub", side_effect=server.ConfigurationError("protocol not configured")):
            with urlopen(signed("GET", "/api/tutor/settings"), timeout=10) as ok:
                assert json.loads(ok.read()) == DEFAULTS
            body = json.dumps({"pack": "auto"}).encode()
            with urlopen(signed("POST", "/api/tutor/settings", body), timeout=10) as ok:
                assert json.loads(ok.read())["pack"] == "auto"
    finally:
        httpd.shutdown()
        httpd.server_close()
        worker.join(timeout=5)
