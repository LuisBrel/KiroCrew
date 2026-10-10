from __future__ import annotations

import pytest

from runtime.dispatcher import DispatchError


RESEARCH_AGENTS = {
    "deep_researcher",
    "evidence_synthesizer",
    "knowledge_scout",
    "research_director",
    "source_verifier",
}


def test_research_agents_are_tainted_data_plane_only(runtime):
    for agent_id in RESEARCH_AGENTS:
        boundary = runtime.dispatcher.execution_boundary(agent_id)
        assert boundary["shell_access"] is False
        assert boundary["filesystem_access"] is False
        assert boundary["browser_access"] is False
        assert boundary["arbitrary_tool_access"] is False
        assert boundary["connector_execution"] is False
        assert boundary["model_tool_calls"] is False
        assert boundary["write_exports"] is False
        assert boundary["read_local_files"] is False
        assert boundary["network_access"] == "research_gateway_only"
        assert boundary["allowed_capabilities"] == [
            "research_gateway.search",
            "research_gateway.fetch",
        ]
        with pytest.raises(DispatchError):
            runtime.dispatcher.authorize_external_capability(agent_id, "shell.exec")
        with pytest.raises(DispatchError):
            runtime.dispatcher.authorize_external_capability(agent_id, "filesystem.read")
        with pytest.raises(DispatchError):
            runtime.dispatcher.authorize_external_capability(agent_id, "browser.open")

    runtime.dispatcher.authorize_external_capability(
        "source_verifier", "research_gateway.fetch"
    )


@pytest.mark.parametrize(
    ("agent_id", "skill_id"),
    [
        ("knowledge_scout", "create_knowledge_unit"),
        ("knowledge_scout", "register_source"),
        ("research_director", "research_register_source"),
        ("source_verifier", "verify_sources"),
    ],
)
def test_tainted_research_agents_cannot_turn_hostile_content_into_local_writes(
    runtime, agent_id, skill_id
):
    with pytest.raises(DispatchError, match="tainted research data plane"):
        runtime.dispatcher.dispatch(agent_id, skill_id)
