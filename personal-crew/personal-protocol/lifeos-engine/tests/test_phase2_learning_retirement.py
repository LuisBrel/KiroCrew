from __future__ import annotations

import json
from pathlib import Path

import pytest

from runtime.app import build_runtime
from runtime.command_layer import CommandContractRegistry, CommandError
from runtime.dispatcher import DispatchError


ROOT = Path(__file__).resolve().parents[1]
RETIRED_IDS = {
    "abandon_learning_session",
    "complete_learning_session",
    "confirm_learning_evaluation",
    "evaluate_learning_attempt",
    "learning_sessions",
    "start_learning_session",
    "submit_learning_attempt",
    "analyze_errors",
    "assess_learning",
    "compare_methods",
    "create_exam_plan",
    "create_study_plan",
    "create_worked_example",
    "explain_concept",
    "generate_practice",
    "record_error",
    "register_course",
    "register_learning_objective",
    "run_cumulative_review",
    "schedule_retrieval",
    "schedule_spaced_review",
    "track_confidence",
}


def test_retired_learning_contracts_have_external_redirect_metadata() -> None:
    scope = json.loads(
        (ROOT / "config/release_scope.json").read_text(encoding="utf-8")
    )
    records = {item["id"]: item for item in scope["retired_engine_contracts"]}
    assert set(records) == RETIRED_IDS
    assert all(item["status"] == "retired" for item in records.values())
    assert all(
        item["replacement_path"] == "/Users/luisbrel/Desktop/agents/learning-protocol"
        for item in records.values()
    )
    assert set(scope["redirect_boundary"]["retired_contract_ids"]) == RETIRED_IDS
    assert scope["retired_engine_contracts_total"] == len(RETIRED_IDS)
    assert scope["known_contracts_total"] == scope["skills_total"] + len(RETIRED_IDS)


def test_retired_skill_and_command_calls_fail_closed_with_redirect(tmp_path: Path) -> None:
    with build_runtime(ROOT, tmp_path / "phase2-retirement-test.db") as runtime:
        with pytest.raises(DispatchError, match="learning-protocol"):
            runtime.dispatcher.dispatch("life_orchestrator", "start_learning_session")

    registry = CommandContractRegistry(ROOT)
    with pytest.raises(CommandError, match="learning-protocol") as error:
        registry.validate("kce.learning.start", {})
    assert error.value.code == "retired_command"
    assert error.value.status == 410


def test_shared_kce_paths_remain_available_after_session_retirement(tmp_path: Path) -> None:
    assert (ROOT / "runtime/curriculum.py").is_file()
    assert (ROOT / "runtime/review.py").is_file()
    assert not (ROOT / "runtime/learning.py").exists()
    with build_runtime(ROOT, tmp_path / "phase2-retirement-shared-kce.db") as runtime:
        assert hasattr(runtime.services, "curriculum")
        assert hasattr(runtime.services, "review")
        assert not hasattr(runtime.services, "learning")
        assert not hasattr(runtime.services, "start_learning_session")
