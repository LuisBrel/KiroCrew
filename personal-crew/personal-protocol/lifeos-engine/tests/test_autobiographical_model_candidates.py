from __future__ import annotations

import json

import pytest

from runtime.app import build_runtime
from runtime.services import ServiceError


def _fixture(source_id, related_id=None):
    return {
        "summary": "One bounded autobiographical candidate was identified.",
        "source_ids": [source_id],
        "candidates": [
            {
                "candidate_type": "autobiographical_event",
                "label": "Possible educational transition",
                "statement": "The source may describe a change in educational context.",
                "time_hint": "around 2014",
                "temporal_precision": "approximate",
                "confidence": 0.68,
                "epistemic_type": "inferred",
                "source_ids": [source_id],
                "related_object_ids": [related_id] if related_id else [],
                "requires_user_confirmation": True,
            }
        ],
        "questions": ["Was this transition important enough to include in your life story?"],
        "raw_content_persisted": False,
        "canonical_write_performed": False,
    }


def test_model_autobiographical_candidates_are_ephemeral_and_allowlisted(root, tmp_path) -> None:
    runtime = build_runtime(root, tmp_path / "lifeos.db")
    try:
        source = runtime.services.submit_personal_evidence(
            "I changed schools around 2014.", source_role="user"
        )["id"]
        epoch = runtime.services.create_life_epoch(
            "School years", "Educational chapter", principal="user"
        )["object_id"]
        runtime.services.model_gateway.backends["fixture"].fixtures[
            "autobiographical_candidates"
        ] = _fixture(source, epoch)
        before = runtime.services.life_graph()["counts"]
        result = runtime.services.model_extract_autobiographical_candidates(
            [source],
            {"bounded_summary": "The user reported a school transition."},
            related_object_ids=[epoch],
            provider_id="fixture",
        )
        assert result["payload"]["candidates"][0]["requires_user_confirmation"] is True
        assert result["payload"]["candidates"][0]["epistemic_type"] == "inferred"
        assert runtime.services.life_graph()["counts"] == before
        assert runtime.services.luis_b_claims() == []
        persisted = json.dumps(
            runtime.store.query(["model_run_record"], max_sensitivity="ordinary")
        )
        assert "The user reported a school transition" not in persisted
        assert "Possible educational transition" not in persisted
    finally:
        runtime.close()


def test_model_autobiographical_candidate_invented_ids_fail_closed(root, tmp_path) -> None:
    runtime = build_runtime(root, tmp_path / "lifeos.db")
    try:
        source = runtime.services.submit_personal_evidence(
            "I changed schools.", source_role="user"
        )["id"]
        bad = _fixture(source)
        bad["candidates"][0]["source_ids"] = ["invented-source"]
        runtime.services.model_gateway.backends["fixture"].fixtures[
            "autobiographical_candidates"
        ] = bad
        with pytest.raises(ServiceError, match="unauthorized source"):
            runtime.services.model_extract_autobiographical_candidates(
                [source], {"bounded_summary": "transition"}, provider_id="fixture"
            )
        assert runtime.services.life_graph()["events"] == []

        bad_related = _fixture(source)
        bad_related["candidates"][0]["related_object_ids"] = ["invented-object"]
        runtime.services.model_gateway.backends["fixture"].fixtures[
            "autobiographical_candidates"
        ] = bad_related
        with pytest.raises(ServiceError, match="unauthorized life-graph"):
            runtime.services.model_extract_autobiographical_candidates(
                [source], {"bounded_summary": "transition"}, provider_id="fixture"
            )
    finally:
        runtime.close()
