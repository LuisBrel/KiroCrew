"""R20 W3b: the owner-only per-role web switch for the three research roles.

Root decision (2026-10-04 13:13): mechanism A, with E as the fallback.

* A: Venture rewrites ONLY the ``tools`` list of its own installed agent template for one of the
  three research roles (``<KiroCrew home>/apps/venture-control/...``), then asks Core to
  re-materialize the app's agents with ``kiro_crew.apps.bridges.refresh_app_agents`` (the same
  pattern as Core's Mochi, ``mochi/agent_policy.py:281``). ``tools`` is framework-owned
  (``bridges.py:719-737``), so the rebuilt agent carries exactly what the template says.
* E: when that function is missing, cannot take the arguments, raises or does not land, the switch
  is "not available on this KiroCrew" and falls back to a prompt override in the app's own
  ``data/agent_mcp_policy.json`` (``bridges.py:211-222`` read, ``:256-314`` applied), labelled
  "soft: not enforced".

Every test runs in a tmp KiroCrew home with a fake ``refresh_app_agents``. Nothing here imports
Core, and nothing touches the real KiroCrew home.
"""
from __future__ import annotations

import asyncio
import hashlib
import importlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tokenize
import types
from pathlib import Path

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
MODULE_FILE = ROOT / "backend" / "web_switch.py"
APP = "venture-control"
ROLES = {
    "research-opportunity-lead": "modules/research/agents/research-opportunity-lead.json",
    "ux-researcher": "agents/ux-researcher.json",
    "lead-researcher": "agents/lead-researcher.json",
}
WEB = {"web_fetch", "web_search"}
# The W1 pins: the shipped templates of the three roles. W3b must never change them.
PINS = {
    # Venture 0.12.0 2026-11-08: ux-researcher re-pinned after the merges edited its prompt and skill line, and
    # lead-researcher replaces apple-market-researcher as the third web role; tools unchanged.
    # Venture 0.13.0-0.15.0 2026-11-08: all three re-pinned (code-of-conduct first, the rules library and the
    # lead-finding skills in prompt and resources); tools and allowedTools unchanged.
    "agents/ux-researcher.json": "727cb9e74cdf2d3c7179a380b0a2c9e2f06e9166d47979867474e867e6774db0",
    # Venture 0.18.0 chain review: lead-researcher re-pinned after its Web paragraph lost the drafting clause.
    # Venture 0.18.1: re-pinned again after its Teach me line stopped naming Learning Protocol; tools unchanged.
    "agents/lead-researcher.json": "ce7a9762492c2a3bbb617b8d38d85703a9e732d003ee12700a1af975419859c9",
    # R21 2026-10-08: re-pinned after transcription left its requested-capability line (F13); tools unchanged.
    # Venture 0.18.1: re-pinned after "Learning Protocol owns learner state" became "The learner owns learner state".
    "modules/research/agents/research-opportunity-lead.json": "bf01d93cce88796d44095a444752e2e0668d891cdc5aa07b34252a5c55b0604c",
}
NOW = "2026-10-04T12:00:00Z"


def load(name="venture_web_switch_test"):
    spec = importlib.util.spec_from_file_location(name, MODULE_FILE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(base: Path, *, skip=()) -> dict[str, str]:
    out = {}
    for path in sorted(base.rglob("*")):
        rel = path.relative_to(base).as_posix()
        if any(rel == s or rel.startswith(s + "/") for s in skip):
            continue
        if path.is_file():
            out[rel] = sha(path)
    return out


def tools_of(path: Path) -> list[str]:
    return json.loads(path.read_text(encoding="utf-8"))["tools"]


class FakeRefresh:
    """Stands in for ``refresh_app_agents(app_name, io_failures=None) -> list[str]``."""

    def __init__(self, env, *, raises=None, returns=None, failures=()):
        self.env, self.raises, self.returns, self.failures = env, raises, returns, failures
        self.calls = []

    def __call__(self, app_name, io_failures=None):
        # What the template said at the moment Core would re-materialize it.
        self.calls.append((app_name, {r: tools_of(self.env.root / rel) for r, rel in ROLES.items()}))
        if io_failures is not None:
            io_failures.extend(self.failures)
        if self.raises:
            raise self.raises
        if self.returns is not None:
            return self.returns
        manifest = json.loads((self.env.root / "app.json").read_text(encoding="utf-8"))
        names = [json.loads((self.env.root / rel).read_text(encoding="utf-8"))["name"] for rel in manifest["agents"]]
        return [f"{app_name}/{name}" for name in names]


def resolver_for(refresh):
    return lambda: types.SimpleNamespace(refresh_app_agents=refresh)


def missing_resolver():
    raise ImportError("no kiro_crew.apps.bridges here")


@pytest.fixture
def env(tmp_path):
    home = tmp_path / "home"
    crew = home / ".kiro" / "crew"
    root = crew / "apps" / APP
    manifest = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
    for rel in ["app.json", "company/suite-display-index.v2.json", *manifest["agents"]]:
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, target)
    other = crew / "apps" / "other-app"
    (other / "agents").mkdir(parents=True)
    (other / "app.json").write_text(json.dumps({"name": "other-app"}) + "\n", encoding="utf-8")
    shutil.copyfile(ROOT / "agents" / "ux-researcher.json", other / "agents" / "ux-researcher.json")
    ns = types.SimpleNamespace(home=home, crew=crew, root=root, data=root / "data", other=other,
                               ctx=types.SimpleNamespace(data_dir=root / "data"))
    ns.refresh = FakeRefresh(ns)
    ns.resolver = resolver_for(ns.refresh)
    return ns


def outside_switch(env):
    """Every file the switch must never touch: the whole crew tree but Venture's data folder and the 3 templates."""
    skip = [f"apps/{APP}/data"] + [f"apps/{APP}/{rel}" for rel in ROLES.values()]
    return tree(env.crew, skip=skip)


# ── the fixed scope ───────────────────────────────────────────────────────────

def test_roles_tools_and_paths_are_the_fixed_reviewed_set():
    ws = load()
    assert ws.ROLES == ROLES
    assert tuple(ws.WEB_TOOLS) == ("web_fetch", "web_search")
    assert ws.APP == APP


def test_installed_root_comes_from_cores_context_then_kirocrew_home_then_home(env, tmp_path):
    ws = load()
    assert ws.installed_root(env.ctx, environ={}, home=tmp_path / "nobody") == env.root
    assert ws.installed_root(None, environ={"KIROCREW_HOME": str(env.crew)}, home=tmp_path / "nobody") == env.root
    assert ws.installed_root(None, environ={}, home=env.home) == env.root
    assert ws.installed_root(types.SimpleNamespace(data_dir=None), environ={}, home=env.home) == env.root


@pytest.mark.parametrize("data_dir", ["apps/other-app/data", "apps/Venture-Control/data", "apps/venture-control/notdata",
                                      "apps/venture-control-x/data"])
def test_installed_root_refuses_another_app_a_case_variant_or_a_non_data_folder(env, data_dir):
    ws = load()
    with pytest.raises(ws.SwitchError):
        ws.status(ws.installed_root(types.SimpleNamespace(data_dir=env.crew / data_dir)), resolver=env.resolver)


def test_installed_root_refuses_a_folder_whose_manifest_is_not_venture(env):
    ws = load()
    (env.root / "app.json").write_text(json.dumps({"name": "other-app"}) + "\n", encoding="utf-8")
    with pytest.raises(ws.SwitchError):
        ws.status(env.root, resolver=env.resolver)


# ── A: the enforced switch ────────────────────────────────────────────────────

def test_off_removes_exactly_the_two_web_tools_and_keeps_every_other_key(env):
    ws = load()
    path = env.root / ROLES["ux-researcher"]
    before = json.loads(path.read_text(encoding="utf-8"))
    result = ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)
    after = json.loads(path.read_text(encoding="utf-8"))
    assert after["tools"] == [t for t in before["tools"] if t not in WEB]
    assert {k: v for k, v in after.items() if k != "tools"} == {k: v for k, v in before.items() if k != "tools"}
    assert list(after) == list(before)
    row = {r["role"]: r for r in result["roles"]}["ux-researcher"]
    assert row == {**row, "web": False, "mechanism": "templates", "enforced": True, "template_web": False, "soft_prompt": False}
    assert result["available"] is True and result["reason"] == ""
    # Written BEFORE Core was asked to rebuild, and Core was asked exactly once, for this app only.
    assert [call[0] for call in env.refresh.calls] == [APP]
    assert env.refresh.calls[0][1]["ux-researcher"] == after["tools"]
    assert env.refresh.calls[0][1]["lead-researcher"] == before["tools"]


def test_on_restores_the_shipped_list_and_the_pinned_bytes_exactly(env):
    ws = load()
    for role, rel in ROLES.items():
        ws.switch(env.root, role, False, resolver=env.resolver, now=NOW)
        assert sha(env.root / rel) != PINS[rel]
        ws.switch(env.root, role, True, resolver=env.resolver, now=NOW)
        assert (env.root / rel).read_bytes() == (ROOT / rel).read_bytes()
        assert sha(env.root / rel) == PINS[rel]


def test_turn_all_web_off_uses_the_same_code_path_in_one_refresh(env):
    ws = load()
    result = ws.switch(env.root, "all", False, resolver=env.resolver, now=NOW)
    for rel in ROLES.values():
        assert not set(tools_of(env.root / rel)) & WEB
    assert len(env.refresh.calls) == 1
    assert {r["role"]: r["web"] for r in result["roles"]} == {role: False for role in ROLES}
    history = ws.status(env.root, resolver=env.resolver)["history"]
    assert sorted(h["role"] for h in history) == sorted(ROLES)
    assert {h["web"] for h in history} == {"off"} and {h["mechanism"] for h in history} == {"templates"}


def test_turn_all_web_on_is_not_a_request_the_switch_takes(env):
    ws = load()
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "all", True, resolver=env.resolver, now=NOW)


@pytest.mark.parametrize("role", ["UX-Researcher", "Ux-researcher", "ux-researcher.json", "../agents/ux-researcher",
                                  "..\\agents\\ux-researcher", "agents/ux-researcher", "C:\\Windows\\win.ini",
                                  "/etc/passwd", "other-app/ux-researcher", "integration-engineer", "knowledge-curator",
                                  "venture-control/ux-researcher", "", " ux-researcher", None, 3, ["ux-researcher"]])
def test_only_the_three_exact_role_names_are_accepted(env, role):
    ws = load()
    before = tree(env.crew)
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, role, False, resolver=env.resolver, now=NOW)
    assert tree(env.crew) == before and env.refresh.calls == []


@pytest.mark.parametrize("bad", ["execute_bash", "fs_write", "code", "@kirocrew-dashboard/session_create"])
def test_a_tampered_pinned_list_cannot_add_any_other_tool(env, bad):
    ws = load()
    index_path = env.root / "company" / "suite-display-index.v2.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    for row in index["agents"]:
        if row["agentId"] == "ux-researcher":
            row["declaredToolAccess"] = row["declaredToolAccess"] + [bad]
    index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    ws.switch(env.root, "lead-researcher", False, resolver=env.resolver, now=NOW)  # another role still works
    before = tree(env.crew)
    for web_on in (False, True):
        with pytest.raises(ws.SwitchError):
            ws.switch(env.root, "ux-researcher", web_on, resolver=env.resolver, now=NOW)
    assert tree(env.crew) == before
    assert bad not in tools_of(env.root / ROLES["ux-researcher"])


def test_a_template_that_drifted_from_its_pin_is_refused_not_merged(env):
    ws = load()
    path = env.root / ROLES["ux-researcher"]
    spec = json.loads(path.read_text(encoding="utf-8"))
    spec["tools"] = spec["tools"] + ["fs_write"]
    path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    before = tree(env.crew)
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "ux-researcher", True, resolver=env.resolver, now=NOW)
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)
    assert tree(env.crew) == before


@pytest.mark.parametrize("change", ["no_web_in_pin", "path_mismatch", "row_missing", "other_app_row"])
def test_a_pinned_row_that_is_not_this_roles_web_grant_is_refused(env, change):
    ws = load()
    index_path = env.root / "company" / "suite-display-index.v2.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    rows = index["agents"]
    row = next(r for r in rows if r["agentId"] == "ux-researcher")
    if change == "no_web_in_pin":
        row["declaredToolAccess"] = [t for t in row["declaredToolAccess"] if t not in WEB]
    elif change == "path_mismatch":
        row["agentPath"] = "agents/integration-engineer.json"
    elif change == "row_missing":
        rows.remove(row)
    else:
        row["app"] = "other-app"
    index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)


def test_a_case_variant_identity_inside_the_template_is_refused(env):
    ws = load()
    path = env.root / ROLES["ux-researcher"]
    path.write_text(path.read_text(encoding="utf-8").replace('"name": "ux-researcher"', '"name": "UX-researcher"', 1),
                    encoding="utf-8")
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)


def test_the_switch_touches_no_other_agent_no_other_app_and_no_kirocrew_state(env, monkeypatch):
    ws = load()
    before = outside_switch(env)
    destinations = []
    real_replace = os.replace

    def recording(src, dst, *a, **k):
        destinations.append(Path(dst).resolve())
        return real_replace(src, dst, *a, **k)

    monkeypatch.setattr(os, "replace", recording)
    ws.switch(env.root, "all", False, resolver=env.resolver, now=NOW)
    for role in ROLES:
        ws.switch(env.root, role, True, resolver=env.resolver, now=NOW)
    ws.switch(env.root, "ux-researcher", False, resolver=missing_resolver, now=NOW)
    assert outside_switch(env) == before
    allowed = {(env.root / rel).resolve() for rel in ROLES.values()}
    data = env.data.resolve()
    assert destinations and all(d in allowed or d.is_relative_to(data) for d in destinations), destinations


@pytest.mark.parametrize("rel", ["../other-app/agents/ux-researcher.json", "agents/../../other-app/agents/ux-researcher.json",
                                 "ABSOLUTE", "agents/integration-engineer.json", "company/suite-display-index.v2.json",
                                 "data/agent_mcp_policy.json", "app.json"])
def test_a_template_path_outside_the_two_agents_folders_is_refused(env, monkeypatch, rel):
    ws = load()
    if rel == "ABSOLUTE":
        rel = str((env.other / "agents" / "ux-researcher.json").resolve())
    monkeypatch.setitem(ws.ROLES, "ux-researcher", rel)
    before = tree(env.crew)
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)
    assert tree(env.crew) == before and env.refresh.calls == []


def _symlink(link: Path, target: Path, *, directory=False):
    try:
        os.symlink(target, link, target_is_directory=directory)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"symlinks unavailable here: {exc}")


def _junction(link: Path, target: Path):
    if os.name != "nt":
        _symlink(link, target, directory=True)
        return
    import _winapi
    _winapi.CreateJunction(str(target), str(link))


def test_a_symlinked_template_is_refused(env):
    ws = load()
    path = env.root / ROLES["ux-researcher"]
    path.unlink()
    _symlink(path, env.other / "agents" / "ux-researcher.json")
    before = sha(env.other / "agents" / "ux-researcher.json")
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)
    assert sha(env.other / "agents" / "ux-researcher.json") == before


@pytest.mark.parametrize("target", ["template", "policy", "state"])
def test_a_file_the_os_reports_as_a_link_is_refused(env, monkeypatch, target):
    # Same refusal as a real symlink, for hosts where creating one needs a privilege.
    ws = load()
    ws.switch(env.root, "lead-researcher", False, resolver=missing_resolver, now=NOW)
    path = {"template": env.root / ROLES["ux-researcher"], "policy": env.data / "agent_mcp_policy.json",
            "state": env.data / "web-switch" / "state.json"}[target]
    assert path.is_file()
    real = Path.is_symlink
    monkeypatch.setattr(Path, "is_symlink", lambda self: os.path.normcase(str(self)) == os.path.normcase(str(path)) or real(self))
    before = tree(env.crew)
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)
    assert tree(env.crew) == before and env.refresh.calls == []


def test_a_hard_linked_template_never_writes_through_to_the_other_file(env):
    # A hard link needs no privilege. The temp-file-then-replace write swaps the directory entry,
    # so the other app's file keeps its bytes.
    ws = load()
    path = env.root / ROLES["ux-researcher"]
    other = env.other / "agents" / "ux-researcher.json"
    path.unlink()
    try:
        os.link(other, path)
    except OSError as exc:
        pytest.skip(f"hard links unavailable here: {exc}")
    before = sha(other)
    ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)
    assert sha(other) == before and not set(tools_of(path)) & WEB


def test_a_junctioned_agents_folder_is_refused(env):
    ws = load()
    agents = env.root / "agents"
    shutil.copytree(agents, env.other / "agents2")
    shutil.rmtree(agents)
    _junction(agents, env.other / "agents2")
    before = tree(env.other)
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)
    assert tree(env.other) == before and env.refresh.calls == []


def test_a_junctioned_installed_root_is_refused(env, tmp_path):
    ws = load()
    real = tmp_path / "elsewhere"
    shutil.copytree(env.root, real)
    shutil.rmtree(env.root)
    _junction(env.root, real)
    before = tree(real)
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)
    assert tree(real) == before


def test_a_junctioned_data_folder_is_refused(env):
    ws = load()
    (env.other / "data").mkdir()
    _junction(env.data, env.other / "data")
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)
    assert list((env.other / "data").iterdir()) == []
    assert tools_of(env.root / ROLES["ux-researcher"]) == tools_of(ROOT / ROLES["ux-researcher"])


def test_a_symlinked_policy_file_is_refused(env):
    ws = load()
    env.data.mkdir()
    target = env.other / "app.json"
    before = sha(target)
    _symlink(env.data / "agent_mcp_policy.json", target)
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "ux-researcher", False, resolver=missing_resolver, now=NOW)
    assert sha(target) == before


# ── capability, not version ───────────────────────────────────────────────────

def test_refresh_is_detected_by_capability(env):
    ws = load()
    fn, reason = ws.core_refresh(env.resolver)
    assert fn is env.refresh and reason == ""

    def no_args():
        return []

    def three(a, b, c):
        return []

    def no_io(app_name):
        return []

    def kw_only(*, app_name, io_failures=None):
        return []

    cases = {
        "missing": [missing_resolver, lambda: types.SimpleNamespace(), lambda: None],
        "not_callable": [lambda: types.SimpleNamespace(refresh_app_agents="refresh")],
        "wrong_signature": [resolver_for(no_args), resolver_for(three), resolver_for(no_io), resolver_for(kw_only)],
    }
    for want, resolvers in cases.items():
        for resolver in resolvers:
            assert ws.core_refresh(resolver) == (None, want)


def test_a_core_version_number_plays_no_part(env):
    ws = load()
    for version in ("0.0.1", "0.8.0.6", "99.0"):
        module = types.SimpleNamespace(refresh_app_agents=env.refresh, __version__=version)
        assert ws.core_refresh(lambda module=module: module)[0] is env.refresh
    tokens = tokenize.generate_tokens(io.StringIO(MODULE_FILE.read_text(encoding="utf-8")).readline)
    names = {t.string for t in tokens if t.type == tokenize.NAME}
    assert not names & {"__version__", "version", "parse_version", "Version", "minKiroCrewVersion"}


# ── E: the soft fallback ──────────────────────────────────────────────────────

def policy(env):
    return json.loads((env.data / "agent_mcp_policy.json").read_text(encoding="utf-8"))


def assert_soft_off(ws, env, result, role, reason):
    rel = ROLES[role]
    assert result["available"] is False and result["reason"] == reason
    row = {r["role"]: r for r in result["roles"]}[role]
    assert row["web"] is False and row["mechanism"] == "soft" and row["enforced"] is False and row["soft_prompt"] is True
    entry = policy(env)["agents"][role]["prompt"]
    assert entry.startswith("file://")
    prompt = Path(entry[len("file://"):])
    assert prompt.is_absolute() and prompt.resolve().is_relative_to(env.data.resolve())
    text = prompt.read_text(encoding="utf-8")
    shipped = json.loads((ROOT / rel).read_text(encoding="utf-8"))["prompt"]
    assert text.startswith(shipped)
    assert "Web is switched off" in text and "web_fetch" in text and "web_search" in text
    assert ws.SOFT_LABEL == "soft: not enforced"


def test_a_missing_refresh_falls_back_to_the_soft_prompt_and_leaves_the_template(env):
    ws = load()
    before = (env.root / ROLES["ux-researcher"]).read_bytes()
    result = ws.switch(env.root, "ux-researcher", False, resolver=missing_resolver, now=NOW)
    assert_soft_off(ws, env, result, "ux-researcher", "missing")
    assert (env.root / ROLES["ux-researcher"]).read_bytes() == before
    assert "not available on this KiroCrew" in result["availability"]


def test_a_refresh_with_the_wrong_signature_falls_back(env):
    ws = load()
    result = ws.switch(env.root, "ux-researcher", False, resolver=resolver_for(lambda: []), now=NOW)
    assert_soft_off(ws, env, result, "ux-researcher", "wrong_signature")
    assert sha(env.root / ROLES["ux-researcher"]) == PINS[ROLES["ux-researcher"]]


@pytest.mark.parametrize("kind,reason", [("raises", "refresh_failed"), ("empty", "refresh_incomplete"),
                                         ("partial", "refresh_incomplete"), ("io_failure", "refresh_incomplete"),
                                         ("not_list", "refresh_incomplete")])
def test_a_refresh_that_does_not_land_rolls_the_templates_back_and_falls_back(env, kind, reason):
    ws = load()
    originals = {rel: (env.root / rel).read_bytes() for rel in ROLES.values()}
    refresh = {
        "raises": FakeRefresh(env, raises=RuntimeError("C:\\secret\\path boom")),
        "empty": FakeRefresh(env, returns=[]),
        "partial": FakeRefresh(env, returns=[f"{APP}/ux-researcher"]),
        "io_failure": FakeRefresh(env, failures=["venture-control--lead-researcher.json"]),
        "not_list": FakeRefresh(env, returns=None),
    }[kind]
    if kind == "not_list":
        refresh.returns = "ok"
    result = ws.switch(env.root, "all", False, resolver=resolver_for(refresh), now=NOW)
    assert len(refresh.calls) == 1
    for rel, raw in originals.items():
        assert (env.root / rel).read_bytes() == raw
    for role in ROLES:
        assert_soft_off(ws, env, result, role, reason)
    assert "secret" not in json.dumps(result) and str(env.root) not in json.dumps(result)


def test_soft_on_removes_only_its_own_entry_and_keeps_every_other_policy_key(env):
    ws = load()
    env.data.mkdir()
    existing = {"servers": {"x": {"allow": True}}, "agents": {"finance-lead": {"servers": ["y"]},
                                                              "ux-researcher": {"servers": ["z"]}}}
    (env.data / "agent_mcp_policy.json").write_text(json.dumps(existing) + "\n", encoding="utf-8")
    ws.switch(env.root, "ux-researcher", False, resolver=missing_resolver, now=NOW)
    assert policy(env)["servers"] == existing["servers"]
    assert policy(env)["agents"]["finance-lead"] == existing["agents"]["finance-lead"]
    assert policy(env)["agents"]["ux-researcher"]["servers"] == ["z"]
    ws.switch(env.root, "ux-researcher", True, resolver=missing_resolver, now=NOW)
    assert policy(env) == existing


def test_an_enforced_switch_clears_an_earlier_soft_entry_before_core_rebuilds(env):
    ws = load()
    ws.switch(env.root, "ux-researcher", False, resolver=missing_resolver, now=NOW)
    assert "ux-researcher" in policy(env)["agents"]
    seen = {}

    def refresh(app_name, io_failures=None):
        seen["policy"] = json.loads((env.data / "agent_mcp_policy.json").read_text(encoding="utf-8"))
        return env.refresh(app_name, io_failures)

    result = ws.switch(env.root, "ux-researcher", False, resolver=resolver_for(refresh), now=NOW)
    assert "ux-researcher" not in seen["policy"].get("agents", {})
    row = {r["role"]: r for r in result["roles"]}["ux-researcher"]
    assert row["mechanism"] == "templates" and row["enforced"] is True and row["soft_prompt"] is False


def test_soft_on_restores_a_template_an_earlier_enforced_off_left_without_web(env):
    ws = load()
    rel = ROLES["ux-researcher"]
    ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)
    result = ws.switch(env.root, "ux-researcher", True, resolver=missing_resolver, now=NOW)
    assert sha(env.root / rel) == PINS[rel]
    row = {r["role"]: r for r in result["roles"]}["ux-researcher"]
    assert row["web"] is True and row["mechanism"] == "soft" and row["template_web"] is True and row["soft_prompt"] is False


def test_a_role_without_an_inline_prompt_gets_no_soft_copy(env):
    ws = load()
    path = env.root / ROLES["ux-researcher"]
    spec = json.loads(path.read_text(encoding="utf-8"))
    spec["prompt"] = "file://" + str(env.root / "prompt.md")
    path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    index_path = env.root / "company" / "suite-display-index.v2.json"
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "ux-researcher", False, resolver=missing_resolver, now=NOW)
    assert not (env.data / "agent_mcp_policy.json").exists() and index_path.is_file()


# ── atomic writes, backups, history, start ────────────────────────────────────

def test_every_write_is_a_same_folder_temp_file_then_replace_and_a_backup_is_kept(env, monkeypatch):
    ws = load()
    pairs = []
    real_replace = os.replace

    def recording(src, dst, *a, **k):
        pairs.append((Path(src), Path(dst)))
        return real_replace(src, dst, *a, **k)

    monkeypatch.setattr(os, "replace", recording)
    before = (env.root / ROLES["ux-researcher"]).read_bytes()
    ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)
    assert pairs
    for src, dst in pairs:
        assert src.parent == dst.parent and src.name.startswith("." + dst.name) and src.name.endswith(".tmp")
    assert (env.data / "web-switch" / "backup" / "ux-researcher.json").read_bytes() == before
    assert not list(env.root.rglob("*.tmp"))


def test_a_failed_write_leaves_every_template_as_it_was_and_no_temp_file(env, monkeypatch):
    ws = load()
    originals = {rel: (env.root / rel).read_bytes() for rel in ROLES.values()}
    real_replace = os.replace
    count = {"templates": 0}

    def failing(src, dst, *a, **k):
        if Path(dst).name.endswith("researcher.json") or Path(dst).name.endswith("lead.json"):
            if Path(dst).parent.name == "agents":
                count["templates"] += 1
                if count["templates"] == 2:
                    raise OSError("disk full")
        return real_replace(src, dst, *a, **k)

    monkeypatch.setattr(os, "replace", failing)
    with pytest.raises(ws.SwitchError):
        ws.switch(env.root, "all", False, resolver=env.resolver, now=NOW)
    for rel, raw in originals.items():
        assert (env.root / rel).read_bytes() == raw
    assert not list(env.root.rglob("*.tmp")) and env.refresh.calls == []
    assert ws.status(env.root, resolver=env.resolver)["history"] == []


def test_history_records_time_role_on_off_mechanism_and_trigger(env):
    ws = load()
    ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now="2026-10-04T10:00:00Z")
    ws.switch(env.root, "ux-researcher", True, resolver=missing_resolver, now="2026-10-04T10:05:00Z")
    history = ws.status(env.root, resolver=env.resolver)["history"]
    assert history == [
        {"at": "2026-10-04T10:00:00Z", "role": "ux-researcher", "web": "off", "mechanism": "templates", "trigger": "owner"},
        {"at": "2026-10-04T10:05:00Z", "role": "ux-researcher", "web": "on", "mechanism": "soft", "trigger": "owner"},
    ]


def test_history_is_bounded(env, monkeypatch):
    ws = load()
    monkeypatch.setattr(ws, "HISTORY_MAX", 5)
    for i in range(8):
        ws.switch(env.root, "ux-researcher", bool(i % 2), resolver=env.resolver, now=f"2026-10-04T10:0{i}:00Z")
    history = ws.status(env.root, resolver=env.resolver)["history"]
    assert len(history) == 5 and history[-1]["at"] == "2026-10-04T10:07:00Z"


def test_the_desired_setting_is_reapplied_at_app_start_after_an_update(env, monkeypatch):
    ws = load()
    ws.switch(env.root, "lead-researcher", False, resolver=env.resolver, now=NOW)
    # An app update reinstalls the shipped templates; data/ survives.
    shutil.copyfile(ROOT / ROLES["lead-researcher"], env.root / ROLES["lead-researcher"])
    refresh = FakeRefresh(env)
    monkeypatch.setattr(ws, "default_resolver", resolver_for(refresh))
    asyncio.run(ws.on_startup(env.ctx))
    assert not set(tools_of(env.root / ROLES["lead-researcher"])) & WEB
    assert sha(env.root / ROLES["ux-researcher"]) == PINS[ROLES["ux-researcher"]]
    assert len(refresh.calls) == 1
    last = ws.status(env.root, resolver=env.resolver)["history"][-1]
    assert last["role"] == "lead-researcher" and last["web"] == "off" and last["trigger"] == "startup"


def test_start_with_nothing_switched_writes_nothing_and_calls_nothing(env, monkeypatch):
    ws = load()
    refresh = FakeRefresh(env)
    monkeypatch.setattr(ws, "default_resolver", resolver_for(refresh))
    before = tree(env.crew)
    asyncio.run(ws.on_startup(env.ctx))
    assert tree(env.crew) == before and refresh.calls == []
    ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)
    history = len(ws.status(env.root, resolver=env.resolver)["history"])
    asyncio.run(ws.on_startup(env.ctx))  # already applied: nothing to do
    assert refresh.calls == [] and len(ws.status(env.root, resolver=env.resolver)["history"]) == history


def test_start_without_refresh_applies_the_soft_fallback(env, monkeypatch):
    ws = load()
    ws.switch(env.root, "ux-researcher", False, resolver=env.resolver, now=NOW)
    shutil.copyfile(ROOT / ROLES["ux-researcher"], env.root / ROLES["ux-researcher"])
    monkeypatch.setattr(ws, "default_resolver", missing_resolver)
    asyncio.run(ws.on_startup(env.ctx))
    assert "ux-researcher" in policy(env)["agents"]
    assert ws.status(env.root, resolver=missing_resolver)["history"][-1]["mechanism"] == "soft"


def test_start_never_raises_into_the_gateway(env, monkeypatch, tmp_path):
    ws = load()
    (env.root / "app.json").write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(ws, "default_resolver", env.resolver)
    asyncio.run(ws.on_startup(env.ctx))
    monkeypatch.setenv("KIROCREW_HOME", str(tmp_path / "no-kirocrew-home"))  # never the real home
    asyncio.run(ws.on_startup(types.SimpleNamespace(data_dir=None)))
    assert not (tmp_path / "no-kirocrew-home").exists()


def test_status_reads_without_writing_and_shows_no_host_path(env):
    ws = load()
    before = tree(env.crew)
    result = ws.status(env.root, resolver=env.resolver)
    assert tree(env.crew) == before and env.refresh.calls == [] and not env.data.exists()
    assert result["schema"] == "venture.web-switch.v1" and result["app"] == APP
    assert {r["role"]: (r["web"], r["mechanism"]) for r in result["roles"]} == {role: (True, "shipped") for role in ROLES}
    assert result["available"] is True and result["history"] == []
    assert result["session_note"] == "A running session keeps its tools until a new session starts."
    dumped = json.dumps(result)
    assert str(env.home) not in dumped and "\\\\" not in dumped


# ── the owner-only route ──────────────────────────────────────────────────────

def stub(monkeypatch, name, **attrs):
    module = types.ModuleType(name)
    module.__dict__.update(attrs)
    monkeypatch.setitem(sys.modules, name, module)
    return module


@pytest.fixture
def route_env(env, monkeypatch):
    for name in ("kiro_crew", "kiro_crew.apps", "kiro_crew.dashboard", "kiro_crew.dashboard.handlers"):
        stub(monkeypatch, name, __path__=[])
    enabled, origin = {"value": True}, {"value": True}
    stub(monkeypatch, "kiro_crew.apps.manager", is_app_enabled=lambda _name: enabled["value"])
    stub(monkeypatch, "kiro_crew.apps.route_registry", AppRoute=lambda *x: x)
    stub(monkeypatch, "kiro_crew.dashboard.origin", check_origin=lambda request, require=False, fallback_header=None: origin["value"])

    async def require_owner(request, operation):
        assert operation == "venture_web_switch"
        return None if request.get("user") == "test-owner" else web.json_response({"error": "owner"}, status=403)

    stub(monkeypatch, "kiro_crew.dashboard.handlers._shared", require_owner_dashboard_request=require_owner)
    ws = load("venture_web_switch_route")
    monkeypatch.setattr(ws, "default_resolver", env.resolver)

    @web.middleware
    async def claims(request, handler):
        kind = request.headers.get("X-Test-Caller", "owner")
        if kind != "anonymous":
            request["user"] = "someone-else" if kind == "other-user" else "test-owner"
        if kind == "app":
            request["app"] = APP
        if kind == "internal":
            request["internal_auth"] = True
        return await handler(request)

    def app():
        result = web.Application(middlewares=[claims])
        for method, path, handler in ws.register_routes(env.ctx):
            result.router.add_route(method, path, lambda request, handler=handler: handler(request, env.ctx))
        return result

    return types.SimpleNamespace(app=app, ws=ws, enabled=enabled, origin=origin, env=env)


def run(coro):
    return asyncio.run(coro)


def test_routes_are_one_get_and_one_post_under_venture(route_env):
    assert [r[:2] for r in route_env.ws.register_routes(route_env.env.ctx)] == [("GET", "/web-switch"), ("POST", "/web-switch")]


def test_owner_reads_and_switches_uncached(route_env):
    async def go():
        async with TestClient(TestServer(route_env.app())) as client:
            got = await client.get("/web-switch")
            assert got.status == 200 and got.headers.get("Cache-Control") == "no-store"
            assert (await got.json())["schema"] == "venture.web-switch.v1"
            posted = await client.post("/web-switch", json={"role": "ux-researcher", "web": False})
            assert posted.status == 200 and posted.headers.get("Cache-Control") == "no-store"
            body = await posted.json()
            assert {r["role"]: r["web"] for r in body["roles"]}["ux-researcher"] is False
            posted = await client.post("/web-switch", json={"role": "all", "web": False})
            assert posted.status == 200
    run(go())
    for rel in ROLES.values():
        assert not set(tools_of(route_env.env.root / rel)) & WEB


@pytest.mark.parametrize("kind,status", [("anonymous", 401), ("app", 403), ("internal", 403), ("other-user", 403)])
def test_non_owners_are_refused_and_nothing_is_written(route_env, kind, status):
    before = tree(route_env.env.crew)

    async def go():
        async with TestClient(TestServer(route_env.app())) as client:
            assert (await client.get("/web-switch", headers={"X-Test-Caller": kind})).status == status
            assert (await client.post("/web-switch", json={"role": "all", "web": False},
                                      headers={"X-Test-Caller": kind})).status == status
    run(go())
    assert tree(route_env.env.crew) == before and route_env.env.refresh.calls == []


@pytest.mark.parametrize("header,value", [("X-Session-Key", "chat-1"), ("X-Internal-Secret", "x")])
def test_agent_sessions_and_internal_callers_are_refused(route_env, header, value):
    async def go():
        async with TestClient(TestServer(route_env.app())) as client:
            assert (await client.post("/web-switch", json={"role": "all", "web": False}, headers={header: value})).status == 403
    run(go())
    assert route_env.env.refresh.calls == []


def test_a_post_without_native_origin_is_refused(route_env):
    route_env.origin["value"] = False

    async def go():
        async with TestClient(TestServer(route_env.app())) as client:
            assert (await client.post("/web-switch", json={"role": "all", "web": False})).status == 403
            assert (await client.get("/web-switch")).status == 200
    run(go())
    assert route_env.env.refresh.calls == []


def test_a_disabled_app_is_refused(route_env):
    route_env.enabled["value"] = False

    async def go():
        async with TestClient(TestServer(route_env.app())) as client:
            assert (await client.get("/web-switch")).status == 403
            assert (await client.post("/web-switch", json={"role": "all", "web": False})).status == 403
    run(go())


@pytest.mark.parametrize("body,status", [
    ({"role": "ux-researcher"}, 400), ({"web": False}, 400), ({"role": "ux-researcher", "web": "false"}, 400),
    ({"role": "ux-researcher", "web": 0}, 400), ({"role": "all", "web": True}, 400),
    ({"role": "UX-Researcher", "web": False}, 400), ({"role": "../x", "web": False}, 400),
    ({"role": "ux-researcher", "web": False, "tools": ["execute_bash"]}, 400),
    ({"role": "ux-researcher", "web": False, "path": "C:\\x"}, 400), (["ux-researcher"], 400), ("x", 400)])
def test_bad_bodies_are_refused_without_a_write(route_env, body, status):
    before = tree(route_env.env.crew)

    async def go():
        async with TestClient(TestServer(route_env.app())) as client:
            response = await client.post("/web-switch", json=body)
            assert response.status == status
            text = await response.text()
            assert str(route_env.env.home) not in text
    run(go())
    assert tree(route_env.env.crew) == before


def test_wrong_media_type_and_oversize_bodies_are_refused(route_env):
    async def go():
        async with TestClient(TestServer(route_env.app())) as client:
            assert (await client.post("/web-switch", data="role=all", headers={"Content-Type": "text/plain"})).status == 415
            big = json.dumps({"role": "all", "web": False, "pad": "x" * 10000})
            assert (await client.post("/web-switch", data=big, headers={"Content-Type": "application/json"})).status == 413
    run(go())
    assert route_env.env.refresh.calls == []


def test_a_refused_switch_says_why_without_host_paths(route_env, monkeypatch):
    monkeypatch.setitem(route_env.ws.ROLES, "ux-researcher", "../other-app/agents/ux-researcher.json")

    async def go():
        async with TestClient(TestServer(route_env.app())) as client:
            response = await client.post("/web-switch", json={"role": "ux-researcher", "web": False})
            assert response.status == 409
            body = await response.json()
            assert body["status"] == "refused" and str(route_env.env.home) not in json.dumps(body)
    run(go())


# ── wiring, manifest, verifier, pins ──────────────────────────────────────────

def test_the_route_hook_and_the_start_hook_are_wired(route_env, monkeypatch):
    env = route_env.env
    package = types.ModuleType("venture_pkg_w3b")
    package.__path__ = [str(ROOT)]
    monkeypatch.setitem(sys.modules, "venture_pkg_w3b", package)
    suite = importlib.import_module("venture_pkg_w3b.suite_routes")
    paths = [route[:2] for route in suite.register_routes(env.ctx)]
    assert ("GET", "/web-switch") in paths and ("POST", "/web-switch") in paths
    assert ("GET", "/permission-probe") in paths and ("GET", "/workspace") in paths
    assert asyncio.iscoroutinefunction(suite.on_startup)


def manifest():
    return json.loads((ROOT / "app.json").read_text(encoding="utf-8"))


def test_manifest_declares_the_route_and_the_start_hook():
    data = manifest()
    assert "/api/apps/venture-control/web-switch" in data["permissions"]["api"]
    assert data["backend"]["hooks"] == {"routes": "suite_routes:register_routes", "on_startup": "suite_routes:on_startup"}
    assert all(data["permissions"][k] is False for k in ("spawn", "cron", "storage"))
    # Venture 0.18.2: network declares the web tools this switch turns off; mcpTools is the host allow-list.
    assert data["permissions"]["network"] is True
    assert data["permissions"]["mcpTools"] == ["chat_tag_assign", "chat_tag_create", "session_create", "session_send"]


def load_verifier():
    spec = importlib.util.spec_from_file_location("verify_single_venture_w3b", REPO / "tools" / "verify_single_venture.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_verifier_allows_exactly_the_switch_route_and_the_start_hook(monkeypatch):
    verifier = load_verifier()
    assert verifier.check(REPO)["source_package"] == APP
    real = verifier.read

    def edited(change):
        def read(path):
            data = real(path)
            if Path(path).name == "app.json" and Path(path).parent.name == APP:
                change(data)
            return data
        return read

    changes = {
        "unexpected API scope": [
            lambda d: d["permissions"].__setitem__("api", [p for p in d["permissions"]["api"] if not p.endswith("/web-switch")]),
            lambda d: d["permissions"]["api"].append("/api/apps/venture-control/web-switch/extra"),
            lambda d: d["permissions"]["api"].append("/api/apps/other-app/web-switch"),
        ],
        "unexpected backend hooks": [
            lambda d: d["backend"]["hooks"].__setitem__("on_startup", "backend.web_switch:on_startup"),
            lambda d: d["backend"]["hooks"].pop("on_startup"),
            lambda d: d["backend"]["hooks"].__setitem__("on_shutdown", "suite_routes:on_shutdown"),
        ],
    }
    for message, edits in changes.items():
        for change in edits:
            monkeypatch.setattr(verifier, "read", edited(change))
            with pytest.raises(ValueError, match=message):
                verifier.check(REPO)


def test_the_pinned_shipped_templates_are_unchanged():
    index = json.loads((ROOT / "company" / "suite-display-index.v2.json").read_text(encoding="utf-8"))
    rows = {row["agentPath"]: row for row in index["agents"]}
    for rel, pin in PINS.items():
        assert sha(ROOT / rel) == pin == rows[rel]["sourceSha256"]
        assert set(rows[rel]["declaredToolAccess"]) >= WEB


def test_the_switch_never_names_kirocrew_owned_state_or_the_network():
    text = MODULE_FILE.read_text(encoding="utf-8")
    code = []
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type in (tokenize.COMMENT,):
            continue
        code.append(token.string)
    joined = " ".join(code)
    for forbidden in (".kiro/agents", "auto_deny_tools", "config.json", "mcp.json", "KiroCrewInternal", "Toolbox",
                      "urlopen", "http://", "https://", "subprocess", "_register_agents", "register_app(",
                      "reconcile_enabled_app_resources", "shutil.rmtree"):
        assert forbidden not in joined, forbidden
    assert text.count("os.replace(") == 1, "every write goes through the one atomic writer"
    server = (ROOT / "backend" / "server.py").read_text(encoding="utf-8")
    proxy = (ROOT / "backend" / "proxy_auth.py").read_text(encoding="utf-8")
    assert "web_switch" not in server and "web_switch" not in proxy


def test_the_ui_says_a_running_session_keeps_its_tools():
    note = "A running session keeps its tools until a new session starts."
    assert note in (ROOT / "ui" / "src" / "web-switch.mjs").read_text(encoding="utf-8")
    assert note in (ROOT / "ui" / "dist" / "index.mjs").read_text(encoding="utf-8")
    overview = (ROOT / "ui" / "src" / "ControlOverview.tsx").read_text(encoding="utf-8")
    assert "{WEB_SWITCH_SESSION_NOTE}" in overview
