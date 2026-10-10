"""An agent's skills reach it only through skill:// entries in ``resources``.

KiroCrew 0.8.0.3 never reads an agent JSON ``skills`` key: its capability model
takes skills from ``resources`` (agent_capabilities._rows) and kiro-cli loads the
SKILL.md each ``skill://`` URI names (agent_discovery.skill_resource_uris). So an
agent that lists skills must map each one, and every mapping must name a skill
its own app registers. Offline; reads files only.
"""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APPS = sorted(p.parent.name for p in ROOT.glob("*/app.json"))


def agents(app):
    manifest = json.loads((ROOT / app / "app.json").read_text(encoding="utf-8"))
    registered = {Path(rel).name for rel in manifest.get("skills", [])}
    for rel in manifest.get("agents", []):
        yield rel, json.loads((ROOT / app / rel).read_text(encoding="utf-8")), registered


@pytest.mark.parametrize("app", APPS)
def test_listed_skills_are_mapped_as_resources(app):
    for rel, spec, _ in agents(app):
        for name in spec.get("skills", []):
            assert f"skill://~/.kiro/crew/skills/{app}/{name}/SKILL.md" in spec.get("resources", []), (rel, name)


# KiroCrew's own built-in skills, which every host ships; an app may map them.
# Both ship in kiro_crew/builtin_skills/ (checked 2026-10-08 on KiroCrewInternal\current);
# apple-engineering-control maps ios-simulator-preview since its round-2 G2 fix.
HOST_BUILTIN_SKILLS = {"goal-conductor", "ios-simulator-preview"}
APP_FILE = re.compile(r"skill://~/\.kiro/crew/apps/([^/]+)/(.+/SKILL\.md)")
BUILTIN = re.compile(r"skill://~/\.kiro/crew/skills/([^/]+)/SKILL\.md")


def test_the_checks_are_not_vacuous():
    # Every app ships at least its conductor, so each parametrized case reads agents.
    assert all(list(agents(app)) for app in APPS)
    assert any(spec.get("skills") for app in APPS for _, spec, _ in agents(app))


@pytest.mark.parametrize("app", APPS)
def test_every_agent_maps_a_skill_that_resolves(app):
    own = re.compile(r"skill://~/\.kiro/crew/skills/" + re.escape(app) + r"/([^/]+)/SKILL\.md")
    manifest = json.loads((ROOT / app / "app.json").read_text(encoding="utf-8"))
    dirs = {Path(rel).name: ROOT / app / rel for rel in manifest.get("skills", [])}
    for rel, spec, _ in agents(app):
        skills = [r for r in spec.get("resources", []) if isinstance(r, str) and r.startswith("skill://")]
        assert skills, f"{app}/{rel}: maps no skill:// resource"
        for resource in skills:
            match, app_file, builtin = own.fullmatch(resource), APP_FILE.fullmatch(resource), BUILTIN.fullmatch(resource)
            if match:
                assert (dirs.get(match.group(1), ROOT / "missing") / "SKILL.md").is_file(), (rel, resource)
            elif app_file:
                assert app_file.group(1) == app and (ROOT / app / app_file.group(2)).is_file(), (rel, resource)
            else:
                assert builtin and builtin.group(1) in HOST_BUILTIN_SKILLS, (rel, resource)


@pytest.mark.parametrize("app", APPS)
def test_mapped_skills_are_registered_by_the_app(app):
    own = re.compile(r"skill://~/\.kiro/crew/skills/" + re.escape(app) + r"/([^/]+)/SKILL\.md")
    for rel, spec, registered in agents(app):
        for resource in spec.get("resources", []):
            match = own.fullmatch(resource)
            if match:
                assert match.group(1) in registered, (rel, resource)
