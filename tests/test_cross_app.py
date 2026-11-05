"""Cross-app contract: every app ships its conductor, and nothing points at a missing file.

Offline; reads files only. Each rule names the decision it enforces, so a red test
says which recorded choice a change broke:

- R13-W-R1 / R13-W-D7: every app ships ``<app id>-conductor``; the one listed
  exception is software-engineering-control, whose conductor is
  ``software-engineering-lead-swe``.
- R13-W-R2 as ruled by the R14 conductor: every app conductor that already holds
  tools gets ``chat_folder_tree`` and ``chat_folder_create`` as per-tool
  ``@kirocrew-dashboard/<tool>`` refs. research-studio (R13-RS-D3) and
  venture-control (R13-V-D3) keep tool-less / folder-tool-less conductors, and
  kirocrew-conductor runs their folder setup. R18 V2: venture-control's conductor
  may hold exactly the approval-gated session_create and session_send refs.
- Least privilege: the gateway materialises the dashboard server for a per-tool
  ref (kiro_crew/apps/bridges.py ``_materialize_managed_refs``), so no app agent
  needs the bare ``@kirocrew-dashboard``, which would expose every dashboard tool.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APPS = sorted(p.parent.name for p in ROOT.glob("*/app.json"))
CONDUCTOR_EXCEPTIONS = {"software-engineering-control": "software-engineering-lead-swe"}  # R13-W-D7
NO_FOLDER_TOOLS = {  # R13-W-R2 does not apply; the decision that says so
    "research-studio": "R13-RS-D3: the conductor has no tools; the release gate requires it",
    "venture-control": "R13-V-D3: kirocrew-conductor runs Venture's folder setup (W-D8 grants hold)",
}
FOLDER_TOOLS = ("@kirocrew-dashboard/chat_folder_tree", "@kirocrew-dashboard/chat_folder_create")
# R18 V2: dashboard refs a NO_FOLDER_TOOLS conductor may still hold (none are folder tools).
SESSION_TOOLS = {"venture-control": {"@kirocrew-dashboard/session_create", "@kirocrew-dashboard/session_send"}}
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
# Repository-level documents whose relative links must resolve in this checkout.
# docs/kirocrew-{app-kit,rfcs,specs} are vendored KiroCrew Core text that links
# into Core's own tree, so they are not part of this check. Instead, each of their
# folders that holds such a link carries a one-line CORE_LINKS.md (D-L1, tested below).
ROOT_DOCS = ("README.md", "AGENTS.md", "CUTOVER_ACCEPTANCE.md", "KIROCREW_VENTURE_SUITE.md", "tools/README.md")


def manifest(app):
    return json.loads((ROOT / app / "app.json").read_text(encoding="utf-8"))


def conductor_name(app):
    return CONDUCTOR_EXCEPTIONS.get(app, f"{app}-conductor")


def agent_specs(app):
    for rel in manifest(app).get("agents") or []:
        yield rel, json.loads((ROOT / app / rel).read_text(encoding="utf-8"))


def test_the_allowlists_name_real_apps():
    assert set(CONDUCTOR_EXCEPTIONS) <= set(APPS)
    assert set(NO_FOLDER_TOOLS) <= set(APPS)
    assert len(APPS) >= 8


@pytest.mark.parametrize("app", APPS)
def test_every_app_ships_and_declares_its_conductor(app):
    names = {spec.get("name"): rel for rel, spec in agent_specs(app)}
    want = conductor_name(app)
    assert want in names, f"{app}: app.json agents must list {want}"
    decl = json.loads((ROOT / app / "setup" / "session-folders.json").read_text(encoding="utf-8"))
    conductor_folders = [f for f in decl["folders"] if f["path"].endswith("/Conductor")]
    assert [f["default_agent"] for f in conductor_folders] == [want]


@pytest.mark.parametrize("app", APPS)
def test_conductors_with_tools_can_create_their_folders(app):
    spec = next(s for _, s in agent_specs(app) if s.get("name") == conductor_name(app))
    tools = spec.get("tools") or []
    if app in NO_FOLDER_TOOLS:
        dashboard = {str(t) for t in tools if str(t).startswith("@kirocrew-dashboard")}
        assert dashboard <= SESSION_TOOLS.get(app, set()), NO_FOLDER_TOOLS[app]
        return
    assert tools, f"{app}: its conductor holds no tools; record a decision in NO_FOLDER_TOOLS or grant them"
    for ref in FOLDER_TOOLS:
        assert ref in tools, f"{app}: {conductor_name(app)} tools must include {ref} (R13-W-R2)"
    # A conductor runs the planner in the session-folders skill, so it maps that skill.
    assert f"skill://~/.kiro/crew/skills/{app}/session-folders/SKILL.md" in (spec.get("resources") or [])


@pytest.mark.parametrize("app", APPS)
def test_no_agent_holds_the_whole_dashboard_server(app):
    for rel, spec in agent_specs(app):
        assert "@kirocrew-dashboard" not in (spec.get("tools") or []), (
            f"{app}/{rel}: grant the per-tool refs it needs, not the whole @kirocrew-dashboard server")


def declared_paths(app, m):
    for rel in m.get("agents") or []:
        yield "agents", rel
    for rel in m.get("skills") or []:
        yield "skills", f"{rel}/SKILL.md"
    for entry in m.get("sops") or []:
        rel = entry if isinstance(entry, str) else (entry.get("path") or entry.get("file") or "")
        if rel:
            yield "sops", rel
    ui = m.get("ui") or {}
    if ui.get("entry"):
        yield "ui.entry", f"ui/{ui['entry']}"
    for page in ui.get("pages") or []:
        if page.get("entryPoint"):
            yield "ui.pages", f"ui/{page['entryPoint']}"
    for control in (m.get("contributes") or {}).get("sessionControls") or []:
        if control.get("entryPoint"):
            yield "sessionControls", f"ui/{control['entryPoint']}"
    backend = m.get("backend") or {}
    if backend.get("entryPoint"):
        yield "backend.entryPoint", backend["entryPoint"]
    for key in ("iconPath", "iconPathDark"):
        if m.get(key):
            yield key, m[key]


@pytest.mark.parametrize("app", APPS)
def test_every_path_app_json_names_exists(app):
    m = manifest(app)
    assert m.get("name") == app
    missing = [f"{kind}: {rel}" for kind, rel in declared_paths(app, m) if not (ROOT / app / rel).is_file()]
    assert missing == []


def dead_links(doc: Path, root: Path = ROOT):
    out = []
    for number, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), 1):
        for target in LINK.findall(line):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
                continue
            path = target.split("#", 1)[0]
            if path and not (doc.parent / path).exists():
                out.append(f"{doc.relative_to(root).as_posix()}:{number} -> {target}")
    return out


@pytest.mark.parametrize("app", APPS)
def test_app_readme_and_docs_links_resolve(app):
    docs = [ROOT / app / "README.md", ROOT / app / "AGENTS.md", *sorted((ROOT / app / "docs").glob("*.md"))]
    found = [link for doc in docs if doc.is_file() for link in dead_links(doc)]
    assert found == []


def test_repository_level_links_resolve():
    found = [link for rel in ROOT_DOCS if (ROOT / rel).is_file() for link in dead_links(ROOT / rel)]
    found += [link for doc in sorted((ROOT / "docs").glob("*.md")) for link in dead_links(doc)]
    # Dated records moved to docs/archive/ in round 2 (2026-10-08) stay link-checked.
    found += [link for doc in sorted((ROOT / "docs" / "archive").rglob("*.md")) for link in dead_links(doc)]
    assert found == []


def test_the_link_check_catches_a_dead_link(tmp_path):
    doc = tmp_path / "README.md"
    doc.write_text("[ok](README.md) [web](https://example.com) [gone](missing.md) [anchor](#x)\n", encoding="utf-8")
    assert dead_links(doc, tmp_path) == ["README.md:1 -> missing.md"]


VENDORED_CORE_DOCS = ("docs/kirocrew-app-kit", "docs/kirocrew-rfcs", "docs/kirocrew-specs")
CORE_LINKS_NOTE = "CORE_LINKS.md"
# D-L1 (R14 X4, R24 A23): the vendored text is left as Core wrote it, except 4 link
# targets retargeted to ``../kirocrew-app-kit/`` (docs/kirocrew-specs/app-kit-platform.md:6,8;
# docs/kirocrew-rfcs/rfc-everything-is-an-app.md:126,349); these are the folders whose
# documents link to Core files kirocrew_apps does not ship, and how many.
CORE_ONLY_LINKS = {"docs/kirocrew-rfcs": 20, "docs/kirocrew-specs": 22}


def test_vendored_core_folders_say_their_links_resolve_only_in_core():
    counts, notes = {}, set()
    for top in VENDORED_CORE_DOCS:
        for folder in sorted({doc.parent for doc in (ROOT / top).rglob("*.md")}):
            rel = folder.relative_to(ROOT).as_posix()
            dead = [link for doc in sorted(folder.glob("*.md")) if doc.name != CORE_LINKS_NOTE
                    for link in dead_links(doc)]
            if dead:
                counts[rel] = len(dead)
            note = folder / CORE_LINKS_NOTE
            if note.is_file():
                notes.add(rel)
                lines = note.read_text(encoding="utf-8").splitlines()
                assert len(lines) == 1, f"{rel}/{CORE_LINKS_NOTE} must be one line"
                assert "resolve only inside KiroCrew Core" in lines[0], rel
                assert f" {len(dead)} of them " in lines[0], f"{rel}: the note's count is not {len(dead)}"
                assert dead_links(note) == [], rel
    assert counts == CORE_ONLY_LINKS
    assert notes == set(CORE_ONLY_LINKS)
