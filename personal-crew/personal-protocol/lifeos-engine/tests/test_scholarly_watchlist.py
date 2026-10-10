from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from runtime.app import build_runtime
from runtime.dispatcher import DispatchError
from runtime.command_layer import UserCommandService
from runtime.scholarly_status import (
    ScholarlyStatusError,
    crossref_update_query_url,
    crossref_work_url,
    parse_crossref_update_discovery,
)

ROOT = Path(__file__).resolve().parents[1]
DOI = "10.1000/watch-me"
OTHER_DOI = "10.1000/other-work"
BASE = "https://api.crossref.org/v1/works/"
DIRECT_URL = crossref_work_url(BASE, DOI)


def discovery_response(*, duplicates: bool = False, affected: str = DOI) -> str:
    relation = {
        "DOI": affected,
        "type": "retraction",
        "source": "retraction-watch",
        "label": "Retraction",
        "updated": {"date-time": "2026-08-10T12:00:00Z"},
    }
    updates = [relation, dict(relation)] if duplicates else [relation]
    return json.dumps({
        "status": "ok",
        "message": {
            "items": [{
                "DOI": "10.1000/retraction-notice",
                "title": ["Retraction notice"],
                "update-to": updates,
            }]
        },
    })


def direct_response(*, status: str = "retracted") -> str:
    updates = []
    if status == "retracted":
        updates = [{
            "DOI": "10.1000/retraction-notice",
            "type": "retraction",
            "source": "crossref",
            "label": "Retraction",
        }]
    return json.dumps({
        "status": "ok",
        "message": {"DOI": DOI, "title": ["A watched source"], "updated-by": updates},
    })


def query_url(types=("retraction",), *, start=None, end=None, rows=100):
    return crossref_update_query_url(
        BASE, types, from_index_date=start, until_index_date=end, rows=rows
    )


def make_runtime(tmp_path, *, discovery=None, direct=None, query_types=("retraction",)):
    url = query_url(query_types)
    fixtures = {
        url: {
            "content": discovery or discovery_response(),
            "title": "Crossref update discovery",
            "publisher": "Crossref",
            "trust_class": "authoritative",
            "media_type": "application/json",
        },
        DIRECT_URL: {
            "content": direct or direct_response(),
            "title": "Crossref DOI metadata",
            "publisher": "Crossref",
            "trust_class": "authoritative",
            "media_type": "application/json",
        },
    }
    return build_runtime(ROOT, tmp_path / "lifeos.db", research_fixtures=fixtures)


def source(runtime, doi=DOI):
    return runtime.services.register_source(
        "Watched source",
        "doi:" + doi,
        doi=doi,
        url="https://doi.org/" + doi,
        publisher="Test publisher",
        integrity_status="current",
        actor="knowledge_scout",
    )


def grant(runtime, *, total=20):
    return runtime.services.create_research_grant(
        "source_verifier",
        ["fixture_offline"],
        ["api.crossref.org"],
        principal="user",
        max_requests_total=total,
    )


def test_discovery_url_is_allow_listed_and_bounded():
    url = query_url(
        ("retraction", "correction"),
        start="2026-08-01",
        end="2026-08-10T12:30:00Z",
        rows=25,
    )
    parsed = urlsplit(url)
    assert parsed.scheme == "https"
    assert parsed.netloc == "api.crossref.org"
    assert parsed.path == "/v1/works"
    query = parse_qs(parsed.query)
    assert query["rows"] == ["25"]
    assert "update-type:correction" in query["filter"][0]
    assert "update-type:retraction" in query["filter"][0]
    assert query["select"] == ["DOI,title,update-to,updated-by,relation,indexed"]
    with pytest.raises(ScholarlyStatusError, match="allow-listed"):
        crossref_update_query_url("https://example.org/v1/works", ["retraction"])
    with pytest.raises(ScholarlyStatusError, match="unsupported"):
        query_url(("malware",))
    with pytest.raises(ScholarlyStatusError, match="invalid from-index"):
        query_url(("retraction",), start="2026-08-01&rows=999")
    with pytest.raises(ScholarlyStatusError, match="reversed"):
        query_url(("retraction",), start="2026-08-11", end="2026-08-10")
    with pytest.raises(ScholarlyStatusError, match="safe bounds"):
        query_url(("retraction",), rows=101)


def test_discovery_parser_deduplicates_and_preserves_relationship_direction():
    parsed = parse_crossref_update_discovery(
        discovery_response(duplicates=True), ["retraction"], rows=100
    )
    assert len(parsed["records"]) == 1
    record = parsed["records"][0]
    assert record["notice_doi"] == "10.1000/retraction-notice"
    assert record["affected_doi"] == DOI
    assert record["proposed_integrity_status"] == "retracted"
    assert record["relationship"] == "update_notice_updates_affected_work"
    assert record["requires_direct_refresh"] is True
    assert parsed["raw_content_persisted"] is False
    assert parsed["automatic_application"] is False


def test_discovery_creates_non_applying_observation(tmp_path):
    runtime = make_runtime(tmp_path)
    try:
        source_id = source(runtime)
        discovery_id = runtime.dispatcher.dispatch(
            "source_verifier",
            "discover_scholarly_updates",
            grant_id=grant(runtime),
            provider_id="fixture_crossref",
            update_types=["retraction"],
        ).result
        row = runtime.store.get(discovery_id)
        assert row["object_type"] == "scholarly_update_discovery"
        assert row["payload"]["automatic_application"] is False
        assert row["payload"]["records"][0]["affected_doi"] == DOI
        assert runtime.store.get(source_id)["payload"]["integrity_status"] == "current"
        assert runtime.store.query(["scholarly_status_observation"], limit=20) == []
    finally:
        runtime.close()


def test_watchlist_requires_user_and_strict_policy(tmp_path):
    runtime = make_runtime(tmp_path)
    try:
        source_id = source(runtime)
        grant_id = grant(runtime)
        with pytest.raises((PermissionError, DispatchError), match="user"):
            runtime.services.create_scholarly_watchlist(
                "Critical sources", [source_id], grant_id,
                provider_id="fixture_crossref", principal="agent"
            )
        watch_id = runtime.dispatcher.dispatch(
            "life_orchestrator",
            "create_scholarly_watchlist",
            title="Critical sources",
            source_ids=[source_id],
            grant_id=grant_id,
            provider_id="fixture_crossref",
            update_types=["retraction"],
            principal="user",
        ).result
        payload = runtime.store.get(watch_id)["payload"]
        assert payload["status"] == "active"
        assert payload["policy"] == {
            "use_discovery_query": True,
            "direct_refresh_required": True,
            "human_review_required": True,
            "automatic_application": False,
            "absence_is_current": False,
        }
        assert runtime.services.scholarly_watchlists()[0]["id"] == watch_id
    finally:
        runtime.close()


def test_watchlist_refresh_always_directly_refreshes_and_never_applies(tmp_path):
    runtime = make_runtime(tmp_path)
    try:
        source_id = source(runtime)
        grant_id = grant(runtime)
        watch_id = runtime.services.create_scholarly_watchlist(
            "Critical sources", [source_id], grant_id,
            provider_id="fixture_crossref", update_types=["retraction"],
            principal="user",
        )
        result = runtime.dispatcher.dispatch(
            "source_verifier", "refresh_scholarly_watchlist",
            watchlist_id=watch_id, force=True,
        ).result
        assert result["status"] == "completed"
        assert result["automatic_application"] is False
        assert result["matched_source_ids"] == [source_id]
        assert len(result["observation_ids"]) == 1
        observation = runtime.store.get(result["observation_ids"][0])
        assert observation["payload"]["status"] == "pending_review"
        assert observation["payload"]["proposed_integrity_status"] == "retracted"
        assert runtime.store.get(source_id)["payload"]["integrity_status"] == "current"
        run = runtime.store.get(result["run_id"])
        assert run["payload"]["discovery_id"] == result["discovery_id"]
        assert run["payload"]["automatic_application"] is False
        assert runtime.store.get(watch_id)["payload"]["last_run_id"] == result["run_id"]
    finally:
        runtime.close()


def test_watchlist_pause_revocation_and_actor_restrictions_fail_closed(tmp_path):
    runtime = make_runtime(tmp_path)
    try:
        source_id = source(runtime)
        grant_id = grant(runtime)
        watch_id = runtime.services.create_scholarly_watchlist(
            "Critical sources", [source_id], grant_id,
            provider_id="fixture_crossref", update_types=["retraction"],
            principal="user",
        )
        runtime.services.set_scholarly_watchlist_status(
            watch_id, "paused", principal="user"
        )
        with pytest.raises(ScholarlyStatusError, match="not active"):
            runtime.services.refresh_scholarly_watchlist(
                watch_id, actor="source_verifier", force=True
            )
        runtime.services.set_scholarly_watchlist_status(
            watch_id, "active", principal="user"
        )
        with pytest.raises(ScholarlyStatusError, match="only the source verifier"):
            runtime.services.refresh_scholarly_watchlist(
                watch_id, actor="knowledge_scout", force=True
            )
        runtime.services.revoke_research_grant(grant_id, principal="user")
        with pytest.raises(Exception, match="not active"):
            runtime.services.refresh_scholarly_watchlist(
                watch_id, actor="source_verifier", force=True
            )
    finally:
        runtime.close()


def test_absence_of_discovery_or_direct_updates_never_promotes_status(tmp_path):
    runtime = make_runtime(
        tmp_path,
        discovery=json.dumps({"status": "ok", "message": {"items": []}}),
        direct=direct_response(status="current"),
    )
    try:
        source_id = source(runtime)
        row = runtime.store.get(source_id)
        payload = dict(row["payload"])
        payload["integrity_status"] = "corrected"
        runtime.store.put(
            "knowledge_source", payload, object_id=source_id,
            sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"], actor="test",
        )
        grant_id = grant(runtime)
        watch_id = runtime.services.create_scholarly_watchlist(
            "Corrected source", [source_id], grant_id,
            provider_id="fixture_crossref", update_types=["retraction"],
            principal="user",
        )
        result = runtime.services.refresh_scholarly_watchlist(
            watch_id, actor="source_verifier", force=True
        )
        observation = runtime.store.get(result["observation_ids"][0])
        assert observation["payload"]["proposed_integrity_status"] == "unknown"
        assert observation["payload"]["status_basis"] == "absence_only"
        assert runtime.store.get(source_id)["payload"]["integrity_status"] == "corrected"
    finally:
        runtime.close()


def test_watchlist_partial_failure_is_bounded_and_auditable(tmp_path):
    runtime = make_runtime(tmp_path)
    try:
        good = source(runtime)
        missing = source(runtime, doi=OTHER_DOI)
        grant_id = grant(runtime)
        watch_id = runtime.services.create_scholarly_watchlist(
            "Two sources", [good, missing], grant_id,
            provider_id="fixture_crossref", update_types=["retraction"],
            principal="user", use_discovery_query=False,
        )
        result = runtime.services.refresh_scholarly_watchlist(
            watch_id, actor="source_verifier", force=True
        )
        assert result["status"] == "partial"
        assert len(result["observation_ids"]) == 1
        assert result["skipped"] == [{
            "source_id": missing,
            "reason": "direct scholarly-status refresh failed; review the research audit",
            "error_class": "ResearchProviderUnavailable",
        }]
        assert OTHER_DOI not in json.dumps(result["skipped"])
    finally:
        runtime.close()


def test_discovery_failure_does_not_block_direct_refresh(tmp_path):
    # Deliberately omit the discovery fixture while retaining direct DOI metadata.
    runtime = build_runtime(
        ROOT,
        tmp_path / "lifeos.db",
        research_fixtures={
            DIRECT_URL: {
                "content": direct_response(),
                "title": "Crossref DOI metadata",
                "publisher": "Crossref",
                "trust_class": "authoritative",
                "media_type": "application/json",
            }
        },
    )
    try:
        source_id = source(runtime)
        grant_id = grant(runtime)
        watch_id = runtime.services.create_scholarly_watchlist(
            "Fallback to direct", [source_id], grant_id,
            provider_id="fixture_crossref", update_types=["retraction"],
            principal="user",
        )
        result = runtime.services.refresh_scholarly_watchlist(
            watch_id, actor="source_verifier", force=True
        )
        assert result["status"] == "completed"
        assert result["discovery_status"] == "failed"
        assert result["discovery_error_class"] == "ResearchProviderUnavailable"
        assert len(result["observation_ids"]) == 1
        assert runtime.store.get(source_id)["payload"]["integrity_status"] == "current"
    finally:
        runtime.close()


def _execute_command(service, command_type, payload, key):
    return service.execute(
        command_type, payload, idempotency_key=key, confirmation_verified=True
    )


def test_user_command_service_watchlist_lifecycle(tmp_path):
    fixtures = {
        query_url(("retraction",)): {
            "content": discovery_response(),
            "title": "Crossref update discovery",
            "publisher": "Crossref",
            "trust_class": "authoritative",
            "media_type": "application/json",
        },
        DIRECT_URL: {
            "content": direct_response(),
            "title": "Crossref DOI metadata",
            "publisher": "Crossref",
            "trust_class": "authoritative",
            "media_type": "application/json",
        },
    }
    runtime = build_runtime(
        ROOT,
        tmp_path / "state" / "lifeos.db.enc",
        storage_backend="encrypted_memory",
        passphrase="watchlist-command-test-passphrase",
        research_fixtures=fixtures,
    )
    try:
        source_id = source(runtime)
        grant_id = grant(runtime)
        commands = UserCommandService(runtime.services, ROOT)
        created = _execute_command(commands, "kce.watchlist.create", {
            "title": "Command watchlist",
            "source_ids": [source_id],
            "grant_id": grant_id,
            "provider_id": "fixture_crossref",
            "update_types": ["retraction"],
            "refresh_interval_days": 7,
            "max_sources_per_run": 5,
            "use_discovery_query": True,
        }, "watchlist-create")
        watch_id = created["receipt"]["result_summary"]["primary_id"]
        paused = _execute_command(commands, "kce.watchlist.status", {
            "watchlist_id": watch_id, "status": "paused"
        }, "watchlist-pause")
        assert paused["receipt"]["status"] == "succeeded"
        _execute_command(commands, "kce.watchlist.status", {
            "watchlist_id": watch_id, "status": "active"
        }, "watchlist-activate")
        refreshed = _execute_command(commands, "kce.watchlist.refresh", {
            "watchlist_id": watch_id,
            "force": True,
            "max_sources": None,
            "from_index_date": None,
            "until_index_date": None,
        }, "watchlist-refresh")
        run_id = refreshed["receipt"]["result_summary"]["primary_id"]
        run = runtime.store.get(run_id)
        assert run["payload"]["automatic_application"] is False
        assert len(run["payload"]["observation_ids"]) == 1
        assert runtime.store.get(source_id)["payload"]["integrity_status"] == "current"
    finally:
        runtime.close()

