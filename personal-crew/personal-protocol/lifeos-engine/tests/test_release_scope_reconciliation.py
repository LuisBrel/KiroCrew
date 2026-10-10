from __future__ import annotations

import json
from pathlib import Path

from runtime.release_scope import build_release_scope

ROOT = Path(__file__).resolve().parents[1]


def test_release_scope_exactly_covers_current_skill_registry() -> None:
    payload = build_release_scope(ROOT)
    registry = json.loads((ROOT / "config" / "skills.json").read_text(encoding="utf-8"))["skills"]
    assert payload["skills_total"] == len(registry)
    assert {item["id"] for item in payload["skills"]} == {item["id"] for item in registry}
    assert payload["internal_scope_resolved"] is True
    assert payload["release_blocking_skills"] == []


def test_unavailable_skill_dispositions_are_audited_and_fail_closed() -> None:
    payload = build_release_scope(ROOT)
    by_id = {item["id"]: item for item in payload["skills"]}
    skills = json.loads((ROOT / "config" / "skills.json").read_text(encoding="utf-8"))["skills"]
    unavailable = [item for item in skills if item["status"] != "implemented"]
    assert unavailable
    allowed = {"merged_alias", "retired", "post_1_0_optional"}
    assert {by_id[item["id"]]["release_disposition"] for item in unavailable} <= allowed
    assert all(by_id[item["id"]]["release_blocking"] is False for item in unavailable)


def test_merged_aliases_have_replacements_and_do_not_become_implemented() -> None:
    payload = build_release_scope(ROOT)
    aliases = [item for item in payload["skills"] if item["release_disposition"] == "merged_alias"]
    assert aliases
    assert all(item["replacement_skills"] for item in aliases)
    assert all(item["registry_status"] == "unavailable" for item in aliases)


def test_current_release_scope_file_matches_generator() -> None:
    expected = build_release_scope(ROOT)
    actual = json.loads((ROOT / "config" / "release_scope.json").read_text(encoding="utf-8"))
    assert actual == expected
