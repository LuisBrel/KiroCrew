"""Flat skill-link names across the kirocrew_apps apps.

KiroCrew's ``apps/bridges.py`` links every app skill twice: namespaced at
``~/.kiro/crew/skills/<app>/<folder>`` and FLAT at ``~/.kiro/crew/skills/<folder>``. A later
app whose skill folder has the same name replaces the flat link. apple-engineering-control's
entry-skill folders therefore carry an ``apple-`` prefix (round 3, G12) so that none of its
flat names is shared with another app. The one exemption is the session-folders installer
skill, which every app vendors byte-identically by design.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPLE = "apple-engineering-control"
SHARED_BY_DESIGN = {"session-folders"}


def flat_names(root: Path | None = None) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for manifest in sorted((root or ROOT).glob("*/app.json")):
        for rel in json.loads(manifest.read_text(encoding="utf-8")).get("skills", []):
            out.setdefault(Path(rel).name, set()).add(manifest.parent.name)
    return out


def files_of(folder: Path) -> dict[str, bytes]:
    return {p.relative_to(folder).as_posix(): p.read_bytes()
            for p in sorted(folder.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


def test_apple_flat_skill_names_are_not_shared_with_another_app() -> None:
    names = flat_names()
    apple = sorted(n for n, apps in names.items() if APPLE in apps)
    assert len(apple) == 36
    shared = sorted(n for n in apple if len(names[n]) > 1 and n not in SHARED_BY_DESIGN)
    assert shared == []


def test_apple_entry_skill_folders_carry_the_app_prefix() -> None:
    skills = json.loads((ROOT / APPLE / "app.json").read_text(encoding="utf-8"))["skills"]
    entry = [Path(rel).name for rel in skills if rel.startswith("library/skills/")]
    assert len(entry) == 34
    assert [n for n in entry if not n.startswith("apple-")] == []


def test_the_shared_session_folders_skill_is_byte_identical_in_every_app() -> None:
    owners = sorted(flat_names()["session-folders"])
    expected = sorted(path.parent.name for path in ROOT.glob("*/app.json"))
    assert owners == expected
    first = files_of(ROOT / owners[0] / "setup" / "session-folders")
    assert first
    for app in owners[1:]:
        assert files_of(ROOT / app / "setup" / "session-folders") == first, app
