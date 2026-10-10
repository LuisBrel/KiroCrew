from datetime import date
from pathlib import Path
import pytest
from knowledge_updater.registry import KnowledgeError, check_offline, create_proposal, staleness_report, validate_official_url, verify_registry
from device_quality_lab.matrix import compare_ppm, full_matrix, load_matrix, pairwise_matrix, resolve_simulators, risk_based_matrix
ROOT=Path(__file__).resolve().parents[1]
def test_knowledge_registry_and_proposal(tmp_path):
    registry=ROOT/"docs/sources/source-index.yaml"; assert verify_registry(registry); checks=check_offline(registry,ROOT/"packages/knowledge-updater/fixtures"); assert all(c.sha256 for c in checks)
    proposal=create_proposal(registry,ROOT/"packages/knowledge-updater/fixtures",tmp_path); assert (proposal/"REPORT.md").is_file(); assert len(staleness_report(registry,date.today())["sources"]) == len(checks)
    with pytest.raises(KnowledgeError): validate_official_url("http://evil.example/x")
def test_matrix_reduction_and_portable_diff(tmp_path):
    config=load_matrix(ROOT/"quality-security-release/device-matrix/default-matrix.yaml"); full=full_matrix(config); pair=pairwise_matrix(config); risk=risk_based_matrix(config)
    assert len(pair)<len(risk)<len(full); assert resolve_simulators()["status"] in {"PASS","NOT_RUN_ENVIRONMENT_UNAVAILABLE"}
    a=tmp_path/"a.ppm"; b=tmp_path/"b.ppm"; a.write_text("P3 1 1 255 0 0 0"); b.write_text("P3 1 1 255 0 0 1")
    assert compare_ppm(a,b,0.01)["status"]=="PASS"
