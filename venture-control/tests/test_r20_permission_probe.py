"""R20 W2: does KiroCrew ask before each web call? yes / no / unknown.

The probe is a PURE evaluation: it reads two values Core's own permission gate reads and
never calls the gate. ``HookManager.on_tool_call`` is not pure in Core 0.8.0.6: its
governance tier writes a ``governance_degraded`` SEL record on an evaluation error
(``hooks.py:1956``) whether or not ``uncounted_gate`` is active, and ``KiroCrewConfig.load``
can persist a config migration (``config/loader.py:906``). So neither is ever called.

Core is never imported here: each test installs a fake ``kiro_crew.hooks`` and a fake gateway
``state`` whose every callable is a trap, so a probe that calls into Core, writes a file or
imports a module fails the test.
"""
from __future__ import annotations

import asyncio
import ast
import builtins
import importlib
import importlib.util
import io
import json
import os
import pathlib
import sys
import tokenize
import types
from pathlib import Path

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

ROOT = Path(__file__).resolve().parents[1]
PROBE_FILE = ROOT / "backend" / "permission_probe.py"
SECRET = "secret-token-do-not-echo"


def load_probe(name="venture_permission_probe_test"):
    spec = importlib.util.spec_from_file_location(name, PROBE_FILE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def trap(label):
    def called(*_args, **_kwargs):
        raise AssertionError("the probe called " + label)
    return called


def stub(monkeypatch, name, **attrs):
    module = types.ModuleType(name)
    module.__dict__.update(attrs)
    monkeypatch.setitem(sys.modules, name, module)
    return module


class Config:
    """Stands in for Core's HooksConfig dataclass (plain fields)."""

    def __init__(self, globs=(), subagent_tools=False):
        self.auto_approve_tools = list(globs)
        self.auto_approve_subagent_tools = subagent_tools


class Manager:
    """Stands in for the live HookManager: its config is readable, every method is a trap."""

    on_tool_call = staticmethod(trap("HookManager.on_tool_call (the gate)"))
    watch_config = staticmethod(trap("HookManager.watch_config"))

    def __init__(self, config):
        self._config = config

    def reload(self, config):  # what Core's live config watcher does on a hooks write
        self._config = config


def fake_core(monkeypatch, *, kinds=frozenset({"read", "fetch"}), globs=(), subagent_tools=False):
    """Install a fake Core and return (hooks module, gateway app mapping)."""
    stub(monkeypatch, "kiro_crew", __path__=[])
    hooks = stub(
        monkeypatch,
        "kiro_crew.hooks",
        _READ_ONLY_TOOL_KINDS=kinds,
        HookManager=trap("HookManager()"),
        hooks_config_from_config_dict=trap("hooks_config_from_config_dict"),
        uncounted_gate=trap("uncounted_gate"),
    )
    stub(monkeypatch, "kiro_crew.config", __path__=[],
         KiroCrewConfig=types.SimpleNamespace(load=trap("KiroCrewConfig.load")))
    stub(monkeypatch, "kiro_crew.sel", sel=trap("sel()"))
    manager = Manager(Config(globs, subagent_tools))
    state = types.SimpleNamespace(context_builder=types.SimpleNamespace(hooks=manager))
    return hooks, {"state": state}


def answers(result):
    return {row["kind"]: row["asks"] for row in result["kinds"]}


def reasons(result):
    return {row["kind"]: row["reason"] for row in result["kinds"]}


# ── the tri-state ─────────────────────────────────────────────────────────────
#
# VW ruling (R20 W3): a tool's answer is yes or no only when it holds for EVERY kind kiro-cli
# could stamp on that tool, including no kind (Core then decides on the call's title). Core
# documents web_fetch's kind as "fetch" (platform/governance.py:482-483) and documents none for
# web_search, so web_search is unknown from settings alone.

def test_read_only_fetch_is_auto_approved_and_search_kind_is_unproven(monkeypatch):
    _hooks, app = fake_core(monkeypatch)
    result = load_probe().probe(app)
    assert answers(result) == {"fetch": "no", "search": "unknown"}
    assert reasons(result) == {"fetch": "kind_auto_approved", "search": "kind_unproven"}


def test_a_core_that_does_not_list_fetch_asks_for_fetch(monkeypatch):
    _hooks, app = fake_core(monkeypatch, kinds=frozenset({"read"}))
    result = load_probe().probe(app)
    assert answers(result) == {"fetch": "yes", "search": "unknown"}
    assert reasons(result) == {"fetch": "kind_asks", "search": "kind_unproven"}


@pytest.mark.parametrize("kinds", [frozenset({"read"}), frozenset({"read", "fetch"}),
                                   frozenset({"read", "fetch", "search"}), frozenset({"search"}),
                                   frozenset({"read", "fetch", "search", "other", "execute"})])
def test_search_stays_unknown_whatever_cores_kind_list_says(monkeypatch, kinds):
    # Even a Core that lists "search" as read-only proves nothing: web_search may carry another
    # kind, or none, and with none the title heuristic decides.
    _hooks, app = fake_core(monkeypatch, kinds=kinds)
    result = load_probe().probe(app)
    assert answers(result)["search"] == "unknown"
    assert reasons(result)["search"] == "kind_unproven"


def test_a_tool_that_may_carry_no_kind_is_unknown(monkeypatch):
    _hooks, app = fake_core(monkeypatch)
    probe = load_probe()
    monkeypatch.setitem(probe.STAMPED_KINDS, "web_fetch", ("fetch", ""))
    result = probe.probe(app)
    assert answers(result)["fetch"] == "unknown" and reasons(result)["fetch"] == "kind_unproven"


def test_a_tool_whose_possible_kinds_disagree_is_unknown(monkeypatch):
    _hooks, app = fake_core(monkeypatch)
    probe = load_probe()
    monkeypatch.setitem(probe.STAMPED_KINDS, "web_fetch", ("fetch", "other"))
    result = probe.probe(app)
    assert answers(result)["fetch"] == "unknown" and reasons(result)["fetch"] == "kind_unproven"


def test_every_possible_kind_agreeing_gives_the_answer(monkeypatch):
    _hooks, app = fake_core(monkeypatch, kinds=frozenset({"read", "fetch"}))
    probe = load_probe()
    monkeypatch.setitem(probe.STAMPED_KINDS, "web_search", ("other", "search"))
    assert answers(probe.probe(app)) == {"fetch": "no", "search": "yes"}
    monkeypatch.setitem(probe.STAMPED_KINDS, "web_search", ("read", "fetch"))
    assert answers(probe.probe(app)) == {"fetch": "no", "search": "no"}


def test_the_documented_kind_table(monkeypatch):
    probe = load_probe()
    assert probe.STAMPED_KINDS == {"web_fetch": ("fetch",), "web_search": None}


def test_operator_auto_approve_rules_make_a_listed_no_stay_and_a_yes_unknown(monkeypatch):
    _hooks, app = fake_core(monkeypatch, kinds=frozenset({"read"}), globs=("web_*",))
    result = load_probe().probe(app)
    assert answers(result) == {"fetch": "unknown", "search": "unknown"}
    assert reasons(result)["fetch"] == "rules_present"
    _hooks, app = fake_core(monkeypatch, globs=("web_*",))
    assert answers(load_probe().probe(app))["fetch"] == "no"


def test_subagent_auto_approve_makes_yes_unknown(monkeypatch):
    _hooks, app = fake_core(monkeypatch, kinds=frozenset({"read"}), subagent_tools=True)
    result = load_probe().probe(app)
    assert answers(result) == {"fetch": "unknown", "search": "unknown"}
    assert reasons(result)["fetch"] == "subagent_auto_approve_on"


def test_missing_core_module_is_unknown(monkeypatch):
    _hooks, app = fake_core(monkeypatch)
    monkeypatch.delitem(sys.modules, "kiro_crew.hooks")
    result = load_probe().probe(app)
    assert answers(result) == {"fetch": "unknown", "search": "unknown"}
    assert set(reasons(result).values()) == {"kinds_unavailable"}


def test_missing_core_value_is_unknown(monkeypatch):
    hooks, app = fake_core(monkeypatch)
    delattr(hooks, "_READ_ONLY_TOOL_KINDS")
    assert answers(load_probe().probe(app)) == {"fetch": "unknown", "search": "unknown"}


@pytest.mark.parametrize("value", ["fetch", "read,fetch", None, 42, {1, 2}, {"fetch": True}, [b"fetch"]])
def test_malformed_core_value_is_unknown(monkeypatch, value):
    # A plain string must never pass: "fetch" in "fetch" is True.
    _hooks, app = fake_core(monkeypatch, kinds=value)
    result = load_probe().probe(app)
    assert answers(result) == {"fetch": "unknown", "search": "unknown"}
    assert set(reasons(result).values()) == {"kinds_malformed"}


@pytest.mark.parametrize("app", [{}, {"state": None}, {"state": types.SimpleNamespace()},
                                 {"state": types.SimpleNamespace(context_builder=None)},
                                 {"state": types.SimpleNamespace(context_builder=types.SimpleNamespace(hooks=None))},
                                 None])
def test_unreadable_live_rules_make_yes_unknown_but_keep_a_proven_no(monkeypatch, app):
    hooks, _app = fake_core(monkeypatch)
    probe = load_probe()
    result = probe.probe(app)
    assert answers(result) == {"fetch": "no", "search": "unknown"}
    hooks._READ_ONLY_TOOL_KINDS = frozenset({"read"})
    result = probe.probe(app)
    assert answers(result) == {"fetch": "unknown", "search": "unknown"}
    assert reasons(result)["fetch"] == "rules_unavailable"


@pytest.mark.parametrize("globs,flag", [("web_*", False), ([1], False), (None, False), ([], "false"), ([], None)])
def test_malformed_live_rules_are_unknown(monkeypatch, globs, flag):
    _hooks, app = fake_core(monkeypatch, kinds=frozenset({"read"}))
    config = app["state"].context_builder.hooks._config
    config.auto_approve_tools, config.auto_approve_subagent_tools = globs, flag
    result = load_probe().probe(app)
    assert answers(result) == {"fetch": "unknown", "search": "unknown"}
    assert reasons(result)["fetch"] == "rules_malformed"


# ── adaptivity: change a Core value, not Venture code ─────────────────────────

def test_changing_cores_read_only_kinds_flips_the_answer(monkeypatch):
    hooks, app = fake_core(monkeypatch)
    probe = load_probe()
    assert answers(probe.probe(app)) == {"fetch": "no", "search": "unknown"}
    hooks._READ_ONLY_TOOL_KINDS = frozenset({"read"})            # a Core release narrows it
    assert answers(probe.probe(app)) == {"fetch": "yes", "search": "unknown"}
    hooks._READ_ONLY_TOOL_KINDS = frozenset({"read", "fetch", "search"})  # ...or widens it
    assert answers(probe.probe(app)) == {"fetch": "no", "search": "unknown"}


def test_a_live_hooks_reload_flips_the_answer(monkeypatch):
    _hooks, app = fake_core(monkeypatch, kinds=frozenset({"read"}))
    probe = load_probe()
    assert answers(probe.probe(app))["fetch"] == "yes"
    app["state"].context_builder.hooks.reload(Config(globs=("web_fetch",)))
    assert answers(probe.probe(app))["fetch"] == "unknown"
    app["state"].context_builder.hooks.reload(Config())
    assert answers(probe.probe(app))["fetch"] == "yes"


# ── purity: no call into Core, no write, no import ────────────────────────────

def test_probe_calls_nothing_writes_nothing_and_imports_nothing(monkeypatch):
    # Every Core callable is already a trap (see fake_core). Here any file write, open,
    # rename, directory creation or new import also fails the test.
    _hooks, app = fake_core(monkeypatch, globs=())
    probe = load_probe()
    for owner, name in ((builtins, "open"), (os, "replace"), (os, "rename"), (os, "makedirs"),
                        (os, "mkdir"), (os, "remove"), (os, "unlink"), (pathlib.Path, "write_text"),
                        (pathlib.Path, "write_bytes"), (pathlib.Path, "touch"), (pathlib.Path, "mkdir"),
                        (pathlib.Path, "open"), (importlib, "import_module")):
        monkeypatch.setattr(owner, name, trap(f"{getattr(owner, '__name__', owner)}.{name}"))
    real_import = builtins.__import__

    def no_new_imports(name, *args, **kwargs):
        if name not in sys.modules:
            raise AssertionError("the probe imported " + name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_new_imports)
    before = set(sys.modules)
    result = probe.probe(app)
    assert set(sys.modules) == before
    assert answers(result) == {"fetch": "no", "search": "unknown"}


def test_probe_source_never_reaches_the_gate_config_loader_or_audit():
    # Code only: the module docstring names these things to say why they are never used.
    tokens = tokenize.generate_tokens(io.StringIO(PROBE_FILE.read_text(encoding="utf-8")).readline)
    code, names, first_string = [], set(), True
    for token in tokens:
        if token.type == tokenize.COMMENT:
            continue
        if token.type == tokenize.STRING and first_string:
            first_string = False
            continue
        code.append(token.string)
        if token.type == tokenize.NAME:
            names.add(token.string)
    for forbidden in ("on_tool_call", "uncounted_gate", "KiroCrewConfig", "hooks_config_from_config_dict",
                      "import_module", "__import__", "sel", "emit_counter", "approve_tool", "reload",
                      "request_permission", "write_text", "write_bytes", "open", "urlopen", "__version__"):
        assert forbidden not in names, forbidden
    joined = " ".join(code)
    for forbidden in ("http://", "https://", "0.8.0"):
        assert forbidden not in joined, forbidden
    assert "kiro_crew.hooks" in PROBE_FILE.read_text(encoding="utf-8")
    tree = ast.parse(PROBE_FILE.read_text(encoding="utf-8"))
    imported = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    imported |= {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert not any(name.startswith(("kiro_crew.hooks", "kiro_crew.config", "kiro_crew.sel")) for name in imported if name)


# ── the payload ───────────────────────────────────────────────────────────────

def test_payload_shape_is_closed_and_carries_no_config(monkeypatch):
    _hooks, app = fake_core(monkeypatch, globs=("web_*", SECRET))
    result = load_probe().probe(app)
    assert set(result) == {"schema", "app", "observed_at", "source", "kinds"}
    assert result["schema"] == "venture.web-permission-probe.v1" and result["app"] == "venture-control"
    assert [(row["kind"], row["tool"]) for row in result["kinds"]] == [("fetch", "web_fetch"), ("search", "web_search")]
    for row in result["kinds"]:
        assert set(row) == {"kind", "tool", "asks", "reason"} and row["asks"] in {"yes", "no", "unknown"}
    dumped = json.dumps(result)
    assert SECRET not in dumped and "web_*" not in dumped


# ── the owner-only route ──────────────────────────────────────────────────────

@pytest.fixture
def route_env(monkeypatch):
    _hooks, gateway = fake_core(monkeypatch)
    stub(monkeypatch, "kiro_crew.apps", __path__=[])
    enabled = {"value": True}
    stub(monkeypatch, "kiro_crew.apps.manager", is_app_enabled=lambda _name: enabled["value"])
    stub(monkeypatch, "kiro_crew.apps.route_registry", AppRoute=lambda *x: x)
    stub(monkeypatch, "kiro_crew.dashboard", __path__=[])
    stub(monkeypatch, "kiro_crew.dashboard.handlers", __path__=[])
    seen = {"probed": 0}

    async def require_owner(request, operation):
        assert operation == "venture_permission_probe"
        return None if request.get("user") == "test-owner" else web.json_response({"error": "owner"}, status=403)

    stub(monkeypatch, "kiro_crew.dashboard.handlers._shared", require_owner_dashboard_request=require_owner)
    probe = load_probe("venture_permission_probe_route")
    real = probe.probe

    def counted(app):
        seen["probed"] += 1
        return real(app)

    monkeypatch.setattr(probe, "probe", counted)

    @web.middleware
    async def claims(request, handler):
        # Stands in for Core's authenticated claims. NOT a production auth route.
        kind = request.headers.get("X-Test-Caller", "owner")
        if kind != "anonymous":
            request["user"] = "someone-else" if kind == "other-user" else "test-owner"
        if kind == "app":
            request["app"] = "venture-control"
        if kind == "other-app":
            request["app"] = "foreign"
        if kind == "internal":
            request["internal_auth"] = True
        return await handler(request)

    def app():
        result = web.Application(middlewares=[claims])
        result["state"] = gateway["state"]
        for method, path, handler in probe.register_routes():
            result.router.add_route(method, path, handler)
        return result

    return types.SimpleNamespace(app=app, probe=probe, enabled=enabled, seen=seen)


def test_route_is_registered_as_one_get(route_env):
    assert [r[:2] for r in route_env.probe.register_routes()] == [("GET", "/permission-probe")]


def test_owner_reads_the_answer_uncached(route_env):
    async def go():
        async with TestClient(TestServer(route_env.app())) as client:
            response = await client.get("/permission-probe")
            assert response.status == 200 and response.headers.get("Cache-Control") == "no-store"
            assert answers(await response.json()) == {"fetch": "no", "search": "unknown"}
    asyncio.run(go())


@pytest.mark.parametrize("kind,status", [("anonymous", 401), ("app", 403), ("other-app", 403),
                                         ("internal", 403), ("other-user", 403)])
def test_non_owners_are_refused_before_anything_is_read(route_env, kind, status):
    async def go():
        async with TestClient(TestServer(route_env.app())) as client:
            response = await client.get("/permission-probe", headers={"X-Test-Caller": kind})
            assert response.status == status
    asyncio.run(go())
    assert route_env.seen["probed"] == 0


@pytest.mark.parametrize("header,value", [("X-Session-Key", "chat-1"), ("X-Internal-Secret", "x")])
def test_agent_session_and_internal_headers_are_refused(route_env, header, value):
    async def go():
        async with TestClient(TestServer(route_env.app())) as client:
            assert (await client.get("/permission-probe", headers={header: value})).status == 403
    asyncio.run(go())
    assert route_env.seen["probed"] == 0


def test_disabled_app_is_refused(route_env):
    route_env.enabled["value"] = False

    async def go():
        async with TestClient(TestServer(route_env.app())) as client:
            assert (await client.get("/permission-probe")).status == 403
    asyncio.run(go())


def test_the_single_route_hook_includes_the_probe(route_env, monkeypatch):
    package = types.ModuleType("venture_pkg_r20")
    package.__path__ = [str(ROOT)]
    monkeypatch.setitem(sys.modules, "venture_pkg_r20", package)
    suite = importlib.import_module("venture_pkg_r20.suite_routes")
    paths = [route[:2] for route in suite.register_routes()]
    assert ("GET", "/permission-probe") in paths
    assert ("GET", "/workspace") in paths and ("GET", "/records/tasks") in paths


def test_signed_proxy_backend_and_manifest_are_not_widened():
    server = (ROOT / "backend" / "server.py").read_text(encoding="utf-8")
    assert "permission" not in server
    manifest = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
    # Venture 0.18.2: network declares the research roles' web tools; the backend still makes no outbound call.
    assert manifest["permissions"]["spawn"] is False and manifest["permissions"]["network"] is True
    assert manifest["permissions"]["mcpTools"] == ["chat_tag_assign", "chat_tag_create", "session_create", "session_send"]
