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

from content import api, config, fakes, lp, narration, registry, runner, scripts  # noqa: E402
from content.base import ContentError  # noqa: E402
from content.narration import Narration  # noqa: E402

LP_OUTPUT = ROOT / "learning-protocol" / "output"
SCENES = [{"id": "intro", "narration": "A limit describes where a function is heading."},
          {"id": "example", "narration": "As x approaches two, x squared approaches four."}]
HINTED = [{"id": "intro", "narration": SCENES[0]["narration"], "delivery": "calm", "pause": 0.9},
          {"id": "example", "narration": SCENES[1]["narration"]}]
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


class _RecordingRun(fakes.FakeRun):
    """FakeRun that notes, for every ffmpeg call, whether its target already existed on disk.

    A real ffmpeg handed ``-n`` and an existing file prints "already exists", exits 0 and leaves the
    old bytes in place (measured on this host), so a target still present when the encode starts is
    exactly the stale-output bug. Every target must be gone by the time ffmpeg is asked to write it.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.targets_present = []

    def _ffmpeg(self, args):
        target = Path(args[-1])
        if target.exists():
            self.targets_present.append(target.name)
        return super()._ffmpeg(args)


def test_macos_say_off_a_mac_is_unsupported_platform(data, monkeypatch):
    configure(data, narration={"engine": "macos-say", "voice_en": "Samantha", "voice_de": "Anna"})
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
    configure(data, narration={"engine": "macos-say", "voice_en": "Samantha", "voice_de": "Anna"})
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
    assert all("-y" in c and "-n" not in c for c in run.calls if c[0].endswith("ffmpeg"))
    assert (LP_OUTPUT.exists() and sorted(p.name for p in LP_OUTPUT.iterdir())) == before


def test_an_existing_output_is_replaced_not_returned_as_success(data, mac, tmp_path):
    """ffmpeg's `-n` refuses to overwrite an existing file and STILL exits 0 (measured: rc=0, the old
    bytes left in place). A stale narration.wav from an earlier attempt would therefore be measured
    and served as this render's audio. Each ffmpeg target is removed before the encode and ffmpeg is
    told `-y`, so the render can only report the bytes it just wrote."""
    run = _RecordingRun()
    out = tmp_path / "job"
    out.mkdir()
    stale_master = b"stale narration master from an earlier attempt"
    (out / "narration.wav").write_bytes(stale_master)
    stale_audio = b"stale compressed companion from an earlier attempt"
    (out / "narration.m4a").write_bytes(stale_audio)
    roles = Narration(run=run).render(spec(), out)
    assert roles["audio"] == "narration.m4a"
    assert run.targets_present == [], \
        f"an ffmpeg target still existed when the encode started: {run.targets_present}"
    assert (out / "narration.wav").read_bytes() != stale_master
    assert (out / "narration.m4a").read_bytes() != stale_audio
    assert all("-y" in c and "-n" not in c for c in run.calls if c[0].endswith("ffmpeg"))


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


# ------------------------------------------------- per-scene delivery hints (pause, preset)

def test_a_script_without_hints_is_stored_exactly_as_before(data):
    """Backward compatibility: no hints means the same cleaned payload, and so the same sha256."""
    script = api.save_script("statistics", "narration", {"title": "Mean", "language": "en", "scenes": SCENES})
    stored = scripts.load("statistics", script["script_id"])
    assert stored["payload"] == {"title": "Mean", "language": "en",
                                 "scenes": [{"id": "intro", "narration": SCENES[0]["narration"]},
                                            {"id": "example", "narration": SCENES[1]["narration"]}]}
    again = api.save_script("statistics", "narration", {"title": "Mean", "language": "en", "scenes": SCENES})
    assert again["sha256"] == script["sha256"]


def test_scene_hints_are_kept_and_the_sha256_stays_deterministic(data):
    payload = {"title": "Mean", "language": "en", "scenes": HINTED}
    first = api.save_script("statistics", "narration", payload)
    second = api.save_script("statistics", "narration", payload)
    assert first["sha256"] == second["sha256"]
    scenes = scripts.load("statistics", first["script_id"])["payload"]["scenes"]
    assert scenes == [{"id": "intro", "narration": SCENES[0]["narration"], "pause": 0.9, "delivery": "calm"},
                      {"id": "example", "narration": SCENES[1]["narration"]}]


@pytest.mark.parametrize("scene", [
    {"id": "a", "narration": "x", "pause": 4},
    {"id": "a", "narration": "x", "pause": -0.5},
    {"id": "a", "narration": "x", "pause": "1"},
    {"id": "a", "narration": "x", "pause": True},
    {"id": "a", "narration": "x", "delivery": "shouty"},
    {"id": "a", "narration": "x", "delivery": None},
    {"id": "a", "narration": "x", "mood": "calm"},
])
def test_a_bad_scene_hint_is_refused_with_a_labelled_error(data, scene):
    with pytest.raises(ContentError) as caught:
        api.save_script("statistics", "narration", {"language": "en", "scenes": [scene]})
    assert type(caught.value) is ContentError   # never a bare ValueError escaping the validator
    assert any(word in str(caught.value).lower() for word in ("pause", "delivery", "scene"))


@pytest.mark.parametrize("turn", [
    {"speaker": "A", "text": "x", "pause": 4},
    {"speaker": "A", "text": "x", "pause": "0.5"},
    {"speaker": "A", "text": "x", "delivery": "calm"},
])
def test_a_bad_turn_hint_is_refused_with_a_labelled_error(data, turn):
    with pytest.raises(ContentError) as caught:
        api.save_script("statistics", "podcast", {"title": "t", "language": "en", "turns": [turn, turn]})
    assert type(caught.value) is ContentError
    assert any(word in str(caught.value).lower() for word in ("pause", "turn"))


def test_a_saved_hinted_script_pads_each_scene_by_its_own_pause(data, mac):
    """End to end: the hint is frozen in the spec, the pause reaches the padding, and the
    macOS voice ignores the preset while saying so."""
    configure(data, narration={"engine": "macos-say", "voice_en": "Samantha", "voice_de": "Anna"})
    registry.use({"narration": Narration(run=fakes.FakeRun())})
    script = api.save_script("statistics", "narration", {"title": "Mean", "language": "en", "scenes": HINTED})
    job = api.request("statistics", script["script_id"], "narration")
    assert job["status"] == "completed", job
    folder = data / "content" / "statistics" / job["job_id"]
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    assert spec["scenes"][0] == {"id": "intro", "narration": SCENES[0]["narration"],
                                 "delivery": "calm", "pause": 0.9}
    assert spec["scenes"][1] == {"id": "example", "narration": SCENES[1]["narration"]}
    cues = json.loads((folder / "cues.json").read_text(encoding="utf-8"))
    speech = round(0.8 * narration.SAMPLE_RATE)
    assert [c["frames"] for c in cues["cues"]] == [speech + round(0.9 * narration.SAMPLE_RATE),
                                                   speech + round(0.6 * narration.SAMPLE_RATE)]
    assert cues["total_frames"] == sum(c["frames"] for c in cues["cues"])
    assert cues["delivery_ignored"] == ["calm"]   # an OS voice has no knob to apply it to


def test_a_podcast_turn_pause_reaches_the_same_path(data, mac):
    configure(data, narration={"engine": "macos-say", "voice_en": "Samantha", "voice_de": "Anna"},
              podcast={"voice_a": "Samantha", "voice_b": "Daniel"})
    registry.use({"narration": Narration(run=fakes.FakeRun())})
    script = api.save_script("statistics", "podcast", {
        "title": "Mean", "language": "en", "names": {"A": "Mia", "B": "Leo"},
        "turns": [{"speaker": "A", "text": "The mean adds the values.", "pause": 1.5},
                  {"speaker": "B", "text": "Then divides by how many there are."}]})
    job = api.request("statistics", script["script_id"], "podcast")
    assert job["status"] == "completed", job
    manifest = json.loads((data / "content" / "statistics" / job["job_id"] / "podcast.json")
                          .read_text(encoding="utf-8"))
    assert [c["speaker"] for c in manifest["cues"]] == ["A", "B"]
    speech = round(0.8 * narration.SAMPLE_RATE)
    assert [c["frames"] for c in manifest["cues"]] == [speech + round(1.5 * narration.SAMPLE_RATE),
                                                       speech + round(0.6 * narration.SAMPLE_RATE)]


def test_each_line_is_padded_by_its_own_pause(data, mac, tmp_path):
    lines = [{"id": "a", "text": "One.", "voice": "Samantha", "pause": 0.2},
             {"id": "b", "text": "Two.", "voice": "Samantha"},
             {"id": "c", "text": "Three.", "voice": "Samantha", "pause": 3}]
    result = Narration(run=fakes.FakeRun()).speak(lines, "en", tmp_path / "job",
                                                  engine="macos-say", tail_silence=0.6)
    speech = round(0.8 * narration.SAMPLE_RATE)
    assert [c["frames"] for c in result["cues"]] == [speech + round(0.2 * narration.SAMPLE_RATE),
                                                    speech + round(0.6 * narration.SAMPLE_RATE),
                                                    speech + round(3 * narration.SAMPLE_RATE)]
    assert result["total_frames"] == sum(c["frames"] for c in result["cues"])


class FakeChatterbox(fakes.FakeRun):
    """FakeRun plus the Chatterbox worker, whose script name matches neither of its cases."""

    def __call__(self, args, *, timeout, cwd=None):
        args = [str(a) for a in args]
        if any(a.endswith("learning_media_chatterbox_worker.py") for a in args[:3]):
            self.calls.append(args)
            folder = Path(args[args.index("--out-dir") + 1])
            scenes = json.loads(Path(args[args.index("--scenes") + 1]).read_text(encoding="utf-8"))
            assert not folder.exists()
            folder.mkdir(parents=True)
            for index, _scene in enumerate(scenes, 1):
                fakes.sine_wav(folder / f"scene-{index:03d}.wav", self.tone, rate=24000)
            return subprocess.CompletedProcess(args, 0, json.dumps({"engine": "chatterbox-mlx-local"}) + "\n", "")
        return super().__call__(args, timeout=timeout, cwd=cwd)

    def workers(self):
        return [c for c in self.calls if any(a.endswith("learning_media_chatterbox_worker.py") for a in c)]


def _knobs(command):
    """[exaggeration, cfg_weight, temperature, speed] as the worker received them."""
    return [command[command.index("--exaggeration") + 1], command[command.index("--cfg-weight") + 1],
            command[command.index("--temperature") + 1], command[command.index("--speed") + 1]]


def _preset_knobs(name):
    values = config.DELIVERY_PRESETS[name]
    return [str(values["exaggeration"]), str(values["cfg_weight"]), str(values["temperature"]),
            str(values["speed"])]


def test_a_saved_script_drives_the_chatterbox_knobs_per_group(data, monkeypatch, tmp_path):
    """End to end on the engine that carries the three delivery knobs: a saved script's
    presets reach the worker, with one run per (voice, delivery) group."""
    monkeypatch.setattr(narration, "_platform", lambda: "darwin")
    monkeypatch.setattr(narration, "_exists", lambda path: True)
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    voices = data / "content" / "voices"
    voices.mkdir(parents=True)
    fakes.sine_wav(voices / "en-house.wav", 0.1)
    configure(data, narration={"engine": "chatterbox", "voice_en": "house"})
    run = FakeChatterbox()
    registry.use({"narration": Narration(run=run)})
    script = api.save_script("statistics", "narration", {
        "title": "Mean", "language": "en",
        "scenes": [{"id": "a", "narration": "One.", "delivery": "warm"},
                   {"id": "b", "narration": "Two.", "delivery": "lively", "pause": 1.2},
                   {"id": "c", "narration": "Three."}]})
    job = api.request("statistics", script["script_id"], "narration")
    assert job["status"] == "completed", job
    assert [_knobs(command) for command in run.workers()] == [_preset_knobs("warm"), _preset_knobs("lively"),
                                                              ["0.5", "0.5", "0.8", "1.0"]]
    cues = json.loads((data / "content" / "statistics" / job["job_id"] / "cues.json")
                      .read_text(encoding="utf-8"))
    speech = round(0.8 * narration.SAMPLE_RATE)
    assert [c["frames"] for c in cues["cues"]] == [speech + round(0.6 * narration.SAMPLE_RATE),
                                                  speech + round(1.2 * narration.SAMPLE_RATE),
                                                  speech + round(0.6 * narration.SAMPLE_RATE)]
    assert "delivery_ignored" not in cues      # Chatterbox applies the preset, so nothing is dropped


def test_each_delivery_group_runs_with_its_own_knobs(data, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    voices = data / "content" / "voices"
    voices.mkdir(parents=True)
    fakes.sine_wav(voices / "en-house.wav", 0.1)
    run = FakeChatterbox()
    lines = [{"id": "a", "text": "One.", "voice": "house", "delivery": "calm"},
             {"id": "b", "text": "Two.", "voice": "house", "delivery": "lively"},
             {"id": "c", "text": "Three.", "voice": "house"}]
    Narration(run=run).speak(lines, "en", tmp_path / "job", engine="chatterbox-mlx-local")
    jobs = run.workers()
    assert len(jobs) == 3          # one worker run per (voice, delivery) group, first-seen order
    assert [_knobs(command) for command in jobs] == [_preset_knobs("calm"), _preset_knobs("lively"),
                                                     ["0.5", "0.5", "0.8", "1.0"]]


def test_two_lines_sharing_a_delivery_share_one_worker_run(data, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    voices = data / "content" / "voices"
    voices.mkdir(parents=True)
    fakes.sine_wav(voices / "en-house.wav", 0.1)
    run = FakeChatterbox()
    lines = [{"id": "a", "text": "One.", "voice": "house", "delivery": "warm"},
             {"id": "b", "text": "Two.", "voice": "house", "delivery": "warm"}]
    Narration(run=run).speak(lines, "en", tmp_path / "job", engine="chatterbox-mlx-local")
    assert len(run.workers()) == 1
    request = Path(run.workers()[0][run.workers()[0].index("--scenes") + 1])
    assert len(json.loads(request.read_text(encoding="utf-8"))) == 2


def test_an_os_voice_ignores_a_delivery_and_records_the_drop(data, mac, tmp_path):
    """macos-say has no delivery knob at all: the preset is dropped and recorded, never refused."""
    run = fakes.FakeRun()
    lines = [{"id": "a", "text": "One.", "voice": "Samantha", "delivery": "lively"}]
    result = Narration(run=run).speak(lines, "en", tmp_path / "job", engine="macos-say")
    assert result["delivery_ignored"] == ["lively"]
    says = [c for c in run.calls if c[0] == narration.SAY and "-o" in c]
    assert len(says) == 1 and not any("exaggeration" in part for part in says[0])


def test_qwen3_reads_a_preset_as_a_style_sentence_not_as_knobs(data, monkeypatch, tmp_path):
    """Qwen3-TTS takes direction as words: the preset's own sentence reaches --instruct, and
    none of the numeric Chatterbox knobs is passed to a worker that would refuse them."""
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    monkeypatch.setenv("LEARNING_QWEN_TTS_PYTHON", "/opt/qwen/bin/python")
    monkeypatch.setenv("LEARNING_QWEN_TTS_MODEL", "/opt/qwen/model")
    run = fakes.FakeRun()
    lines = [{"id": "a", "text": "One.", "voice": "Ryan", "delivery": "warm"}]
    result = Narration(run=run).speak(lines, "en", tmp_path / "job", engine="qwen3-tts-local")
    assert "delivery_ignored" not in result            # the preset was applied, in its own words
    rows, calls = _requested_rows(run, "learning_media_qwen_tts_worker.py")
    assert len(calls) == 1
    # The direction travels in the request file, one entry per scene, and never as worker knobs.
    assert rows == [{"id": "a", "narration": "One.", "instruct": config.DELIVERY_PRESETS["warm"]["instruct"]}]
    assert not any(part.startswith(("--exaggeration", "--speed", "--instruct")) for part in calls[0])


def test_a_line_without_a_preset_keeps_the_job_style_direction(data, monkeypatch, tmp_path):
    """No preset names a style, so the configured direction is what the worker is told."""
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    monkeypatch.setenv("LEARNING_QWEN_TTS_PYTHON", "/opt/qwen/bin/python")
    monkeypatch.setenv("LEARNING_QWEN_TTS_MODEL", "/opt/qwen/model")
    configure(data, narration={"engine": "qwen3-tts", "voice_en": "Serena",
                               "instruct": "Speak as a calm documentary narrator."})
    run = fakes.FakeRun()
    lines = [{"id": "a", "text": "One.", "voice": "Serena"}]
    result = Narration(run=run).speak(lines, "en", tmp_path / "job", engine="qwen3-tts-local")
    assert "delivery_ignored" not in result
    rows, _ = _requested_rows(run, "learning_media_qwen_tts_worker.py")
    assert rows[0]["instruct"] == "Speak as a calm documentary narrator."


def test_an_empty_style_direction_leaves_the_worker_its_own_default(data, monkeypatch, tmp_path):
    """An empty direction is left off the command line rather than sent as an empty string."""
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    monkeypatch.setenv("LEARNING_QWEN_TTS_PYTHON", "/opt/qwen/bin/python")
    monkeypatch.setenv("LEARNING_QWEN_TTS_MODEL", "/opt/qwen/model")
    configure(data, narration={"engine": "qwen3-tts", "voice_en": "Serena", "instruct": ""})
    run = fakes.FakeRun()
    lines = [{"id": "a", "text": "One.", "voice": "Serena"}]
    Narration(run=run).speak(lines, "en", tmp_path / "job", engine="qwen3-tts-local")
    rows, calls = _requested_rows(run, "learning_media_qwen_tts_worker.py")
    assert "instruct" not in rows[0] and len(calls) == 1


def _requested_rows(run, suffix):
    """The scene rows the last worker of this kind was handed, read back from its request file."""
    calls = [c for c in run.calls if any(str(a).endswith(suffix) for a in c)]
    assert calls, f"no {suffix} call"
    row = calls[-1]
    return json.loads(Path(row[row.index("--scenes") + 1]).read_text(encoding="utf-8")), calls


def test_an_unknown_delivery_is_refused_for_every_engine(data, mac, tmp_path):
    lines = [{"id": "a", "text": "One.", "voice": "Samantha", "delivery": "shouty"}]
    with pytest.raises(ContentError, match="Line 1 delivery must be one of"):
        Narration(run=fakes.FakeRun()).speak(lines, "en", tmp_path / "job", engine="macos-say")
    with pytest.raises(ContentError, match="Line 1 delivery must be one of"):
        Narration(run=fakes.FakeRun()).speak(lines, "en", tmp_path / "job2", engine="qwen3-tts-local")


@pytest.mark.parametrize("pause", [4, -0.5, "1", True, float("inf")])
def test_a_bad_line_pause_is_refused_by_speak(data, mac, tmp_path, pause):
    lines = [{"id": "a", "text": "One.", "voice": "Samantha", "pause": pause}]
    with pytest.raises(ContentError, match="Line 1 pause must be 0-3 seconds"):
        Narration(run=fakes.FakeRun()).speak(lines, "en", tmp_path / "job", engine="macos-say")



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


# --------------------------------------------------------------------- Higgs Audio v2 3B


class FakeHiggs(fakes.FakeRun):
    """FakeRun plus the Higgs worker, whose script name matches neither of FakeRun's cases."""

    def __call__(self, args, *, timeout, cwd=None):
        args = [str(a) for a in args]
        if any(a.endswith("learning_media_higgs_worker.py") for a in args[:3]):
            self.calls.append(args)
            folder = Path(args[args.index("--out-dir") + 1])
            scenes = json.loads(Path(args[args.index("--scenes") + 1]).read_text(encoding="utf-8"))
            folder.mkdir(parents=True)
            for index, _scene in enumerate(scenes, 1):
                fakes.sine_wav(folder / f"scene-{index:03d}.wav", self.tone, rate=24000)
            return subprocess.CompletedProcess(args, 0, json.dumps({"engine": "higgs-mlx-local"}) + "\n", "")
        return super().__call__(args, timeout=timeout, cwd=cwd)

    def workers(self):
        return [c for c in self.calls if any(a.endswith("learning_media_higgs_worker.py") for a in c)]


def test_the_higgs_probe_needs_the_codec_as_well_as_the_checkpoint(data, monkeypatch):
    """The checkpoint and its codec are two downloads: a present model with an absent codec is
    reported as not installed rather than left to fail inside the worker."""
    monkeypatch.setattr(narration, "_platform", lambda: "darwin")
    monkeypatch.setattr(narration, "_exists", lambda path: "audio_tokenizer" not in str(path))
    state, detail, fix, model_id = narration.engine_probe("higgs-mlx-local")
    assert state == "not-installed" and "audio_tokenizer" in detail
    assert "LEARNING_HIGGS_CODEC" in fix and model_id == lp.audio().HIGGS_MODEL_ID


def test_a_higgs_voice_is_a_reference_clip_name(data):
    assert narration.voice_problem("higgs-mlx-local", "house-female") is None
    assert "Higgs voice name" in narration.voice_problem("higgs-mlx-local", "af_heart")
    assert narration.voice_problem("higgs-mlx-local", "") == "no voice is set"


def test_the_higgs_worker_is_handed_its_codec_and_the_preset_temperature(data, monkeypatch, tmp_path):
    """Higgs reads the sampling temperature, and its codec must be passed explicitly because the
    port would otherwise resolve it over the network, which the offline host forbids."""
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    voices = data / "content" / "voices"
    voices.mkdir(parents=True)
    fakes.sine_wav(voices / "en-house-female.wav", 0.1)
    monkeypatch.setenv("LEARNING_HIGGS_CODEC", "/opt/higgs/codec")
    run = FakeHiggs()
    lines = [{"id": "a", "text": "One.", "voice": "house-female", "delivery": "lively"},
             {"id": "b", "text": "Two.", "voice": "house-female"}]
    result = Narration(run=run).speak(lines, "en", tmp_path / "job", engine="higgs-mlx-local")
    jobs = run.workers()
    assert len(jobs) == 2                      # one run per group: the preset, then the job knobs
    first, second = jobs
    assert first[first.index("--reference") + 1].endswith("en-house-female.wav")
    assert first[first.index("--codec") + 1] == "/opt/higgs/codec"
    assert first[first.index("--language") + 1] == "en"
    assert first[first.index("--temperature") + 1] == str(config.DELIVERY_PRESETS["lively"]["temperature"])
    assert second[second.index("--temperature") + 1] == str(config.DEFAULTS["narration"]["temperature"])
    assert "delivery_ignored" not in result    # temperature is a knob Higgs reads


def test_a_scene_the_worker_had_to_cut_or_scale_down_is_reported_with_the_cues(data, monkeypatch, tmp_path):
    """Higgs stops at its own generation cap and says so; that belongs in the job's cues, not
    only in the worker's log, otherwise a shortened scene would pass silently."""
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    voices = data / "content" / "voices"
    voices.mkdir(parents=True)
    fakes.sine_wav(voices / "en-house.wav", 0.1)

    class CuttingHiggs(FakeHiggs):
        def __call__(self, args, *, timeout, cwd=None):
            result = super().__call__(args, timeout=timeout, cwd=cwd)
            if any(str(a).endswith("learning_media_higgs_worker.py") for a in args[:3]):
                self.calls[-1] = list(self.calls[-1])
                result.stdout = json.dumps({"engine": "higgs-mlx-local", "scenes": [
                    {"id": "a", "truncated": True, "limiter_applied": True}]}) + "\n"
            return result

    lines = [{"id": "a", "text": "One.", "voice": "house", "pause": 0.5}]
    result = Narration(run=CuttingHiggs()).speak(lines, "en", tmp_path / "job", engine="higgs-mlx-local")
    assert result["truncated"] == ["a"] and result["clipped"] == ["a"]


def test_a_quiet_worker_summary_adds_no_flags(data, monkeypatch, tmp_path):
    """The flags are absent, not empty, when no worker reported anything: an older engine's
    summary (a scene count rather than a scene list) must not invent one."""
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    voices = data / "content" / "voices"
    voices.mkdir(parents=True)
    fakes.sine_wav(voices / "en-house.wav", 0.1)
    lines = [{"id": "a", "text": "One.", "voice": "house"}]
    result = Narration(run=FakeHiggs()).speak(lines, "en", tmp_path / "job", engine="higgs-mlx-local")
    assert "truncated" not in result and "clipped" not in result


# --------------------------------------------------------------------- VoxCPM2


class FakeVoxCPM(fakes.FakeRun):
    """FakeRun plus the VoxCPM2 worker, whose script name matches neither of FakeRun's cases."""

    def __call__(self, args, *, timeout, cwd=None):
        args = [str(a) for a in args]
        if any(a.endswith("learning_media_voxcpm_worker.py") for a in args[:3]):
            self.calls.append(args)
            folder = Path(args[args.index("--out-dir") + 1])
            scenes = json.loads(Path(args[args.index("--scenes") + 1]).read_text(encoding="utf-8"))
            folder.mkdir(parents=True)
            for index, _scene in enumerate(scenes, 1):
                fakes.sine_wav(folder / f"scene-{index:03d}.wav", self.tone, rate=48000)
            return subprocess.CompletedProcess(args, 0, json.dumps({"engine": "voxcpm2-mlx-local"}) + "\n", "")
        return super().__call__(args, timeout=timeout, cwd=cwd)

    def workers(self):
        return [c for c in self.calls if any(a.endswith("learning_media_voxcpm_worker.py") for a in c)]


def test_the_voxcpm_probe_checks_the_runtime_checkpoint_and_worker(data, monkeypatch):
    monkeypatch.setattr(narration, "_platform", lambda: "darwin")
    monkeypatch.setattr(narration, "_exists", lambda path: "VoxCPM2" not in str(path))
    state, detail, fix, model_id = narration.engine_probe("voxcpm2-mlx-local")
    assert state == "not-installed" and "VoxCPM2" in detail
    assert "LEARNING_VOXCPM_PYTHON" in fix and model_id == lp.audio().VOXCPM_MODEL_ID


def test_a_voxcpm_voice_is_a_reference_clip_name(data):
    assert narration.voice_problem("voxcpm2-mlx-local", "house-female") is None
    assert "VoxCPM2 voice name" in narration.voice_problem("voxcpm2-mlx-local", "af_heart")


def test_voxcpm_gets_the_clip_and_the_written_direction_per_group(data, monkeypatch, tmp_path):
    """VoxCPM2 is the engine that takes both: the resolved clip as the voice, and the preset's
    own sentence (or the job's direction) as how that voice should sound."""
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    voices = data / "content" / "voices"
    voices.mkdir(parents=True)
    fakes.sine_wav(voices / "en-house-female.wav", 0.1)
    run = FakeVoxCPM()
    lines = [{"id": "a", "text": "One.", "voice": "house-female", "delivery": "calm"},
             {"id": "b", "text": "Two.", "voice": "house-female"}]
    result = Narration(run=run).speak(lines, "en", tmp_path / "job", engine="voxcpm2-mlx-local")
    rows, calls = _requested_rows(run, "learning_media_voxcpm_worker.py")
    assert len(calls) == 1                     # one call for the voice, not one per delivery
    assert calls[0][calls[0].index("--reference") + 1].endswith("en-house-female.wav")
    assert rows[0]["instruct"] == config.DELIVERY_PRESETS["calm"]["instruct"]
    assert rows[1]["instruct"] == config.DEFAULTS["narration"]["instruct"]
    assert "delivery_ignored" not in result


def test_a_voxcpm_line_with_no_direction_sends_no_instruct(data, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    voices = data / "content" / "voices"
    voices.mkdir(parents=True)
    fakes.sine_wav(voices / "en-house-female.wav", 0.1)
    configure(data, narration={"engine": "voxcpm2", "voice_en": "house-female", "instruct": ""})
    run = FakeVoxCPM()
    lines = [{"id": "a", "text": "One.", "voice": "house-female"}]
    Narration(run=run).speak(lines, "en", tmp_path / "job", engine="voxcpm2-mlx-local")
    rows, _ = _requested_rows(run, "learning_media_voxcpm_worker.py")
    assert "instruct" not in rows[0]


def test_one_lesson_with_three_presets_costs_one_qwen3_load(data, monkeypatch, tmp_path):
    """The reason direction travels per scene: three deliveries used to mean three worker calls, and
    each call pays the model load again. One call per voice keeps the presets and drops the cost."""
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    monkeypatch.setenv("LEARNING_QWEN_TTS_PYTHON", "/opt/qwen/bin/python")
    monkeypatch.setenv("LEARNING_QWEN_TTS_MODEL", "/opt/qwen/model")
    run = fakes.FakeRun()
    lines = [{"id": "a", "text": "One.", "voice": "Serena", "delivery": "calm"},
             {"id": "b", "text": "Two.", "voice": "Serena", "delivery": "warm"},
             {"id": "c", "text": "Three.", "voice": "Serena", "delivery": "lively"},
             {"id": "d", "text": "Four.", "voice": "Ryan", "delivery": "lively"}]
    Narration(run=run).speak(lines, "en", tmp_path / "job", engine="qwen3-tts-local")
    _, calls = _requested_rows(run, "learning_media_qwen_tts_worker.py")
    assert len(calls) == 2                     # one per voice, not one per (voice, delivery) pair
    rows, _ = _requested_rows(run, "learning_media_qwen_tts_worker.py")
    seen = {}
    for call in calls:
        for row in json.loads(Path(call[call.index("--scenes") + 1]).read_text(encoding="utf-8")):
            seen[row["id"]] = row.get("instruct")
    assert seen == {"a": config.DELIVERY_PRESETS["calm"]["instruct"],
                    "b": config.DELIVERY_PRESETS["warm"]["instruct"],
                    "c": config.DELIVERY_PRESETS["lively"]["instruct"],
                    "d": config.DELIVERY_PRESETS["lively"]["instruct"]}
    folders = [str(Path(c[c.index("--out-dir") + 1])) for c in calls]
    assert len(set(folders)) == 2 and len(rows) >= 1
