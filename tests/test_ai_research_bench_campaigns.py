"""Campaign data isolation through the signed Research Bench gateway."""

import json
from pathlib import Path

import pytest

from test_ai_research_bench import _write, _write_json, fusion_config, gateway_request, mlx_worker_bridge


@pytest.fixture
def campaigns(fusion_config):
    engine = fusion_config.engine_root
    model = engine / "models" / "dense-test"
    _write_json(model / "config.json", {"model_type": "llama", "num_hidden_layers": 12})
    _write(model / "model.safetensors", "fake weights for the inventory fixture")
    profiles = {
        "alpha": {"display_name": "Alpha study", "base_model_path": "models/dense-test"},
        "beta": {"display_name": "Beta study", "model_id": "dense-test"},
    }
    for project, metadata in profiles.items():
        _write_json(engine / "outputs" / project / "PROJECT_METADATA.json", metadata)
        _write(engine / "outputs" / project / "02_findings_and_evaluations" / f"{project}_report.md", project)
        _write(engine / "outputs" / project / "02_findings_and_evaluations" / "traces" / "gsm8k.jsonl",
               json.dumps({"prompt": project, "passed": True}))
    _write_json(engine / "outputs/alpha/02_findings_and_evaluations/HEAD_TO_HEAD_SCORECARD.json", {
        "sample_count_per_suite": 2,
        "suites": {
            "gsm8k": {"suite_name": "GSM8K", "base_accuracy": 75, "champion_accuracy": 76, "delta": 1},
            "ifeval": {"suite_name": "IFEval", "base_accuracy": 100, "champion_accuracy": 100, "delta": 0},
        },
    })
    _write_json(engine / "outputs/beta/02_findings_and_evaluations/PAIRED_BEHAVIOR.json", {
        "status": "complete", "model_id": "dense-test",
        "scores": {"base_w0": {"suites": {"arithmetic": {"accuracy": 0.5, "n_samples": 2}}},
                   "candidate": {"suites": {"arithmetic": {"accuracy": 1.0, "n_samples": 2}}}},
    })
    _write_json(engine / "ledger/rsi_status.json", {"project_slug": "alpha", "status": "COMPLETED", "current_generation": 3})
    _write(engine / "ledger/alpha_live.log", "alpha log\n")
    _write(engine / "ledger/jimmy_live.log", "unrelated legacy log\n")
    _write_json(engine / "ledger/jimmy_runs.json", [{"run_id": "a-job", "project_id": "alpha", "model_id": "dense-test"}])
    rows = [
        {"receipt_id": "mine", "project_id": "alpha", "model_id": "dense-test", "track": "weight_track"},
        {"receipt_id": "explicit-beta", "evidence_path": "outputs/beta/02_findings_and_evaluations/PAIRED_BEHAVIOR.json", "model_id": "dense-test", "track": "weight_track"},
        {"receipt_id": "shared-model", "model_id": "dense-test", "track": "weight_track"},
        {"receipt_id": "other", "model_id": "unrelated", "track": "weight_track"},
    ]
    _write(fusion_config.runtime_dir / "eval_receipt_v1.jsonl", "\n".join(map(json.dumps, rows)))
    return model


def test_switch_scope_compare_and_reload(gateway_request, campaigns):
    assert gateway_request("POST", "/api/projects/select", {"project_id": "beta"}) == (200, {"ok": True, "active_project": "beta"})
    code, overview = gateway_request("GET", "/api/overview")
    assert code == 200 and overview["active_project"] == "beta"
    assert overview["project"]["name"] == "Beta study"
    assert overview["live_swarm"]["telemetry_available"] is False
    assert not overview["logs"] and not overview["recent_runs"]
    code, overview = gateway_request("GET", "/api/overview?project=alpha")
    assert code == 200 and overview["active_project"] == "alpha"
    assert overview["live_swarm"]["current_generation"] == 3
    assert overview["logs"] == ["alpha log"]
    assert overview["recent_runs"][0]["run_id"] == "a-job"
    assert gateway_request("GET", "/api/projects")[1]["active_project"] == "beta"
    assert gateway_request("POST", "/api/projects/select", {"project_id": ".."})[0] == 404
    assert gateway_request("POST", "/api/projects/select", {"project_id": "alp"})[0] == 404
    assert gateway_request("GET", "/api/projects")[1]["active_project"] == "beta"

    code, compared = gateway_request("GET", "/api/projects/compare?project=alpha&project=beta")
    assert code == 200
    alpha, beta = compared["campaigns"]
    assert alpha["comparison"]["rows"][0]["delta"] == 1
    historical = next(row for row in alpha["comparison"]["rows"] if row["suite"] == "IFEval")
    assert [historical[k] for k in ("base", "champion", "delta")] == [None, None, None]
    assert "withdrawn" in historical["grade_note"]
    assert alpha["comparison"]["n_per_suite"] == 2
    assert beta["comparison"]["rows"][0]["base"] == 50
    assert beta["comparison"]["rows"][0]["champion"] == 100
    assert gateway_request("GET", "/api/projects/compare?project=alpha&project=alpha")[0] == 400


def test_campaign_receipts_traces_and_documents_are_scoped(gateway_request, campaigns):
    for project, expected_receipt in (("alpha", "mine"), ("beta", "explicit-beta")):
        code, receipts = gateway_request("GET", f"/api/fusion/receipts?project={project}&order=latest")
        assert code == 200
        assert [(r["receipt_id"], r["campaign_match"]) for r in receipts["receipts"]] == [
            ("shared-model", "model"), (expected_receipt, "campaign"),
        ]
        _, trace = gateway_request("GET", f"/api/benchmarks/traces?project={project}")
        assert [row["prompt"] for row in trace["traces"]] == [project]
        _, documents = gateway_request("GET", f"/api/library?project={project}")
        assert documents["items"] and all(row["rel_path"].startswith(f"outputs/{project}/") for row in documents["items"])
        jsonl = next(row for row in documents["items"] if row["type"] == "JSONL")
        code, source = gateway_request("GET", f"/api/reports/content?project={project}&path={jsonl['rel_path']}")
        assert code == 200 and source["type"] == "JSONL" and json.loads(source["content"])["prompt"] == project
    assert gateway_request("GET", "/api/fusion/receipts")[1]["total"] == 4


def test_document_scope_and_redaction_remain_consistent(gateway_request, fusion_config, campaigns):
    relative = "outputs/alpha/02_findings_and_evaluations/alpha_report.md"
    _write(fusion_config.engine_root / relative, "Notes from alpha\nHF_TOKEN=synthetic-credential\n")
    assert gateway_request("GET", f"/api/reports/content?project=beta&path={relative}")[0] == 403
    code, own = gateway_request("GET", f"/api/reports/content?project=alpha&redacted=1&path={relative}")
    assert code == 200 and own["rel_path"] == relative and own["redacted_preview"] is True
    assert "Notes from alpha" in own["content"] and "synthetic-credential" not in own["content"]


def test_launch_and_benchmark_carry_explicit_project_and_checkpoint(gateway_request, campaigns, monkeypatch):
    calls = []

    def proxy(cfg, method, path, payload, **kwargs):
        calls.append((path, payload))
        return 200, {"status": "test stub"}

    monkeypatch.setattr(mlx_worker_bridge, "proxy_json", proxy)
    assert gateway_request("POST", "/api/swarm/start", {"project_id": "alpha"})[0] == 200
    assert calls[-1] == ("/api/jimmy/start", {"project_id": "alpha", "base_model_path": str(campaigns)})
    assert gateway_request("POST", "/api/swarm/start", {"project_id": "beta"})[0] == 409
    assert gateway_request("POST", "/api/swarm/stop", {"project_id": "beta"})[0] == 200
    assert calls[-1] == ("/api/jimmy/stop", {"project_id": "beta"})
    assert gateway_request("POST", "/api/benchmarks/run", {"project_id": "beta", "live": True, "suite": "math500"})[0] == 200
    assert calls[-1][1]["suite"] == "math500"
    assert calls[-1][1]["candidate"] == "dense-test"
    assert calls[-1][1]["model_path"] == str(campaigns)
    assert gateway_request("POST", "/api/mlx/spectrum", {"project_id": "alpha", "model_path": "/does-not-exist"})[0] == 409
    assert gateway_request("POST", "/api/mlx/spectrum", {"project_id": "alpha", "model_path": str(campaigns)})[0] == 200
    assert calls[-1][1]["project"] == "dense-test"


def test_campaign_lifecycle_survives_reload_and_applies_to_aliases(gateway_request, fusion_config, campaigns, monkeypatch):
    (fusion_config.engine_root / "outputs/alias").symlink_to("alpha", target_is_directory=True)
    request = {"project": "alpha", "status": "deprecated"}
    assert gateway_request("POST", "/api/projects/lifecycle", request, signed=False)[0] == 401
    code, saved = gateway_request("POST", "/api/projects/lifecycle", request)
    assert code == 200 and saved["status_updated_at"]
    assert gateway_request("GET", "/api/projects")[1]["active_project"] == "beta"
    assert gateway_request("GET", "/api/overview?project=alias")[1]["project"]["lifecycle_status"] == "deprecated"
    assert gateway_request("POST", "/api/swarm/start", {"project_id": "alias"})[0] == 409
    code, requested = gateway_request("POST", "/api/projects/lifecycle", {"project": "alpha", "status": "archive_requested"})
    assert code == 200 and requested["lifecycle_status"] == "archive_requested"
    assert gateway_request("GET", "/api/library?project=alpha")[1]["items"]
    assert gateway_request("POST", "/api/projects/lifecycle", {"project": "alpha", "status": "active"})[0] == 200
    monkeypatch.setattr(mlx_worker_bridge, "proxy_json", lambda *a, **k: (200, {"ok": True}))
    assert gateway_request("POST", "/api/swarm/start", {"project_id": "alpha"})[0] == 200
    assert gateway_request("POST", "/api/projects/lifecycle", {"project": "absent", "status": "active"})[0] == 404


def test_json_and_scoped_export_use_the_same_source(gateway_request, fusion_config, campaigns):
    relative = "outputs/alpha/measurement.json"
    payload = {"evidence": [1, {"status": "complete"}]}
    _write_json(fusion_config.engine_root / relative, payload)
    code, document = gateway_request("GET", f"/reports/content?project=alpha&path={relative}")
    assert code == 200 and document["type"] == "JSON" and json.loads(document["content"]) == payload
    for target in ("hf", "paper", "linkedin"):
        code, result = gateway_request("POST", "/fusion/pipeline/export", {"target": target, "project": "alpha", "rel_path": relative})
        assert code == 200 and '"status": "complete"' in Path(result["staged_path"]).read_text()
    export = {"target": "hf", "project": "beta", "rel_path": relative}
    assert gateway_request("POST", "/fusion/pipeline/export", export)[0] == 403
    export.update(project="alpha", rel_path="outputs/alpha/missing.json")
    assert gateway_request("POST", "/fusion/pipeline/export", export)[0] == 404
    _write(fusion_config.engine_root / "docs/research_notes/example.md", "vault export body")
    code, result = gateway_request("POST", "/fusion/pipeline/export", {"target": "hf", "source": "research_notes", "rel_path": "example.md"})
    assert code == 200 and "vault export body" in Path(result["staged_path"]).read_text()
