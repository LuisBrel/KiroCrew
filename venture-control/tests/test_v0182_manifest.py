"""Venture 0.18.2: the manifest says where Venture runs and which host tools and network use its agents have.

Three manifest fixes, source only (nothing was installed):

- ``platform.os`` names macos, linux and windows. Without it the App Kit default is macos and linux, and the owner's
  gateway is Windows. The Python suites run on Windows; the optional research-improvement experiment scripts do not
  (they need POSIX file locks, as their README says).
- ``permissions.mcpTools`` names exactly the conductor's four host verbs, by bare name. KiroCrew 0.12.0.9
  (``apps/permissions.py`` ``managed_tool_exclusion``, applied in ``apps/bridges_agents.py``) withholds from every
  app agent each host-managed tool the list does not name, and an empty list withholds nothing, so 0.18.1 left every
  host tool reachable by all 23 agents. The match is on the bare name: an ``@kirocrew-dashboard/...`` spelling would
  match nothing and withhold the conductor's own four verbs as well.
- ``permissions.network`` is true: three research roles hold web_fetch and web_search (the owner's web switch turns
  them off). The backend and the page make no outbound call. KiroCrew does not enforce this field.

These are source checks. They do not show that an install materialized the restriction.
"""

import copy
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.18.2"
COUNTS = {"agents": 23, "skills": 30, "sops": 34}
FOUR = ["chat_tag_assign", "chat_tag_create", "session_create", "session_send"]
WEB_ROLES = {"lead-researcher", "research-opportunity-lead", "ux-researcher"}


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def agents():
    return [read(p) for p in read("app.json")["agents"]]


def test_version_is_0182_everywhere():
    assert read("app.json")["version"] == VERSION
    assert read("ui/package.json")["version"] == VERSION
    lock = read("ui/package-lock.json")
    assert lock["version"] == VERSION and lock["packages"][""]["version"] == VERSION
    assert re.findall(r"^## (\S+)", text("CHANGELOG.md"), re.M)[0] == VERSION
    assert text("README.md").startswith(f"# Venture\n\nVersion {VERSION} ([CHANGELOG.md](CHANGELOG.md)).")
    assert read("data/roster.v1.json")["version"] == VERSION
    assert text("docs/RELEASE_STATUS.md").startswith(f"# Venture {VERSION}: release status\n")


def test_counts_are_unchanged():
    m = read("app.json")
    assert {k: len(m[k]) for k in COUNTS} == COUNTS
    row = [l for l in (ROOT.parent / "README.md").read_text(encoding="utf-8").splitlines()
           if l.startswith("| [venture-control](venture-control/README.md)")]
    assert len(row) == 1 and f"| {VERSION} |" in row[0] and "23 agents" in row[0] and "30 skills, 34 SOPs" in row[0]


def test_platform_names_windows_too():
    assert read("app.json")["platform"] == {"os": ["macos", "linux", "windows"]}


def test_mcp_tools_are_the_bare_names_of_the_host_verbs_the_agents_name():
    named = {}
    for a in agents():
        for t in a["tools"]:
            if t.startswith("@"):
                named.setdefault(t.split("/", 1)[1], set()).add(a["name"])
    assert sorted(named) == FOUR
    assert all(owners == {"venture-control-conductor"} for owners in named.values())
    declared = read("app.json")["permissions"]["mcpTools"]
    assert declared == FOUR
    assert not any(c in t for t in declared for c in "@/*")


def test_network_is_declared_for_the_three_research_roles_only():
    p = read("app.json")["permissions"]
    assert p["network"] is True and all(p[k] is False for k in ("spawn", "cron", "storage"))
    web = {a["name"] for a in agents() if {"web_fetch", "web_search"} & set(a["tools"])}
    assert web == WEB_ROLES


def test_the_page_no_longer_says_external_network_disabled():
    for rel in ("ui/src/ControlOverview.tsx", "ui/dist/index.mjs"):  # the source and the rebuilt bundle
        body = text(rel)
        assert "External network: disabled" not in body and "This page: no outbound calls" in body, rel


def test_release_status_says_what_the_manifest_now_declares():
    doc = " ".join(text("docs/RELEASE_STATUS.md").split())
    for needle in ("`platform.os`", "`windows`", "`permissions.mcpTools`", "`permissions.network`",
                   "research-improvement", "every host tool", "`python3`"):
        assert needle in doc, needle


def _verifier():
    spec = importlib.util.spec_from_file_location("verify_single_venture_0182", ROOT.parent / "tools/verify_single_venture.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("change, message", [
    (lambda p: p.update(mcpTools=[]), "mcpTools must be exactly"),
    (lambda p: p.update(mcpTools=["@kirocrew-dashboard/" + t for t in FOUR]), "mcpTools must be exactly"),
    (lambda p: p.update(mcpTools=FOUR + ["artifact_save"]), "mcpTools must be exactly"),
    (lambda p: p.update(network=False), "web use is not declared"),
])
def test_verifier_refuses_the_old_or_a_wrong_manifest(monkeypatch, change, message):
    module = _verifier()
    real = module.read

    def read(path):
        data = real(path)
        if Path(path).name == "app.json" and Path(path).parent.name == "venture-control":
            data = copy.deepcopy(data)
            change(data["permissions"])
        return data

    monkeypatch.setattr(module, "read", read)
    with pytest.raises(ValueError, match=message):
        module.check(ROOT.parent)


def test_verifier_refuses_mcp_tools_the_agent_files_do_not_name(monkeypatch):
    module = _verifier()
    real = module.read

    def read(path):
        data = real(path)
        if Path(path).name == "venture-control-conductor.json":
            data = copy.deepcopy(data)
            data["tools"].remove("@kirocrew-dashboard/chat_tag_create")
        return data

    monkeypatch.setattr(module, "read", read)
    with pytest.raises(ValueError, match="mcpTools differs from the host tools the agents name"):
        module.check(ROOT.parent)


def test_verifier_accepts_the_shipped_manifest():
    assert _verifier().check(ROOT.parent)["version"] == VERSION
