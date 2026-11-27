"""Tests for the consolidated AI Research Bench KiroCrew backend and bundled engine."""

from __future__ import annotations

import hashlib
import hmac
import json
import sys
import time
from pathlib import Path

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


def _sign_headers(secret: str, method: str, target: str, body: bytes = b"") -> str:
    ts = str(int(time.time()))
    body_hash = hashlib.sha256(body).hexdigest()
    msg = f"{ts}:{method}:{target}:{body_hash}"
    sig = hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()
    return f"{ts}:{sig}"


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
