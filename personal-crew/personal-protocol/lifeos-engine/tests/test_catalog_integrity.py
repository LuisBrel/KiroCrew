from __future__ import annotations

import json
from pathlib import Path

from runtime.repository_validation import validate_repository

ROOT = Path(__file__).resolve().parents[1]


def load(name: str):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def test_repository_validation_passes() -> None:
    report = validate_repository(ROOT)
    assert report.passed, report.as_dict()


def test_unified_team_has_38_active_roles_and_governance() -> None:
    agents = load("config/agents.json")["agents"]
    active = {agent["id"] for agent in agents if agent["status"] == "active"}
    assert len(agents) == 45
    assert len(active) == 38
    assert {
        "life_orchestrator",
        "luis_b_curator",
        "privacy_guardian",
        "security_agent",
        "permission_controller",
        "action_gatekeeper",
        "audit_agent",
        "evaluation_agent",
        "financial_organizer",
        "experience_travel_planner",
    } <= active
    assert {agent["team"] for agent in agents} == {"LifeOS"}


def test_agent_documents_and_ids_are_bijective() -> None:
    agents = load("config/agents.json")["agents"]
    ids = {agent["id"] for agent in agents}
    docs = {
        path.stem
        for path in (ROOT / "agents").glob("*.md")
        if path.name != "COMMON_CONTRACT.md"
    }
    assert ids == docs
    assert len(ids) == len(agents)


def test_skill_registry_is_explicit_and_documented() -> None:
    skills = load("config/skills.json")["skills"]
    ids = {skill["id"] for skill in skills}
    docs = {path.stem for path in (ROOT / "skills").glob("*.md")}
    assert len(skills) >= 136
    assert ids == docs
    assert all(skill["status"] in {"implemented", "unavailable"} for skill in skills)
    assert all(
        skill.get("handler")
        for skill in skills
        if skill["status"] == "implemented"
    )
    assert all(
        skill.get("reason")
        for skill in skills
        if skill["status"] == "unavailable"
    )


def test_grants_reference_only_active_implemented_skills() -> None:
    agents = {agent["id"]: agent for agent in load("config/agents.json")["agents"]}
    skills = {skill["id"]: skill for skill in load("config/skills.json")["skills"]}
    grants = load("config/agent_grants.json")["grants"]
    assert set(grants) == set(agents)
    for agent_id, grant in grants.items():
        assert grant["status"] == agents[agent_id]["status"]
        assert grant["action_ceiling"] == agents[agent_id]["action_ceiling"]
        for skill_id in grant["skills"]:
            assert skill_id in skills
            assert skills[skill_id]["status"] == "implemented"


def test_all_access_profiles_are_resolvable() -> None:
    profiles = load("config/agent_access.json")["profiles"]
    agents = load("config/agents.json")["agents"]
    assert len(profiles) >= 17
    assert all(agent["access_profile"] in profiles for agent in agents)
    assert profiles["user"]["sealed"] is True
    assert all(
        profile.get("sealed") is False
        for name, profile in profiles.items()
        if name != "user"
    )


def test_tool_catalog_is_provider_neutral_and_fail_closed() -> None:
    tools = load("config/tools.json")["tools"]
    assert len(tools) == 11
    assert len({tool["id"] for tool in tools}) == len(tools)
    assert any(tool["id"] == "canonical_store" and tool["status"] == "implemented" for tool in tools)
    assert all(tool["status"] in {"implemented", "disabled", "unavailable"} for tool in tools)


def test_requirements_matrix_has_unique_traceable_entries() -> None:
    requirements = load("REQUIREMENTS_MATRIX.json")["requirements"]
    ids = [item["id"] for item in requirements]
    assert len(ids) == len(set(ids))
    assert len(ids) >= 17
    assert all(item["status"] in {"implemented", "validated", "deferred", "blocked"} for item in requirements)


def test_calendar_provider_catalog_is_readonly_and_disabled_by_default() -> None:
    config = load("config/calendar_providers.json")
    providers = {item["provider_id"]: item for item in config["providers"]}
    assert config["default_provider"] == "disabled_calendar"
    assert providers["disabled_calendar"]["status"] == "disabled"
    assert providers["google_calendar_v3"]["status"] == "disabled"
    assert providers["google_calendar_v3"]["network_access"] is False
    assert all(item["read_only"] is True for item in providers.values())
    assert all(item["network_access"] is False for item in providers.values())
    calendar = next(tool for tool in load("config/tools.json")["tools"] if tool["id"] == "calendar")
    assert calendar["status"] == "implemented"
    assert calendar["write_operations"] == []
    assert calendar["raw_event_content_persisted"] is False
    assert calendar["credentials_persisted"] is False


def test_skill_portfolio_accounts_for_all_original_unavailable_skills() -> None:
    from runtime.skill_portfolio import SkillPortfolio
    portfolio = SkillPortfolio(ROOT)
    summary = portfolio.summary().as_dict()
    assert summary["audited"] == 112
    assert summary["implement"] == 11
    assert summary["merge"] == 23
    assert summary["retire"] == 2
    assert summary["defer"] == 76
    assert summary["actionable_backlog"] == 76


def test_agent_registry_allowed_skills_match_executable_grants() -> None:
    agents = {item["id"]: item for item in load("config/agents.json")["agents"]}
    grants = load("config/agent_grants.json")["grants"]
    assert set(agents) == set(grants)
    for agent_id, agent in agents.items():
        assert set(agent.get("allowed_skills", [])) == set(grants[agent_id]["skills"])


def test_literal_store_edge_relations_are_registered() -> None:
    import ast
    from runtime.store import EDGE_RELATIONS

    discovered: set[str] = set()
    for path in (ROOT / "runtime").glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            if node.func.attr not in {"link", "_link", "unlink"}:
                continue
            relation = None
            if len(node.args) >= 3 and isinstance(node.args[2], ast.Constant):
                relation = node.args[2].value
            for keyword in node.keywords:
                if keyword.arg == "relation" and isinstance(keyword.value, ast.Constant):
                    relation = keyword.value.value
            if isinstance(relation, str):
                discovered.add(relation)
    assert discovered <= EDGE_RELATIONS, sorted(discovered - EDGE_RELATIONS)


def test_reference_edges_do_not_become_derivation_edges() -> None:
    from runtime.store import DERIVATION_RELATIONS, EDGE_RELATIONS

    assert {"documents", "dates", "has_member", "merged_into"} <= EDGE_RELATIONS
    assert not ({"documents", "dates", "has_member", "merged_into"} & DERIVATION_RELATIONS)
    assert "has_check" in DERIVATION_RELATIONS
