"""Exact input binding for a learner-operated two-tier availability comparison."""
import asyncio
from types import SimpleNamespace

import pytest

from backend import gateway_routes, tutor_modes, tutor_worked_visual


ORIGINAL = ("Let me use a replica slider to compare end-to-end availability for an API tier at 99% per replica "
            "and a required database at 98%, both starting with one replica. Assume independent failures and that "
            "one available API replica suffices. What changes when I move only the API tier to two replicas?")
HELDOUT = ("Give me a replica slider for a required database at 96% per replica and an API tier at 95% per replica, "
           "both starting with two replicas. Assume independent failures, both tiers are required, and one available "
           "replica suffices. What changes when I move only the database tier to three replicas?")


@pytest.mark.parametrize("question,ratings,count", [
    (ORIGINAL, [("API", 0.99), ("Database", 0.98)], 1),
    (HELDOUT, [("Database", 0.96), ("API", 0.95)], 2),
])
def test_turn_binds_exact_start_before_the_requested_move(monkeypatch, question, ratings, count):
    metadata = {}
    monkeypatch.setattr(gateway_routes, "course_outline", lambda *_args, **_kwargs: {})
    monkeypatch.setattr(gateway_routes._coaching_engine, "build_course_brief", lambda *_args, **_kwargs: {
        "available_tools": {"simulators": ["cloud-sla-architecture-sim"]},
    })
    monkeypatch.setattr(gateway_routes._tutor_engine, "iu_guideline_context", lambda *_args, **_kwargs: {})
    prompt, *_ = asyncio.run(gateway_routes._turn_prompt(
        None, "cloud-computing", {}, {"id": "fresh", "carry_context": False},
        SimpleNamespace(key="learning-cloud-computing-fresh", messages=[]), "default", question,
        tools=("@learning-hub:cloud-computing",), local_source={}, reply_metadata=metadata,
    ))
    tiers = [{"name": name, "sla": rating, "replicas": count} for name, rating in ratings]
    assert metadata["learningHubWorkedVisual"] == {
        "sim_id": "cloud-sla-architecture-sim", "params": {"topology": "series", "preset": "availability", "tiers": tiers},
    }
    assert "learningHubRequestedExplorer" not in metadata
    assert "then change only the tier the learner named" in prompt
    assert "Leave all simulator markup to the app" in prompt
    assert prompt.endswith("Learner message:\n" + question)


def test_distinct_replica_counts_and_tier_order():
    question = ORIGINAL.replace("both starting with one replica", "with one database and two API replicas")
    visual = tutor_worked_visual.select("cloud-computing", question.replace("to two replicas?", "to three replicas?"), "auto", "default")
    assert [(t["name"], t["replicas"]) for t in visual["params"]["tiers"]] == [("API", 2), ("Database", 1)]


@pytest.mark.parametrize("question", [
    ORIGINAL.replace("required database", "optional database"),
    ORIGINAL.replace("independent failures", "correlated failures"),
    ORIGINAL.replace("independent failures", "failures are not independent"),
    ORIGINAL.replace("both starting with one replica", "both starting with seven replicas"),
    ORIGINAL.replace("required database at 98%", "required database at 87%"),
    ORIGINAL.replace("at 99%", "at -99%"),
    ORIGINAL.replace("one available API replica suffices", "a majority of the API replicas is required"),
    ORIGINAL + " Include a shared power supply.",
    ORIGINAL + " Add a cache at 99%.",
    ORIGINAL + " Actually start the API with four replicas.",
    ORIGINAL + " No sliders.",
    ORIGINAL + " Use only this message.",
    ORIGINAL + " I want to try this unaided.",
    ORIGINAL.replace("both starting with one replica", "with one database and two API replicas"),
])
def test_conflicting_or_unsupported_requests_do_not_bind(question):
    assert tutor_worked_visual.select("cloud-computing", question, "default", "default") is None
    tools = {"simulators": ["cloud-sla-architecture-sim"]}
    assert tutor_modes.requested_explorer("cloud-computing", question, tools, "default") is None
