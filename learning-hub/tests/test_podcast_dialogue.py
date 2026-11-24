"""The Dia engine: a two-host dialogue rendered in ONE pass, not one clip per turn.

Offline. The Dia worker is faked (it writes one WAV and one summary line), so these tests are about
the app's own behaviour: one worker call for the whole exchange, tags in the request and never in what
a learner reads, no voice pair demanded, and an honest refusal everywhere Dia is the wrong tool.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from content import api, config, fakes, lp, narration, podcast, registry, runner, scripts  # noqa: E402
from content.base import ContentError  # noqa: E402
from content.narration import Narration  # noqa: E402

COURSE = "computer-vision"
TURNS = [{"speaker": "A", "text": "Convince me a kernel is more than a formula.", "pause": 0.3},
         {"speaker": "B", "text": "Picture one small lamp sliding over a photograph."},
         {"speaker": "A", "text": "And the numbers in the lamp?"},
         {"speaker": "B", "text": "They decide the question: bright minus left neighbour reports change."}]
SCRIPT = {"title": "Two hosts on the kernel", "language": "en", "concept": "kernel",
          "names": {"A": "Mara", "B": "Tomas"}, "turns": TURNS}


@pytest.fixture
def data(tmp_path, monkeypatch):
    root = tmp_path / "data"
    monkeypatch.setattr(config, "app_data", lambda: root)
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    (root / "content").mkdir(parents=True, exist_ok=True)
    (root / "content" / "config.json").write_text(json.dumps({"narration": {"engine": "dia"}}), encoding="utf-8")
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    return root


class FakeDia(fakes.FakeRun):
    """FakeRun plus the Dia worker, whose script name it has no fake for."""

    def __call__(self, args, *, timeout, cwd=None):
        args = [str(a) for a in args]
        if any(a.endswith("learning_media_dia_worker.py") for a in args[:3]):
            self.calls.append(args)
            folder = Path(args[args.index("--out-dir") + 1])
            folder.mkdir(parents=True, exist_ok=True)
            fakes.sine_wav(folder / "scene-001.wav", self.tone, rate=44100)
            return subprocess.CompletedProcess(
                args, 0, json.dumps({"engine": "dia-mlx-local", "sample_rate": 44100,
                                     "load_seconds": 0.1, "generate_seconds": 1.0}) + "\n", "")
        return super().__call__(args, timeout=timeout, cwd=cwd)

    def workers(self):
        return [c for c in self.calls if any(a.endswith("learning_media_dia_worker.py") for a in c)]


def ready_dia(monkeypatch):
    """The probe Dia's readiness depends on: paths only, and patched so no checkpoint is needed."""
    monkeypatch.setattr(podcast, "engine_probe",
                        lambda engine: ("ready", f"{engine} runtime and dialogue checkpoint present",
                                        None, lp.audio().DIA_MODEL_ID))


def spec_for(language="en"):
    """The stored script record (payload and all) and the frozen spec a request would build from it."""
    row = scripts.save(COURSE, "podcast", {**SCRIPT, "language": language})
    record = scripts.load(COURSE, row["script_id"])
    return record, api.build_spec(COURSE, "podcast", record, config.load())


def test_the_whole_exchange_is_one_worker_call_with_the_tags_in_the_request(data, monkeypatch, tmp_path):
    monkeypatch.setattr(lp.audio(), "dia_python", lambda: sys.executable)
    monkeypatch.setattr(lp.audio(), "dia_model", lambda: str(tmp_path))
    record, spec = spec_for()
    assert spec["voices"] is None, "Dia takes its speakers from the tags, so no voice pair is frozen"
    run = FakeDia()
    out = tmp_path / "job"
    # The dialogue path calls the engine runner for the worker and the content runner for ffmpeg:
    # both are the same fake here, so every command it should have run is recorded.
    monkeypatch.setattr(lp.audio(), "run", run)
    monkeypatch.setattr(runner, "run_command", run)
    registry.use({"narration": Narration(run=run), "podcast": podcast.Podcast()})
    result = registry.get("podcast").render(spec, out)
    assert result == {"audio": "podcast.m4a", "subtitles": "podcast.srt", "transcript": "transcript.md",
                      "cues": "podcast.json"}
    calls = run.workers()
    assert len(calls) == 1, "one generation renders the whole dialogue"
    request = json.loads(Path(calls[0][calls[0].index("--scenes") + 1]).read_text(encoding="utf-8"))
    assert len(request) == 1 and request[0]["id"] == "dialogue"
    assert request[0]["narration"].count("[S1]") == 2 and request[0]["narration"].count("[S2]") == 2
    assert "[S1] Convince me a kernel" in request[0]["narration"]
    manifest = json.loads((out / "podcast.json").read_text(encoding="utf-8"))
    assert manifest["one_pass_dialogue"] is True and len(manifest["cues"]) == 1
    assert manifest["voices"] is None and "not measured" in manifest["turn_times"]
    # What a learner reads never carries a tag: the tags are direction, not words.
    assert "[S1]" not in manifest["cues"][0]["text"]
    subtitles = (out / "podcast.srt").read_text(encoding="utf-8")
    assert "[S1]" not in subtitles and "[S2]" not in subtitles
    assert "Mara:" in (out / "transcript.md").read_text(encoding="utf-8")


def test_a_dialogue_podcast_is_ready_without_any_voice_pair(data, monkeypatch):
    ready_dia(monkeypatch)
    registry.use({"narration": fakes.FakeStatus("narration", "not-configured", engine="dia-mlx-local")})
    row = podcast.Podcast().status()
    assert row["state"] == "ready" and "no voice pair is needed" in row["detail"]
    assert row["engine"] == "dia-mlx-local"


def test_dia_probes_its_own_paths_and_never_a_voice(data, monkeypatch):
    probe_state = narration.engine_probe("dia-mlx-local")[0]
    assert probe_state in ("ready", "not-installed")
    assert "no voice setting" in narration.voice_problem("dia-mlx-local", "Serena")
    configure = {"narration": {"engine": "dia"}}
    (data / "content" / "config.json").write_text(json.dumps(configure), encoding="utf-8")
    row = Narration().status()
    if probe_state == "ready":
        assert row["state"] == "not-configured" and "make a podcast with it" in row["detail"]
    else:
        assert row["state"] == "not-installed"


def test_a_single_voice_narration_with_dia_says_where_it_belongs(data, tmp_path):
    lines = [{"id": "a", "text": "One.", "voice": "Serena"}]
    with pytest.raises(ContentError, match="two-host dialogue in one pass"):
        Narration(run=FakeDia()).speak(lines, "en", tmp_path / "job", engine="dia-mlx-local")


def test_dia_refuses_a_language_it_cannot_speak(data, monkeypatch, tmp_path):
    monkeypatch.setattr(lp.audio(), "dia_python", lambda: sys.executable)
    monkeypatch.setattr(lp.audio(), "dia_model", lambda: str(tmp_path))
    with pytest.raises(ContentError, match="English only"):
        spec_for("de")


def test_the_one_pass_route_says_that_turn_presets_are_not_applied(data, monkeypatch, tmp_path):
    """Dia renders the whole exchange in one pass, so a turn's own `delivery` and `pause` never reach
    it. Dropping them silently is the one thing the app does not do, so the manifest says so -- the
    way it already says that turn times are not measured."""
    monkeypatch.setattr(lp.audio(), "dia_python", lambda: sys.executable)
    monkeypatch.setattr(lp.audio(), "dia_model", lambda: str(tmp_path))
    _record, spec = spec_for()
    spec["turns"] = [{"speaker": "A", "text": "What is an edge?", "delivery": "calm", "pause": 0.8},
                     {"speaker": "B", "text": "Where brightness changes quickly.", "delivery": "lively"}]
    run = FakeDia()
    monkeypatch.setattr(lp.audio(), "run", run)
    monkeypatch.setattr(runner, "run_command", run)
    registry.use({"narration": Narration(run=run), "podcast": podcast.Podcast()})
    out = tmp_path / "job"
    registry.get("podcast").render(spec, out)
    manifest = json.loads((out / "podcast.json").read_text(encoding="utf-8"))
    assert "not applied" in manifest["turn_delivery"], manifest["turn_delivery"]
    assert "one pass" in manifest["turn_delivery"]
