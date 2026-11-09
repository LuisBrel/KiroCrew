"""Venture 0.18.0: chat folders by piece of work, roles as tags (PLAN section 17, decided by Luis on 2026-11-08).

A chat sits in the folder of its piece of work, one level under Venture: Venture/<client>--<project>, Venture/<product>
or Venture/Company (two hyphens join client and project, so no two pieces of work share a name). The role is a tag (role:<agent>) and the title starts with [<folder name>]. tools/folder_for.py
only prints. The conductor holds chat_tag_create and chat_tag_assign in tools only. setup/session-folders.json follows
the shared session-folders kit (Venture, Venture/Conductor, Venture/<agent>) and the workspace layout has two nodes.
An install keeps its old folders; nothing is renamed, moved or deleted.

Venture 0.18.1 and 0.18.2 (2026-11-08): the newest release test pins the version and the counts
(test_v0182_manifest.py); VERSION here is the release these folder checks belong to.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.18.0"
CONDUCTOR = "venture-control-conductor"
TAG_TOOLS = {"@kirocrew-dashboard/chat_tag_assign", "@kirocrew-dashboard/chat_tag_create"}
FOLDER_FOR = ROOT / "tools" / "folder_for.py"
# Area folders 0.13.0 to 0.17.0 made; the shipped text may name them only in the roster's folder moves.
OLD_AREAS = ("Venture/Pipeline", "Venture/Clients", "Venture/Products", "Venture/Growth", "Venture/Library",
             "Venture/Company/Finance")


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def flat(value):
    return " ".join(value.split())


def run(*args):
    return subprocess.run([sys.executable, "-B", str(FOLDER_FOR), *args], capture_output=True, text=True,
                          encoding="utf-8", timeout=30)


def agents():
    return {read(p)["name"]: read(p) for p in read("app.json")["agents"]}


# -- folder_for ------------------------------------------------------------------------


def test_folder_for_self_test_passes():
    result = run("--self-test")
    assert result.returncode == 0 and "checks passed" in result.stdout, result.stderr


@pytest.mark.parametrize("args,folder,tag,prefix,swe", [
    (["--agent", "client-delivery-lead", "--client", "mueller-bau", "--project", "booking-site"],
     "Venture/mueller-bau--booking-site", "role:client-delivery-lead", "[mueller-bau--booking-site] ",
     "Software Engineering/mueller-bau--booking-site/Conductor"),
    (["--agent", "product-lead", "--product", "invoice-helper"],
     "Venture/invoice-helper", "role:product-lead", "[invoice-helper] ", "Software Engineering/invoice-helper/Conductor"),
    (["--agent", "venture-control--chief-of-staff", "--company"],
     "Venture/Company", "role:chief-of-staff", "[Company] ", None),
])
def test_folder_for_prints_one_level_folder_tag_and_prefix(args, folder, tag, prefix, swe):
    result = run(*args, "--json")
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)
    assert (out["folder"], out["tag"], out["title_prefix"], out["swe_folder"]) == (folder, tag, prefix, swe)
    assert out["folder"].count("/") == 1 and out["title_prefix"] == f"[{out['folder'].split('/')[1]}] "
    assert run(*args).stdout == folder + "\n"


@pytest.mark.parametrize("args", [
    [],
    ["--agent", "sales-lead"],
    ["--company"],
    ["--agent", "sales-lead", "--client", "acme"],
    ["--agent", "sales-lead", "--project", "site", "--company"],
    ["--agent", "sales-lead", "--client", "acme", "--product", "tool"],
    ["--agent", "sales-lead", "--client", "Acme GmbH", "--project", "site"],
    ["--agent", "sales-lead", "--client", "acme/../x", "--project", "site"],
    ["--agent", "sales-lead", "--product", "sales-lead"],
    ["--agent", "sales-lead", "--product", "conductor"],
    ["--agent", "sales-lead", "--product", "company"],
    ["--agent", "sales-lead", "--product", "Conductor"],
    *[["--agent", "sales-lead", "--product", old] for old in
      ("clients", "products", "growth", "pipeline", "library", "finance", "research", "control")],
    ["--agent", "sales-lead", "--product", "chief-of-staff"],
    ["--agent", CONDUCTOR, "--company"],
    ["--agent", "Sales-Lead", "--company"],
    ["--agent", "nonexistent-agent", "--company"],
    ["--agent", "frontend-swe", "--company"],
])
def test_folder_for_refuses_bad_input_with_exit_2(args):
    result = run(*args)
    assert result.returncode == 2 and result.stdout == "" and result.stderr.startswith("folder_for: "), result


def test_no_two_pieces_of_work_share_a_folder():
    names = set()
    for args in (["--client", "ab", "--project", "cd-ef"], ["--client", "ab-cd", "--project", "ef"],
                 ["--product", "ab-cd-ef"]):
        result = run("--agent", "sales-lead", *args)
        assert result.returncode == 0, result.stderr
        names.add(result.stdout)
    assert len(names) == 3


def test_a_reserved_name_is_never_offered_as_the_hint():
    result = run("--agent", "sales-lead", "--product", "Conductor")
    assert result.returncode == 2 and "try" not in result.stderr
    assert "try 'my-tool'" in run("--agent", "sales-lead", "--product", "My Tool").stderr


def test_folder_for_only_prints():
    source = text("tools/folder_for.py")
    for call in ("subprocess", "urllib", "socket", "requests", "os.system", "mkdir(", "unlink(", "rename("):
        assert call not in source, call


# -- conductor -------------------------------------------------------------------------


def test_only_the_conductor_holds_the_tag_tools_and_never_auto_approved():
    for name, spec in agents().items():
        held = TAG_TOOLS & set(spec["tools"])
        assert held == (TAG_TOOLS if name == CONDUCTOR else set()), name
        assert not TAG_TOOLS & set(spec["allowedTools"]), name


def test_conductor_starts_a_chat_in_five_steps_with_the_tag():
    prompt = flat(agents()[CONDUCTOR]["prompt"])
    for needle in ("1. Find the folder: run `python3 tools/folder_for.py --agent",
                   "chat_tag_assign with the session key session_create returned and the tag that folder_for printed",
                   "then chat_tag_assign with the id chat_tag_create returned, not with the name",
                   "A failed tag call does not undo the start",
                   "A conductor chat gets no role tag",
                   "Add only that one tag, and only to the session key session_create just returned: never remove a "
                   "tag, never tag any other session, and call chat_tag_create for no other name.",
                   "session_create makes the chat folder on its first chat",
                   "every execute_bash, session_create, session_send, chat_tag_assign and chat_tag_create call waits"):
        assert needle in prompt, needle


def test_no_shipped_text_files_a_chat_in_an_old_area_folder():
    paths = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix in (".md", ".json", ".html", ".py")
             and not {"tests", "node_modules", "__pycache__"} & set(p.relative_to(ROOT).parts)
             and p.relative_to(ROOT).as_posix() not in ("CHANGELOG.md", "data/roster.v1.json")]
    found = [(p.relative_to(ROOT).as_posix(), old) for p in paths for old in OLD_AREAS
             if old in p.read_text(encoding="utf-8", errors="replace")]
    assert found == []


def test_the_hand_off_skills_name_the_swe_project_as_folder_for_prints_it():
    handoff = flat(text("skills/swe-handoff/SKILL.md"))
    assert re.search(r"^version: 1\.2\.0$", text("skills/swe-handoff/SKILL.md"), re.M)
    assert re.search(r"^version: 1\.2\.0$", text("skills/client-folders/SKILL.md"), re.M)
    assert ("set `swe_project` to the name `tools/folder_for.py` prints (`{client}--{project}`, or `{product}` for an"
            " own product)") in handoff
    assert "`Software Engineering/{product}/Conductor`" in handoff
    assert "the same in every folder and chat" not in handoff
    assert "`Software Engineering/{client}--{project}/Conductor`" in handoff
    assert "Software Engineering/{project}" not in handoff and "to the project slug" not in handoff
    assert "`swe_project` (the software engineering project name, `{client}--{project}`" in flat(
        text("skills/client-folders/SKILL.md"))


# -- folders, layout and roster ----------------------------------------------------------


def test_declared_folders_and_layout_follow_the_kit():
    nodes = read("workspace/layout.v1.json")["nodes"]
    assert [(n["key"], n["name"], n["parent"], n["agent"]) for n in nodes] == [
        ("venture", "Venture", "", CONDUCTOR), ("conductor", "Conductor", "venture", CONDUCTOR)]
    declared = read("setup/session-folders.json")["folders"]
    assert declared[:2] == [{"path": "Venture", "default_agent": None},
                            {"path": "Venture/Conductor", "default_agent": CONDUCTOR}]
    assert sorted(f["path"] for f in declared[2:]) == sorted(f"Venture/{a}" for a in agents() if a != CONDUCTOR)
    assert all(f["default_agent"] == f["path"].split("/", 1)[1] for f in declared[2:])


def test_roster_records_the_folder_rule_and_keeps_old_folders():
    roster = read("data/roster.v1.json")
    moves = [m for m in roster["folderMoves"] if m["release"] == VERSION]
    assert len(moves) == 8
    assert {m["to"] for m in moves if m["app"] == "venture-control"} == {
        "Venture/Company", "Venture/{client}--{project}", "Venture/{product}"}
    rule = roster["folderRule"]
    assert rule.startswith(VERSION + ":") and "role:<agent>" in rule
    assert "nothing is renamed, moved or deleted" in rule
