"""IU guideline lookup, freshness and intake against an isolated store."""
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import guidelines_store as store

FETCHED = datetime(2026, 11, 24, 20, 30, tzinfo=timezone.utc)
SOURCE = "https://mycampus-classic.iu.org/mod/resource/view.php?id=1"
RESOLVED = "https://mycampus-classic.iu.org/pluginfile.php/1/guideline.pdf"
PDF = b"%PDF-1.4\noriginal\n%%EOF\n"


@pytest.fixture
def guidelines(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "GUIDELINES_ROOT", tmp_path)
    (tmp_path / "raw").mkdir()
    (tmp_path / "normalized").mkdir()
    entry = {
        "source_url": SOURCE, "resolved_url": RESOLVED, "fetched_at": FETCHED.isoformat(),
        "sha256": hashlib.sha256(PDF).hexdigest(), "verified_against_iu": True,
        "raw_path": "raw/project-report.pdf", "normalized_path": "normalized/project-report.json",
    }
    body = {
        "slug": "project-report", "title": "Project report", "kind": "assessment",
        "sha256": entry["sha256"], "rules": {"minimum_pages": 7}, "source_sections_or_pages": [2],
    }
    (tmp_path / entry["raw_path"]).write_bytes(PDF)
    (tmp_path / entry["normalized_path"]).write_text(json.dumps(body), encoding="utf-8")
    manifest = {"documents": {"project-report": entry},
                "staleness_policy": {"warn_after_days": 28, "expired_after_days": 42}}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return tmp_path


def test_assessment_lookup_and_provenance(guidelines):
    row = store.get_guideline_for_assessment(" Written_Project Report ")
    assert row == store.get_guideline("project-report")
    assert row["rules"] == {"minimum_pages": 7}
    assert row["source_url"] == SOURCE
    assert row["sha256"] == hashlib.sha256((guidelines / row["raw_path"]).read_bytes()).hexdigest()
    assert store.get_guideline_for_assessment("exam") is None
    assert store.get_guideline("unknown") is None


@pytest.mark.parametrize(("age_days", "status"), [
    (-1, "unverified_seed"), (0, "fresh"), (27, "fresh"),
    (28, "stale_warn"), (41, "stale_warn"), (42, "stale_expired"),
])
def test_staleness_boundaries(guidelines, age_days, status):
    now = FETCHED + timedelta(days=age_days)
    assert store.check_staleness("project-report", now) == status
    assert store.check_staleness(now=now) == {"project-report": status}


def test_refresh_preserves_rules_only_for_matching_source_bytes(guidelines):
    seen = []

    def fetch(url):
        seen.append(url)
        return {"status": 200, "resolved_url": RESOLVED, "content_bytes": content}

    content = PDF
    moment = FETCHED + timedelta(days=30)
    refreshed = store.refresh_from_url("project-report", fetch, now=moment)
    assert refreshed["rules"] == {"minimum_pages": 7}
    assert store.check_staleness("project-report", moment) == "fresh"

    content = PDF + b"revision"
    revised = store.refresh_from_url("project-report", fetch, now=moment)
    assert revised["rules"] is None
    assert revised["sha256"] == hashlib.sha256(content).hexdigest()
    assert (guidelines / revised["raw_path"]).read_bytes() == content
    assert store.get_guideline("project-report") == revised

    normalized = {"rules": {"minimum_pages": 8}, "source_sections_or_pages": [3]}
    reviewed = store.refresh_from_url("project-report", fetch, normalized=normalized, now=moment)
    assert reviewed["rules"] == normalized["rules"]
    assert reviewed["source_sections_or_pages"] == [3]
    assert seen == [SOURCE, SOURCE, SOURCE]


def test_failed_refresh_leaves_manifest_intact(guidelines):
    before = store.load_manifest()
    with pytest.raises(ValueError, match="official IU"):
        store.refresh_from_url("project-report", lambda _: {
            "status": 200, "resolved_url": "https://example.test/guideline.pdf", "content_bytes": PDF,
        })
    assert store.load_manifest() == before


def test_manual_import_keeps_official_reference_and_remains_unverified(guidelines):
    uploaded = PDF + b"local copy"
    row = store.import_guideline_file("project-report", "Copy.PDF", uploaded, "https://example.test/copy.pdf")
    assert (guidelines / row["raw_path"]).read_bytes() == uploaded
    assert row["official_source_url"] == SOURCE
    assert row["verified_against_iu"] is False
    assert row["rules"] is None
    assert store.check_staleness("project-report", datetime.now(timezone.utc)) == "unverified_seed"

    before = store.load_manifest()
    with pytest.raises(ValueError, match="slug"):
        store.import_guideline_file("../project-report", "Copy.PDF", uploaded, SOURCE)
    with pytest.raises(ValueError, match="Expected PDF bytes"):
        store.import_guideline_file("project-report", "Copy.PDF", b"not a PDF", SOURCE)
    assert store.load_manifest() == before
