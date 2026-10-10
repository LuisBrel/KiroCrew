from __future__ import annotations

import json
from pathlib import Path

from runtime.factory import create_runtime
from runtime.skill_portfolio import SkillPortfolio

ROOT = Path(__file__).resolve().parents[1]


def test_skill_portfolio_covers_the_original_112_skill_audit() -> None:
    portfolio = SkillPortfolio(ROOT)
    summary = portfolio.summary().as_dict()
    assert summary == {
        "audited": 112,
        "implement": 11,
        "merge": 23,
        "retire": 2,
        "defer": 76,
        "actionable_backlog": 76,
    }
    assert portfolio.ranked_backlog()[0]["priority"] == "P0"


def test_activated_legacy_handlers_are_dispatchable_but_actor_bound(tmp_path: Path) -> None:
    with create_runtime(root=ROOT, db_path=tmp_path / "lifeos.db") as runtime:
        result = runtime.dispatcher.dispatch(
            "project_manager", "create_task", title="Prepare calendar adapter"
        )
        row = runtime.store.get(result.result)
        assert row["object_type"] == "task"
        assert row["payload"]["title"] == "Prepare calendar adapter"
        assert row["payload"]["data"]["project_id"] is None


def test_agent_retrieval_cannot_impersonate_user_for_sealed_memory(tmp_path: Path) -> None:
    with create_runtime(root=ROOT, db_path=tmp_path / "lifeos.db") as runtime:
        evidence = runtime.services.submit_personal_evidence(
            "sealed fact", sensitivity="restricted", privacy_mode="sealed"
        )
        memory = runtime.services.create_memory(
            "sealed memory", source_ids=[evidence["id"]], privacy_mode="sealed"
        )
        import pytest
        with pytest.raises(PermissionError):
            runtime.dispatcher.dispatch(
                "memory_steward", "retrieve_memory", query="sealed", principal="user",
                include_sealed=True,
            )
        assert runtime.store.get(memory, include_sealed=True) is not None


def test_identity_confirmation_requires_explicit_user(tmp_path: Path) -> None:
    with create_runtime(root=ROOT, db_path=tmp_path / "lifeos.db") as runtime:
        evidence = runtime.services.submit_personal_evidence("I prefer mornings")
        claim = runtime.services.propose_luis_b_update(
            "Luis prefers mornings", [evidence["id"]], confidence=0.9,
            domain="preferences",
        )
        try:
            runtime.dispatcher.dispatch(
                "luis_b_curator", "confirm_luis_b_update", claim_id=claim
            )
        except PermissionError:
            pass
        else:
            raise AssertionError("confirmation without explicit user must fail")
        runtime.dispatcher.dispatch(
            "luis_b_curator", "confirm_luis_b_update",
            claim_id=claim, principal="user",
        )
        assert runtime.store.get(claim)["payload"]["status"] == "confirmed"
