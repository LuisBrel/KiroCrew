"""Tests for the consolidated AI Research Bench KiroCrew backend and bundled engine."""

from __future__ import annotations

import hashlib
import hmac
import io
import json
import os
import socket
import sys
import time
from contextlib import nullcontext
from dataclasses import replace
from http.client import HTTPResponse
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
BENDER_APP = REPO_ROOT / "ai-research-bench"
BENDER_BACKEND = BENDER_APP / "backend"

if str(BENDER_BACKEND) not in sys.path:
    sys.path.insert(0, str(BENDER_BACKEND))

import engine_reader  # noqa: E402
import mlx_worker_bridge  # noqa: E402
import proxy_auth  # noqa: E402
import runtime_config  # noqa: E402
import server as gateway  # noqa: E402


def _sign_headers(secret: str, method: str, target: str, body: bytes = b"") -> str:
    ts = str(int(time.time()))
    body_hash = hashlib.sha256(body).hexdigest()
    msg = f"{ts}:{method}:{target}:{body_hash}"
    sig = hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()
    return f"{ts}:{sig}"


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _write_json(path: Path, value: object) -> Path:
    return _write(path, json.dumps(value))


@pytest.fixture
def fusion_config(tmp_path: Path) -> runtime_config.RuntimeConfig:
    return runtime_config.RuntimeConfig(
        app_root=tmp_path / "app",
        data_dir=tmp_path / "app" / "data",
        engine_root=tmp_path / "engine",
        mlx_python=None,
        base_model_path=None,
        worker_host="127.0.0.1",
        worker_port=59991,
        config_source="test",
        harkness_root=tmp_path / "harkness",
        model_search_roots=(),
        runtime_dir=tmp_path / "runtime",
        harness_dir=tmp_path / "harness",
    )


_NOTE_BODY = "# Research note\nModel at `/Users/fixture/models/example`.\nWorker 100.64.12.7.\nBearer sample-credential\n"
_REDACTED_NOTE = "# Research note\nModel at `[REDACTED]`.\nWorker [REDACTED].\nBearer [REDACTED]\n"
_NOTE_PATH = "nested/sample note.md"


@pytest.fixture
def fusion_note(fusion_config: runtime_config.RuntimeConfig) -> Path:
    return _write(fusion_config.engine_root / "docs" / "research_notes" / _NOTE_PATH, _NOTE_BODY)


@pytest.fixture
def gateway_request(fusion_config: runtime_config.RuntimeConfig, monkeypatch: pytest.MonkeyPatch):
    secret = "gateway-test-secret"
    monkeypatch.setenv("KIROCREW_PROXY_SECRET", secret)
    monkeypatch.setattr(gateway, "CFG", fusion_config)

    def request(method, target, payload=None, *, signed=True, signed_target=None):
        body = json.dumps(payload).encode() if payload is not None else b""
        headers = [f"{method} {target} HTTP/1.1", "Host: localhost", f"Content-Length: {len(body)}"]
        if signed:
            signature = _sign_headers(secret, method, signed_target or target, body)
            headers.append(f"{proxy_auth.HEADER}: {signature}")
        raw = "\r\n".join([*headers, "", ""]).encode("ascii") + body
        # Feed real HTTP requests to the handler without opening a TCP listener.
        client, handler = socket.socketpair()
        with client, handler:
            client.settimeout(3)
            worker = Thread(target=gateway.Handler, args=(handler, ("127.0.0.1", 0), None))
            worker.start()
            try:
                client.sendall(raw)
                client.shutdown(socket.SHUT_WR)
                with HTTPResponse(client, method=method) as response:
                    response.begin()
                    assert response.getheader("Content-Type") == "application/json"
                    assert response.getheader("Cache-Control") == "no-store"
                    return response.status, json.loads(response.read())
            finally:
                worker.join(timeout=3)
                assert not worker.is_alive()

    return request


def test_read_fusion_status(fusion_config, monkeypatch) -> None:
    def probe(address, timeout):
        assert address[0] == "127.0.0.1"
        assert timeout > 0
        if address[1] == 8000:
            raise ConnectionRefusedError
        if address[1] == 8199:
            raise PermissionError
        assert address[1] == 8420
        return nullcontext()

    def deny_status(request, timeout):
        raise PermissionError

    monkeypatch.setattr(engine_reader.socket, "create_connection", probe)
    monkeypatch.setattr(engine_reader._LOCAL_MODELS_HTTP, "open", deny_status)
    status = engine_reader.read_fusion_status(fusion_config)
    assert status == {
        "metal_lease": None,
        "lease_status": "unknown",
        "services": {
            "harkness_studio": {"status": "online", "host": "127.0.0.1", "port": 8420},
            "mlx_daemon": {"status": "offline", "host": "127.0.0.1", "port": 8000},
            "omlx": {"status": "unknown", "host": "127.0.0.1", "port": 8199},
        },
        "local_models": {
            "status": "unknown", "resident_routes": [], "total_resident_bytes": 0,
            "total_resident_gb": None, "capacity": None,
        },
    }
    lease = {"pid": 42, "holder": "test-worker", "ttl_sec": 60}
    path = _write_json(fusion_config.runtime_dir / "metal_lease.json", lease)
    assert engine_reader.read_fusion_status(fusion_config) == {**status, "metal_lease": lease, "lease_status": "available"}
    _write(path, '{"pid":')
    assert engine_reader.read_fusion_status(fusion_config) == status


@pytest.mark.parametrize("routes_as_mapping", [False, True])
def test_read_local_models_status_online(monkeypatch, routes_as_mapping) -> None:
    routes = [
        {"id": "idle", "owner": "omlx", "port": 8200, "state": "ready", "active_requests": 0,
         "loaded": True, "actual_size_bytes": 1_234_000_000, "estimated_size_bytes": 1_500_000_000, "ttl": 120},
        {"id": "busy", "owner": "omlx", "port": 8201, "state": "ready", "active_requests": 2,
         "loaded": True, "actual_size_bytes": 0, "estimated_size_bytes": 2_344_000_000, "ttl": 240},
        {"id": "cold", "loaded": False, "estimated_size_bytes": 3_000_000_000},
    ]
    capacity = {"max_resident_bytes": 5_000_000_000}
    if routes_as_mapping:
        routes = {route["id"]: {key: value for key, value in route.items() if key != "id"} for route in routes}

    def open_status(request, timeout):
        assert request.full_url == "http://127.0.0.1:8199/status"
        assert request.get_method() == "GET"
        assert timeout == 0.6
        return io.BytesIO(json.dumps({"routes": routes, "capacity": capacity}).encode())

    monkeypatch.setattr(engine_reader._LOCAL_MODELS_HTTP, "open", open_status)
    assert engine_reader.read_local_models_status() == {
        "status": "online",
        "resident_routes": [
            {"id": "idle", "owner": "omlx", "port": 8200, "state": "ready", "active_requests": 0,
             "size_bytes": 1_234_000_000, "size_gb": 1.23, "ttl": 120},
            {"id": "busy", "owner": "omlx", "port": 8201, "state": "ready", "active_requests": 2,
             "size_bytes": 2_344_000_000, "size_gb": 2.34, "ttl": 240},
        ],
        "total_resident_bytes": 3_578_000_000,
        "total_resident_gb": 3.58,
        "capacity": capacity,
    }


@pytest.mark.parametrize(("failure", "status"), [
    (URLError(ConnectionRefusedError()), "offline"),
    (TimeoutError(), "offline"),
    (URLError(PermissionError()), "unknown"),
    (b'{"routes":', "unknown"),
    (b'{"routes": null}', "unknown"),
])
def test_read_local_models_status_unavailable(monkeypatch, failure, status) -> None:
    def open_status(request, timeout):
        if isinstance(failure, Exception):
            raise failure
        return io.BytesIO(failure)

    monkeypatch.setattr(engine_reader._LOCAL_MODELS_HTTP, "open", open_status)
    assert engine_reader.read_local_models_status() == {
        "status": status, "resident_routes": [], "total_resident_bytes": 0,
        "total_resident_gb": None, "capacity": None,
    }


def test_read_fusion_receipts_pagination_and_tracks(fusion_config) -> None:
    path = fusion_config.runtime_dir / "eval_receipt_v1.jsonl"
    assert engine_reader.read_fusion_receipts(fusion_config)["status"] == "unknown"
    agent_first = {"id": "agent-1", "track": "agent_track"}
    agent_second = {"id": "agent-2", "track": "agent_track"}
    weight_first = {"id": "weight-1", "track": "weight_track"}
    weight_second = {"id": "weight-2", "track": "weight_track"}
    untracked = {"id": "untracked"}
    _write(path, "\n".join([
        json.dumps(agent_first), "{malformed", json.dumps(weight_first), "[]",
        json.dumps(agent_second), json.dumps(untracked), json.dumps(weight_second),
    ]) + "\n")
    assert engine_reader.read_fusion_receipts(fusion_config, limit=2, offset=1) == {
        "status": "available", "total": 5, "limit": 2, "offset": 1, "track": None,
        "receipts": [weight_first, agent_second],
    }
    for track, receipts in (("agent_track", [agent_first, agent_second]), ("weight_track", [weight_first, weight_second])):
        assert engine_reader.read_fusion_receipts(fusion_config, track=track)["receipts"] == receipts
        page = engine_reader.read_fusion_receipts(fusion_config, track=track, limit=1, offset=1)
        assert page == {"status": "available", "total": 2, "limit": 1, "offset": 1, "track": track, "receipts": receipts[1:]}
    assert engine_reader.read_fusion_receipts(fusion_config, offset=9)["receipts"] == []
    newest = engine_reader.read_fusion_receipts(fusion_config, limit=2, offset=1, latest=True)
    original = engine_reader.read_fusion_receipts(fusion_config)["receipts"]
    assert newest["receipts"] == list(reversed(original))[1:3]
    assert engine_reader.read_fusion_receipts(fusion_config, limit=0)["total"] == 5
    with pytest.raises(ValueError, match="non-negative"):
        engine_reader.read_fusion_receipts(fusion_config, offset=-1)


def test_read_fusion_adapters(fusion_config) -> None:
    assert engine_reader.read_fusion_adapters(fusion_config) == {
        "active": None, "manifest": None, "staging": [], "quarantine": [], "serving_candidate": None,
    }
    root = fusion_config.harness_dir / "loras"
    pointer = _write(root / "ACTIVE", "promoted-adapter\n")
    manifest = {"adapters": [{"id": "promoted-adapter"}]}
    manifest_path = _write_json(root / "adapter_manifest.json", manifest)
    for directory in ("_staging/zeta", "_staging/alpha", "_quarantine/rejected"):
        (root / directory).mkdir(parents=True)
    found = {
        "active": "promoted-adapter", "manifest": manifest, "staging": ["alpha", "zeta"],
        "quarantine": ["rejected"], "serving_candidate": None,
    }
    assert engine_reader.read_fusion_adapters(fusion_config) == found
    serving_candidate = {
        "adapter_name": "promoted-adapter", "base_model": "example/base", "sha256": "abc123",
        "receipt_id": "receipt-1", "omlx_cli_hint": "omlx run promoted-adapter",
    }
    _write_json(fusion_config.runtime_dir / "serving_candidate_v1.json", serving_candidate)
    assert engine_reader.read_fusion_adapters(fusion_config)["serving_candidate"] == serving_candidate
    _write_json(pointer, {"id": "promoted-adapter"})
    assert engine_reader.read_fusion_adapters(fusion_config)["active"] == {"id": "promoted-adapter"}
    pointer.unlink()
    pointer.symlink_to("promoted-adapter")
    _write(manifest_path, "invalid JSON")
    assert engine_reader.read_fusion_adapters(fusion_config) == {
        **found, "manifest": None, "serving_candidate": serving_candidate,
    }


def test_read_fusion_vault_indexes_sources_and_visibility(fusion_config, fusion_note, tmp_path) -> None:
    engine = fusion_config.engine_root
    _write(engine.parent / "PLATFORM_ATLAS.md", "# Atlas")
    _write(fusion_config.harkness_root / "docs/notebook/00_index.md", "# Notebook")
    _write(fusion_config.harkness_root / "docs/notebook/16_last.md", "# Last Notebook")
    _write(fusion_config.harkness_root / "docs/notebook/17_outside.md", "# Excluded")
    _write(engine / "briefs/daily.md", "# Brief")
    _write(engine / "papers/published.pdf", "%PDF-1.7")
    _write(engine / "papers/draft.pdf", "%PDF-1.7")
    _write_json(engine / "papers/INDEX.json", {
        "published": {"pdf_filename": "published.pdf", "arxiv_id": "0000.00000"},
        "draft": {"pdf_filename": "draft.pdf"},
    })
    _write(fusion_note.parent / ".hidden.md", "Hidden")
    _write(fusion_note.parent / "outside.csv", "x,y")
    outside = _write(tmp_path / "outside.md", "Outside")
    (fusion_note.parent / "linked.md").symlink_to(outside)

    vault = engine_reader.read_fusion_vault(fusion_config)
    expected = {
        ("platform_atlas", "PLATFORM_ATLAS.md"),
        ("harkness_notebook", "00_index.md"), ("harkness_notebook", "16_last.md"),
        ("research_notes", _NOTE_PATH), ("briefs", "daily.md"),
        ("papers", "published.pdf"), ("papers", "draft.pdf"), ("papers", "INDEX.json"),
    }
    items = {(item["source"], item["rel_path"]): item for item in vault["items"]}
    assert set(items) == expected
    assert vault["total"] == len(expected)
    assert {key for key, item in items.items() if item["visibility"] == "Public-Safe"} == {("papers", "published.pdf")}
    assert items["research_notes", _NOTE_PATH]["size_bytes"] == fusion_note.stat().st_size
    assert items["research_notes", _NOTE_PATH]["type"] == "MD"


@pytest.mark.parametrize(("raw", "expected"), [
    ("/Users/fixture/models/x, then `/Users/fixture/My Models/x`.",
     "[REDACTED], then `[REDACTED]`."),
    (r'"/Users/fixture/My \"Quoted\" Folder/x" /Users/fixture/sk-fake/private.md',
     '"[REDACTED]" [REDACTED]'),
    (r"See [notes](</Users/fixture/My Documents/x.md>) and /Users/fixture/My\ Models/x.",
     "See [notes](<[REDACTED]>) and [REDACTED]."),
    ("100.64.0.1, 192.168.3.255 and https://10.25.0.3:8437. Keep 8.8.8.8 and 110.25.0.3.",
     "[REDACTED], [REDACTED] and https://[REDACTED]:8437. Keep 8.8.8.8 and 110.25.0.3."),
    ('{"Authorization": "bEaReR aBc-_+=/", "x-api-key": "quoted secret", "model": "sample"}',
     '{"Authorization": "bEaReR [REDACTED]", "x-api-key": "[REDACTED]", "model": "sample"}'),
    ('Authorization: Bearer `opaque-secret`\nMY_SERVICE_API_KEY="generic-secret"\nHF_TOKEN=fixture-value',
     'Authorization: Bearer `[REDACTED]`\nMY_SERVICE_API_KEY="[REDACTED]"\nHF_TOKEN=[REDACTED]'),
    ("**API key:** `generic secret`\nAPI_TOKEN='token-text'\n?access_token=inline&other=2\n"
     "hf_Synthetic sk-fake-key ghp_fake_token sk_test_synthetic",
     "**API key:** `[REDACTED]`\nAPI_TOKEN='[REDACTED]'\n?access_token=[REDACTED]&other=2\n"
     "[REDACTED] [REDACTED] [REDACTED] [REDACTED]"),
    ("# Public title\nSee [docs](https://example.test/a).\n", "# Public title\nSee [docs](https://example.test/a).\n"),
])
def test_redact_public_markdown(raw, expected) -> None:
    assert engine_reader.redact_public_markdown(raw) == expected


def test_read_fusion_doc_redaction_and_truncation(fusion_config, fusion_note, monkeypatch) -> None:
    code, raw = engine_reader.read_fusion_doc(fusion_config, "research_notes", _NOTE_PATH)
    assert code == 200
    assert raw["content"] == _NOTE_BODY
    assert raw["truncated"] is False
    code, preview = engine_reader.read_fusion_doc(fusion_config, "research_notes", _NOTE_PATH, redacted=True)
    assert code == 200
    assert preview == {**raw, "redacted": True, "redacted_preview": True, "content": _REDACTED_NOTE}
    assert fusion_note.read_text(encoding="utf-8") == _NOTE_BODY

    _write(fusion_note, "Public text 192.168.4.15 tail")
    monkeypatch.setattr(engine_reader, "_VAULT_READ_LIMIT", len("Public text 192.168.4"))
    code, partial = engine_reader.read_fusion_doc(fusion_config, "research_notes", _NOTE_PATH, redacted=True)
    assert code == 200
    assert partial["truncated"] is True
    assert partial["content"] == "Public text "


@pytest.mark.parametrize("redacted", [False, True])
def test_read_fusion_doc_rejects_traversal_and_symlinks(fusion_config, fusion_note, tmp_path, redacted) -> None:
    outside = _write(tmp_path / "outside.md", "Protected")
    notes = fusion_note.parents[1]
    (notes / "linked.md").symlink_to(outside)
    (notes / "linked_dir").symlink_to(outside.parent, target_is_directory=True)
    for path in ("../outside.md", "nested/../../outside.md", str(outside), r"nested\outside.md", "\0.md",
                 "linked.md", "linked_dir/outside.md", ".hidden.md", "script.py"):
        assert engine_reader.read_fusion_doc(fusion_config, "research_notes", path, redacted=redacted)[0] == 403
    assert engine_reader.read_fusion_doc(fusion_config, "unknown", _NOTE_PATH, redacted=redacted)[0] == 403
    assert engine_reader.read_fusion_doc(fusion_config, "research_notes", "missing.md", redacted=redacted)[0] == 404


def test_read_fusion_doc_scorecard_and_pdf(fusion_config) -> None:
    scorecard = "outputs/run/scorecard.md"
    _write(fusion_config.engine_root / scorecard, _NOTE_BODY)
    code, preview = engine_reader.read_fusion_doc(fusion_config, "scorecards", scorecard, redacted=True)
    assert code == 200
    assert preview["content"] == _REDACTED_NOTE
    for path in ("docs/private/scorecard.md", "outputs/../data/scorecard.md", "outputs/run/log.md"):
        assert engine_reader.read_fusion_doc(fusion_config, "scorecards", path, redacted=True)[0] == 403
    _write(fusion_config.engine_root / "papers/draft.pdf", "%PDF-1.7")
    code, pdf = engine_reader.read_fusion_doc(fusion_config, "papers", "draft.pdf", redacted=True)
    assert code == 200
    assert pdf["content"] is None
    assert pdf["truncated"] is False
    assert pdf["redacted_preview"] is True


def test_read_harness_storage_counts_and_does_not_follow_symlinks(fusion_config, tmp_path) -> None:
    harness = fusion_config.harness_dir
    _write(harness / "kv_cache/block", "x" * 12)
    _write(harness / "kv_cache/nested/shard", "x" * 8)
    _write(harness / "telemetry.db", "x" * 4)
    outside = _write(tmp_path / "outside/large", "x" * 100)
    (harness / "kv_cache/link").symlink_to(outside)
    (harness / "kv_cache/linked_dir").symlink_to(outside.parent, target_is_directory=True)
    (harness / "traces").symlink_to(outside.parent, target_is_directory=True)
    (harness / "sessions").mkdir()

    entries = {entry["name"]: entry for entry in engine_reader.read_harness_storage(fusion_config)["entries"]}
    assert set(entries) == {"kv_cache", "snapshots", "loras", "traces", "sessions", "telemetry.db"}
    assert entries["kv_cache"] == {
        "name": "kv_cache", "status": "available", "entry_count": 4, "size_bytes": 20, "size_mb": 0.00002,
    }
    assert entries["telemetry.db"] == {
        "name": "telemetry.db", "status": "available", "entry_count": 1, "size_bytes": 4, "size_mb": 0.000004,
    }
    assert entries["sessions"]["entry_count"] == entries["sessions"]["size_bytes"] == 0
    assert entries["snapshots"]["status"] == "missing"
    assert entries["traces"]["status"] == "unknown"
    for name in ("traces", "snapshots"):
        assert entries[name]["entry_count"] is entries[name]["size_bytes"] is entries[name]["size_mb"] is None


def test_read_models_from_multiple_roots_and_hub_snapshots(fusion_config, tmp_path) -> None:
    dense = fusion_config.engine_root / "models/dense"
    _write_json(dense / "config.json", {"model_type": "llama", "num_hidden_layers": 16, "hidden_size": 2048})
    _write(dense / "model.safetensors", "x" * 32)
    moe = tmp_path / "base/moe"
    _write_json(moe / "config.json", {"text_config": {"model_type": "qwen", "num_local_experts": 8, "num_hidden_layers": 24}})
    _write(moe / "model.safetensors", "x" * 16)
    search = tmp_path / "search"
    quantized = search / "quantized"
    _write_json(quantized / "config.json", {"model_type": "gemma", "quantization": {"bits": 4}})
    _write(quantized / "model.safetensors", "x" * 8)
    (search / "dense-alias").symlink_to(dense, target_is_directory=True)
    _write(search / "unrelated/adapter.safetensors", "x")

    hub = tmp_path / "hub"
    repo = hub / "models--test-org--test-model"
    blob = _write(repo / "blobs/weight", "x" * 12)
    index = {"metadata": {"total_size": 12}, "weight_map": {"tensor": "model-00001-of-00001.safetensors"}}
    for revision in ("complete", "incomplete"):
        snapshot = repo / "snapshots" / revision
        _write_json(snapshot / "config.json", {"model_type": "llama"})
        _write_json(snapshot / "model.safetensors.index.json", index)
        target = blob.name if revision == "complete" else "missing"
        (snapshot / index["weight_map"]["tensor"]).symlink_to(Path("../../blobs") / target)

    cfg = replace(fusion_config, base_model_path=moe, model_search_roots=(search, hub))
    result = engine_reader.read_models(cfg)
    models = {model["id"]: model for model in result["models"]}
    assert result["total"] == 5
    assert set(models) == {"dense", "moe", "quantized", "test-org/test-model@complete", "test-org/test-model@incomplete"}
    assert models["dense"]["source"] == "engine/models"
    assert models["dense"]["architecture"] == "dense"
    assert models["dense"]["weights_status"] == "weights_ready"
    assert models["dense"]["num_hidden_layers"] == 16
    assert models["dense"]["hidden_size"] == 2048
    assert models["moe"]["source"] == "configured_base_model"
    assert models["moe"]["architecture"] == "moe"
    assert models["moe"]["num_hidden_layers"] == 24
    assert models["quantized"]["source"] == "model_search_root"
    assert models["quantized"]["quantized"] is True
    assert models["dense"]["quantized"] is False
    complete = models["test-org/test-model@complete"]
    incomplete = models["test-org/test-model@incomplete"]
    assert complete["source"] == incomplete["source"] == "huggingface_hub"
    assert complete["weights_status"] == "weights_ready"
    assert incomplete["weights_status"] == "config_only"
    assert complete["size_bytes"] - incomplete["size_bytes"] == 12
    assert complete["estimated_metal_gb"] == incomplete["estimated_metal_gb"] == 12 / 1_000_000_000


@pytest.mark.parametrize(("route", "key"), [
    ("/fusion/status", "lease_status"),
    ("/fusion/status", "local_models"),
    ("/fusion/receipts", "receipts"),
    ("/fusion/adapters", "active"),
    ("/fusion/vault", "items"),
    ("/fusion/harness_storage", "entries"),
])
def test_signed_fusion_get_routes(gateway_request, monkeypatch, route, key) -> None:
    monkeypatch.setattr(engine_reader, "_loopback_status", lambda port: "offline")
    monkeypatch.setattr(engine_reader._LOCAL_MODELS_HTTP, "open", lambda request, timeout: io.BytesIO(b'{"routes": []}'))
    assert gateway_request("GET", route, signed=False)[0] == 401
    code, response = gateway_request("GET", route)
    assert code == 200
    assert key in response


def test_signed_fusion_unload_idle_routes(gateway_request, monkeypatch) -> None:
    route = "/fusion/local_models/unload_idle"
    routes = [
        {"id": "idle", "loaded": True, "active_requests": 0},
        {"id": "busy", "loaded": True, "active_requests": 2},
        {"id": "cold", "loaded": False, "active_requests": 0},
        {"id": "unverified", "loaded": True},
        {"id": "unload-failed", "loaded": True, "active_requests": 0},
    ]
    requests = []

    def open_local_models(request, timeout):
        assert request.full_url == f"http://127.0.0.1:8199{request.selector}"
        assert timeout == 5.0
        if request.get_method() == "GET":
            assert request.selector == "/status"
            requests.append("status")
            return io.BytesIO(json.dumps({"routes": routes}).encode())
        assert request.get_method() == "POST"
        assert request.selector == "/unload"
        assert request.get_header("Content-type") == "application/json"
        payload = json.loads(request.data)
        assert set(payload) == {"model"}
        requests.append(payload["model"])
        if payload["model"] == "unload-failed":
            raise HTTPError(request.full_url, 409, "route changed", {}, None)
        return io.BytesIO()

    monkeypatch.setattr(engine_reader._LOCAL_MODELS_HTTP, "open", open_local_models)
    with pytest.raises(ValueError, match="confirm_idle must be True"):
        engine_reader.unload_idle_omlx_routes()
    assert gateway_request("POST", route, {"confirm_idle": True}, signed=False)[0] == 401
    for payload in ({}, {"confirm_idle": False}, {"confirm_idle": "true"}, {"confirm_idle": 1}):
        assert gateway_request("POST", route, payload)[0] == 400
    assert requests == []

    assert gateway_request("POST", route, {"confirm_idle": True}) == (200, {
        "ok": True,
        "unloaded": ["idle"],
        "skipped_busy": ["busy"],
        "errors": [
            {"id": "unverified", "error": "invalid active_requests"},
            {"id": "unload-failed", "error": "HTTP Error 409: route changed"},
        ],
    })
    assert requests == ["status", "idle", "unload-failed"]


def test_signed_fusion_unload_idle_returns_503_when_unreachable(gateway_request, monkeypatch) -> None:
    def refuse(request, timeout):
        assert request.get_method() == "GET"
        assert request.selector == "/status"
        raise URLError(ConnectionRefusedError())

    monkeypatch.setattr(engine_reader._LOCAL_MODELS_HTTP, "open", refuse)
    assert gateway_request("POST", "/fusion/local_models/unload_idle", {"confirm_idle": True}) == (
        503, {"error": "local_models_unavailable"},
    )


def test_signed_fusion_receipts_query(gateway_request, fusion_config) -> None:
    _write(fusion_config.runtime_dir / "eval_receipt_v1.jsonl",
           '{"track":"agent_track","id":1}\n{"track":"weight_track","id":2}\n{"track":"weight_track","id":3}\n')
    route = "/fusion/receipts?track=weight_track&limit=1&offset=1"
    assert gateway_request("GET", route) == (200, {
        "status": "available", "total": 2, "track": "weight_track", "limit": 1, "offset": 1,
        "receipts": [{"track": "weight_track", "id": 3}],
    })
    for query in ("limit=-1", "offset=bad"):
        assert gateway_request("GET", f"/fusion/receipts?{query}")[0] == 400


def test_signed_fusion_doc_redacted_query_and_traversal(gateway_request, fusion_note) -> None:
    query = urlencode({"source": "research_notes", "rel_path": _NOTE_PATH})
    raw = f"/api/fusion/doc?{query}"
    redacted = f"{raw}&redacted=1"
    assert gateway_request("GET", redacted, signed=False)[0] == 401
    assert gateway_request("GET", redacted, signed_target=raw)[0] == 401
    assert gateway_request("GET", f"{raw}&redacted=0")[1]["content"] == _NOTE_BODY
    code, payload = gateway_request("GET", redacted)
    assert code == 200
    assert payload["redacted"] is payload["redacted_preview"] is True
    assert payload["content"] == _REDACTED_NOTE
    assert gateway_request("GET", "/fusion/doc?source=research_notes&rel_path=%2E%2E%2Fsecret.md&redacted=1")[0] == 403


def test_signed_preflight_offline(gateway_request, monkeypatch) -> None:
    def refuse(request, timeout):
        assert request.selector == "/api/preflight/safetensors"
        assert request.get_method() == "POST"
        assert json.loads(request.data) == payload
        assert timeout > 0
        raise URLError(ConnectionRefusedError("test worker offline"))

    monkeypatch.setattr(mlx_worker_bridge.urllib.request, "urlopen", refuse)
    route = "/preflight/safetensors"
    payload = {"model": "test-model"}
    assert gateway_request("POST", route, payload, signed=False)[0] == 401
    code, body = gateway_request("POST", route, payload)
    assert code == 503
    assert body["status"] == "worker_offline"
    assert body["can_start"] is True


@pytest.mark.parametrize(("status", "worker_body"), [
    (422, {"error": "weights_unavailable", "detail": "Model weights are not available."}),
    (409, {
        "error": "kernel_busy",
        "holder_service": "omlx",
        "pid": 4242,
        "detail": "MLX kernel is held by another service.",
    }),
])
def test_signed_spectrum_propagates_worker_errors(gateway_request, fusion_config, monkeypatch, status, worker_body) -> None:
    payload = {"model": "test-model", "layer": 3}

    def raise_worker_error(request, timeout):
        assert request.full_url == f"http://{fusion_config.worker_host}:{fusion_config.worker_port}/api/action/simulate_steering"
        assert request.get_method() == "POST"
        assert json.loads(request.data) == payload
        assert timeout == 30.0
        raise HTTPError(request.full_url, status, "worker error", {}, io.BytesIO(json.dumps(worker_body).encode()))

    monkeypatch.setattr(mlx_worker_bridge.urllib.request, "urlopen", raise_worker_error)
    assert gateway_request("POST", "/mlx/spectrum", payload) == (status, worker_body)


def test_signed_spectrum_forwards_storage_mode_and_preserves_metrics(gateway_request, fusion_config, monkeypatch) -> None:
    payload = {"model": "test-model", "layer": 3, "storage_mode": "bf16_lowrank_residual"}
    worker_body = {
        "status": "ok",
        "storage_mode": "bf16_lowrank_residual",
        "adapter_overhead_kb": 1.25,
        "dense_overhead_kb": 4.5,
        "compression_ratio": 3.6,
        "bf16_drift_pct": 0.12,
        "signal_survival_cos": 0.998,
    }

    class WorkerResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

        def read(self):
            return json.dumps(worker_body).encode()

    def return_worker_response(request, timeout):
        assert request.full_url == f"http://{fusion_config.worker_host}:{fusion_config.worker_port}/api/action/simulate_steering"
        assert request.get_method() == "POST"
        assert json.loads(request.data) == payload
        assert timeout == 30.0
        return WorkerResponse()

    monkeypatch.setattr(mlx_worker_bridge.urllib.request, "urlopen", return_worker_response)
    code, response = gateway_request("POST", "/mlx/spectrum", payload)
    assert code == 200
    assert response == worker_body
    assert response["storage_mode"] == "bf16_lowrank_residual"
    for metric in ("adapter_overhead_kb", "dense_overhead_kb", "compression_ratio", "bf16_drift_pct", "signal_survival_cos"):
        assert response[metric] == worker_body[metric]


def test_signed_fusion_lease_release_blocks_live_and_requires_stale_confirmation(gateway_request, fusion_config, monkeypatch) -> None:
    route = "/fusion/lease/release"
    lease = {"pid": os.getpid(), "acquired_at": "2000-01-01T00:00:00+00:00", "ttl_sec": 60}
    path = _write_json(fusion_config.runtime_dir / "metal_lease.json", lease)
    confirmation = {"confirm_stale": True}
    assert gateway_request("POST", route, confirmation, signed=False)[0] == 401
    assert gateway_request("POST", route, confirmation) == (409, {"error": "lease_holder_live"})
    assert json.loads(path.read_text()) == lease

    def dead_pid(pid, signal):
        assert pid == lease["pid"]
        assert signal == 0
        raise ProcessLookupError

    lease["pid"] = 42
    _write_json(path, lease)
    monkeypatch.setattr(engine_reader.os, "kill", dead_pid)
    assert gateway_request("POST", route, {"confirm_stale": "true"})[0] == 400
    assert path.exists()
    assert gateway_request("POST", route, confirmation) == (200, {"ok": True, "released": True, "status": "released"})
    assert not path.exists()
    assert gateway_request("POST", route, confirmation) == (200, {"ok": True, "released": False, "status": "no_lease"})


def test_proxy_auth_verification() -> None:
    secret = "test-secret-key"
    target = "/api/overview"
    header = _sign_headers(secret, "GET", target)
    assert proxy_auth.verify_proxy_request(header, method="GET", target=target, body=b"", secret=secret)
    assert not proxy_auth.verify_proxy_request("", method="GET", target=target, body=b"", secret=secret)
    assert not proxy_auth.verify_proxy_request(header, method="POST", target=target, body=b"", secret=secret)
    assert not proxy_auth.verify_proxy_request(header, method="GET", target="/api/models", body=b"", secret=secret)
    assert not proxy_auth.verify_proxy_request(header, method="GET", target=target, body=b"tampered", secret=secret)

    stale_ts = str(int(time.time()) - 120)
    stale_sig = hmac.new(
        secret.encode(),
        f"{stale_ts}:GET:{target}:{hashlib.sha256(b'').hexdigest()}".encode(),
        hashlib.sha256,
    ).hexdigest()
    assert not proxy_auth.verify_proxy_request(f"{stale_ts}:{stale_sig}", method="GET", target=target, body=b"", secret=secret)


def test_runtime_config_defaults_and_overrides(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    app_dir = tmp_path / "app"
    data_dir = app_dir / "data"
    engine_dir = app_dir / "engine"
    data_dir.mkdir(parents=True)
    engine_dir.mkdir(parents=True)

    (data_dir / "config.json").write_text(
        json.dumps({"engine_root": "./engine", "worker_port": 8437}),
        encoding="utf-8",
    )

    for var in ("BENDER_BENCH_ROOT", "BENDER_MLX_PYTHON", "BENDER_BASE_MODEL_PATH", "BENDER_WORKER_HOST", "BENDER_WORKER_PORT"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("BENDER_BENCH_DATA_DIR", str(data_dir))

    cfg = runtime_config.load_config(app_dir)
    assert cfg.engine_root == engine_dir.resolve()
    assert cfg.worker_host == "127.0.0.1"
    assert cfg.worker_port == 8437

    override_engine = tmp_path / "custom-engine"
    override_engine.mkdir()
    monkeypatch.setenv("BENDER_BENCH_ROOT", str(override_engine))
    monkeypatch.setenv("BENDER_WORKER_PORT", "8499")
    cfg_override = runtime_config.load_config(app_dir)
    assert cfg_override.engine_root == override_engine.resolve()
    assert cfg_override.worker_port == 8499


def test_engine_reader_fixture_zero_fabrication_and_traversal_guard(tmp_path: Path) -> None:
    app_dir = tmp_path / "app"
    data_dir = app_dir / "data"
    engine_dir = app_dir / "engine"
    note_dir = engine_dir / "docs" / "research_notes"
    note_dir.mkdir(parents=True)
    data_dir.mkdir(parents=True)

    (note_dir / "sample_note.md").write_text("# Sample Research Note\nVerified body.\n", encoding="utf-8")

    cfg = runtime_config.RuntimeConfig(
        app_root=app_dir,
        data_dir=data_dir,
        engine_root=engine_dir,
        mlx_python=None,
        base_model_path=None,
        worker_host="127.0.0.1",
        worker_port=8437,
        config_source="test",
    )

    overview = engine_reader.read_overview(cfg, {"state": "offline", "port": 8437})
    assert overview["worker"]["state"] == "offline"
    assert overview["runs_count"] == 0
    assert overview["generations"] == []
    assert overview["live_swarm"]["telemetry_available"] is False
    assert overview["live_swarm"]["status"] == "unknown"
    assert overview["live_swarm"]["m4_max_watts"] is None

    lib = engine_reader.read_library(cfg)
    assert any(item["rel_path"] == "docs/research_notes/sample_note.md" for item in lib["items"])

    status, ok_doc = engine_reader.read_report_content(cfg, "docs/research_notes/sample_note.md")
    assert status == 200
    assert "Verified body." in ok_doc["content"]

    bad_status, _ = engine_reader.read_report_content(cfg, "../../etc/passwd")
    assert bad_status in (400, 403, 404)

    with pytest.raises(ValueError, match="unsupported prune targets"):
        engine_reader.prune_storage(cfg, ["models"], dry_run=True)


def test_worker_status_offline_on_unused_port(tmp_path: Path) -> None:
    cfg = runtime_config.RuntimeConfig(
        app_root=tmp_path,
        data_dir=tmp_path / "data",
        engine_root=tmp_path / "engine",
        mlx_python=None,
        base_model_path=None,
        worker_host="127.0.0.1",
        worker_port=59991,
        config_source="test",
    )
    status = mlx_worker_bridge.worker_status(cfg, timeout=0.2)
    assert status["state"] == "offline"
    assert status["port"] == 59991
    assert status["kernel_lock"]["busy"] is False


def test_kernel_lock_returns_409_when_held(tmp_path: Path) -> None:
    cfg = runtime_config.RuntimeConfig(
        app_root=tmp_path,
        data_dir=tmp_path / "data",
        engine_root=tmp_path / "engine",
        mlx_python=None,
        base_model_path=None,
        worker_host="127.0.0.1",
        worker_port=59991,
        config_source="test",
    )
    assert mlx_worker_bridge._KERNEL_LOCK.acquire(blocking=False)
    try:
        code, body = mlx_worker_bridge.proxy_json(cfg, "POST", "/api/action/simulate_steering", {"layer": 0})
        assert code == 409
        assert body["error"] == "kernel_busy"
    finally:
        mlx_worker_bridge._KERNEL_LOCK.release()


def test_app_packaging_portability_and_ui_bundle() -> None:
    example_cfg = json.loads((BENDER_APP / "data" / "config.example.json").read_text(encoding="utf-8"))
    assert example_cfg["worker_port"] == 8437
    assert "/Users/" not in json.dumps(example_cfg)

    manifest = json.loads((BENDER_APP / "app.json").read_text(encoding="utf-8"))
    assert manifest["backend"]["entryPoint"] == "backend/server.py"
    assert "8420" not in json.dumps(manifest)

    dist_bundle = BENDER_APP / "ui" / "dist" / "index.mjs"
    assert dist_bundle.is_file()
    latest_src = max(p.stat().st_mtime for p in (BENDER_APP / "ui" / "src").rglob("*") if p.is_file())
    assert dist_bundle.stat().st_mtime >= latest_src - 1.0
    bundle = dist_bundle.read_text(encoding="utf-8")
    assert all(value in bundle for value in ("storage_mode", "bf16_residual", "baked_bf16", "requant_4bit", "signal_survival_cos", "bf16_drift_pct"))
    assert "bf16_lowrank_residual" in bundle
    assert "/Users/" not in bundle


def test_consolidated_real_engine_if_present() -> None:
    engine_dir = BENDER_APP / "engine"
    if not (engine_dir / "src").is_dir():
        pytest.skip("Consolidated gitignored engine/ checkout not present in this clone.")

    cfg = runtime_config.RuntimeConfig(
        app_root=BENDER_APP,
        data_dir=BENDER_APP / "data",
        engine_root=engine_dir,
        mlx_python=None,
        base_model_path=None,
        worker_host="127.0.0.1",
        worker_port=8437,
        config_source="test",
    )
    notes_dir = engine_dir / "docs" / "research_notes"
    assert notes_dir.is_dir()
    assert len(list(notes_dir.glob("*.md"))) >= 5
    assert len(engine_reader.read_benchmarks_15()["suites"]) == 15
    assert len(engine_reader.read_library(cfg)["items"]) > 0


def test_signed_pipeline_and_cli_routes(gateway_request, fusion_config: runtime_config.RuntimeConfig, monkeypatch: pytest.MonkeyPatch) -> None:
    _write(
        fusion_config.engine_root / "STATUS.md",
        "# Status\njimmy pelican BenderBench run at /Users/fixture/secret and 100.64.1.2\n",
    )
    monkeypatch.setattr("pipeline_orchestrator.urllib.request.urlopen", lambda *a, **kw: (_ for _ in ()).throw(OSError("offline")))
    code, bad_cli = gateway_request("POST", "/fusion/harkness/command", {"command": "mlx badsub"})
    assert code == 400
    assert bad_cli["ok"] is False

    import pipeline_orchestrator as po
    argv, kind = po.build_harkness_argv(None, "helloe", None)
    assert argv == ["-p", "helloe"] and kind == "chat_prompt"

    code, ask = gateway_request("POST", "/fusion/pipeline/notebook/ask", {"question": "What is in Status?"})
    assert code == 200
    assert ask["ok"] is True
    assert "STATUS.md" in ask["citations"]

    code, offload = gateway_request("POST", "/fusion/pipeline/offload", {"dry_run": True})
    assert code == 200
    assert offload["dry_run"] is True

    code, audit = gateway_request("POST", "/fusion/pipeline/audit", {"experiment_id": "exp_demo"})
    assert code == 200
    assert audit["ok"] is True
    assert set(audit["redacted_terms"]) >= {"jimmy", "pelican", "benderbench"}

    code, exp = gateway_request("POST", "/fusion/pipeline/export", {"target": "hf", "experiment_id": "exp_demo"})
    assert code == 200
    staged_text = Path(exp["staged_path"]).read_text(encoding="utf-8")
    assert "jimmy" not in staged_text.lower()
    assert "pelican" not in staged_text.lower()
    assert "/Users/" not in staged_text


def test_built_ui_bundle_is_agnostic_and_portable() -> None:
    bundle = (BENDER_APP / "ui" / "dist" / "index.mjs").read_text(encoding="utf-8")
    for forbidden in ("Proto: Zero-Regression Nemotron", "15-Suite Runner", "127.0.0.1:8420", "/Users/"):
        assert forbidden not in bundle


@pytest.mark.parametrize("upload_output", ['{"id":"drive-12345"}', 'Uploaded: artifact.bin (ID: drive-12345)\n'])
def test_drive_backup_restore_is_verified_and_requires_confirmation(gateway_request, fusion_config, monkeypatch, upload_output) -> None:
    import subprocess
    import pipeline_orchestrator as po

    source = fusion_config.engine_root / "outputs" / "artifact.bin"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_bytes(b"artifact content")
    monkeypatch.setattr(po, "_gdrive_bin", lambda: Path("/mock/gdrive"))
    requests = []

    def run(args, **kwargs):
        requests.append(args[1:3])
        if args[1:3] == ["mutate", "upload"]:
            assert args[3:] == [str(source), "--json"]
            return subprocess.CompletedProcess(args, 0, stdout=upload_output)
        assert args[1:5] == ["readonly", "download", "drive-12345", "--out"]
        Path(args[5]).write_bytes(b"artifact content")
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(po.subprocess, "run", run)
    code, report = po.scan_or_offload_heavy(fusion_config, dry_run=False, min_mb=0)
    assert code == 200 and report["ok"] and len(report["offloaded"]) == 1
    assert not source.exists()
    _, backups = gateway_request("GET", "/fusion/pipeline/backups")
    record = backups["backups"][0]["path"]
    code, preview = gateway_request("POST", "/fusion/pipeline/hydrate", {"tombstone_path": record})
    assert code == 200 and preview["state"] == "metadata_ready" and not source.exists()
    assert preview["restore_available"] is True and preview["restore_issue"] is None

    code, restored = gateway_request("POST", "/fusion/pipeline/hydrate", {"tombstone_path": record, "restore": True})
    assert code == 200 and restored["state"] == "restored" and source.read_bytes() == b"artifact content"
    code, repeated = gateway_request("POST", "/fusion/pipeline/hydrate", {"tombstone_path": record, "restore": True})
    assert code == 200 and repeated["state"] == "already_restored"
    source.write_bytes(b"different local file")
    code, _ = gateway_request("POST", "/fusion/pipeline/hydrate", {"tombstone_path": record, "restore": True})
    assert code == 409 and source.read_bytes() == b"different local file"
    assert requests == [["mutate", "upload"], ["readonly", "download"], ["readonly", "download"]]


def test_legacy_drive_record_can_be_inspected_without_offering_restore(gateway_request, fusion_config) -> None:
    root = fusion_config.engine_root / "outputs"
    root.mkdir(parents=True, exist_ok=True)
    record = root / "legacy.bin.gdrive.json"
    record.write_text(json.dumps({"schema_version": "gdrive_tombstone_v1", "filename": "legacy.bin"}))

    status, body = gateway_request("POST", "/fusion/pipeline/hydrate", {"tombstone_path": str(record)})
    assert status == 200 and body["state"] == "metadata_ready"
    assert body["restore_available"] is False and "checksum" in body["restore_issue"]
    status, result = gateway_request("POST", "/fusion/pipeline/hydrate", {"tombstone_path": str(record), "restore": True})
    assert status == 409 and result["error"] == body["restore_issue"]


def test_checkpoint_restore_runs_in_background_and_verifies_weights(gateway_request, fusion_config, monkeypatch) -> None:
    import hashlib
    import time
    from threading import Event
    from urllib.parse import urlencode

    import pipeline_orchestrator as po

    checkpoint = fusion_config.engine_root / "checkpoints" / "archived"
    source = checkpoint / "model.safetensors"
    _write_json(checkpoint / "config.json", {"model_type": "llama"})
    data = b"verified checkpoint"
    record = source.with_suffix(".safetensors.gdrive.json")
    _write_json(record, {"schema_version": "gdrive_tombstone_v1", "filename": source.name,
                         "size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "drive_file_id": "testfile01"})
    ready = Event()
    received = []

    def download(drive, file_id, output, *, timeout):
        received.append(file_id)
        assert ready.wait(3)
        output.write_bytes(data)

    monkeypatch.setattr(po, "_gdrive_bin", lambda: Path("/mock/gdrive"))
    monkeypatch.setattr(po, "_download_drive_artifact", download)
    _, backups = gateway_request("GET", "/fusion/pipeline/backups")
    assert backups["backups"] == [{"path": str(record), "name": "checkpoints/archived/model.safetensors"}]
    endpoint = "/fusion/pipeline/hydrate"
    request = {"tombstone_path": str(record)}
    status_url = "/fusion/pipeline/restore-status?" + urlencode({"path": str(record)})
    assert gateway_request("GET", status_url, signed=False)[0] == 401
    assert gateway_request("POST", endpoint, request)[1]["restore_available"] is True
    assert gateway_request("POST", endpoint, {**request, "restore": True})[0] == 202
    assert gateway_request("POST", endpoint, {**request, "restore": True})[0] == 202
    assert gateway_request("GET", status_url)[1]["state"] == "restoring"
    assert not source.exists()
    ready.set()
    for _ in range(60):
        result = gateway_request("GET", status_url)[1]
        if result["state"] != "restoring":
            break
        time.sleep(0.01)
    assert result["state"] == "restored" and source.read_bytes() == data and received == ["testfile01"]


def test_storage_diagnostics_reads_host_capacity(gateway_request, monkeypatch) -> None:
    import server

    values = {"SC_PAGE_SIZE": 4096, "SC_PHYS_PAGES": 32_000}
    monkeypatch.setattr(server.os, "sysconf", values.__getitem__)
    status, body = gateway_request("GET", "/diagnostics")
    assert status == 200 and body["host_memory_bytes"] == 4096 * 32_000


def test_worker_stop_rejects_an_active_metal_lease(gateway_request, fusion_config, monkeypatch) -> None:
    import mlx_worker_bridge as bridge

    _write_json(fusion_config.runtime_dir / "metal_lease.json", {"pid": os.getpid()})
    monkeypatch.setattr(bridge, "_stop_idle_worker", lambda _: pytest.fail("must preserve a busy worker"))
    status, result = gateway_request("POST", "/worker/stop", {})
    assert status == 409 and result["status"] == "metal_lease_active"


def test_worker_stop_recognizes_the_current_managed_module(fusion_config, monkeypatch) -> None:
    import signal
    from subprocess import CompletedProcess
    import mlx_worker_bridge as bridge

    pid = 43210
    _write_json(fusion_config.data_dir / "worker.pid", {"pid": pid})
    command = f"python -m ai_research_bench.web.server --host 127.0.0.1 --port {fusion_config.worker_port}"
    monkeypatch.setattr(bridge.subprocess, "run", lambda *a, **k: CompletedProcess(a, 0, stdout=command))
    monkeypatch.setattr(bridge, "_pid_live", lambda _: False)
    signals = []
    monkeypatch.setattr(bridge.os, "kill", lambda process, sig: signals.append((process, sig)))

    assert bridge.stop_worker(fusion_config)["status"] == "stopped"
    assert signals == [(pid, signal.SIGTERM)]
    assert not (fusion_config.data_dir / "worker.pid").exists()


def test_signed_worker_actions_with_a_real_isolated_process(gateway_request, fusion_config, monkeypatch) -> None:
    with socket.socket() as available:
        available.bind(("127.0.0.1", 0))
        port = available.getsockname()[1]
    cfg = replace(fusion_config, mlx_python=Path(sys.executable), worker_port=port)
    monkeypatch.setattr(gateway, "CFG", cfg)
    _write(cfg.engine_root / "src/ai_research_bench/web/server.py", """
import json, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer

class Worker(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"status": "ok", "pid": os.getpid()}).encode())

HTTPServer(("127.0.0.1", int(sys.argv[-1])), Worker).serve_forever()
""")
    assert gateway_request("GET", "/worker/status")[1]["state"] == "offline"
    code, first = gateway_request("POST", "/worker/start", {})
    assert code == 200 and first["worker"]["managed"] is True
    try:
        code, repeat = gateway_request("POST", "/worker/start", {})
        assert code == 200 and repeat["status"] == "already_running"
        assert first["worker"]["pid"] == repeat["worker"]["pid"]
    finally:
        code, stopped = gateway_request("POST", "/worker/stop", {})
        assert code == 200 and stopped["ok"] is True
    assert gateway_request("GET", "/worker/status")[1]["state"] == "offline"


def test_signed_pipeline_reports_actual_outcomes(gateway_request, fusion_config) -> None:
    scripts = fusion_config.engine_root / "scripts"
    _write(scripts / "generate_research_briefs.py", "print('Wrote 2 research briefs')\n")
    assert gateway_request("POST", "/fusion/pipeline/briefs", {})[1]["message"] == "Wrote 2 research briefs"
    notebook = _write(scripts / "sync_notebook_drive.py", "print('not a confirmation')\n")
    assert gateway_request("POST", "/fusion/pipeline/notebook/sync", {})[0] == 502
    report = {"mode": "push", "errors": [], "manual_sync_prompt": ["brief.md"]}
    notebook.write_text(f"print({json.dumps(report)!r})\n", encoding="utf-8")
    code, outcome = gateway_request("POST", "/fusion/pipeline/notebook/sync", {})
    assert code == 200 and outcome["changed_sources"] == 1 and "Refresh" in outcome["message"]


def test_long_drive_sync_has_one_job_and_preserves_its_failure(gateway_request, monkeypatch) -> None:
    import time
    from threading import Event

    import pipeline_orchestrator as pipeline

    release = Event()
    calls = []

    def sync(cfg, **kwargs):
        calls.append(kwargs)
        assert release.wait(3)
        return 502, {"ok": False, "error": "Drive returned no confirmation."}

    monkeypatch.setattr(pipeline, "sync_notebook", sync)
    sync_url = "/fusion/pipeline/notebook/sync"
    request = {"background": True}
    status, pending = gateway_request("POST", sync_url, request)
    assert status == 202 and pending["pending"] is True
    assert gateway_request("POST", sync_url, request) == (202, pending)
    assert gateway_request("POST", "/research/notebook/sync", request)[0] == 409
    url = f"/fusion/pipeline/status?job={pending['pipeline_job']}"
    assert gateway_request("GET", url, signed=False)[0] == 401
    assert gateway_request("GET", url) == (200, pending)
    release.set()
    for _ in range(60):
        code, result = gateway_request("GET", url)
        if not result.get("pending"):
            break
        time.sleep(0.01)
    assert (code, result) == (200, {"ok": False, "error": "Drive returned no confirmation."}) and calls == [{}]


def test_notebook_does_not_confuse_local_evidence_with_notebooklm(gateway_request, fusion_config, monkeypatch) -> None:
    import pipeline_orchestrator as pipeline

    _write(fusion_config.engine_root / "outputs/alpha/measurement.md", "## Sparse router\nThe Zeta checkpoint finished. test@example.org\n")
    _write(fusion_config.engine_root / "outputs/beta/foreign.md", "The Zeta checkpoint leaked a foreign campaign result.\n")
    monkeypatch.setattr(pipeline, "_list_omlx_models", lambda: [])
    assert gateway_request("GET", "/fusion/pipeline/notebook", signed=False)[0] == 401
    code, meta = gateway_request("GET", "/fusion/pipeline/notebook")
    assert code == 200 and meta["local_models_available"] is False
    assert meta["notebook"]["notebook"] == "unavailable"
    code, answer = gateway_request("POST", "/fusion/pipeline/notebook/ask", {"experiment_id": "alpha", "question": "What is Zeta?"})
    assert code == 200 and answer["mode"] == "extractive-index" and answer["citations"] == ["measurement.md"]
    assert answer["sources"][0]["rel_path"] == "outputs/alpha/measurement.md"
    assert "contact redacted" in answer["sources"][0]["excerpt"] and "example.org" not in answer["sources"][0]["excerpt"]
    code, empty = gateway_request("POST", "/fusion/pipeline/notebook/ask", {"question": "xylophone11253"})
    assert code == 200 and empty["mode"] == "no-sources" and not empty["sources"]


def test_antigravity_bridge_requires_an_isolated_conversation(gateway_request, monkeypatch) -> None:
    import pipeline_orchestrator as pipeline

    model = "antigravity:gemini-4-neon-low"
    session = "bench-agy-" + "1" * 32
    catalog = {"antigravity_workbench_version": 1, "models": [{"id": model, "is_local": False, "dialect": "antigravity"}]}
    requests = []

    def studio(_cfg, path, payload=None):
        requests.append((path, payload))
        if path == "/v1/models":
            return 200, catalog
        if path == "/v1/sessions" and payload is not None:
            return 201, {"ok": True, "session": {"session_id": session}}
        if path == "/v1/sessions":
            return 200, {"ok": True, "sessions": [{"session_id": session}, {"session_id": "local"}], "active_session_id": session}
        return 202, {"ok": True, "run_id": "accepted"}

    monkeypatch.setattr(pipeline, "_studio_request", studio)
    monkeypatch.setattr(pipeline, "_list_omlx_models", lambda: [])
    root = "/fusion/harkness/sessions"
    _, state = gateway_request("GET", root)
    assert state["sessions"] == [{"session_id": "local"}] and state["active_session_id"] is None
    assert state["antigravity"]["sessions"] == [{"session_id": session}]
    assert state["antigravity"]["active_session_id"] == session
    assert gateway_request("POST", root, {"provider": "antigravity"})[0] == 200
    payload = {"provider": "antigravity", "model": model, "agent_mode": "ask", "prompt": "Hello", "experiment_id": "private"}
    assert gateway_request("POST", f"{root}/local/messages", payload)[0] == 409
    assert gateway_request("POST", f"{root}/{session}/messages", {**payload, "agent_mode": "act"})[0] == 400
    assert gateway_request("POST", f"{root}/{session}/messages", payload)[0] == 202
    assert requests[-1][1] == {"provider": "antigravity", "model_id": model, "mode": "ASK", "prompt": "Hello"}


def test_research_routes_use_signed_campaign_and_catalog_sync(gateway_request, fusion_config, monkeypatch) -> None:
    import pipeline_orchestrator as pipeline
    import research_dashboard

    monkeypatch.setattr(research_dashboard, "read_research", lambda cfg, project: {"project": project})
    calls = []

    def synchronize(cfg, *, research_only=False):
        calls.append((cfg, research_only))
        return 200, {"ok": True}

    monkeypatch.setattr(pipeline, "sync_notebook", synchronize)
    assert gateway_request("GET", "/research?project=proto", signed=False)[0] == 401
    assert gateway_request("GET", "/research?project=proto") == (200, {"project": "proto"})
    assert gateway_request("POST", "/research/notebook/sync", {}, signed=False)[0] == 401
    assert not calls
    assert gateway_request("POST", "/research/notebook/sync", {}) == (200, {"ok": True})
    assert calls == [(fusion_config, True)]


def test_drive_offload_retains_local_file_if_download_verification_fails(gateway_request, fusion_config, monkeypatch) -> None:
    import subprocess
    import pipeline_orchestrator as po

    source = fusion_config.engine_root / "outputs" / "artifact.bin"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_bytes(b"original")
    monkeypatch.setattr(po, "_gdrive_bin", lambda: Path("/mock/gdrive"))
    monkeypatch.setattr(po.subprocess, "run", lambda args, **kwargs: subprocess.CompletedProcess(args, 0, stdout='{"id":"drive-12345"}'))
    monkeypatch.setattr(po, "_download_drive_artifact", lambda drive, file_id, output: output.write_bytes(b"wrong bytes"))
    code, malformed = gateway_request("POST", "/fusion/pipeline/offload", {"dry_run": None})
    assert code == 400 and malformed["ok"] is False
    code, report = po.scan_or_offload_heavy(fusion_config, dry_run=False, min_mb=0)
    assert code == 200 and report["ok"] is False and report["offloaded"] == []
    assert source.read_bytes() == b"original"
    assert not source.with_suffix(".bin.gdrive.json").exists()


def test_storage_prune_preserves_backups_and_model_artifacts(gateway_request, fusion_config) -> None:
    outputs = fusion_config.engine_root / "outputs"
    for name, filename in (("tmp-record", "asset.bin.gdrive.json"), ("tmp-model", "asset.safetensors"), ("tmp-cache", "scratch.log")):
        _write(outputs / name / filename, "fixture")
    code, _ = gateway_request("POST", "/storage/prune", {"targets": ["tmp"], "dry_run": None})
    assert code == 400 and (outputs / "tmp-cache").is_dir()
    code, preview = gateway_request("POST", "/storage/prune", {"targets": ["tmp"], "dry_run": True})
    assert code == 200 and preview["count"] == 1 and len(preview["protected"]) == 2
    code, result = gateway_request("POST", "/storage/prune", {"targets": ["tmp"], "dry_run": False})
    assert code == 200 and result["removed_count"] == 1
    assert not (outputs / "tmp-cache").exists()
    assert (outputs / "tmp-record" / "asset.bin.gdrive.json").is_file()
    assert (outputs / "tmp-model" / "asset.safetensors").is_file()


def test_studio_session_message_route_preserves_act_and_workspace_approvals(gateway_request, monkeypatch) -> None:
    import pipeline_orchestrator as po

    calls = []

    def studio_request(cfg, path, payload=None):
        calls.append((path, payload))
        if path == "/v1/models":
            return 200, {
                "workbench_version": 1,
                "workspace": str(cfg.engine_root.resolve()),
                "models": [
                    {"id": "local-model", "is_local": True, "compatible_efforts": ["off", "low", "high", "xhigh"],
                     "default_effort": "high"},
                    {"id": "provider-managed", "is_local": True, "compatible_efforts": []},
                    {"id": "cloud-model", "is_local": False},
                ],
            }
        return 202, {"ok": True, "run_id": "accepted"}

    monkeypatch.setattr(po, "_studio_request", studio_request)
    path = "/fusion/harkness/sessions/session-123/messages"
    status, result = gateway_request("POST", path, {"prompt": "Explain", "model": "local-model", "agent_mode": "act"})
    assert status == 202 and result["run_id"] == "accepted"
    assert calls[-1] == ("/v1/sessions/session-123/messages", {
        "prompt": "Explain", "mode": "ACT", "effort": "high", "model_id": "local-model",
        "protected_workbench": True, "expected_workspace": str(gateway.CFG.engine_root.resolve()),
    })
    for level in ("off", "xhigh"):
        status, _ = gateway_request("POST", path, {"prompt": "Explain", "model": "local-model", "effort": level})
        assert status == 202 and calls[-1][1]["effort"] == level
    status, _ = gateway_request("POST", path, {"prompt": "Explain", "model": "provider-managed"})
    assert status == 202 and "effort" not in calls[-1][1]
    status, _ = gateway_request("POST", path, {"prompt": "Explain", "model": "cloud-model"})
    assert status == 400
    assert calls[-1] == ("/v1/models", None)


def test_studio_workbench_routes_require_gateway_signature_and_validate_actions(gateway_request, monkeypatch) -> None:
    import pipeline_orchestrator as po

    calls = []

    def studio_request(cfg, path, payload=None):
        calls.append((path, payload))
        if path == "/v1/models":
            return 200, {"workbench_version": 1, "workspace": str(cfg.engine_root.resolve())}
        return 200, {"ok": True}

    monkeypatch.setattr(po, "_studio_request", studio_request)
    base = "/fusion/harkness/sessions/test-session"
    assert gateway_request("GET", f"{base}/events?after_seq=42", signed=False)[0] == 401
    assert gateway_request("GET", f"{base}/events?after_seq=42&after_seq=43")[0] == 400
    assert gateway_request("GET", f"{base}/events?after_seq=42")[0] == 200
    assert calls.pop() == ("/v1/sessions/test-session/events?after_seq=42", None)
    assert gateway_request("POST", f"{base}/approvals/apr-1", {"decision": "ignore"})[0] == 400
    assert gateway_request("POST", f"{base}/approvals/apr-1", {"decision": "reject"})[0] == 200
    assert calls[-1] == ("/v1/sessions/test-session/approvals/apr-1", {
        "decision": "reject", "protected_workbench": True, "expected_workspace": str(gateway.CFG.engine_root.resolve()),
    })


def test_harkness_fallback_requires_studio_for_every_action_mode(gateway_request) -> None:
    for mode in ("act", "auto", "learn"):
        path = "/fusion/harkness/command"
        assert gateway_request("POST", path, {"mode": "chat", "prompt": "Inspect tests", "agent_mode": mode})[0] == 409
        assert gateway_request("POST", path, {"mode": "chat", "command": f"/{mode} Inspect tests"})[0] == 409


def test_get_post_separation_and_limit_validation(gateway_request) -> None:
    code, err = gateway_request("GET", "/fusion/harkness/command")
    assert code == 404
    assert "not found" in err["error"]

    code, bad_lim = gateway_request("GET", "/runs?limit=notanumber")
    assert code == 400
    assert "integer" in bad_lim["error"]


def test_antigravity_distinguishes_studio_outage_from_empty_catalog(gateway_request, monkeypatch) -> None:
    import pipeline_orchestrator as pipeline

    def unavailable(cfg, path, payload=None):
        return 502, {"ok": False, "error": "Studio is unavailable. Try again when it reconnects."}

    monkeypatch.setattr(pipeline, "_studio_request", unavailable)
    monkeypatch.setattr(pipeline, "_list_omlx_models", lambda: [])
    code, state = gateway_request("GET", "/fusion/harkness/sessions")
    assert code == 200 and not state["antigravity"]["available"]
    assert state["antigravity"]["error"] == "Studio is unavailable. Try again when it reconnects."


def test_research_desk_reads_and_routes_signed_paired_evaluations(gateway_request, monkeypatch):
    import studio_research
    calls = []

    def studio(cfg, path, payload=None):
        calls.append((path, payload))
        if path.endswith("/evaluations") and payload is None:
            return 200, {"ok": True, "runs": [{"id": "run-1", "status": "completed", "baseline": {"label": "A", "experts": [1]},
                "candidate": {"label": "B"}, "summary": {"overall": {"pairs": 4, "baseline_correct": 2, "candidate_correct": 3}}}]}
        return (202 if payload else 200), {"ok": True, "run": {"id": "run-1"}}

    monkeypatch.setattr(studio_research, "_studio_request", studio)
    base = "/api/research/harkness/"
    assert gateway_request("GET", base + "overview", signed=False)[0] == 401
    assert gateway_request("GET", base + "checkpoint-map?id=..%2Fetc")[0] == 400
    assert gateway_request("GET", base + "unknown")[0] == 404
    assert gateway_request("POST", base + "topics", {})[0] == 404
    assert not calls
    assert gateway_request("GET", base + "checkpoint-map?id=checkpoint-1")[0] == 200
    assert calls[-1] == ("/v1/research/checkpoint-map?id=checkpoint-1", None)
    history = gateway_request("GET", base + "evaluations")[1]["runs"][0]
    assert history["baseline"] == "A" and history["overall"]["candidate_correct"] == 3
    config = {"baseline_id": "left", "candidate_id": "right", "suite_id": "core", "limit": 1}
    assert gateway_request("POST", base + "evaluations", config)[0] == 202
    assert calls[-1] == ("/v1/research/evaluations", config)
    assert gateway_request("POST", base + "evaluations/run-1/cancel", {})[0] == 200


def test_protected_cloud_workbench_pins_workspace_and_provider(gateway_request, fusion_config, monkeypatch):
    import pipeline_orchestrator as bridge
    cloud = "bench-host-agy-" + "a" * 32
    model = "antigravity:gemini-4-neon-high"
    calls = []
    catalog = {"workspace": str(fusion_config.engine_root), "workbench_version": 1,
               "protected_antigravity_workbench_version": 1, "antigravity_workbench_version": 1,
               "models": [{"id": model, "is_local": False, "dialect": "antigravity"}]}
    def stub(cfg, path, payload=None):
        calls.append((path, payload))
        if path == "/v1/models":
            return 200, catalog
        if path == "/v1/sessions":
            return (201, {"session": {"session_id": cloud}}) if payload else (200, {"ok": True, "sessions": [{"session_id": cloud}]})
        return 200, {"ok": True}
    monkeypatch.setattr(bridge, "_studio_request", stub)
    monkeypatch.setattr(bridge, "_list_omlx_models", lambda: [])
    base = "/api/fusion/harkness/sessions"
    state = gateway_request("GET", base)[1]
    assert state["sessions"] == [] and state["cloud_workbench"]["sessions"][0]["session_id"] == cloud
    assert gateway_request("POST", base, {"provider":"harkness-antigravity"})[0] == 200
    scope = {"protected_workbench": True, "expected_workspace": str(fusion_config.engine_root)}
    assert calls[-1] == ("/v1/sessions", {"provider":"harkness-antigravity", **scope})
    user = {"provider":"harkness-antigravity", "model": model, "agent_mode": "act", "prompt":"Read the fixture"}
    assert gateway_request("POST", base + "/" + cloud + "/messages", user)[0] == 200
    assert calls[-1][1] == {**scope, "model_id":model, "mode":"ACT", "provider":"harkness-antigravity", "prompt":"Read the fixture"}
    assert gateway_request("POST", base + "/ordinary/messages", user)[0] == 409
    catalog["protected_antigravity_workbench_version"] = 0
    assert gateway_request("POST", base + "/" + cloud + "/messages", user)[0] == 409
