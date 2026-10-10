from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = sorted((ROOT / "schemas").glob("*.schema.json"))
MODEL_CONTRACTS = sorted((ROOT / "schemas/model_outputs").glob("*.json"))
RESEARCH_CONTRACTS = sorted((ROOT / "schemas/research_ingress").glob("*.json"))


@pytest.mark.parametrize("path", SCHEMAS, ids=lambda path: path.stem)
def test_each_canonical_schema_is_valid_draft_2020_12(path: Path) -> None:
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    assert schema.get("type") == "object"
    assert schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema"


@pytest.mark.parametrize(
    "path", MODEL_CONTRACTS + RESEARCH_CONTRACTS, ids=lambda path: path.stem
)
def test_each_model_or_research_contract_is_valid(path: Path) -> None:
    Draft202012Validator.check_schema(json.loads(path.read_text(encoding="utf-8")))


def test_schema_catalog_is_substantive_and_unique() -> None:
    names = [path.name.removesuffix(".schema.json") for path in SCHEMAS]
    assert len(SCHEMAS) >= 80
    assert len(names) == len(set(names))
    assert {
        "personal_evidence",
        "luis_b_claim",
        "journal_entry",
        "calibration_domain",
        "knowledge_unit",
        "migration_record",
        "restore_rehearsal",
        "action_proposal",
    } <= set(names)
