"""Every Learning Hub agent loads its skills through skill:// resources, never a skills key.

KiroCrew 0.8.0.3 never reads an agent JSON ``skills`` key: only ``resources`` load. Each
URI must resolve, through an app.json ``skills`` entry, to a SKILL.md this app ships.
Source contracts only; no gateway is contacted.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
URI = re.compile(r"skill://~/\.kiro/crew/skills/learning-hub/([a-z0-9-]+)/SKILL\.md")
MANIFEST = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
SKILLS = {Path(entry).name: entry for entry in MANIFEST["skills"]}
AGENTS = [(rel, json.loads((ROOT / rel).read_text(encoding="utf-8"))) for rel in MANIFEST["agents"]]
TUTORS = ("math-analysis", "computer-vision", "statistics", "artificial-intelligence",
          "german", "german-c1", "spanish", "python", "cloud-computing", "oop-functional-python", "sql-databases",
          "research-methods", "interdisciplinary-knowledge", "communication-business")


def front_matter_name(path):
    match = re.match(r"^---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.S)
    assert match, f"{path} has no front matter"
    name = re.search(r"^name:\s*(\S+)\s*$", match.group(1), re.M)
    return name.group(1) if name else None


def test_every_agent_file_is_declared_in_the_manifest():
    on_disk = {f"agents/{p.name}" for p in (ROOT / "agents").glob("*.json")}
    assert on_disk == set(MANIFEST["agents"])
    assert len(MANIFEST["agents"]) == 16 == len(set(MANIFEST["agents"]))


def test_skill_leaves_are_unique_so_each_uri_resolves_to_one_skill():
    assert len(SKILLS) == len(MANIFEST["skills"])
    for leaf, entry in SKILLS.items():
        skill_md = ROOT / entry / "SKILL.md"
        assert skill_md.is_file(), entry
        assert front_matter_name(skill_md) == leaf, entry


@pytest.mark.parametrize("rel,spec", AGENTS, ids=[rel for rel, _ in AGENTS])
def test_agent_has_no_skills_key_and_resolving_skill_resources(rel, spec):
    assert "skills" not in spec, f"{rel}: KiroCrew ignores 'skills'; map skills in 'resources'"
    resources = spec.get("resources")
    assert isinstance(resources, list) and resources, f"{rel}: maps no skill"
    assert len(set(resources)) == len(resources)
    for uri in resources:
        match = URI.fullmatch(uri)
        assert match, f"{rel}: {uri} is not a learning-hub skill:// URI"
        leaf = match.group(1)
        assert leaf in SKILLS, f"{rel}: {leaf} is not an app.json skill"
        assert (ROOT / SKILLS[leaf] / "SKILL.md").is_file(), f"{rel}: {leaf} has no SKILL.md"


def _leaves(spec):
    return [URI.fullmatch(uri).group(1) for uri in spec["resources"]]


def test_each_agent_maps_the_skills_it_needs():
    specs = {spec["name"]: spec for _, spec in AGENTS}
    for tutor in TUTORS:
        assert {"course-tutor", "learning-protocol"} <= set(_leaves(specs[tutor])), tutor
    assert "session-folders" in _leaves(specs["learning-hub-conductor"])
    assert {"learning-protocol", "study-pack"} <= set(_leaves(specs["learning-hub-conductor"]))
    # Round 2: the vendored book-to-skill copy was dropped; no agent maps it any more.
    assert all("book-to-skill" not in _leaves(spec) for spec in specs.values())
    assert "course-factory" in _leaves(specs["learning-hub-conductor"])
    assert all("course-factory" not in _leaves(specs[tutor]) for tutor in TUTORS)
    assert {"course-tutor", "learning-protocol"} <= set(_leaves(specs["learning-hub-study-coach"]))


def test_every_tutor_excludes_the_host_control_plane():
    """A course tutor is its own course server, not the KiroCrew control plane.

    The ACP runtime mounts the managed servers for every agent; without a
    ``managedToolPolicy.exclude`` a tutor was handed 110 host tools (spawn_run,
    cron_*, computer_*, browser, ...) while its spec still looked confined to
    ``@learning-hub:<course>``. The exclusion is what the managed servers honour.
    """
    dangerous = {"spawn_run", "cron_add", "task_run", "computer_click", "browser",
                 "select_crew", "deploy_artifact", "send_message"}
    for course in TUTORS:
        spec = json.loads((ROOT / f"agents/{course}.json").read_text(encoding="utf-8"))
        policy = spec.get("managedToolPolicy")
        assert isinstance(policy, dict), course
        excluded = policy.get("exclude")
        assert isinstance(excluded, list) and len(excluded) >= 100, course
        assert all(isinstance(name, str) for name in excluded), course
        assert dangerous <= set(excluded), course
        # The course's own tools are NOT hidden: only the host plane is.
        assert not any(name.startswith("learning-hub") for name in excluded), course
        assert spec["tools"] == [f"@learning-hub:{course}"]


@pytest.fixture
def preparer(monkeypatch):
    service = types.ModuleType("backend.service")
    service.COURSES = TUTORS
    monkeypatch.setitem(sys.modules, "backend.service", service)
    spec = importlib.util.spec_from_file_location("resources_preparer_under_test", ROOT / "prepare_install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_install_gate_approves_exactly_the_shipped_resources(preparer):
    for _, spec in AGENTS:
        assert spec["resources"] == preparer.approved_resources(spec["name"]), spec["name"]


def test_agent_prompts_contain_no_gateway_template_placeholder_collisions():
    import re
    pat = re.compile(r"\{[A-Z][A-Z0-9_]*\}")
    for path, spec in AGENTS:
        matches = pat.findall(spec.get("prompt", ""))
        assert not matches, f"{path} has unresolved placeholder-like braces {matches}"


def test_every_course_agent_ships_foundational_pedagogy_and_traps():
    checked = []
    trap_blocks = {}
    for path, spec in AGENTS:
        name = spec.get("name", "")
        if name.startswith("learning-hub-"):
            continue
        prompt = spec.get("prompt", "")
        assert "<!-- foundational-pedagogy:v1 -->" in prompt, f"{path} missing foundational-pedagogy block"
        assert "Phase 0" in prompt and "Diagnostic" in prompt, f"{path} missing roadmap or diagnostic ladder"
        assert (
            "High-Yield Foundational Traps & Progressive Guard" in prompt
            or "Prerequisite Order & Formulary Awareness" in prompt
        ), f"{path} missing course-specific foundational trap guard"
        marker = (
            "High-Yield Foundational Traps & Progressive Guard"
            if "High-Yield Foundational Traps & Progressive Guard" in prompt
            else "Prerequisite Order & Formulary Awareness"
        )
        tail = prompt.split(marker, 1)[1].strip()
        assert tail not in trap_blocks, f"{path} duplicates trap guard from {trap_blocks[tail]} (untailored template)"
        trap_blocks[tail] = path
        checked.append(path)
    assert len(checked) >= 11, f"Expected at least 11 course agents, checked {len(checked)}"


@pytest.mark.parametrize("slug", TUTORS)
def test_onboarding_roadmap_belongs_to_active_course(slug):
    prompt = json.loads((ROOT / "agents" / (slug + ".json")).read_text())["prompt"]
    ladders = re.findall(r"Course Roadmap & Diagnostic Ladder \(`([^`]+)`\)", prompt)
    assert ladders == [slug]


@pytest.mark.parametrize("slug", ("german", "german-c1"))
def test_german_course_instructions_include_c1_without_a_conflicting_cap(slug):
    prompt = json.loads((ROOT / "agents" / (slug + ".json")).read_text())["prompt"]
    assert "C1" in prompt and "source speaker" in prompt
    assert "canonical A1-B2" not in prompt and "PROTOCOL (A1 -> B2)" not in prompt


def test_spanish_tutor_has_its_own_grammar_and_simulator():
    prompt = json.loads((ROOT / "agents/spanish.json").read_text())["prompt"]
    assert "Spanish" in prompt and "spanish-contrast-lab" in prompt
    assert "GERMAN CEFR COACHING" not in prompt and "german-syntax-builder" not in prompt
