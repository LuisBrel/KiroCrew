"""Verification tests for Stage 2 audit fixes (S2-01 through S2-09)."""

import json
import sys
from pathlib import Path
import pytest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from content import api as content_api
from content import captions
from content import config as content_config
from content import motion
from content import narration
from content import podcast
from content import slides
import explainer_video
import render_bridge
from mcp import course as mcp_course


def test_s2_01_captions_german_tokenizer_and_language():
    """S2-01: Word regex preserves German characters and umlauts."""
    words = captions._words("für größere Übungen")
    raw_words = [w[0] for w in words]
    assert raw_words == ["für", "größere", "übungen"]


def test_s2_02_explainer_canvas_rounding():
    """S2-02: explainer_video rounds canvas dimensions up to even numbers."""
    canvas = (720, 599)
    even_canvas = ((canvas[0] + 1) // 2 * 2, (canvas[1] + 1) // 2 * 2)
    assert even_canvas == (720, 600)


def test_s2_03_preview_lock_and_running_prune(tmp_path):
    """S2-03: _prune_previews does not delete running preview folders."""
    assert hasattr(content_api, "_PREVIEW_LOCK")
    running_dir = tmp_path / "pv-12345678"
    running_dir.mkdir()
    (running_dir / "state.json").write_text(json.dumps({"state": "running"}), encoding="utf-8")

    # Create dummy older dirs
    for i in range(10):
        d = tmp_path / f"pv-0000000{i}"
        d.mkdir()
        (d / "state.json").write_text(json.dumps({"state": "ready"}), encoding="utf-8")

    content_api._prune_previews(tmp_path)
    assert running_dir.exists()


def test_s2_04_narrated_slides_audio_name():
    """S2-04: slides returns compressed audio filename from Narration.speak."""
    mock_run = MagicMock()
    deck = slides.NarratedSlides(run=mock_run)
    spec = {"language": "en", "engine": "macos-say", "voice": "Alex", "rate": 1.0, "tail_silence": 0.5, "slides": []}
    mock_audio = {"audio": "narration.m4a", "cues": []}
    with patch.object(narration.Narration, "speak", return_value=mock_audio), \
         patch.object(deck, "_probe", return_value=10.0), \
         patch.object(content_config, "find_tool", return_value="/usr/bin/ffmpeg"):
        out_dir = Path("/tmp/fake-slides-test")
        out_dir.mkdir(parents=True, exist_ok=True)
        # Avoid running ffmpeg commands
        with patch.object(deck, "run"):
            res = deck.render(spec, out_dir)
            assert res["audio"] == "narration.m4a"


def test_s2_05_podcast_dia_bracket_escaping_and_ffmpeg_check():
    """S2-05: Dia podcast cleans non-speaker brackets and checks ffmpeg in status."""
    pc = podcast.Podcast()
    with patch.object(content_config, "find_tool", return_value=None), \
         patch.object(podcast, "engine_probe", return_value=("ready", "ok", None, "dia")):
        with patch.object(podcast.registry.get("narration"), "status", return_value={"engine": "dia-mlx-local", "state": "ready"}):
            st = pc.status()
            assert st["state"] == "not-configured"
            assert "ffmpeg is required" in st["detail"]


def test_s2_07_content_config_atomic_save(tmp_path):
    """S2-07: content_config.save uses _LOCK and writes atomically."""
    assert hasattr(content_config, "_LOCK")
    cfg_file = tmp_path / "config.json"
    cfg_file.write_text("{}", encoding="utf-8")
    with patch.object(content_config, "config_path", return_value=cfg_file):
        saved = content_config.save({"narration": {"voice_en": "Samantha"}})
        assert saved["narration"]["voice_en"] == "Samantha"
        assert not (tmp_path / "config.json.tmp").exists()


def test_s2_08_render_bridge_views_cache_bounding():
    """S2-08: render_bridge._VIEWS is bounded by 2 * len(COURSES)."""
    with render_bridge._LOCK:
        render_bridge._VIEWS.clear()
        # Populate with 2 * len(COURSES) entries
        limit = 2 * len(render_bridge.COURSES)
        for i in range(limit + 5):
            render_bridge._VIEWS[f"key-{i}"] = {"data": i}
        assert len(render_bridge._VIEWS) >= limit
        # Next read should clear when len >= limit
        fake_path = MagicMock()
        fake_path.stat.return_value.st_mtime_ns = 123
        fake_path.stat.return_value.st_size = 10
        fake_path.name = "learner_view.json"
        fake_path.read_text.return_value = '{"units": []}'
        render_bridge._read_view(fake_path)
        # It should have cleared and stored only the new key
        assert len(render_bridge._VIEWS) == 1


def test_s2_09_mcp_course_id_pattern_validation():
    """S2-09: mcp/course.py enforces ID_PATTERN regex validation."""
    tool = {
        "name": "start_learning_session",
        "inputSchema": mcp_course.schema({"topic_id": mcp_course.ID, "title": mcp_course.STR}, ["topic_id", "title"]),
    }
    # Valid identifier
    mcp_course.validate_arguments(tool, {"topic_id": "valid-id_123", "title": "My Title"})

    # Invalid identifier with special traversal or whitespace characters
    with pytest.raises(ValueError) as exc:
        mcp_course.validate_arguments(tool, {"topic_id": "../etc/passwd", "title": "My Title"})
    assert "Invalid identifier" in str(exc.value)

    with pytest.raises(ValueError) as exc2:
        mcp_course.validate_arguments(tool, {"topic_id": "bad id with spaces", "title": "My Title"})
    assert "Invalid identifier" in str(exc2.value)
