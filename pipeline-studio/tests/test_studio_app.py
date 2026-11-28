"""Pipeline Studio 2.0.0: the moved studio backend mounted in the one app (R30 M1).

Runs the real aiohttp app on a loopback test server, as the gateway reaches it: the
studio routes under /api/studio/, the capability route, the run-controls gate, the
walk over every registered route and the engine lookup. Every helper and process is
faked; one test starts the real entry point and reads /health.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import importlib.machinery
import importlib.util
import json
import os
import signal
import socket
import subprocess
import sys
import time
import types
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from aiohttp.test_utils import TestClient, TestServer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_support import APP  # noqa: E402
from test_server_config import fixture_repo, load_server  # noqa: E402

SECRET = "test-only-proxy-secret"
SESSION = "zz-armada-probe-session"
FEATURES = ("os.killpg", "os.setsid", "signal.SIGKILL", "os.O_NOFOLLOW", "fcntl")
UNAVAILABLE = {"error": "run_controls_unavailable", "message": "Mac/Linux only",
               "detail": "Run controls (start, save, edit, retake, review and publish) need macOS or Linux "
                         "process groups and file locks, which this host does not have. Every view still "
                         "reads; GET /apps/pipeline-studio/api/capabilities lists what is missing."}
# Every studio route that starts, writes or needs a POSIX feature (route-map.tsv).
GATED = {
    ("POST", "/studio/ai-propose"), ("POST", "/studio/save"), ("POST", "/studio/start"),
    ("POST", "/studio/recover"), ("POST", "/studio/retake"),
    ("POST", "/studio/storyboard/create"), ("POST", "/studio/storyboard/edit"),
    ("POST", "/studio/storyboard/generate"), ("POST", "/studio/storyboard/retake"),
    ("POST", "/studio/storyboard/shot-asset"),  # R31 T6: the per-shot asset chip write
    ("POST", "/studio/compare/plan"), ("POST", "/studio/compare/start"), ("POST", "/studio/compare/use"),
    ("POST", "/studio/history/plan"), ("POST", "/studio/history/check"),
    ("POST", "/studio/history/save"), ("POST", "/studio/history/start"),
    ("GET", "/studio/history/catalog"), ("GET", "/studio/history/run"),
    # R31 Q: gates + the A/V review queue (tests/test_studio_review_routes.py)
    ("GET", "/studio/gates"), ("POST", "/studio/gates/decide"),
    ("GET", "/studio/review-queue"), ("POST", "/studio/review-queue/decide"),
    ("GET", "/studio/review-queue/media"),
    # R31 P10: the asset write route and the publish routes (tests/test_studio_publish_routes.py)
    ("POST", "/studio/assets/create"), ("POST", "/studio/assets/reuse"),
    ("POST", "/studio/publish/draft"), ("POST", "/studio/publish/confirm"), ("POST", "/studio/publish/upload"),
    # R31 P10 fix round 1: the packaging build (tests/test_studio_packaging_route.py)
    ("POST", "/studio/packaging/build"),
    ("POST", "/studio/analytics/normalize"),  # R31 L11: the analytics export write
}


def sign(method: str, target: str, body: bytes = b"", secret: str = SECRET) -> str:
    ts = int(time.time())
    message = f"{ts}:{method}:{target}:{hashlib.sha256(body).hexdigest()}"
    return f"{ts}:{hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()}"


def host_missing() -> list[str]:
    present = {
        "os.killpg": hasattr(os, "killpg"),
        "os.setsid": hasattr(os, "setsid"),
        "signal.SIGKILL": hasattr(signal, "SIGKILL"),
        "os.O_NOFOLLOW": hasattr(os, "O_NOFOLLOW"),
        "fcntl": importlib.util.find_spec("fcntl") is not None,
    }
    return [name for name in FEATURES if not present[name]]


def engine_repo(root: Path) -> Path:
    """A Pipeline Studio fixture repository that also holds the two engine entry files."""
    repo = fixture_repo(root)
    (repo / "tools").mkdir()
    for name in ("studio_control.py", "session_workspace.py"):
        (repo / "tools" / name).write_text("raise SystemExit('fixture')\n", encoding="utf-8")
    return repo.resolve()


@pytest.fixture
def studio(tmp_path, monkeypatch):
    repo = engine_repo(tmp_path / "video-pipeline")
    monkeypatch.setenv("PIPELINE_STUDIO_REPO", str(repo))
    monkeypatch.setenv("PIPELINE_STUDIO_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("KIROCREW_PROXY_SECRET", SECRET)
    monkeypatch.setenv("STUDIO_PYTHON", sys.executable)
    monkeypatch.setenv("STUDIO_SESSION_ID", SESSION)
    for name in ("PIPELINE_ROOT", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    return types.SimpleNamespace(server=load_server(), repo=repo, monkeypatch=monkeypatch)


def serve(studio, scenario, setup=None):
    """Build a fresh app, let ``setup`` patch its studio module, run ``scenario(client, history)``."""
    app = studio.server.create_app()
    history = app[studio.server.studio_bridge.HISTORY_KEY]
    if setup is not None:
        setup(history)

    async def go():
        async with TestClient(TestServer(app)) as client:
            return await scenario(client, history)

    return asyncio.run(go())


async def fetch(client, method, target, payload=None, *, signed=True, header=None):
    body = b"" if payload is None else json.dumps(payload).encode()
    headers = {}
    if signed:
        headers["X-KiroCrew-Proxy"] = header or sign(method, target, body)
    response = await client.request(method, target, data=body if method != "GET" else None, headers=headers)
    raw = await response.read()
    try:
        value = json.loads(raw)
    except ValueError:
        value = raw.decode("utf-8", "replace")
    return response.status, value


def forbid_work(history):
    def refuse(*_args, **_kwargs):
        raise AssertionError("a helper, launch or process was reached")
    base = history.base
    for module, name in ((base, "invoke_helper"), (base, "launch_run"), (base, "launch_recovery"),
                         (base, "launch_retake"), (base, "launch_batch"), (history, "invoke_history"),
                         (history, "launch_history")):
        setattr(module, name, refuse)
    base.subprocess = types.SimpleNamespace(run=refuse, Popen=refuse, DEVNULL=None, PIPE=None,
                                            TimeoutExpired=subprocess.TimeoutExpired)


def without_posix(monkeypatch):
    """Make this host lack a POSIX feature: real on Windows, simulated elsewhere."""
    if not host_missing():
        monkeypatch.delattr(os, "killpg")


def with_posix(monkeypatch):
    """Simulate a Mac/Linux host: every probed feature present."""
    monkeypatch.setattr(os, "killpg", lambda _pid, _sig: None, raising=False)
    monkeypatch.setattr(os, "setsid", lambda: 0, raising=False)
    monkeypatch.setattr(signal, "SIGKILL", 9, raising=False)
    monkeypatch.setattr(os, "O_NOFOLLOW", 0, raising=False)
    fake = types.ModuleType("fcntl")
    fake.__spec__ = importlib.machinery.ModuleSpec("fcntl", None)
    monkeypatch.setitem(sys.modules, "fcntl", fake)


def payload_for(route):
    return {} if route[0] == "POST" else None


def target_for(route):
    # A query the test client sends byte-for-byte (it would rewrite %3A), so the signature matches.
    return "/api" + route[1] + ("?run_id=studio-x" if route[1] == "/studio/history/run" else "")


# --------------------------------------------------------------------------- capabilities


def test_capabilities_reports_this_hosts_real_posix_features(studio):
    async def scenario(client, _history):
        return (await fetch(client, "GET", "/api/capabilities"),
                await fetch(client, "GET", "/api/capabilities", signed=False))

    (status, body), (unsigned, _) = serve(studio, scenario)
    missing = host_missing()
    assert status == 200
    assert body == {"run_controls": not missing, "platform": sys.platform,
                    "reason": "Mac/Linux only" if missing else None, "missing": missing}
    assert unsigned == 401
    if sys.platform == "win32":
        assert body == {"run_controls": False, "platform": "win32", "reason": "Mac/Linux only",
                        "missing": ["os.killpg", "os.setsid", "signal.SIGKILL", "os.O_NOFOLLOW", "fcntl"]}


def test_capabilities_on_a_simulated_posix_host_enable_run_controls(studio):
    with_posix(studio.monkeypatch)

    async def scenario(client, _history):
        return await fetch(client, "GET", "/api/capabilities")

    assert serve(studio, scenario) == (200, {"run_controls": True, "platform": sys.platform,
                                             "reason": None, "missing": []})


def test_each_missing_feature_alone_disables_run_controls(studio):
    for name in FEATURES:
        with pytest.MonkeyPatch.context() as patch:
            with_posix(patch)
            if name == "fcntl":
                patch.setattr(importlib.util, "find_spec",
                              lambda module, *a, _real=importlib.util.find_spec: None if module == "fcntl" else _real(module, *a))
            else:
                owner, attr = name.split(".")
                patch.delattr(os if owner == "os" else signal, attr)
            assert studio.server.studio_bridge.probe() == {
                "run_controls": False, "platform": sys.platform, "reason": "Mac/Linux only", "missing": [name]}


# --------------------------------------------------------------------------- the 501 gate


def test_run_control_routes_answer_501_after_auth_without_posix_features(studio):
    without_posix(studio.monkeypatch)

    async def scenario(client, _history):
        out = {}
        for route in sorted(GATED):
            target = target_for(route)
            out[route] = (await fetch(client, route[0], target, payload_for(route), signed=False),
                          await fetch(client, route[0], target, payload_for(route)))
        return out

    results = serve(studio, scenario, setup=forbid_work)
    assert set(results) == GATED
    for route, (unsigned, signed) in results.items():
        assert unsigned == (401, {"error": "invalid proxy signature"}), route
        assert signed == (501, UNAVAILABLE), route


def test_run_control_routes_check_the_secret_before_the_gate(studio):
    without_posix(studio.monkeypatch)
    studio.monkeypatch.delenv("KIROCREW_PROXY_SECRET")

    async def scenario(client, _history):
        return {route: await fetch(client, route[0], target_for(route), payload_for(route), signed=False)
                for route in sorted(GATED)}

    for route, answer in serve(studio, scenario, setup=forbid_work).items():
        assert answer == (503, {"error": "proxy authentication is not configured"}), route


def test_run_control_routes_reach_their_launch_on_a_posix_host(studio):
    with_posix(studio.monkeypatch)
    calls = []

    def setup(history):
        history.base.launch_run = lambda draft_id, approvals=None: calls.append(("start", draft_id)) or {
            "run_id": "studio:" + "b" * 32, "status": "submitted"}
        history.invoke_history = lambda action, payload, **kw: calls.append(("history", action)) or {"ok": action}

    async def scenario(client, _history):
        return (await fetch(client, "POST", "/api/studio/start", {"draft_id": "a" * 32}),
                await fetch(client, "GET", "/api/studio/history/catalog"))

    started, catalog = serve(studio, scenario, setup=setup)
    assert started == (200, {"run_id": "studio:" + "b" * 32, "status": "submitted"})
    assert catalog == (200, {"ok": "catalog"})
    assert calls == [("start", "a" * 32), ("history", "catalog")]


def test_read_routes_still_work_without_posix_features(studio):
    without_posix(studio.monkeypatch)
    calls = []

    def setup(history):
        history.base.invoke_helper = lambda action, payload, **kw: calls.append((action, payload, kw)) or {"ok": action}

    async def scenario(client, _history):
        return [await fetch(client, "GET", "/api/studio/snapshot"),
                await fetch(client, "GET", "/api/studio/model-options"),
                await fetch(client, "GET", "/api/studio/storyboard"),
                await fetch(client, "GET", "/api/studio/compare"),
                await fetch(client, "POST", "/api/studio/validate", {"workflow_id": "brief:x", "edits": []}),
                await fetch(client, "POST", "/api/studio/video-quote", {"draft_id": "a" * 32})]

    answers = serve(studio, scenario, setup=setup)
    assert answers == [(200, {"ok": "snapshot"}), (200, {"ok": "model-options"}),
                       (200, {"ok": "storyboard-list"}), (200, {"ok": "compare-list"}),
                       (200, {"ok": "validate"}), (200, {"ok": "video-quote"})]
    assert [c[0] for c in calls] == ["snapshot", "model-options", "storyboard-list", "compare-list",
                                     "validate", "video-quote"]


def test_the_gate_covers_every_write_and_launch_route_the_backend_dispatches(studio):
    async def scenario(_client, history):
        return history

    history = serve(studio, scenario)
    base = history.base
    dispatched = {("POST", route) for route, (_a, _v, mode) in base.STUDIO_POST_ROUTES.items() if mode != "read"}
    dispatched |= {("POST", r) for r in ("/studio/save", "/studio/start", "/studio/recover", "/studio/retake",
                                         "/studio/ai-propose")}
    dispatched |= {("POST", "/studio/history/" + a) for a in ("plan", "check", "save", "start")}
    dispatched |= {("GET", "/studio/history/catalog"), ("GET", "/studio/history/run")}
    dispatched |= {("GET", "/studio/gates"), ("POST", "/studio/gates/decide"), ("GET", "/studio/review-queue"),
                   ("POST", "/studio/review-queue/decide"), ("GET", "/studio/review-queue/media")}
    dispatched |= {("POST", "/studio/publish/confirm"), ("POST", "/studio/publish/upload")}  # R31 P10
    assert studio.server.studio_bridge.GATED == frozenset(dispatched) == frozenset(GATED)


# --------------------------------------------------------------------------- auth walk


EXPECTED_ROUTES = {
    ("GET", "/health"), ("HEAD", "/health"),
    ("GET", "/api/status"), ("HEAD", "/api/status"),
    ("GET", "/api/workflows"), ("HEAD", "/api/workflows"),
    ("GET", "/api/source-work"), ("HEAD", "/api/source-work"),
    ("GET", "/api/canaries"), ("HEAD", "/api/canaries"),
    ("GET", "/api/file"), ("HEAD", "/api/file"),
    ("GET", "/api/capabilities"), ("HEAD", "/api/capabilities"),
    ("GET", "/api/board"), ("HEAD", "/api/board"),
    ("GET", "/api/board/presets"), ("HEAD", "/api/board/presets"),
    ("GET", "/api/board/media"), ("HEAD", "/api/board/media"),
    ("GET", "/api/board/jobs"), ("HEAD", "/api/board/jobs"),
    ("POST", "/api/board/launch"),
    ("GET", "/api/studio"), ("POST", "/api/studio"), ("PUT", "/api/studio"),
    ("GET", "/api/studio/{tail}"), ("POST", "/api/studio/{tail}"), ("PUT", "/api/studio/{tail}"),
}


def test_every_registered_route_refuses_an_unsigned_request(studio):
    async def scenario(client, history):
        routes = {(r.method, r.resource.canonical) for r in client.server.app.router.routes()}
        out = {}
        for method, canonical in sorted(routes):
            target = canonical.replace("{tail}", "snapshot")
            payload = {} if method in ("POST", "PUT") else None
            out[(method, canonical)] = await fetch(client, method, target, payload, signed=False)
        return routes, out

    routes, answers = serve(studio, scenario, setup=forbid_work)
    assert routes == EXPECTED_ROUTES
    for (method, canonical), (status, body) in answers.items():
        if canonical == "/health":
            assert status == 200, method
            if method == "GET":
                assert set(body) == {"ok", "app", "ts"} and body["ok"] is True and body["app"] == "pipeline-studio"
        elif method == "PUT":
            assert (status, body) == (405, {"error": "method not allowed"}), canonical
        else:
            assert status == 401, (method, canonical)


def test_studio_routes_fail_closed_without_a_secret_while_read_only_routes_keep_dev_loopback(studio):
    studio.monkeypatch.delenv("KIROCREW_PROXY_SECRET")

    async def scenario(client, _history):
        return (await fetch(client, "GET", "/api/studio/snapshot", signed=False),
                await fetch(client, "GET", "/api/status", signed=False),
                await fetch(client, "GET", "/api/capabilities", signed=False))

    studio_answer, status_answer, caps = serve(studio, scenario, setup=forbid_work)
    assert studio_answer == (503, {"error": "proxy authentication is not configured"})
    assert status_answer[0] == 200  # 1.2.1: a manual dev start serves loopback callers
    assert caps[0] == 200


def test_a_signed_studio_post_is_one_shot(studio):
    def setup(history):
        history.base.invoke_helper = lambda action, payload, **kw: {"ok": action}

    async def scenario(client, _history):
        body = {"workflow_id": "brief:x", "edits": []}
        header = sign("POST", "/api/studio/validate", json.dumps(body).encode())
        return (await fetch(client, "POST", "/api/studio/validate", body, header=header),
                await fetch(client, "POST", "/api/studio/validate", body, header=header))

    first, replay = serve(studio, scenario, setup=setup)
    assert first == (200, {"ok": "validate"})
    assert replay == (401, {"error": "invalid proxy signature"})


def test_the_signature_binds_the_target_the_backend_receives(studio):
    def setup(history):
        history.base.invoke_helper = lambda action, payload, **kw: {"ok": action}

    async def scenario(client, _history):
        wrong = sign("GET", "/apps/pipeline-studio/api/studio/snapshot")
        return (await fetch(client, "GET", "/api/studio/snapshot", header=wrong),
                await fetch(client, "GET", "/api/studio/snapshot?x=1", header=sign("GET", "/api/studio/snapshot")),
                await fetch(client, "GET", "/api/studio/snapshot"))

    assert serve(studio, scenario, setup=setup) == (
        (401, {"error": "invalid proxy signature"}), (401, {"error": "invalid proxy signature"}),
        (200, {"ok": "snapshot"}))


# --------------------------------------------------------------------------- engine lookup


def test_the_pipeline_root_is_pipeline_studios_own_repository(studio, tmp_path):
    async def scenario(_client, history):
        return history

    history = serve(studio, scenario)
    assert history.base._configured_root() == studio.repo
    other = engine_repo(tmp_path / "other-pipeline")
    studio.monkeypatch.setenv("PIPELINE_ROOT", str(other))
    with pytest.raises(history.base.ApiError, match="different folders"):
        history.base._configured_root()
    studio.monkeypatch.setenv("PIPELINE_ROOT", str(studio.repo))
    assert history.base._configured_root() == studio.repo


def test_the_studio_config_lives_in_the_apps_data_folder(studio, tmp_path):
    async def scenario(_client, history):
        return history

    history = serve(studio, scenario)
    assert history.base.CONFIG_PATH == tmp_path / "data" / "studio-config.json"
    assert history.base.APP_ROOT == APP


# --------------------------------------------------------------------------- real start


def test_the_backend_imports_and_starts_on_this_host(tmp_path):
    repo = engine_repo(tmp_path / "video-pipeline")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    env = {k: v for k, v in os.environ.items() if k not in ("PIPELINE_ROOT", "PIPELINE_STUDIO_DATA_DIR")}
    env.update(PIPELINE_STUDIO_REPO=str(repo), PIPELINE_STUDIO_DATA_DIR=str(tmp_path / "data"),
               KIROCREW_PROXY_SECRET=SECRET, PORT=str(port), PYTHONDONTWRITEBYTECODE="1")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # loopback, never a proxy
    proc = subprocess.Popen([sys.executable, "-B", str(APP / "backend" / "server.py")], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        deadline = time.time() + 45
        health = None
        while time.time() < deadline and health is None:
            if proc.poll() is not None:
                pytest.fail("backend exited: " + proc.stderr.read().decode("utf-8", "replace"))
            try:
                with opener.open(f"http://127.0.0.1:{port}/health", timeout=2) as resp:
                    health = (resp.status, json.loads(resp.read()))
            except (urllib.error.URLError, ConnectionError, OSError):
                time.sleep(0.3)
        assert health is not None and health[0] == 200 and health[1]["app"] == "pipeline-studio"
        for path in ("/api/capabilities", "/api/studio/snapshot"):
            with pytest.raises(urllib.error.HTTPError) as refused:
                opener.open(f"http://127.0.0.1:{port}{path}", timeout=5)
            assert refused.value.code == 401, path
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=15)
        proc.stderr.close()


# --------------------------------------------------------------------------- package


def manifest():
    return json.loads((APP / "app.json").read_text(encoding="utf-8"))


def test_manifest_declares_the_run_path_permissions_exactly(studio):
    async def scenario(_client, history):
        return history

    history = serve(studio, scenario)
    m = manifest()
    # Restated from the repository's VPC manifest test with Pipeline Studio 2.2.0's values.
    assert m["version"] == history.base.APP_VERSION == "2.2.0"
    assert m["displayName"] == "Pipeline Studio"
    assert "defaultEnabled" not in m
    assert m["minKiroCrewVersion"] == "0.8.0"
    assert m["permissions"] == {
        "api": ["/apps/pipeline-studio/api", "/apps/pipeline-studio/api/*"],
        "storage": True,
        "network": True,
        "spawn": False,
        "mcpTools": ["@kirocrew-dashboard/chat_folder_tree", "@kirocrew-dashboard/chat_folder_create",
                     # R33: the six the agents already held, now declared too (advisory, not gated).
                     "@kirocrew-dashboard/session_create", "@kirocrew-dashboard/session_send",
                     "@kirocrew-work/work_brief", "@kirocrew-work/work_report",
                     "@kirocrew-work/work_ledger_read", "@kirocrew-work/work_ledger_record"],
    }
    assert m["backend"] == {"entryPoint": "backend/server.py", "port": 9171, "healthCheck": "/health",
                            "routes": "/apps/pipeline-studio/api"}
    assert "platform" not in m  # any OS: run controls answer 501 where POSIX features are missing
    assert {"setup/session-folders", "skills/pipeline-operations"} <= set(m["skills"])
    assert "agents/pipeline-studio-conductor.json" in m["agents"]
    text = "\n".join(m["configuration"])
    for needle in ("data/config.json", "PIPELINE_STUDIO_REPO", "STUDIO_PYTHON", "STUDIO_SESSION_ID",
                   "data/studio-config.json", "KIROCREW_PROXY_SECRET", "/apps/pipeline-studio/api/studio/",
                   "/apps/pipeline-studio/api/capabilities", "501"):
        assert needle in text, needle
    assert "video-pipeline-control" not in text


def test_the_pipeline_operations_skill_ships_with_the_app():
    text = (APP / "skills" / "pipeline-operations" / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---\nname: pipeline-operations\n")


def test_the_security_posture_names_every_new_route_and_is_linked(studio):
    async def scenario(_client, history):
        return history

    history = serve(studio, scenario)
    doc = (APP / "docs" / "SECURITY-POSTURE.md").read_text(encoding="utf-8")
    readme = (APP / "README.md").read_text(encoding="utf-8")
    assert "(docs/SECURITY-POSTURE.md)" in readme
    posts = set(history.base.STUDIO_POST_ROUTES) | {
        "/studio/validate", "/studio/ai-propose", "/studio/local-video", "/studio/model-settings",
        "/studio/save", "/studio/video-quote", "/studio/cloud-check", "/studio/start", "/studio/recover",
        "/studio/retake", "/studio/history/plan", "/studio/history/save", "/studio/history/check",
        "/studio/history/start"}
    for route in sorted(posts):
        assert f"`POST /apps/pipeline-studio/api{route}`" in doc, route
    assert "`GET /apps/pipeline-studio/api/capabilities`" in doc
    for permission in ("`network`", "`spawn`", "`storage`", "`mcpTools`", "`api`"):
        assert permission in doc, permission


def test_configuration_sends_operators_to_the_history_doc_in_the_configured_pipeline():
    """R30 F-3: the Pipeline Studio half of the history-doc pointer. The repo half is
    tests/test_docs_current_defaults.py::test_history_doc_is_the_one_pipeline_studio_configuration_names."""
    m = json.loads((APP / "app.json").read_text(encoding="utf-8"))
    named = [line for line in m["configuration"] if "MODEL_FIRST_HISTORY_WORKFLOW" in line]
    assert named == [(
        "The History & biography workflow uses backend-authored compatible choices. Hosted speech additionally "
        "requires operator-configured remote-TTS permission, a draft-bound approval and an existing shared speech "
        "allowance. See docs/MODEL_FIRST_HISTORY_WORKFLOW.md in the configured pipeline."
    )]
