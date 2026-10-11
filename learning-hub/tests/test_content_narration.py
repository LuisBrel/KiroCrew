"""Narration backend: engine probes, LP helper reuse, LP worker commands, outputs under data/content.

Offline. ``FakeRun`` stands in for say, ffmpeg and the LP workers; the real
say + ffmpeg case runs only on a Mac that has both and is skipped elsewhere.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from content import api, config, fakes, lp, narration, registry, runner  # noqa: E402
from content.base import ContentError  # noqa: E402
from content.narration import Narration  # noqa: E402

LP_OUTPUT = ROOT / "learning-protocol" / "output"
SCENES = [{"id": "intro", "narration": "A limit describes where a function is heading."},
          {"id": "example", "narration": "As x approaches two, x squared approaches four."}]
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


def configure(data, **sections):
    path = data / "content" / "config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sections), encoding="utf-8")


def spec(**extra):
    return {"kind": "narration", "language": "en", "voice": "Samantha", "engine": "macos-say", "rate": 165,
            "tail_silence": 0.6, "scenes": SCENES, **extra}


def test_macos_say_off_a_mac_is_unsupported_platform(data, monkeypatch):
    monkeypatch.setattr(narration, "_platform", lambda: "win32")
    row = Narration().status()
    assert row["state"] == "unsupported-platform" and "win32" in row["detail"]
    assert row["fix"] == narration.SAPI_SETUP_FIX and '"windows-sapi"' in row["fix"]
    monkeypatch.setattr(narration, "_platform", lambda: "linux")
    row = Narration().status()
    assert row["state"] == "unsupported-platform" and "linux" in row["detail"] and row["fix"] is None


def test_mac_without_say_or_ffmpeg_is_not_installed(data, mac, monkeypatch):
    monkeypatch.setattr(config, "_which", lambda name: None)
    row = Narration().status()
    assert row["state"] == "not-installed" and row["fix"] == "brew install ffmpeg"
    monkeypatch.setattr(narration, "_is_file", lambda path: False)
    assert Narration().status()["state"] == "not-installed"


def test_unset_english_voice_is_not_configured(data, mac):
    configure(data, narration={"voice_en": None})
    row = Narration().status()
    assert row["state"] == "not-configured" and "say -v" in row["fix"]


def test_mac_with_say_ffmpeg_and_a_voice_is_ready(data, mac):
    row = Narration().status()
    assert row["state"] == "ready" and "Samantha" in row["detail"] and "Anna" in row["detail"]


def test_model_engines_check_runtime_and_checkpoint_paths_only(data, monkeypatch, tmp_path):
    monkeypatch.setattr(narration, "_platform", lambda: "linux")
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    python, model = tmp_path / "rt" / "python", tmp_path / "qwen-model"
    monkeypatch.setenv("LEARNING_QWEN_TTS_PYTHON", str(python))
    monkeypatch.setenv("LEARNING_QWEN_TTS_MODEL", str(model))
    configure(data, narration={"engine": "qwen3-tts", "voice_en": "Ryan"})
    row = Narration().status()
    assert row["state"] == "not-installed" and str(python) in row["detail"]
    assert row["model_id"] == "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice"
    python.parent.mkdir()
    python.write_text("")
    model.mkdir()
    (model / "config.json").write_text("{}")
    assert Narration().status()["state"] == "ready"
    configure(data, narration={"engine": "qwen3-tts", "voice_en": "Samantha"})
    assert Narration().status()["state"] == "not-configured"
    configure(data, narration={"engine": "kokoro"})
    assert Narration().status()["state"] == "unsupported-platform"


def test_unknown_engine_is_an_error_row(data):
    configure(data, narration={"engine": "espeak"})
    assert registry.status_of("narration")["state"] == "error"


def test_render_reuses_lp_helpers_never_synthesize_and_stays_in_the_job_folder(data, mac, monkeypatch, tmp_path):
    audio = lp.audio()

    def forbidden(*_a, **_k):
        raise AssertionError("LP synthesize() and its output gate must not be used")
    monkeypatch.setattr(audio, "synthesize", forbidden)
    monkeypatch.setattr(audio, "prepare_output", forbidden)
    before = LP_OUTPUT.exists() and sorted(p.name for p in LP_OUTPUT.iterdir())
    run = fakes.FakeRun()
    out = tmp_path / "job"
    roles = Narration(run=run).render(spec(), out)
    # The served audio is the compact AAC companion, because a 48 kHz PCM narration is
    # ~36 MB for six minutes -- too large to hand a player over a slow link. The PCM
    # master stays beside it in the job folder, unserved, and cues.json records both.
    assert roles == {"audio": "narration.m4a", "subtitles": "narration.srt", "cues": "cues.json"}
    assert (out / "narration.m4a").is_file() and (out / "narration.wav").is_file()
    assert sorted(p.name for p in out.iterdir()) == sorted(
        p.name for p in out.iterdir() if p.parent == out), "every output stays in the job folder"
    measured = audio.inspect_wav(out / "narration.wav")
    cues = json.loads((out / "cues.json").read_text(encoding="utf-8"))
    assert cues["total_frames"] == measured["frames"] == sum(c["frames"] for c in cues["cues"])
    assert cues["engine"] == "macos-say" and cues["review_status"].startswith("candidate")
    assert (out / "narration.srt").read_text(encoding="utf-8").count(" --> ") == 2
    says = [c for c in run.calls if c[0] == narration.SAY and "-o" in c]
    assert len(says) == 2 and all(c[c.index("-v") + 1] == "Samantha" for c in says)
    assert all("-n" in c for c in run.calls if c[0].endswith("ffmpeg"))
    assert (LP_OUTPUT.exists() and sorted(p.name for p in LP_OUTPUT.iterdir())) == before


def test_a_voice_not_installed_for_the_language_is_refused(data, mac, tmp_path):
    with pytest.raises(ContentError, match="not an installed en voice"):
        Narration(run=fakes.FakeRun()).render(spec(voice="Anna"), tmp_path / "job")


def test_lp_scene_validation_is_reused(data, mac, tmp_path):
    bad = [{"id": "a", "narration": "Say [[slnc 500]] this"}]
    with pytest.raises(ContentError, match="speech-control"):
        Narration(run=fakes.FakeRun()).render(spec(scenes=bad), tmp_path / "job")
    with pytest.raises(ContentError):
        api.save_script("python", "narration", {"language": "en", "scenes": bad})


def test_model_engines_run_the_lp_worker_as_a_subprocess(data, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    monkeypatch.setenv("LEARNING_QWEN_TTS_PYTHON", "/opt/qwen/bin/python")
    monkeypatch.setenv("LEARNING_QWEN_TTS_MODEL", "/opt/qwen/model")
    run = fakes.FakeRun()
    out = tmp_path / "job"
    Narration(run=run).render(spec(engine="qwen3-tts-local", voice="Ryan"), out)
    worker = [c for c in run.calls if c[0] == "/opt/qwen/bin/python"]
    assert len(worker) == 1
    command = worker[0]
    assert command[1] == str(lp.audio().QWEN_TTS_WORKER)
    assert command[command.index("--speaker") + 1] == "Ryan" and command[command.index("--language") + 1] == "en"
    assert Path(command[command.index("--out-dir") + 1]).parent == out
    assert not any(c[0] == narration.SAY for c in run.calls)
    with pytest.raises(ContentError, match="English only"):
        Narration(run=fakes.FakeRun()).render(spec(engine="kokoro-mlx-local", voice="af_heart", language="de"),
                                              tmp_path / "job2")


def test_production_narration_uses_the_offline_runner():
    assert Narration().run is runner.run_command


def test_a_saved_narration_script_renders_through_the_api(data, mac):
    registry.use({"narration": Narration(run=fakes.FakeRun())})
    script = api.save_script("statistics", "narration", {"title": "Mean", "language": "en", "scenes": SCENES})
    job = api.request("statistics", script["script_id"], "narration")
    assert job["status"] == "completed", job
    assert set(job["outputs"]) == {"audio", "subtitles", "cues", "receipt"}
    assert all((data / "content" / rel).is_file() for rel in job["outputs"].values())
    german = api.save_script("german", "narration", {"language": "de", "scenes": SCENES})
    configure(data, narration={"voice_de": None})
    with pytest.raises(ContentError, match="narration.voice_de"):
        api.request("german", german["script_id"], "narration")


@pytest.mark.skipif(not REAL, reason="needs macOS /usr/bin/say and ffmpeg on PATH; this host has neither")
def test_real_say_and_ffmpeg_narration_on_a_mac(data, tmp_path):
    out = tmp_path / "real"
    Narration().render(spec(scenes=SCENES[:1]), out)
    assert lp.audio().inspect_wav(out / "narration.wav")["duration"] > 0.5



# ---------------------------------------------------------------- windows-sapi
ZIRA = "Microsoft Zira Desktop"
HOSTILE = "It's $(Remove-Item C:\\x) \"quoted\" `tick`; Write-Host pwned & echo done"


@pytest.fixture
def windows(monkeypatch):
    """A Windows host with PowerShell and System.Speech present and NO ffmpeg anywhere."""
    real_file, real_exists = narration._is_file, narration._exists
    monkeypatch.setattr(narration, "_platform", lambda: "win32")
    monkeypatch.setattr(narration, "_is_file",
                        lambda path: str(path) == str(narration.powershell_path()) or real_file(path))
    monkeypatch.setattr(narration, "_exists",
                        lambda path: str(path) == str(narration.speech_assembly_dir()) or real_exists(path))
    monkeypatch.setattr(config, "_which", lambda name: None)


class FakeSapi:
    """Stands in for runner.run_command for the two fixed SAPI scripts; records argv."""

    def __init__(self, voices=None):
        self.voices = {ZIRA: "en-US", "Microsoft David Desktop": "en-US"} if voices is None else voices
        self.calls, self.payloads = [], []

    def __call__(self, args, *, timeout, cwd=None):
        args = [str(a) for a in args]
        self.calls.append(args)
        assert isinstance(timeout, (int, float)) and 0 < timeout <= narration.SAPI_TIMEOUT
        assert args[:4] == [str(narration.powershell_path()), "-NoProfile", "-NonInteractive", "-Command"]
        assert len(args) == 5
        script = args[4]
        if script == narration.SAPI_VOICES_SCRIPT:
            stdout = "".join(f"{name}\t{culture}\n" for name, culture in self.voices.items())
            return subprocess.CompletedProcess(args, 0, stdout, "")
        prefix, _, rest = narration.SAPI_SPEAK_SCRIPT.partition("@PAYLOAD@")
        assert script.startswith(prefix) and script.endswith(rest)
        encoded = script[len(prefix):len(script) - len(rest)]
        assert re.fullmatch(r"[A-Za-z0-9+/=]+", encoded)
        payload = json.loads(base64.b64decode(encoded).decode("utf-8"))
        self.payloads.append(payload)
        assert set(payload) == {"text", "out", "voice", "rate"}
        if payload["voice"] not in self.voices:
            raise ContentError("powershell.exe failed (rc=1): voice not installed")
        assert Path(payload["text"]).is_file() and not Path(payload["out"]).exists()
        fakes.sine_wav(payload["out"], 0.8)  # SAPI writes 48 kHz mono 16-bit PCM directly
        return subprocess.CompletedProcess(args, 0, "", "")


def test_sapi_status_per_platform_is_a_pure_probe(data, windows, monkeypatch):
    def refuse(*_a, **_k):
        raise AssertionError("status() must not start a process")
    monkeypatch.setattr(subprocess, "run", refuse)
    monkeypatch.setattr(subprocess, "Popen", refuse)
    configure(data, narration={"engine": "sapi", "voice_en": ZIRA, "voice_de": None})
    row = Narration().status()
    assert row["state"] == "ready" and row["engine"] == "windows-sapi" and row["fix"] is None
    assert row["detail"] == (f"windows-sapi: English voice {ZIRA}, no German voice set. "
                             "Each job checks its voice against the installed list.")
    monkeypatch.setattr(narration, "_is_file", lambda path: False)
    row = Narration().status()
    assert row["state"] == "not-installed" and row["detail"] == f"{narration.powershell_path()} is missing."
    monkeypatch.setattr(narration, "_platform", lambda: "darwin")
    row = Narration().status()
    assert row["state"] == "unsupported-platform"
    assert row["detail"] == "Windows speech (SAPI) runs only on Windows; this host is darwin."
    monkeypatch.setattr(narration, "_platform", lambda: "linux")
    assert Narration().status()["detail"] == "Windows speech (SAPI) runs only on Windows; this host is linux."


def test_sapi_without_system_speech_is_not_installed(data, windows, monkeypatch):
    monkeypatch.setattr(narration, "_exists", lambda path: False)
    configure(data, narration={"engine": "windows-sapi", "voice_en": ZIRA})
    row = Narration().status()
    assert row["state"] == "not-installed" and "System.Speech" in row["detail"]
    assert row["fix"] == "Turn on .NET Framework 4.8 in Windows Features."


def test_sapi_unset_voice_points_at_the_windows_voice_list(data, windows):
    configure(data, narration={"engine": "windows-sapi", "voice_en": None})
    row = Narration().status()
    assert row["state"] == "not-configured" and row["fix"] == narration.SAPI_FIX
    assert "GetInstalledVoices" in row["fix"] and "say -v" not in row["fix"]


def test_sapi_route_command_shape_keeps_learner_text_out_of_argv_and_needs_no_ffmpeg(data, windows, tmp_path):
    scenes = [{"id": "intro", "narration": HOSTILE}, SCENES[1]]
    run = FakeSapi()
    out = tmp_path / "job"
    roles = Narration(run=run).render(spec(engine="windows-sapi", voice=ZIRA, rate=199, scenes=scenes), out)
    assert roles == {"audio": "narration.wav", "subtitles": "narration.srt", "cues": "cues.json"}
    assert run.calls[0][4] == narration.SAPI_VOICES_SCRIPT and len(run.calls) == 3
    for argv in run.calls:
        for text in (HOSTILE, SCENES[1]["narration"], "Remove-Item", "pwned"):
            assert all(text not in part for part in argv)
    assert [p["voice"] for p in run.payloads] == [ZIRA, ZIRA]
    assert [p["rate"] for p in run.payloads] == [2, 2]
    assert [Path(p["text"]).name for p in run.payloads] == ["scene-001.txt", "scene-002.txt"]
    assert [Path(p["out"]).name for p in run.payloads] == ["scene-001.speech.wav", "scene-002.speech.wav"]
    assert (out / "scene-001.txt").read_text(encoding="utf-8") == HOSTILE
    assert not any(Path(argv[0]).name.startswith("ffmpeg") for argv in run.calls)
    measured = lp.audio().inspect_wav(out / "narration.wav")
    cues = json.loads((out / "cues.json").read_text(encoding="utf-8"))
    pad = round(0.6 * narration.SAMPLE_RATE)
    assert [c["frames"] for c in cues["cues"]] == [round(0.8 * narration.SAMPLE_RATE) + pad] * 2
    assert cues["total_frames"] == measured["frames"] == sum(c["frames"] for c in cues["cues"])
    assert cues["engine"] == "windows-sapi"


def test_sapi_rate_mapping_is_exact():
    assert [narration.sapi_rate(w) for w in (80, 148, 165, 182, 199, 250)] == [-5, -1, 0, 1, 2, 5]


def test_sapi_voice_not_installed_for_the_language_is_refused(data, windows, tmp_path):
    with pytest.raises(ContentError, match="not an installed de voice") as caught:
        Narration(run=FakeSapi()).render(spec(engine="windows-sapi", voice=ZIRA, language="de"), tmp_path / "job")
    assert narration.SAPI_FIX in str(caught.value)


def test_sapi_refuses_to_overwrite_an_existing_clip(data, windows, tmp_path):
    out = tmp_path / "job"
    out.mkdir()
    (out / "scene-001.speech.wav").write_bytes(b"old")
    with pytest.raises(ContentError, match="scene-001.speech.wav already exists"):
        Narration(run=FakeSapi()).render(spec(engine="windows-sapi", voice=ZIRA), out)


def _real_sapi_voice():
    if os.name != "nt" or not narration.powershell_path().is_file():
        return None
    try:
        voices = Narration()._sapi_voices()
    except ContentError:
        return None
    return next((name for name, culture in sorted(voices.items()) if culture.startswith("en-")), None)


@pytest.mark.skipif(os.name != "nt", reason="needs Windows SAPI (System.Speech) through Windows PowerShell")
def test_real_sapi_narration_on_windows(data, tmp_path):
    voice = _real_sapi_voice()
    assert voice, "no enabled English SAPI voice is installed on this Windows host"
    out = tmp_path / "real-sapi"
    Narration().render(spec(engine="windows-sapi", voice=voice, scenes=SCENES[:1]), out)
    for name in ("scene-001.speech.wav", "narration.wav"):
        head = (out / name).read_bytes()[:12]
        assert head[:4] == b"RIFF" and head[8:12] == b"WAVE" and (out / name).stat().st_size > 44
    assert lp.audio().inspect_wav(out / "narration.wav")["duration"] > 0.5
