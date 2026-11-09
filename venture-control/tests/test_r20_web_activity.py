"""R20 W3: the Web activity view reads KiroCrew's own owner-only security event log.

Package-level checks. The view itself is pure JS: ``ui/tests/web-activity.test.mjs`` covers the
reader, the masking and the text, and ``ui/tests/web_activity_browser.py`` drives it in Chrome
from a fixture.

* The manifest adds exactly ONE Core read grant, ``/api/sel/events`` (GET, owner-only in Core:
  ``dashboard/handlers/core.py`` ``api_sel_events``), plus Venture's own probe path. The host
  SDK's ``useAppApi`` refuses any path outside ``permissions.api`` before sending, Venture's own
  namespace included, so without that entry the probe line could never load in a live host.
* Every literal API path the UI calls sits under a declared entry, by the SDK's own rule.
* Venture adds no in-process log read. The one mechanism that rewrites an agent's tools is the
  R20 W3b web switch (``backend/web_switch.py``, root decision 2026-10-04 13:13); nothing else
  names it, and nothing anywhere names KiroCrew-owned tool state.
"""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
UI = ROOT / "ui"
CORE_READS = {"/api/app-projections/agents", "/api/sel/events", "/api/agents/installed"}  # R20 W5: + the agent list
EXPECTED_API = {
    "/api/app-projections/agents",
    "/apps/venture-control/api/projection",
    "/api/apps/venture-control/records",
    "/api/apps/venture-control/workspace",
    "/api/apps/venture-control/permission-probe",
    "/api/sel/events",
    "/api/apps/venture-control/web-switch",  # R20 W3b
    "/api/apps/venture-control/views",  # Venture 0.17.0: the owner-only views
    "/api/agents/installed",  # R20 W5
}
LITERAL = re.compile(r"""['"`](/(?:api|apps)/[^'"`\s]*)""")


def manifest():
    return json.loads((ROOT / "app.json").read_text(encoding="utf-8"))


def sdk_allows(pattern: str, path: str) -> bool:
    """The host SDK's ``useAppApi`` path rule (dashboard bundle, ``UH``): prefix boundary, ``/*``, ``*``."""
    pattern = pattern.strip()
    if not pattern:
        return False
    if pattern.endswith("/*"):
        base = pattern[:-2]
        return path == base or path.startswith(base + "/")
    if pattern.endswith("*"):
        return path.startswith(pattern[:-1])
    return path == pattern or path.startswith(pattern + "/")


def ui_paths():
    found = {}
    prefix_var = re.compile(r"""(?:const|var|let)\s+(\w+)\s*=\s*['"`](/(?:api|apps)/[^'"`\s]*)['"`]""")
    for file in sorted((UI / "src").glob("*")) + [UI / "dist" / "index.mjs"]:
        text = file.read_text(encoding="utf-8")
        bases = {}
        for name, base in prefix_var.findall(text):
            joined = re.findall(r"\b" + re.escape(name) + r"""\s*\+\s*['"`]([^'"`\s]*)""", text)
            if joined:  # a namespace prefix only ever used to build a path: check what it builds
                bases[base] = [base + suffix for suffix in joined]
        for match in LITERAL.finditer(text):
            path = urlsplit(match.group(1).split("${", 1)[0]).path
            for built in bases.get(path, [path]):
                found.setdefault(urlsplit(built).path, file.name)
    return found


def test_api_scope_is_the_reviewed_set_plus_one_core_read():
    api = set(manifest()["permissions"]["api"])
    assert api == EXPECTED_API
    own = ("/api/apps/venture-control", "/apps/venture-control")
    assert {p for p in api if not p.startswith(own)} == CORE_READS
    assert manifest()["permissions"]["events"] == []
    assert all(manifest()["permissions"][k] is False for k in ("spawn", "cron", "storage"))
    assert manifest()["permissions"]["network"] is True  # Venture 0.18.2: the research roles' web tools


def test_every_literal_api_path_the_ui_calls_is_declared():
    declared = manifest()["permissions"]["api"]
    paths = ui_paths()
    assert "/api/sel/events" in paths and "/api/apps/venture-control/permission-probe" in paths
    missing = {path: name for path, name in paths.items() if not any(sdk_allows(p, path) for p in declared)}
    assert missing == {}


def test_the_sdk_rule_is_a_path_boundary():
    assert sdk_allows("/api/sel/events", "/api/sel/events")
    assert not sdk_allows("/api/sel/events", "/api/sel/eventsx")
    assert not sdk_allows("/api/sel/events", "/api/sel/verify")
    assert not sdk_allows("/api/apps/venture-control/records", "/api/apps/venture-control/permission-probe")


def load_verifier():
    spec = importlib.util.spec_from_file_location("verify_single_venture_w3", REPO / "tools" / "verify_single_venture.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_source_verifier_allows_exactly_this_scope(monkeypatch):
    verifier = load_verifier()
    assert verifier.check(REPO)["source_package"] == "venture-control"
    real = verifier.read
    for extra in ("/api/sessions", "/api/sel/verify", "/api/approvals"):
        def widened(path, extra=extra):
            data = real(path)
            if Path(path).name == "app.json" and Path(path).parent.name == "venture-control":
                data["permissions"]["api"] = data["permissions"]["api"] + [extra]
            return data
        monkeypatch.setattr(verifier, "read", widened)
        with pytest.raises(ValueError, match="unexpected API scope"):
            verifier.check(REPO)
    def narrowed(path):
        data = real(path)
        if Path(path).name == "app.json" and Path(path).parent.name == "venture-control":
            data["permissions"]["api"] = [p for p in data["permissions"]["api"] if p != "/api/sel/events"]
        return data
    monkeypatch.setattr(verifier, "read", narrowed)
    with pytest.raises(ValueError, match="unexpected API scope"):
        verifier.check(REPO)


def package_sources():
    for path in ROOT.rglob("*.py"):
        if any(part in {"tests", "__pycache__", "node_modules"} for part in path.relative_to(ROOT).parts):
            continue
        if path.name.startswith("test_"):
            continue
        yield path


def test_venture_reads_the_log_only_through_cores_owner_only_route():
    for path in package_sources():
        text = path.read_text(encoding="utf-8")
        for forbidden in ("sel()", "kiro_crew.sel", "log_tool_invocation", "SecurityEventLog", "audit-log"):
            assert forbidden not in text, f"{path.name}: {forbidden}"
    overview = (UI / "src" / "ControlOverview.tsx").read_text(encoding="utf-8")
    assert overview.count("api.get(WEB_ACTIVITY_PATH)") == 1
    assert "api.post(WEB_ACTIVITY_PATH" not in overview and "api.put(" not in overview


def test_the_route_hook_gains_only_the_web_switch():
    source = (ROOT / "suite_routes.py").read_text(encoding="utf-8")
    assert "web_activity" not in source
    # Venture 0.17.0: + the owner-only views (views/routes.py), which name no web switch.
    assert source.count("register_routes as ") == 5 and "backend.web_switch import register_routes" in source
    assert "views.routes import register_routes" in source


SWITCH_FILES = {"web_switch.py", "web-switch.mjs", "ControlOverview.tsx", "suite_routes.py"}


def test_only_the_web_switch_names_a_tool_rewriting_mechanism():
    # R20 W3b (root, 2026-10-04 13:13): A = Venture's own installed templates + Core's
    # refresh_app_agents, E = the app's own data/agent_mcp_policy.json. Only web_switch.py names
    # either; nothing anywhere names KiroCrew's host-wide deny list or its agents folder.
    for path in list(package_sources()) + sorted((UI / "src").glob("*")):
        text = path.read_text(encoding="utf-8")
        for forbidden in ("auto_deny_tools", ".kiro/agents"):
            assert forbidden not in text, f"{path.name}: {forbidden}"
        if path.name != "web_switch.py":
            for forbidden in ("refresh_app_agents", "agent_mcp_policy"):
                assert forbidden not in text, f"{path.name}: {forbidden}"
        if path.name not in SWITCH_FILES:
            assert "web-switch" not in text and "web_switch" not in text, path.name


def test_the_fixture_log_uses_only_example_hosts():
    text = (UI / "tests" / "fixtures" / "sel-web-events.json").read_text(encoding="utf-8")
    hosts = {urlsplit(url).hostname for url in re.findall(r"https?://[^\s\"']+", text)}
    assert hosts == {"example.com"}
