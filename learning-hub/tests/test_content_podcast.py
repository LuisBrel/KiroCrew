"""Two-voice podcast: tutor-written script validation, two configured voices, labelled outputs.

Offline. Real Narration with ``FakeRun`` (fake say + ffmpeg) proves each turn is
read by its speaker's voice; the real say + ffmpeg case is skipped off a Mac.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from content import api, config, fakes, narration, registry, runner  # noqa: E402
from content.base import CANDIDATE_LABEL, ContentError  # noqa: E402
from content.narration import Narration  # noqa: E402
from content.podcast import Podcast  # noqa: E402

TURNS = [{"speaker": "A", "text": "Why does the chain rule work?"},
         {"speaker": "B", "text": "Because small changes multiply through each layer."},
         {"speaker": "A", "text": "So the rates compose."}]
SCRIPT = {"title": "The chain rule", "language": "en", "concept": "chain rule",
          "names": {"A": "Mia", "B": "Leo"}, "turns": TURNS}
REAL = sys.platform == "darwin" and Path(narration.SAY).is_file() and shutil.which("ffmpeg")


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_data", lambda: tmp_path / "data")
    previous = registry.use(launcher=runner.execute)
    yield tmp_path / "data"
    registry.restore(previous)


@pytest.fixture
def mac(monkeypatch):
    real = narration._is_file
    monkeypatch.setattr(narration, "_platform", lambda: "darwin")
    monkeypatch.setattr(narration, "_is_file", lambda path: str(path) == narration.SAY or real(path))
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")


def configure(data, engine="macos-say", **podcast):
    """A podcast config with the macOS voices these tests exercise. The app's own shipped default
    is Qwen3-TTS now, so a test about two macOS voices has to name that engine explicitly."""
    path = data / "content" / "config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    voices = {"Samantha": "Samantha", "Anna": "Anna", "Daniel": "Daniel", "Markus": "Markus"}
    path.write_text(json.dumps({"narration": {"engine": engine, "voice_en": "Samantha", "voice_de": "Anna"},
                                "podcast": {**podcast,
                                            "voice_a": voices.get(podcast.get("voice_a"), podcast.get("voice_a")),
                                            "voice_b": voices.get(podcast.get("voice_b"), podcast.get("voice_b"))}}),
                    encoding="utf-8")


@pytest.mark.parametrize("change", [
    {"turns": TURNS[:1]},
    {"turns": [{"speaker": "A", "text": "one"}, {"speaker": "A", "text": "two"}]},
    {"turns": [{"speaker": "C", "text": "hi"}, {"speaker": "A", "text": "yo"}]},
    {"turns": TURNS * 27},
    {"turns": [{"speaker": "A", "text": "bad\x07bell"}, {"speaker": "B", "text": "ok"}]},
    {"turns": [{"speaker": "A", "text": "x" * 2501}, {"speaker": "B", "text": "ok"}]},
    {"names": {"A": "Mia"}},
    {"language": "fr"},
    {"voice": "Samantha"},
    {"title": None},
])
def test_bad_podcast_scripts_are_refused(data, change):
    payload = {**SCRIPT, **change}
    payload = {k: v for k, v in payload.items() if v is not None}
    with pytest.raises(ContentError):
        api.save_script("math-analysis", "podcast", payload)


def test_a_saved_script_is_normalised_and_gets_default_names(data):
    row = api.save_script("python", "podcast", {"title": " Loops ", "language": "en", "turns": TURNS[:2]})
    assert row["kind"] == "podcast" and row["title"] == "Loops" and row["script_id"].startswith("cs-")
    stored = json.loads((data / "content" / "python" / "scripts" / f"{row['script_id']}.json")
                        .read_text(encoding="utf-8"))
    assert stored["payload"]["names"] == {"A": "Host A", "B": "Host B"} and stored["author"] == "tutor-agent"


def test_status_follows_narration_then_needs_two_distinct_voices(data):
    registry.use({"narration": fakes.FakeStatus("narration", "unsupported-platform")})
    row = Podcast().status()
    assert row["state"] == "unsupported-platform" and row["detail"].startswith("Needs narration")
    registry.use({"narration": fakes.FakeStatus("narration", "ready")})
    row = Podcast().status()
    assert row["state"] == "not-configured" and "podcast.voice_a" in row["fix"]
    configure(data, voice_a="Samantha", voice_b="Samantha")
    assert "same voice" in Podcast().status()["detail"]
    configure(data, voice_a="Samantha", voice_b="Daniel")
    row = Podcast().status()
    assert row["state"] == "ready" and "A = Samantha, B = Daniel" in row["detail"]
    assert "no German voice pair" in row["detail"]


def test_windows_sapi_podcast_points_at_the_windows_voice_list(data):
    from content.podcast import SAPI_VOICE_FIX, VOICE_FIX
    registry.use({"narration": fakes.FakeStatus("narration", "ready", engine="windows-sapi")})
    row = Podcast().status()
    assert row["state"] == "not-configured" and row["engine"] == "windows-sapi"
    assert row["detail"] == "podcast.voice_a: no voice is set."
    assert row["fix"] == SAPI_VOICE_FIX and "GetInstalledVoices" in row["fix"] and "say -v" not in row["fix"]
    registry.use({"narration": fakes.FakeStatus("narration", "ready")})
    assert Podcast().status()["fix"] == VOICE_FIX


def test_each_turn_is_read_by_its_speakers_voice(data, mac):
    configure(data, voice_a="Samantha", voice_b="Daniel")
    run = fakes.FakeRun()
    registry.use({"narration": Narration(run=run)})
    script = api.save_script("math-analysis", "podcast", SCRIPT)
    job = api.request("math-analysis", script["script_id"], "podcast")
    assert job["status"] == "completed", job
    assert set(job["outputs"]) == {"audio", "subtitles", "transcript", "cues", "receipt"}
    says = [c[c.index("-v") + 1] for c in run.calls if c[0] == narration.SAY and "-o" in c]
    assert says == ["Samantha", "Daniel", "Samantha"]
    folder = data / "content" / "math-analysis" / job["job_id"]
    captions = (folder / "podcast.srt").read_text(encoding="utf-8")
    assert captions.count("Mia: ") == 2 and captions.count("Leo: ") == 1
    transcript = (folder / "transcript.md").read_text(encoding="utf-8")
    assert transcript.startswith("# The chain rule") and "**Leo:**" in transcript and CANDIDATE_LABEL in transcript
    manifest = json.loads((folder / "podcast.json").read_text(encoding="utf-8"))
    assert manifest["voices"] == {"A": "Samantha", "B": "Daniel"} and manifest["script_author"] == "tutor-agent"
    assert [c["speaker"] for c in manifest["cues"]] == ["A", "B", "A"]


def test_a_fake_narration_also_drives_the_podcast(data):
    configure(data, voice_a="Samantha", voice_b="Daniel")
    fake = fakes.FakeStatus("narration", "ready")
    registry.use({"narration": fake})
    script = api.save_script("communication-business", "podcast", SCRIPT)
    job = api.request("communication-business", script["script_id"], "podcast")
    assert job["status"] == "completed", job
    assert [line["voice"] for line in fake.spoken[0]] == ["Samantha", "Daniel", "Samantha"]


def test_german_needs_its_own_voice_pair(data):
    configure(data, voice_a="Samantha", voice_b="Daniel")
    registry.use({"narration": fakes.FakeStatus("narration", "ready")})
    script = api.save_script("german", "podcast", {**SCRIPT, "language": "de"})
    with pytest.raises(ContentError, match="podcast.voice_a_de"):
        api.request("german", script["script_id"], "podcast")
    configure(data, voice_a="Samantha", voice_b="Daniel", voice_a_de="Anna", voice_b_de="Markus")
    job = api.request("german", script["script_id"], "podcast")
    assert job["status"] == "completed"
    spec = json.loads((data / "content" / "german" / job["job_id"] / "spec.json").read_text(encoding="utf-8"))
    assert spec["voices"] == {"A": "Anna", "B": "Markus"}


def test_the_backend_never_writes_the_words():
    source = (ROOT / "backend" / "content" / "podcast.py").read_text(encoding="utf-8")
    for banned in ("/api/chat", "openai", "anthropic", "urllib", "http.client", "requests"):
        assert banned not in source, banned


@pytest.mark.skipif(not REAL, reason="needs macOS /usr/bin/say and ffmpeg on PATH; this host has neither")
def test_real_two_voice_podcast_on_a_mac(data, tmp_path):
    configure(data, voice_a="Samantha", voice_b="Daniel")
    spec = {"title": "t", "language": "en", "engine": "macos-say", "rate": 165, "tail_silence": 0.3,
            "voices": {"A": "Samantha", "B": "Daniel"}, "names": {"A": "Mia", "B": "Leo"}, "turns": TURNS[:2]}
    roles = Podcast().render(spec, tmp_path / "real")
    assert (tmp_path / "real" / roles["audio"]).stat().st_size > 1000


def test_a_german_only_pair_is_ready_and_says_what_english_is_missing(data):
    """A German course can be a podcast with two German voices and no English pair: readiness
    follows any complete pair, and the missing language is named rather than blocking the pill."""
    registry.use({"narration": fakes.FakeStatus("narration", "ready")})
    configure(data, voice_a=None, voice_b=None, voice_a_de="Serena", voice_b_de="Ryan")
    row = Podcast().status()
    assert row["state"] == "ready"
    assert "Two German voices: A = Serena, B = Ryan" in row["detail"]
    assert "podcast.voice_a: no voice is set." in row["detail"]
