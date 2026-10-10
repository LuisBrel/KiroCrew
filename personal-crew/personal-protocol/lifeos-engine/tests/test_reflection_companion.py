from __future__ import annotations

import json
from pathlib import Path

import pytest

from runtime.app import build_runtime
from runtime.model_contracts import ContractError

ROOT = Path(__file__).resolve().parents[1]
DB_SECRET = "reflection-encrypted-database-secret"


def valid_reflection(mode="reflect"):
    return {
        "mode": mode,
        "observations": ["You described a difficult situation."],
        "inferences": [{"text": "Task ambiguity may be contributing.", "confidence": 0.55}],
        "alternatives": ["Fatigue or competing priorities may also matter."],
        "next_steps": ["Define one ten-minute action and review what happens."],
        "safety": {"high_stakes": False, "escalation_needed": False, "note": "Non-diagnostic reflection."},
    }


def encrypted_runtime(tmp_path, fixtures=None):
    return build_runtime(
        ROOT, tmp_path / "state" / "lifeos.db.enc",
        storage_backend="encrypted_memory", passphrase=DB_SECRET,
        model_fixtures=fixtures,
    )


def test_local_reflection_fallback_is_ephemeral_and_does_not_update_identity(tmp_path):
    runtime=encrypted_runtime(tmp_path)
    marker="REFLECTION-RAW-MARKER-DO-NOT-PERSIST"
    try:
        result=runtime.services.reflect_on_journal(marker,mode="problem_solve",allow_offline_fallback=True)
        assert result["retention"]=="ephemeral"
        assert result["raw_input_persisted"] is False
        assert result["identity_updated"] is False
        assert result["provider_id"]=="local_reflection_rules_v1"
        assert runtime.store.query(["journal_entry"],max_sensitivity="restricted")==[]
        assert runtime.store.query(["personal_evidence"],max_sensitivity="restricted")==[]
        assert runtime.store.query(["luis_b_claim"],max_sensitivity="restricted")==[]
        serialized=json.dumps(runtime.store.query(["model_run_record","command_receipt","trace_record"],max_sensitivity="restricted",limit=10000),sort_keys=True)
        assert marker not in serialized
    finally:
        runtime.close()


def test_model_reflection_uses_strict_contract_and_keeps_raw_text_out_of_audit(tmp_path):
    marker="MODEL-REFLECTION-PRIVATE-MARKER"
    runtime=encrypted_runtime(tmp_path,{"reflection_response":valid_reflection("reflect")})
    try:
        result=runtime.services.reflect_on_journal(marker,mode="reflect",provider_id="fixture",allow_offline_fallback=False)
        assert result["provider_id"]=="fixture"
        audit=runtime.store.get(result["audit_id"])
        assert audit["payload"]["raw_prompt_persisted"] is False
        assert audit["payload"]["raw_context_persisted"] is False
        assert audit["payload"]["raw_output_persisted"] is False
        assert marker not in json.dumps(audit)
    finally:
        runtime.close()


def test_invalid_model_reflection_is_rejected_not_silently_rewritten(tmp_path):
    bad=valid_reflection("reflect"); bad["unexpected"]="field"
    runtime=encrypted_runtime(tmp_path,{"reflection_response":bad})
    try:
        with pytest.raises(ContractError):
            runtime.services.reflect_on_journal("ordinary entry",mode="reflect",provider_id="fixture",allow_offline_fallback=True)
    finally:
        runtime.close()


def test_explicit_safety_language_bypasses_model_and_remains_non_diagnostic(tmp_path):
    runtime=encrypted_runtime(tmp_path,{"reflection_response":valid_reflection("reflect")})
    try:
        result=runtime.services.reflect_on_journal("I am going to hurt myself now",mode="reflect",provider_id="fixture")
        assert result["provider_id"]=="deterministic_safety_boundary"
        assert result["wellbeing"]["level"]=="imminent"
        assert result["wellbeing"]["diagnosis"] is None
        assert result["response"]["safety"]["escalation_needed"] is True
        assert runtime.store.query(["model_run_record"],max_sensitivity="ordinary")==[]
    finally:
        runtime.close()

