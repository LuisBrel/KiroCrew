"""The caption check: what the audio actually says, and word-timed subtitles from it.

Offline. The recogniser is a fake that writes a transcript file, so every rule here is about the
app's own behaviour: the per-scene comparison, the subtitle grouping, the refusals, and the two files
a check leaves in the job. The real recogniser is exercised on this Mac by hand, not here.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import content_routes  # noqa: E402
from content import captions, config, fakes, jobs, registry, runner, scripts  # noqa: E402
from content.base import ContentError  # noqa: E402

COURSE = "statistics"
SCENES = [{"id": "s1", "narration": "A convolution is one small lamp moved over a photograph."},
          {"id": "s2", "narration": "The lamp reads the pixels underneath it."}]


@pytest.fixture
def data(tmp_path, monkeypatch):
    root = tmp_path / "data"
    monkeypatch.setattr(config, "app_data", lambda: root)
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    (root / "content").mkdir(parents=True, exist_ok=True)
    (root / "content" / "config.json").write_text(json.dumps({
        "narration": {"engine": "macos-say", "voice_en": "Samantha", "voice_de": "Anna"}}), encoding="utf-8")
    from content import narration as narration_module
    real_is_file = narration_module._is_file
    monkeypatch.setattr(narration_module, "_platform", lambda: "darwin")
    monkeypatch.setattr(narration_module, "_is_file",
                        lambda path: str(path) == narration_module.SAY or real_is_file(path))
    monkeypatch.setattr(config, "_which", lambda name: f"/opt/fake/bin/{name}")
    from content.narration import Narration
    previous = registry.use({"narration": Narration(run=fakes.FakeRun())}, launcher=runner.execute)
    yield root
    registry.restore(previous)


def configure(data, **captions_cfg):
    """Write the caption settings beside the narration ones the fixture already wrote."""
    path = data / "content" / "config.json"
    stored = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    stored["captions"] = captions_cfg
    path.write_text(json.dumps(stored), encoding="utf-8")


def finished_job(data, scenes=SCENES):
    """A completed narration job with real cue times and an audio file, from the real backend.

    The real narration backend is used (not a fake backend) because a caption check reads the job's
    own ``cues.json`` for the scene windows -- the fake backends do not write one.
    """
    script = scripts.save(COURSE, "narration", {"title": "Captions", "language": "en",
                                                "scenes": [{"id": row["id"], "narration": row["narration"]}
                                                           for row in scenes]})
    from content import api
    out = api.request(COURSE, script["script_id"], "narration")
    assert out["status"] == "completed", out
    return jobs.load(out["job_id"])


def windows_for(data, job):
    """{scene id: (start, end)} from the job's own cues -- where the recogniser's words belong."""
    folder = data / "content" / COURSE / job["job_id"]
    cues = json.loads((folder / "cues.json").read_text(encoding="utf-8"))["cues"]
    return {cue["id"]: (float(cue["start"]), float(cue["end"])) for cue in cues}


def words_for(text, start=0.0, step=0.4):
    import re
    found, at = [], start
    for raw in re.findall(r"[^\s]+", text):
        found.append({"word": raw, "start": round(at, 3), "end": round(at + step, 3)})
        at += step
    return found


class FakeRecogniser:
    """A run() that writes the transcript a real worker would, derived from the script it is given.

    *windows* is ``{scene id: (start, end)}`` from the job's own cues: a real recogniser's words fall
    inside the speech it heard, so the fake lays them out there instead of from zero.
    """

    def __init__(self, *, drop=(), engine="whisper-mlx-stt", speech=None, windows=None):
        self.calls, self.drop, self.engine = [], set(drop), engine
        self.speech, self.windows = speech, windows or {}

    def __call__(self, args, *, timeout, cwd=None):
        self.calls.append([str(a) for a in args])
        args = [str(a) for a in args]
        script = json.loads(Path(args[args.index("--script") + 1]).read_text(encoding="utf-8"))
        heard, at = [], 0.0
        for row in script:
            text = row["text"]
            if self.speech is not None:
                text = self.speech.get(row["id"], text)
            start, end = self.windows.get(row["id"], (at, at + 10.0))
            step = max(0.05, (end - start) / max(1, len(text.split())))
            for word in words_for(text, start, step):
                if word["end"] > end:
                    break
                if word["word"].lower().strip(".,") in self.drop:
                    continue
                heard.append(word)
            at = end
        Path(args[args.index("--out") + 1]).write_text(json.dumps({
            "engine": self.engine, "model_id": "fake-whisper", "language": args[args.index("--language") + 1],
            "text": " ".join(word["word"] for word in heard), "words": heard,
            "load_seconds": 0.5, "transcribe_seconds": 1.0}), encoding="utf-8")
        return subprocess.CompletedProcess(args, 0, "", "")


def test_status_says_what_is_missing_before_anything_runs(data):
    assert captions.status()["state"] == "not-configured"
    configure(data, python="/nope/python", model_dir="/nope/model")
    row = captions.status()
    assert row["state"] == "not-installed" and "/nope/python" in row["detail"]
    configure(data, python=sys.executable, model_dir=str(Path(sys.executable).parent))
    assert captions.status()["state"] == "ready"


def test_the_comparison_folds_spelling_but_reports_the_words_it_heard(data):
    """neighbour/neighbor is the same word spoken; a dropped word is not."""
    words = [{"word": "The", "start": 0.0, "end": 0.2}, {"word": "neighbor", "start": 0.2, "end": 0.6},
             {"word": "colour", "start": 0.6, "end": 1.0}]
    rows, summary = captions.compare_script([{"id": "s", "text": "The neighbour colour"}], words)
    assert summary["missing"] == 0 and summary["ratio"] == 1.0
    rows, summary = captions.compare_script([{"id": "s", "text": "The neighbour colour was bright"}], words)
    assert rows[0]["missing"] == ["was", "bright"] and summary["ratio"] == pytest.approx(0.6)
    assert rows[0]["extra"] == []


def test_each_scene_is_compared_inside_its_own_window(data):
    cues = [{"id": "a", "text": "one two", "start": 0.0, "end": 1.0},
            {"id": "b", "text": "three four", "start": 1.0, "end": 2.0}]
    words = words_for("one two three four", 0.0, 0.5)          # 0.0, 0.5, 1.0, 1.5
    rows, summary = captions.compare_script([{"id": "a", "text": "one two"}, {"id": "b", "text": "three four"}],
                                            words, cues=cues)
    assert [row["id"] for row in rows] == ["a", "b"]
    assert [row["matched"] for row in rows] == [2, 2] and summary["by_scene"] is True
    # Without cue windows the whole transcript is compared at once, and the report says so.
    _rows, loose = captions.compare_script([{"id": "a", "text": "one two"}], words)
    assert loose["by_scene"] is False


def test_subtitles_group_into_readable_lines_and_break_at_pauses():
    words = [{"word": word, "start": index * 0.3, "end": index * 0.3 + 0.25}
             for index, word in enumerate("one two three four five six seven eight nine ten".split())]
    srt = captions.subtitles_from_words(words)
    lines = [line for line in srt.splitlines() if line and not line.isdigit() and "-->" not in line]
    assert max(len(line.split()) for line in lines) <= 7
    assert srt.splitlines()[0] == "1" and srt.splitlines()[1] == "00:00:00,000 --> 00:00:02,050"
    # A long silence before the fifth word must break the caption in two -- and the whole tail moves
    # with it, because a pause shifts everything after it.
    paused = [dict(word) for word in words]
    for word in paused[4:]:
        word["start"] += 4.0
        word["end"] += 4.0
    longer = captions.subtitles_from_words(paused)
    first_lines = [block.splitlines()[2].split() for block in longer.split("\n\n") if block.strip()]
    assert len(first_lines[0]) < 7, "the pause must break the line earlier than the word cap does"
    assert len(first_lines) == 2
    for block in longer.split("\n\n"):
        if not block.strip():
            continue
        timing = block.splitlines()[1]
        left, right = timing.split(" --> ")
        assert left <= right, timing


def test_a_check_writes_both_files_and_records_them_on_the_job(data):
    configure(data, python=sys.executable, model_dir=str(Path(sys.executable).parent))
    job = finished_job(data)
    run = FakeRecogniser(windows=windows_for(data, job))
    out = captions.check(COURSE, job["job_id"], run=run)
    assert out["checked"] is True
    assert out["summary"]["ratio"] == 1.0 and out["summary"]["by_scene"] is True
    folder = data / "content" / COURSE / job["job_id"]
    report = json.loads((folder / "captions.json").read_text(encoding="utf-8"))
    assert report["scenes"][0]["id"] == "s1" and report["recogniser"]["model_id"] == "fake-whisper"
    assert report["audio"]["sha256"] and report["audio"]["path"].endswith(".wav")
    assert (folder / "captions.srt").read_text(encoding="utf-8").startswith("1\n00:00:00,000")
    stored = jobs.load(job["job_id"])
    assert stored["outputs"]["captions"].endswith("captions.json")
    assert stored["outputs"]["captions_srt"].endswith("captions.srt")
    # The recogniser is handed the script, the audio and the configured model, and nothing else.
    command = run.calls[0]
    assert command[command.index("--model") + 1] == str(Path(sys.executable).parent)
    assert command[command.index("--language") + 1] == "en"
    assert command[command.index("--audio") + 1].endswith("narration.wav")


def test_a_word_the_recogniser_did_not_hear_is_reported_not_hidden(data):
    configure(data, python=sys.executable, model_dir=str(Path(sys.executable).parent))
    job = finished_job(data)
    out = captions.check(COURSE, job["job_id"],
                         run=FakeRecogniser(drop={"photograph"}, windows=windows_for(data, job)))
    assert out["summary"]["missing"] == 1 and out["summary"]["ratio"] < 1.0
    folder = data / "content" / COURSE / job["job_id"]
    report = json.loads((folder / "captions.json").read_text(encoding="utf-8"))
    # The diff reports the comparable word, so the trailing stop is folded away with the case.
    assert report["scenes"][0]["missing"] == ["photograph"]


def test_a_check_that_cannot_run_says_why(data):
    job = finished_job(data)
    with pytest.raises(ContentError, match="No speech recogniser is configured"):
        captions.check(COURSE, job["job_id"], run=FakeRecogniser(windows=windows_for(data, job)))
    configure(data, python=sys.executable, model_dir=str(Path(sys.executable).parent))

    class Silent(FakeRecogniser):
        def __call__(self, args, *, timeout, cwd=None):
            self.calls.append([str(a) for a in args])
            return subprocess.CompletedProcess([str(a) for a in args], 1, "", "boom: no transcript")

    with pytest.raises(ContentError, match="wrote no transcript"):
        captions.check(COURSE, job["job_id"], run=Silent())
    with pytest.raises(ContentError, match="belongs to another course"):
        captions.check("math-analysis", job["job_id"], run=FakeRecogniser(windows=windows_for(data, job)))
    with pytest.raises(ContentError, match="Only a finished content job"):
        jobs.save({**job, "status": "running"}, "running")
        captions.check(COURSE, job["job_id"], run=FakeRecogniser(windows=windows_for(data, job)))


def test_the_route_checks_one_finished_job_and_refuses_the_rest(data, monkeypatch):
    configure(data, python=sys.executable, model_dir=str(Path(sys.executable).parent))
    job = finished_job(data)
    # The route calls check() without a runner, so the fake recogniser goes on the module it uses.
    monkeypatch.setattr(captions.runner, "run_command", FakeRecogniser(windows=windows_for(data, job)))
    seen = content_routes.dispatch_content(None, "POST",
                                           ["courses", COURSE, "content", "jobs", job["job_id"], "captions"], {}, "")
    assert seen["checked"] is True and seen["summary"]["scenes"] == len(SCENES)
    with pytest.raises(ValueError):
        content_routes.dispatch_content(None, "POST",
                                        ["courses", COURSE, "content", "jobs", job["job_id"], "captions"],
                                        {"extra": 1}, "")
    with pytest.raises(KeyError):
        content_routes.dispatch_content(None, "POST",
                                        ["courses", COURSE, "content", "jobs", "cg-" + "f" * 24, "captions"], {}, "")
    assert content_routes.handles(["courses", COURSE, "content", "jobs", job["job_id"], "captions"]) is True
