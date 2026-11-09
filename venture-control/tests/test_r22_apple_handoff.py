"""R22 (2026-11-07): Venture's Apple hand-off names the team that owns Apple work now.

apple-engineering-control was merged into software-engineering-control 0.11.0 and removed. Native Apple
engineering belongs to that app's Apple team: its conductor software-engineering-lead-swe and its seven
-ap agents. Signing, notarization, App Store submission and TestFlight distribution stay the person's;
that team only prepares them. Venture hands work over only when the page shows the conductor and all
seven -ap agents as that app's own (Luis 2026-11-07, option 1); anything less keeps it a plan.

Source contracts only: no live install, detection or hand-off. The two checks that read the
software-engineering-control folder skip when this checkout does not have it.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
OLD_APP = "apple-engineering-control"
NEW_APP = "software-engineering-control"
LEAD = "software-engineering-lead-swe"
SEVEN = ["architect-ap", "platform-engineer-ap", "backend-engineer-ap", "designer-ap", "builder-ap", "reviewer-ap",
         "product-release-ap"]
OWNER_ONLY = "signing, notarization, App Store submission and TestFlight distribution stay with the person"
LIBRARY = "`~/.kiro/crew/apps/software-engineering-control/apple/library/agent-system/skills/<name>/SKILL.md`"
PACK = ROOT / "skills" / "apple-platform-skill-pack"
MANIFEST = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
AGENTS = {rel: json.loads((ROOT / rel).read_text(encoding="utf-8")) for rel in MANIFEST["agents"]}
TEXT_SUFFIXES = {".json", ".md", ".mjs", ".tsx", ".ts", ".py", ".html", ".yaml", ".yml", ".txt"}


def shipped_text_files():
    """Every text file the package carries, minus its tests and the dated change log."""
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        if {"node_modules", "__pycache__", "tests"} & set(rel.parts) or rel.as_posix() == "CHANGELOG.md":
            continue
        yield rel.as_posix(), path.read_text(encoding="utf-8")


def test_no_shipped_file_names_the_removed_apple_app():
    assert [rel for rel, text in shipped_text_files() if OLD_APP in text] == []


def test_the_page_line_is_the_apple_team_not_an_apple_app():
    assert [rel for rel, text in shipped_text_files() if "Apple team app" in text] == []


def test_every_agent_that_mentions_native_apple_work_names_the_owning_team():
    mentions = {rel: s for rel, s in AGENTS.items() if re.search(r"native apple", s["prompt"], re.I)}
    # Venture 0.11.0: 42 -> 28, the 14 Venture Apple copies are gone. Venture 0.12.0: 28 -> 15, 16 roles retired.
    # Venture 0.13.0: 15 -> 4, the conductor and the product trio (the Apple pack is on the trio only).
    assert len(mentions) == 4
    assert [rel for rel, s in mentions.items() if NEW_APP not in s["prompt"]] == []


def test_every_apple_pack_role_keeps_signing_and_submission_with_the_person():
    pack = {rel: s for rel, s in AGENTS.items() if any(u.endswith("/apple-platform-skill-pack/SKILL.md") for u in s["resources"])}
    assert len(pack) == 3  # Venture 0.13.0: the product trio
    for rel, s in pack.items():
        assert OWNER_ONLY in s["prompt"], rel
        assert "through the Venture conductor" in s["prompt"], rel


def test_every_role_that_hands_apple_work_over_routes_it_and_keeps_signing_with_the_person():
    # Venture 0.12.0: exactly the pack roles (frontend-engineer, the one role that deferred native Apple work
    # without loading the pack, retired).
    conductor = "agents/venture-control-conductor.json"
    hand = {rel: s for rel, s in AGENTS.items() if rel != conductor and f"to the Apple team of the {NEW_APP} app" in s["prompt"]}
    pack = {rel for rel, s in AGENTS.items() if any(u.endswith("/apple-platform-skill-pack/SKILL.md") for u in s["resources"])}
    assert len(hand) == 3 and set(hand) == pack  # Venture 0.13.0: the product trio
    for rel, s in hand.items():
        assert OWNER_ONLY in s["prompt"], rel
        assert "through the Venture conductor" in s["prompt"], rel


def test_the_conductor_hands_off_to_the_lead_only_with_all_seven():
    prompt = AGENTS["agents/venture-control-conductor.json"]["prompt"]
    block = " ".join(prompt.split("Apple build, test and release work.", 1)[1].split("\n\n", 1)[0].split())
    for needle in (f"agent set to {LEAD}, exactly the name the page shows", "folder Software Engineering/Conductor",
                   "(" + ", ".join(SEVEN) + ")", f"Present needs {LEAD} and all seven -ap agents",
                   "a missing -ap agent means that app's Apple group is off, which reads as not present",
                   "(a name listed only from another app's file reads as unknown)",
                   "Signing, notarization, App Store submission and TestFlight distribution stay Luis's own"):
        assert needle in block, needle


def test_the_page_checks_the_lead_and_the_seven_by_their_own_files():
    module = (ROOT / "ui/src/apple-team.mjs").read_text(encoding="utf-8")
    assert f"export const APPLE_APP = '{NEW_APP}'" in module
    assert f"export const APPLE_CONDUCTOR = '{LEAD}'" in module
    listed = re.search(r"export const APPLE_AGENTS = Object\.freeze\(\[(.*?)\]\)", module, re.S).group(1)
    assert re.findall(r"'([a-z0-9-]+)'", listed) == SEVEN
    assert "APPLE_APP + '--' + name + '.json'" in module


def test_the_skill_pack_points_at_the_sealed_apple_library():
    for name in ("SKILL.md", "MANIFEST.md"):
        text = (PACK / name).read_text(encoding="utf-8")
        assert LIBRARY in text, name
        assert "apps/" + OLD_APP not in text, name


def test_the_seven_and_the_lead_are_the_software_engineering_apps_own():
    swe = REPO / NEW_APP
    if not (swe / "setup" / "agent-groups.json").is_file():
        pytest.skip("software-engineering-control is not in this checkout")
    groups = json.loads((swe / "setup" / "agent-groups.json").read_text(encoding="utf-8"))["groups"]
    apple = [g for g in groups if g["name"] == "apple"]
    assert len(apple) == 1
    names = [json.loads((swe / rel).read_text(encoding="utf-8"))["name"] for rel in apple[0]["agents"]]
    assert sorted(names) == sorted(SEVEN)
    assert json.loads((swe / "agents" / f"{LEAD}.json").read_text(encoding="utf-8"))["name"] == LEAD
    folders = json.loads((swe / "setup" / "session-folders.json").read_text(encoding="utf-8"))["folders"]
    assert {"path": "Software Engineering/Conductor", "default_agent": LEAD} in folders


def test_every_skill_the_pack_names_is_in_the_sealed_library():
    library = REPO / NEW_APP / "apple" / "library" / "agent-system" / "skills"
    if not library.is_dir():
        pytest.skip("software-engineering-control is not in this checkout")
    listed = re.findall(r"^- ([a-z0-9-]+)$", (PACK / "MANIFEST.md").read_text(encoding="utf-8").split("## Skills", 1)[1], re.M)
    assert len(listed) == 97
    assert [name for name in listed if not (library / name / "SKILL.md").is_file()] == []
