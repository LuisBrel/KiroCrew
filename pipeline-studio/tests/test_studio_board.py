"""Tests for Studio Visual Board backend (board.py + server.py routes)."""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest
from aiohttp.test_utils import TestClient, TestServer

APP = Path(__file__).resolve().parents[1]


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


board = _load(APP / "backend" / "board.py", "pipeline_studio_board_test")
server = _load(APP / "backend" / "server.py", "pipeline_studio_server_test")


@pytest.fixture()
def board_env(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    mlx_dir = tmp_path / "mlx_studio"
    runs_dir = mlx_dir / "runs" / "20261126_test_run" / "stop_motion_16x9"
    runs_dir.mkdir(parents=True)

    (mlx_dir / "models_manifest.json").write_text(
        json.dumps({
            "blocked_regex": r"(?i)(\b5b\b|gguf|nvfp4|int8_convrot)",
            "models": {
                "qwen_image_2_1_mlx": {
                    "modality": "image",
                    "capabilities": ["t2i", "i2i"],
                    "hf_repo": "mlx-community/Qwen-Image-2.1-mflux-q4",
                    "local_dir": str(tmp_path / "missing_weights"),
                }
            },
        }),
        encoding="utf-8",
    )
    (mlx_dir / "presets.json").write_text(
        json.dumps({"formats": {"16:9": {"delivery": {"width": 1920, "height": 1080}}}, "styles": {}}),
        encoding="utf-8",
    )

    png_bytes = b"\x89PNG\r\n\x1a\n" + b"0" * 64
    mp4_bytes = b"\x00\x00\x00\x18ftypmp42" + b"1" * 128
    (runs_dir / "01_keyframe_start.png").write_bytes(png_bytes)
    (runs_dir / "06_final_16x9.mp4").write_bytes(mp4_bytes)
    (runs_dir / "05_subtitles.ass").write_text("[Script Info]\nPlayResX: 1920\n", encoding="utf-8")

    manifest = {
        "schema_version": 1,
        "run_id": "20261126_test_run",
        "created_at": "2026-11-26T00:00:00Z",
        "lanes": [
            {
                "id": "stop_motion_16x9",
                "style": "stop_motion",
                "style_label": "Clay Stop-Motion",
                "format_preset": "16:9",
                "seed": 4201,
                "physics_notes": ["matte clay micro-texture"],
                "subtitle_cues": [{"start": 0.2, "end": 1.6, "text": "Hand-sculpted brass gears"}],
                "cards": {
                    "keyframe": {"rel": "stop_motion_16x9/01_keyframe_start.png", "meta": {"model_key": "qwen_image_2_1_mlx"}},
                    "subtitle": {"rel": "stop_motion_16x9/05_subtitles.ass", "final_rel": "stop_motion_16x9/06_final_16x9.mp4", "meta": {"model_key": "ffmpeg_assembler"}},
                },
            }
        ],
    }
    (mlx_dir / "runs" / "20261126_test_run" / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    legacy_dir = tmp_path / "legacy_matrix"
    (legacy_dir / "qwen_image_2_1_mlx").mkdir(parents=True)
    (legacy_dir / "qwen_image_2_1_mlx" / "anime.png").write_bytes(png_bytes)
    (data_dir / "config.json").write_text(json.dumps({"board_roots": {"legacy_test": str(legacy_dir)}}), encoding="utf-8")

    monkeypatch.setenv("PIPELINE_STUDIO_DATA_DIR", str(data_dir))
    monkeypatch.setenv("MLX_STUDIO_DIR", str(mlx_dir))
    monkeypatch.setenv("KIROCREW_PROXY_SECRET", "")
    monkeypatch.setattr(server, "DATA_DIR", data_dir)
    monkeypatch.setattr(server, "CONFIG_PATH", data_dir / "config.json")
    return tmp_path, mlx_dir, legacy_dir, data_dir


def test_board_media_confinement_rejects_traversal_and_symlinks(board_env):
    tmp_path, mlx_dir, _legacy, data_dir = board_env
    roots = board.resolve_board_roots(data_dir)
    assert "mlx_runs" in roots
    assert "legacy_test" in roots

    # Traversal
    assert board.resolve_board_media(roots, "mlx_runs", "../models_manifest.json") == (None, 400)
    assert board.resolve_board_media(roots, "mlx_runs", "/etc/passwd") == (None, 400)
    assert board.resolve_board_media(roots, "mlx_runs", "20261126_test_run/stop_motion_16x9/01_keyframe_start.png")[1] == 200

    # Symlink defense
    outside = tmp_path / "secret.png"
    outside.write_bytes(b"secret")
    link = mlx_dir / "runs" / "20261126_test_run" / "leak.png"
    link.symlink_to(outside)
    assert board.resolve_board_media(roots, "mlx_runs", "20261126_test_run/leak.png") == (None, 403)


@pytest.mark.asyncio
async def test_board_routes_and_range_requests(board_env):
    app = server.create_app()
    async with TestClient(TestServer(app)) as client:
        resp = await client.get("/api/board")
        assert resp.status == 200
        payload = await resp.json()
        assert "mlx_runs" in payload["sources"]
        assert "legacy_test" in payload["sources"]
        assert len(payload["runs"]) == 2
        assert payload["audit"]["comfyui_catalog_total"] > 0
        assert payload["audit"]["comfyui_blocked_count"] > 0

        presets_resp = await client.get("/api/board/presets")
        assert presets_resp.status == 200
        presets = await presets_resp.json()
        assert "16:9" in presets["formats"]

        media_resp = await client.get(
            "/api/board/media?root=mlx_runs&path=20261126_test_run/stop_motion_16x9/06_final_16x9.mp4",
            headers={"Range": "bytes=0-31"},
        )
        assert media_resp.status == 206
        assert "Content-Range" in media_resp.headers

        jobs_resp = await client.get("/api/board/jobs")
        assert jobs_resp.status == 200
        assert (await jobs_resp.json())["jobs"] == []

        # Without studio_bridge run controls, launch returns 501
        unavail_launch = await client.post("/api/board/launch", json={"style": "stop_motion", "format": "16:9"})
        assert unavail_launch.status == 501

        # With run controls available, invalid parameters return 400
        orig_probe = server.studio_bridge.probe
        server.studio_bridge.probe = lambda: {"available": True}
        try:
            bad_launch = await client.post("/api/board/launch", json={"style": "../bad", "format": "16:9"})
            assert bad_launch.status == 400
        finally:
            server.studio_bridge.probe = orig_probe
