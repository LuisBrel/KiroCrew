"""The silent deck: the slides' own words, one frame each, in one mp4 with no audio at all.

Offline by default -- the unit tests drive an injected runner, so the point is that every frame
carries its slide's own words, that the frames share one canvas, that the hold and the manifest are
honest, and that a bad request is refused before anything is spawned. The study guide's own engine
still draws each frame for real: it is the bundled, stdlib-only module the app itself uses.

The one real test at the bottom rasterises and encodes a two-slide deck with this machine's own
sips and ffmpeg and reads the clip back with ffprobe, because the only proof this route makes a
trackless mp4 is a trackless mp4.
"""
from __future__ import annotations

import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import content_routes  # noqa: E402
import create_resources as cr  # noqa: E402
import render_bridge  # noqa: E402
from content import api, base, config, fakes, jobs, motion, registry, runner, scripts  # noqa: E402
from content.base import ContentError  # noqa: E402
from content.slides import KIND, LABEL, SILENT_LABEL, SILENT_SECONDS, NarratedSlides, frame_spec  # noqa: E402

COURSE = "computer-vision"
DECK = {"title": "Edges and Gradients", "language": "en",
        "slides": [{"id": "s1", "narration": "Edges are where brightness changes fast.",
                    "image": {"color": "#123456"}},
                   {"id": "s2", "narration": "A gradient measures that change, point by point.",
                    "image": {"color": "#0B3D91"}}]}


# ---------------------------------------------------------------- the machine and the tools

@pytest.fixture
def data(tmp_path, monkeypatch):
    """The app data root swapped for a temp dir: none of this may touch the learner's own store."""
    root = tmp_path / "data"
    monkeypatch.setattr(config, "app_data", lambda: root)
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    yield root


def drawable(monkeypatch, *, missing=()):
    """This machine assumed able to draw and encode; naming a tool as *missing* drives a refusal.

    ``motion`` looks for the rasteriser and the encoder on PATH, while ``config.find_tool`` resolves
    the encoder and the prober (and can be pointed at a binary of its own), so both are set here.
    """
    def on_path(name):
        return None if name in missing else f"/usr/bin/{name}"

    def configured(name):
        return None if name in missing else f"/opt/fake/bin/{name}"

    monkeypatch.setattr(motion.sys, "platform", "darwin")
    monkeypatch.setattr(motion.shutil, "which", on_path)
    monkeypatch.setattr(config, "_which", configured)
    # The silent deck asks for itself rather than through motion.supported(): the rasteriser question
    # in slides' own namespace, the encoder through config's resolver. Both are driven from here.
    import content.slides as slides_module
    monkeypatch.setattr(slides_module.sys, "platform", "darwin")
    monkeypatch.setattr(slides_module.shutil, "which", on_path)


def _done(stdout):
    return subprocess.CompletedProcess([], 0, stdout, "")


class FakeRun:
    """A runner that records every command and writes the file that command was asked to produce.

    ``sips`` is asked for one PNG of the picture it was given, so this writes a real PNG at the size
    that picture declares -- the canvas is the SVG's own and the rasteriser is never asked to resize
    anything. ffmpeg is only asked for the clip, so an empty stand-in is enough there. ffprobe
    answers with a duration that is deliberately NOT the one the slides and the hold imply, so a
    manifest that wrote the derived number instead of the measured one fails here.
    """

    DURATION = "2.4"

    def __init__(self, taller=None):
        self.calls, self.taller = [], taller

    def __call__(self, command, timeout=None, **kwargs):
        command = [str(part) for part in command]
        self.calls.append(command)
        tool = pathlib.Path(command[0]).name
        if tool == "sips":
            target = pathlib.Path(command[command.index("--out") + 1])
            picture = pathlib.Path(command[command.index("--out") - 1])
            size = re.search(r'width="(\d+)" height="(\d+)"', picture.read_text(encoding="utf-8"))
            width, height = (int(size.group(1)), int(size.group(2))) if size else (8, 8)
            if self.taller and picture.name == self.taller:
                height += 12      # what a rasteriser that ignored the canvas would hand back
            target.write_bytes(base.solid_png(width, height))
        elif tool.startswith("ffprobe"):
            return _done(json.dumps({"streams": [{"codec_type": "video", "width": 720, "height": 188}],
                                     "format": {"duration": self.DURATION}}))
        else:
            pathlib.Path(command[-1]).write_bytes(b"mp4")
        return _done("")

    def tools(self):
        return [pathlib.Path(call[0]).name for call in self.calls]


def silent_spec(data, *, deck=None, silent=True):
    """The spec ``api.request`` freezes for a deck: the real builder, not a hand-made copy."""
    saved = api.save_script(COURSE, "slides", deck or DECK)
    record = scripts.load(COURSE, saved["script_id"])
    return api.build_spec(COURSE, "narrated-slides", record, config.load(), silent=silent)


def render_silent(data, run, tmp_path, *, deck=None):
    out = tmp_path / "silent"
    roles = NarratedSlides(run=run).render(silent_spec(data, deck=deck), out)
    manifest = json.loads((out / "slides.json").read_text(encoding="utf-8"))
    return roles, manifest, out


# ---------------------------------------------------------------- the frames and the files

def test_one_frame_per_slide_and_one_mp4_with_no_audio_machinery_at_all(data, tmp_path, monkeypatch):
    drawable(monkeypatch)
    run = FakeRun()
    roles, _manifest, out = render_silent(data, run, tmp_path)
    assert sorted(p.name for p in out.glob("frame-*.png")) == ["frame-0001.png", "frame-0002.png"]
    assert roles == {"video": f"{KIND}.mp4", "manifest": "slides.json"}
    assert (out / f"{KIND}.mp4").stat().st_size > 0
    # Nothing was spoken, so nothing that speaks was made: no track, no subtitles, no colour card
    # and no per-slide clip.
    assert not [p.name for p in out.iterdir() if p.suffix in (".wav", ".srt")]
    assert not list(out.glob("clip-*")) and not list(out.glob("slide-*"))
    # the two commands a silent deck needs, and only those: rasterise each frame, encode once, then
    # measure the file back. No narration worker is ever started.
    assert run.tools() == ["sips", "sips", "ffmpeg", "ffprobe"], run.calls
    assert sum(1 for call in run.calls if call[0].endswith("ffmpeg")) == 1


def test_every_frame_carries_its_own_slides_words_under_the_decks_title(data, tmp_path, monkeypatch):
    drawable(monkeypatch)
    run = FakeRun()
    _roles, _manifest, out = render_silent(data, run, tmp_path)
    for index, slide in enumerate(DECK["slides"], 1):
        svg = (out / f"frame-{index:04d}.svg").read_text(encoding="utf-8")
        assert slide["narration"] in svg, f"frame {index} does not carry its slide's own words"
        assert DECK["title"] in svg
    # One canvas for the whole set, grown inside the SVG: the rasteriser is never asked to resize or
    # to pad anything, so no frame can be padded somewhere else than the one beside it.
    assert "--padToHeightWidth" not in " ".join(" ".join(call) for call in run.calls)
    assert len({base.png_size(out / f"frame-{k:04d}.png") for k in (1, 2)}) == 1


def test_a_frame_left_behind_by_an_earlier_attempt_is_cleared_first(data, tmp_path, monkeypatch):
    """frames_to_video reads the whole numbered sequence from the folder and refuses a stale extra
    frame -- so this module has to clear its own folder, and a successful render is the proof."""
    drawable(monkeypatch)
    out = tmp_path / "silent"
    out.mkdir()
    (out / "frame-0009.png").write_bytes(base.solid_png(720, 100))
    (out / "frame-0009.svg").write_text("<svg/>", encoding="utf-8")
    roles = NarratedSlides(run=FakeRun()).render(silent_spec(data), out)
    assert roles["video"] == f"{KIND}.mp4"
    assert sorted(p.name for p in out.glob("frame-*.png")) == ["frame-0001.png", "frame-0002.png"]
    assert not (out / "frame-0009.png").exists() and not (out / "frame-0009.svg").exists()


# ---------------------------------------------------------------- the honest manifest

def test_the_manifest_says_what_it_is_and_never_overclaims(data, tmp_path, monkeypatch):
    drawable(monkeypatch)
    run = FakeRun()
    _roles, manifest, out = render_silent(data, run, tmp_path)
    # The kind is still narrated-slides (one backend, one folder discipline) but the LABEL is its own:
    # calling a deck with no voice "Narrated slides" would be a plain lie about what the file is.
    assert manifest["kind"] == KIND == "narrated-slides" and manifest["label"] == SILENT_LABEL
    assert manifest["label"] != LABEL
    assert manifest["silent"] is True and manifest["audio"] is None
    assert manifest["generated_video"] is False
    assert manifest["registered_in_video_catalogue"] is False
    assert manifest["review_status"] == "candidate-requires-watching"
    assert manifest["seconds_each"] == SILENT_SECONDS == 6.0
    assert manifest["slides"] == [{"id": slide["id"], "text": slide["narration"],
                                   "frame": f"frame-{index:04d}.png", "seconds": SILENT_SECONDS}
                                  for index, slide in enumerate(DECK["slides"], 1)]
    # the frames were drawn by the study guide's own engine, and nothing here invents a pixel
    assert "no model" in manifest["engine"] and "SVG engine" in manifest["engine"]
    assert manifest["file"] == f"{KIND}.mp4"
    assert json.loads((out / "slides.json").read_text(encoding="utf-8")) == manifest


def test_the_hold_is_the_only_thing_holding_the_frames(data, tmp_path, monkeypatch):
    drawable(monkeypatch)
    run = FakeRun()
    _roles, manifest, _out = render_silent(data, run, tmp_path)
    encode = next(call for call in run.calls if call[0].endswith("ffmpeg"))
    assert encode[encode.index("-framerate") + 1] == f"{1 / SILENT_SECONDS:.6f}"
    assert f"fps={motion.FPS}," in " ".join(encode)
    assert manifest["fps"] == motion.FPS


def test_the_duration_is_the_files_own_measured_not_the_one_the_hold_implies(data, tmp_path, monkeypatch):
    """The slides and the hold say what the file was ASKED for; ffprobe says what it holds."""
    drawable(monkeypatch)
    run = FakeRun()
    _roles, manifest, _out = render_silent(data, run, tmp_path)
    assert manifest["duration"] == float(FakeRun.DURATION) == 2.4
    assert manifest["duration"] != len(DECK["slides"]) * SILENT_SECONDS
    assert run.tools().count("ffprobe") == 1


# ---------------------------------------------------------------- refusals, before anything runs

def test_a_deck_with_no_slides_is_refused(data, tmp_path, monkeypatch):
    drawable(monkeypatch)
    run = FakeRun()
    with pytest.raises(ContentError, match="no slides"):
        NarratedSlides(run=run).render({"kind": KIND, "course_id": COURSE, "silent": True,
                                        "language": "en", "slides": []}, tmp_path / "silent")
    assert run.calls == []


def test_a_missing_svg_engine_is_refused_with_a_sentence_naming_it(data, tmp_path, monkeypatch):
    drawable(monkeypatch)
    monkeypatch.setattr(render_bridge, "load_engines", lambda root=None: {})
    run = FakeRun()
    with pytest.raises(ContentError, match="SVG engine"):
        NarratedSlides(run=run).render(silent_spec(data), tmp_path / "silent")
    assert run.calls == []


@pytest.mark.parametrize("missing, sentence", [
    # The encoder is asked for the way the app resolves it (`tools.ffmpeg`, then PATH), so the refusal
    # names that. sips is not here: a Mac without sips on PATH but with /usr/bin/sips is NOT refused,
    # because the rasteriser itself falls back to that path -- the case below covers it.
    (("ffmpeg",), "needs ffmpeg to encode its frames")])
def test_a_missing_rasteriser_or_encoder_is_refused_before_anything_is_written(data, tmp_path, monkeypatch,
                                                                               missing, sentence):
    drawable(monkeypatch, missing=missing)
    run = FakeRun()
    with pytest.raises(ContentError, match=sentence):
        NarratedSlides(run=run).render(silent_spec(data), tmp_path / "silent")
    assert run.calls == []


def test_a_missing_prober_is_refused_before_anything_is_written(data, tmp_path, monkeypatch):
    """The duration is measured, so a machine that cannot measure it cannot make the deck."""
    drawable(monkeypatch, missing=("ffprobe",))
    run = FakeRun()
    with pytest.raises(ContentError, match="ffprobe is required"):
        NarratedSlides(run=run).render(silent_spec(data), tmp_path / "silent")
    assert run.calls == []


def test_a_frame_the_engine_sized_without_whole_pixels_is_refused(data, tmp_path, monkeypatch):
    """The canvas is measured from the frames themselves, so a size that cannot be read exactly is
    refused instead of guessed at -- and refused before anything is spawned."""
    drawable(monkeypatch)

    class Percent:
        __name__ = "percent_svg"

        def render(self, spec):
            return '<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%"></svg>'

    monkeypatch.setattr(render_bridge, "load_engines", lambda root=None: {"svg": Percent()})
    run = FakeRun()
    with pytest.raises(ContentError, match="whole-pixel"):
        NarratedSlides(run=run).render(silent_spec(data), tmp_path / "silent")
    assert run.calls == []


def test_frames_that_do_not_come_back_one_size_are_refused_never_padded(data, tmp_path, monkeypatch):
    """A deck whose frames are not all one size must not be encoded. Padding the odd one out would
    make a clip that changes size part way through, so the encoder's own refusal is left to stand."""
    drawable(monkeypatch)
    out = tmp_path / "silent"
    run = FakeRun(taller="frame-0002.svg")
    with pytest.raises(ContentError, match="more than one size"):
        NarratedSlides(run=run).render(silent_spec(data), out)
    assert not (out / f"{KIND}.mp4").exists()
    assert run.tools() == ["sips", "sips"], run.calls


# ---------------------------------------------------------------- the switch travels

def test_the_switch_lands_on_the_job_spec_and_changes_nothing_else(data):
    """The same way ``scope`` travels: onto the job. A spec asked for narration is byte for byte the
    spec it was before this route existed."""
    saved = api.save_script(COURSE, "slides", DECK)
    record = scripts.load(COURSE, saved["script_id"])
    plain = api.build_spec(COURSE, "narrated-slides", record, config.load())
    assert "silent" not in plain
    quiet = api.build_spec(COURSE, "narrated-slides", record, config.load(), silent=True)
    assert quiet["silent"] is True
    assert {key: value for key, value in quiet.items() if key != "silent"} == plain


def test_request_carries_the_switch_to_the_job_and_refuses_it_where_it_means_nothing(data, monkeypatch):
    drawable(monkeypatch)
    deck = api.save_script(COURSE, "slides", DECK)
    talk = api.save_script(COURSE, "narration", {"title": "Limits", "language": "en",
                                                 "scenes": [{"id": "s1", "narration": "Where it settles."}]})
    previous = registry.use({"narration": fakes.FakeStatus("narration", "ready"),
                             "narrated-slides": NarratedSlides(run=FakeRun())}, launcher=lambda job_id: None)
    try:
        started = api.request(COURSE, deck["script_id"], "narrated-slides", silent=True)
        assert started["started"] is True
        assert jobs.read_spec(jobs.load(started["job_id"]))["silent"] is True
        with pytest.raises(ContentError, match="is not a thing"):
            api.request(COURSE, talk["script_id"], "narration", silent=True)
        with pytest.raises(ContentError, match="true or false"):
            api.request(COURSE, deck["script_id"], "narrated-slides", silent="yes")
    finally:
        registry.restore(previous)


# ---------------------------------------------------------------- the creation carries it

SLOT = "learning-math-analysis-tutor-1"
SLIDES_SCRIPT = {"title": "Limits", "language": "en",
                 "slides": [{"id": "s1", "narration": "Terms come closer.", "image": {"color": "#1f2937"}}]}


def route(method, parts, payload=None, query=""):
    return content_routes.dispatch_content(None, method, parts, payload, query)


def make(kind, **extra):
    return route("POST", ["courses", "math-analysis", "content", "create"],
                 {"slot": SLOT, "kind": kind, "topic": "Limits of sequences", **extra})


def listed():
    return route("GET", ["courses", "math-analysis", "content", "creations", SLOT])["items"]


@pytest.fixture
def creations(data, monkeypatch):
    """Every content backend fake except the deck itself, which is the real one over a fake runner."""
    drawable(monkeypatch)
    previous = registry.use({"narration": fakes.FakeStatus("narration", "ready"),
                             "narrated-slides": NarratedSlides(run=FakeRun())},
                            launcher=runner.execute)
    yield
    registry.restore(previous)


def test_a_silent_video_creation_is_stored_published_and_made_silently(creations):
    made = make("video", silent=True)
    assert made["state"] == "waiting" and made["waiting_for"] == "script"
    assert made["silent"] is True and cr._read("math-analysis", SLOT)["items"][0]["silent"] is True
    api.save_script("math-analysis", "slides", SLIDES_SCRIPT)      # the tutor's own save
    shown = listed()[0]
    assert shown["state"] == "done", shown
    assert shown["silent"] is True
    assert "audio" not in shown["roles"] and "subtitles" not in shown["roles"]
    assert jobs.read_spec(jobs.load(shown["job_id"]))["silent"] is True
    folder = jobs.job_dir("math-analysis", shown["job_id"])
    manifest = json.loads((folder / "slides.json").read_text(encoding="utf-8"))
    assert manifest["silent"] is True and manifest["audio"] is None
    assert manifest["slides"][0]["text"] == "Terms come closer."
    assert "Terms come closer." in (folder / "frame-0001.svg").read_text(encoding="utf-8")
    assert not [p.name for p in folder.iterdir() if p.suffix in (".wav", ".srt")]


def test_a_video_that_carries_no_silent_is_the_narrated_deck_it_always_was(creations):
    made = make("video")
    assert made["silent"] is None
    assert "silent" not in cr._read("math-analysis", SLOT)["items"][0]
    api.save_script("math-analysis", "slides", SLIDES_SCRIPT)
    shown = listed()[0]
    assert shown["state"] == "done", shown
    assert "audio" in shown["roles"] and "subtitles" in shown["roles"]
    assert "silent" not in jobs.read_spec(jobs.load(shown["job_id"]))


def test_a_video_that_says_false_is_still_the_narrated_deck(creations):
    made = make("video", silent=False)
    assert made["silent"] is False


@pytest.mark.parametrize("kind", ["image", "narration", "podcast", "quiz", "flashcards", "diagram", "explainer"])
def test_a_silent_creation_of_another_kind_is_refused(creations, kind):
    """A silent picture or a silent quiz is not a thing: the field belongs to the video kind alone."""
    with pytest.raises(ValueError, match="is not a thing"):
        make(kind, silent=True)


def test_silent_must_be_a_real_boolean(creations):
    for value in ("yes", 1, [], {}):
        with pytest.raises(ValueError, match="true or false"):
            make("video", silent=value)


# ---------------------------------------------------------------- the real thing

REAL = sys.platform == "darwin" and shutil.which("sips") and shutil.which("ffmpeg") \
    and shutil.which("ffprobe")


@pytest.mark.skipif(not REAL, reason="needs macOS sips plus a real ffmpeg and ffprobe")
def test_a_two_slide_deck_becomes_a_real_silent_mp4(data, tmp_path):
    """The one end-to-end check, and it asserts only what it can measure: the deck's own words drawn
    and rasterised by this machine's own sips, encoded by its own ffmpeg, and read back with
    ffprobe -- one frame per slide, each held ``SILENT_SECONDS``, and no audio stream at all."""
    out = tmp_path / "render"
    roles = NarratedSlides().render(silent_spec(data), out)
    video = out / roles["video"]
    assert video.is_file() and video.stat().st_size > 0
    assert sorted(p.name for p in out.glob("frame-*.png")) == ["frame-0001.png", "frame-0002.png"]
    assert not [p.name for p in out.iterdir() if p.suffix in (".wav", ".srt")]
    for index, slide in enumerate(DECK["slides"], 1):
        assert slide["narration"] in (out / f"frame-{index:04d}.svg").read_text(encoding="utf-8")
    manifest = json.loads((out / "slides.json").read_text(encoding="utf-8"))
    assert manifest["silent"] is True and manifest["audio"] is None
    assert manifest["generated_video"] is False and manifest["registered_in_video_catalogue"] is False

    ffprobe = shutil.which("ffprobe")
    probe = runner.run_command([ffprobe, "-v", "error", "-show_entries",
                                "stream=codec_type,width,height:format=duration",
                                "-of", "json", str(video)], timeout=120)
    read_back = json.loads(probe.stdout)
    assert [stream["codec_type"] for stream in read_back["streams"]] == ["video"], read_back["streams"]
    duration = float(read_back["format"]["duration"])
    assert manifest["duration"] == pytest.approx(duration, abs=0.05)
    assert duration == pytest.approx(len(DECK["slides"]) * SILENT_SECONDS, abs=0.2)
    counted = runner.run_command([ffprobe, "-v", "error", "-select_streams", "v:0", "-count_frames",
                                  "-show_entries", "stream=nb_read_frames", "-of", "json", str(video)],
                                 timeout=300)
    held = int(json.loads(counted.stdout)["streams"][0]["nb_read_frames"])
    assert abs(held - len(DECK["slides"]) * SILENT_SECONDS * motion.FPS) <= 2, held


def test_a_listing_can_tell_a_silent_deck_from_a_narrated_one(data):
    """The Library badges an item by its backend's name, and a silent deck's backend is still
    `narrated-slides` -- so the job view has to say which one it was, or a deck with no voice is
    labelled "Narrated slides"."""
    from content import api as content_api, jobs as content_jobs
    narrated = content_jobs.create("math-analysis", "narrated-slides", {"kind": "slides"},
                                   deadline_seconds=60)
    assert content_api.job_view(narrated["job_id"])["silent"] is False
    silent = content_jobs.create("math-analysis", "narrated-slides",
                                 {"kind": "slides", "silent": True}, deadline_seconds=60, silent=True)
    assert content_api.job_view(silent["job_id"])["silent"] is True


def test_the_listing_carries_the_switch_not_only_the_job_view(creations):
    """The Library reads the LISTING route, and a listing reads the JOB RECORD.

    The first attempt at this put `silent` on `job_view` alone and tested there -- and passed while
    the Library, reading this route, still badged a deck with no voice "Narrated slides". So the
    switch lives on the record, and this asserts the route the badge actually reads.
    """
    made = make("video", silent=True)
    api.save_script("math-analysis", "slides", SLIDES_SCRIPT)
    silent_job = listed()[0]["job_id"]
    narrated = make("video")
    assert narrated["silent"] is None
    api.save_script("math-analysis", "slides", {**SLIDES_SCRIPT, "title": "The narrated one"})
    narrated_job = api.request("math-analysis",
                               [s for s in scripts.list_scripts("math-analysis")
                                if s["title"] == "The narrated one"][0]["script_id"],
                               "narrated-slides")["job_id"]
    rows = {row["job_id"]: row for row in api.list_content("math-analysis")["jobs"]}
    assert rows[silent_job]["silent"] is True
    assert rows[narrated_job]["silent"] is False
    assert api.job_view(silent_job)["silent"] is True


def test_a_silent_creation_never_adopts_a_narrated_render_of_the_same_script(creations):
    """A render is identified by the script AND the switch. Without the switch in that match, a
    creation asked for a silent deck adopted an already-rendered narrated job and reported itself
    done while pointing at a file with a voice in it -- and the other way round."""
    made = make("video", silent=True)
    script = api.save_script("math-analysis", "slides", SLIDES_SCRIPT)
    narrated = api.request("math-analysis", script["script_id"], "narrated-slides")
    assert narrated["started"] is True
    assert jobs.read_spec(jobs.load(narrated["job_id"])).get("silent") is None
    shown = listed()[0]                       # the creation now claims a script and starts its own job
    assert shown["job_id"] != narrated["job_id"], "it adopted the narrated render"
    assert jobs.read_spec(jobs.load(shown["job_id"])).get("silent") is True
    assert api.job_view(shown["job_id"])["silent"] is True


def test_a_mac_whose_sips_is_not_on_path_still_makes_the_deck(data, tmp_path, monkeypatch):
    """The rasteriser falls back to /usr/bin/sips, so the deck's own check must agree with it: asking
    PATH alone would refuse a deck this Mac can draw."""
    drawable(monkeypatch, missing=("sips",))
    assert pathlib.Path("/usr/bin/sips").is_file(), "this test is about the machine that HAS the fallback"
    run = FakeRun()
    NarratedSlides(run=run).render(silent_spec(data), tmp_path / "fallback")
    assert run.calls, "the deck was refused even though sips could be run"


@pytest.mark.skipif(not REAL, reason="needs macOS sips, a real ffmpeg and ffprobe")
def test_a_card_whose_own_height_is_odd_still_encodes(data, tmp_path):
    """The engine's card is 188 px plus 21 per wrapped line, so its height is odd as often as not --
    and libx264 encodes yuv420p, which refuses an odd dimension outright (measured: 720x587 failed with
    "height not divisible by 2" and left a zero-byte mp4, while the same deck narrated was fine).

    The failing text is FOUND rather than hard-coded, by walking the engine's own card height, so this
    test cannot go quietly stale when the engine's font metrics change.
    """
    engine = render_bridge.load_engines().get("svg")
    assert engine is not None, "this test is about the guide engine's own card"
    odd_text = None
    for words in range(4, 60):
        text = " ".join(["terms"] * words)
        card = engine.render(frame_spec("Limits", {"id": "s1", "narration": text}, 1, 1))
        height = int(re.search(r'height="(\d+)"', card).group(1))
        if height % 2:
            odd_text, odd_height = text, height
            break
    assert odd_text, "no odd-height card was found to test with"
    # The premise, stated so the test cannot pass by finding an even card: this deck's own card is odd,
    # so WITHOUT the rounding the canvas would have been odd and the encode refused.

    assert odd_height % 2 == 1
    out = tmp_path / "odd"
    roles = NarratedSlides().render(silent_spec(data, deck={"title": "Limits", "language": "en", "slides": [{"id": "s1", "narration": odd_text}]}), out)
    video = out / roles["video"]
    assert video.is_file() and video.stat().st_size > 0, "an odd-height deck left no video behind"
    manifest = json.loads((out / "slides.json").read_text(encoding="utf-8"))
    assert manifest["height"] % 2 == 0, "the canvas is not even, so the encode would be refused"
    assert manifest["height"] >= 188
    frame = base.png_size(out / "frame-0001.png")
    assert frame == (manifest["width"], manifest["height"]), "the manifest states a size no frame has"
