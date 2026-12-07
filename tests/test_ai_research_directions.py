"""Research catalog scoping, evidence provenance, and separate synchronization phases."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

BACKEND = Path(__file__).resolve().parents[1] / "ai-research-bench" / "backend"
sys.path.insert(0, str(BACKEND))

from research_dashboard import read_notebook_state, read_research
from runtime_config import RuntimeConfig

SOURCE = "43_Research_Directions.md"
NOTEBOOK_ID = "notebooks/11111111-1111-1111-1111-111111111111"


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _json_file(path: Path, data) -> None:
    _write(path, json.dumps(data).encode())


def _state(root: Path):
    engine = root / "engine"
    config = RuntimeConfig(root, root / "data", engine, None, None, "127.0.0.1", 8437,
                           "test", runtime_dir=root / "runtime", harness_dir=root / "harness")
    catalog = engine / "docs" / "research_notes" / "research_directions.json"
    document = catalog.with_name("RESEARCH_DIRECTIONS.md")
    export = engine / "export" / "gemini_notebook_sources"
    return config, catalog, document, export


def _direction(identifier: str, campaigns: list[str]):
    return {"id": identifier, "title": identifier, "track": "Weight", "status": "measured",
            "question": "A question", "achievement": "A measured result", "blocker": "A blocking gate",
            "next_step": "Check held-out pairs", "campaigns": campaigns,
            "checkpoint": "A checkpoint", "stages": [{"label": "Promotion", "value": "Blocked"}],
            "receipt_ids": [f"{identifier}-candidate"]}


def test_research_distinguishes_campaign_and_portfolio_and_uses_latest_receipt(tmp_path):
    cfg, catalog, _, _ = _state(tmp_path)
    proto = _direction("proto-study", ["proto"])
    proto["evidence"] = [
        {"label": "Study", "root": "engine", "path": "docs/research_notes/study.md",
         "library": {"source": "research_notes", "path": "study.md"}},
        {"label": "Missing", "root": "engine", "path": "outputs/missing.md",
         "library": {"source": "research_notes", "path": "missing.md"}},
        {"label": "Traversal", "root": "engine", "path": "../private.md"},
    ]
    _write(catalog.parent / "study.md", b"a local study")
    _json_file(catalog, {"version": 1, "reviewed_on": "2026-11-29", "directions": [
        proto, _direction("jimmy-study", ["jimmy"]), _direction("shared-study", []),
    ]})
    receipts = cfg.runtime_dir / "eval_receipt_v1.jsonl"
    _write(receipts, b'{"candidate_id":"proto-study-candidate","receipt_id":"old","verdict":"PASS"}\n'
                     b'{"candidate_id":"proto-study-candidate","receipt_id":"new","verdict":"QUARANTINED"}\n')

    result = read_research(cfg, "proto")

    assert result["status"] == "available"
    assert [(item["id"], item["scope"]) for item in result["directions"]] == [
        ("proto-study", "related"), ("jimmy-study", "other"), ("shared-study", "shared")]
    direction = result["directions"][0]
    assert direction["checkpoint"] == "A checkpoint" and direction["stages"][0]["value"] == "Blocked"
    assert direction["receipts"][0]["receipt_id"] == "new"
    assert [evidence["available"] for evidence in direction["evidence"]] == [True, False]
    assert direction["evidence"][0]["library"]["path"] == "study.md"
    assert direction["evidence"][0]["workspace_path"] == "engine/docs/research_notes/study.md"


def test_notebook_verification_is_bound_to_source_id_notebook_and_current_document(tmp_path):
    cfg, catalog, document, export = _state(tmp_path)
    assert read_notebook_state(cfg)["documentation"] == "missing"
    _json_file(catalog, {"version": 1, "directions": []})
    revision = hashlib.sha256(catalog.read_bytes()).hexdigest()
    raw_document = f"Research catalog revision `{revision}`".encode()
    _write(document, raw_document)
    _json_file(export / "NOTEBOOK_SOURCES_MANIFEST.json", {
        "notebook_id": NOTEBOOK_ID, "target_drive_folder_id": "folder", "notebook_name": "Example"})
    result = read_notebook_state(cfg)
    assert (result["documentation"], result["drive"], result["notebook"]) == ("ready", "pending", "unverified")
    _json_file(export / ".research_directions_drive_sync_state.json", {
        "folder_id": "folder", "files": {SOURCE: {"drive_file_id": "drive-id", "md5": hashlib.md5(raw_document).hexdigest()}}})
    result = read_notebook_state(cfg)
    assert (result["drive"], result["notebook"]) == ("synced", "unverified")
    mark = {"notebook_id": NOTEBOOK_ID, "drive_file_id": "old-drive-id", "source_name": SOURCE,
            "catalog_revision": revision, "document_sha256": hashlib.sha256(raw_document).hexdigest(),
            "verified_at": "2026-11-29T16:40:00Z"}
    _json_file(export / ".research_directions_notebook_verification.json", mark)
    assert read_notebook_state(cfg)["notebook"] == "unverified"
    mark["drive_file_id"] = "drive-id"
    _json_file(export / ".research_directions_notebook_verification.json", mark)
    result = read_notebook_state(cfg)
    assert result["notebook"] == "verified" and result["notebook_verified_at"] == mark["verified_at"]
    _json_file(catalog, {"version": 1, "directions": [_direction("new", [])]})
    result = read_notebook_state(cfg)
    assert (result["documentation"], result["drive"], result["notebook"]) == ("stale", "pending", "unverified")
