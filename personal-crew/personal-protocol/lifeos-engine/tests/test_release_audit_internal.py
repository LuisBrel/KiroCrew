from pathlib import Path
from runtime.release_audit import ReleaseAudit

def test_release_audit_runs_and_has_external_gate_truthfulness():
 r=ReleaseAudit(Path(__file__).resolve().parents[1]).run()
 assert set(r["sections"])=={"secret_scan","package_hygiene","python_static","connector_surface","accessibility_static","localization_static","performance_smoke"}
 assert r["independent_human_review_completed"] is False
 assert r["external_pilot_completed"] is False

def test_connector_surface_has_no_external_mutation_methods():
 r=ReleaseAudit(Path(__file__).resolve().parents[1]).connector_surface()
 assert r["forbidden_methods"]==[] and r["raw_audit_flags"] is True


def test_release_audit_scans_repository_even_when_parent_is_named_data():
 r=ReleaseAudit(Path(__file__).resolve().parents[1]).run()
 assert r["sections"]["performance_smoke"]["files"] > 100
 assert r["sections"]["performance_smoke"]["bytes"] > 0

def test_release_audit_detects_secret_and_package_artifact(tmp_path):
 (tmp_path/"runtime").mkdir()
 (tmp_path/"runtime"/"personal_services.py").write_text(
  "raw_content_persisted credentials_persisted provider_identifiers_persisted\n", encoding="utf-8")
 (tmp_path/"leak.txt").write_text("api_key = \"abcdefghijklmnop\"", encoding="utf-8")
 (tmp_path/"live.db").write_bytes(b"not-a-real-db")
 r=ReleaseAudit(tmp_path).run()
 assert r["sections"]["secret_scan"]["pass"] is False
 assert "leak.txt" in r["sections"]["secret_scan"]["findings"]
 assert r["sections"]["package_hygiene"]["pass"] is False
 assert "live.db" in r["sections"]["package_hygiene"]["findings"]
