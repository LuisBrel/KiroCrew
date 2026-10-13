"""The explainer's mp4: the card's own frames encoded, and the instructions around that.

Offline by default -- the unit tests drive an injected runner, so no real sips or ffmpeg is spawned:
the point is that the frame names, the one canvas, the hold and the manifest are right, and that a
bad request is refused before anything runs. The single real test at the bottom rasterises and
encodes the bundled section with the machine's own sips and ffmpeg, then reads the result back with
ffprobe, because the only proof this route produces a real mp4 is a real mp4.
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

import explainer  # noqa: E402
import explainer_video  # noqa: E402
import study_timer  # noqa: E402
from content import base, config, motion, runner  # noqa: E402


class Fake:
    """A runner that records every command and writes the file the command was asked to produce.

    `sips` is asked for one PNG of the picture it was given, so the fake writes a real PNG of the
    size that picture declares -- the canvas is the SVG's own, and the rasteriser is never asked to
    resize anything. The encode step checks every frame's size itself and would refuse a placeholder;
    ffmpeg is only asked for the clip, so an empty stand-in is enough there.
    """

    def __init__(self):
        self.calls = []

    def __call__(self, command, timeout=None, **kwargs):
        command = [str(part) for part in command]
        self.calls.append(command)
        if "--out" in command:
            target = pathlib.Path(command[command.index("--out") + 1])
            picture = pathlib.Path(command[command.index("--out") - 1])
            size = re.search(r'width="(\d+)" height="(\d+)"', picture.read_text(encoding="utf-8"))
            width, height = (int(size.group(1)), int(size.group(2))) if size else (8, 8)
            target.write_bytes(base.solid_png(width, height))
        else:
            pathlib.Path(command[-1]).write_bytes(b"mp4")
        return type("R", (), {"stdout": "", "returncode": 0})()


class Engine:
    """A stand-in for the study guide's SVG engine: one road map whose height grows with the step.

    The real engine's frames differ in height exactly like this (measured on the bundled section:
    194/214/214/234 px at 720 wide), which is why one canvas has to cover the tallest of them.
    """

    __name__ = "fake_guide_svg"

    def render(self, spec):
        revealed = sum(1 for node in spec["nodes"] if node["detail"])
        height = 100 + 10 * revealed
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="300" height="{height}">'
                f"<text>step {revealed}</text></svg>")


def _spec(steps=3):
    return {"title": "A three-step walkthrough", "source": "worked-example", "section_title": "S",
            "steps": [{"n": k, "work": f"work {k}", "format": "text", "reason": f"reason {k}"}
                      for k in range(1, steps + 1)]}


def _engines(monkeypatch, engines):
    """The engine the module will find, and this machine assumed able to draw and encode: the unit
    tests are about the instructions, not about what this particular host has installed."""
    monkeypatch.setattr(explainer_video.render_bridge, "load_engines", lambda root=None: engines)
    monkeypatch.setattr(explainer_video.motion, "supported", lambda: (True, ""))


def _render(monkeypatch, tmp_path, spec=None):
    _engines(monkeypatch, {"svg": Engine()})
    run = Fake()
    out = tmp_path / "out"
    manifest = explainer_video.render(spec if spec is not None else _spec(), out, run=run)
    return manifest, run, out


# ---------------------------------------------------------------- the frames

def test_the_frames_are_named_and_numbered_upward_with_no_gap(monkeypatch, tmp_path):
    manifest, run, out = _render(monkeypatch, tmp_path)
    assert sorted(p.name for p in out.glob("frame-*.svg")) == \
        ["frame-0001.svg", "frame-0002.svg", "frame-0003.svg"]
    assert sorted(p.name for p in out.glob("frame-*.png")) == \
        ["frame-0001.png", "frame-0002.png", "frame-0003.png"]
    assert manifest["steps"] == 3
    # the encode was handed exactly the three frames in this folder, under ffmpeg's own pattern
    encode = run.calls[-1]
    assert str(out / "frame-%04d.png") in encode, encode


def test_every_frame_shares_one_canvas_and_is_never_resized_by_the_rasteriser(monkeypatch, tmp_path):
    """The engine's frames differ in height (the road map grows a line taller per step) and ffmpeg
    takes one size for the set, so all of them go onto one canvas: the tallest frame sizes it.

    The canvas is grown inside the SVG and anchored to the top left, and the rasteriser is asked to
    resize NOTHING. Padding afterwards was the first attempt and it was wrong: `sips` pads centred
    (measured: a 134-pixel road map landed 33 pixels down a 234-pixel frame while a 194-pixel one
    landed at 13), so the drawing climbed 20 pixels between two steps of one walkthrough -- a defect
    every frame-size assertion here would happily have passed.
    """
    manifest, run, out = _render(monkeypatch, tmp_path)
    assert "--padToHeightWidth" not in " ".join(" ".join(call) for call in run.calls)
    assert [call[call.index("--out") - 1] for call in run.calls[:-1]] == \
        [str(out / f"frame-{k:04d}.svg") for k in (1, 2, 3)]
    assert (manifest["width"], manifest["height"]) == (300, 130)
    for k in (1, 2, 3):
        assert base.png_size(out / f"frame-{k:04d}.png") == (300, 130)
        # every frame's own SVG was fitted to that canvas before it was styled
        assert f'width="300" height="130"' in (out / f"frame-{k:04d}.svg").read_text(encoding="utf-8")


def test_the_hold_is_passed_through_and_is_the_only_thing_holding_the_frames(monkeypatch, tmp_path):
    manifest, run, out = _render(monkeypatch, tmp_path)
    encode = run.calls[-1]
    assert encode[encode.index("-framerate") + 1] == f"{1 / explainer_video.HOLD:.6f}"
    assert f"fps={motion.FPS}," in " ".join(encode)
    assert manifest["seconds_each"] == explainer_video.HOLD == 2.5
    assert manifest["fps"] == motion.FPS


def test_a_frame_left_behind_by_an_earlier_attempt_is_cleared_first(monkeypatch, tmp_path):
    """frames_to_video reads the whole numbered sequence from the folder and refuses a stale extra
    frame -- so this module has to clear its own folder, and a successful render is the proof."""
    out = tmp_path / "out"
    out.mkdir()
    (out / "frame-0009.png").write_bytes(base.solid_png(300, 130))
    (out / "frame-0009.svg").write_text("<svg/>", encoding="utf-8")
    manifest, _run, _out = _render(monkeypatch, tmp_path)
    assert manifest["steps"] == 3
    assert not (out / "frame-0009.png").exists() and not (out / "frame-0009.svg").exists()


# ---------------------------------------------------------------- the honest manifest

def test_the_manifest_says_what_it_is_and_never_overclaims(monkeypatch, tmp_path):
    manifest, _run, out = _render(monkeypatch, tmp_path)
    assert manifest["kind"] == explainer_video.KIND == "explainer-road-map"
    assert manifest["generated_video"] is False
    assert manifest["registered_in_video_catalogue"] is False
    assert manifest["review_status"] == "candidate-requires-watching"
    assert "MathML" in manifest["equations"] and "road map" in manifest["equations"]
    assert manifest["source"] == "worked-example"
    assert "fake_guide_svg" in manifest["engine"]           # names the engine that drew the frames
    assert manifest["file"] == explainer_video.OUT == "explainer.mp4"
    assert json.loads((out / explainer_video.MANIFEST).read_text(encoding="utf-8")) == manifest


def test_the_duration_is_derived_from_the_frames_and_the_hold(monkeypatch, tmp_path):
    manifest, run, _out = _render(monkeypatch, tmp_path, spec=_spec(4))
    assert manifest["duration"] == 4 * explainer_video.HOLD == 10.0
    assert manifest["duration"] == manifest["steps"] * manifest["seconds_each"]
    # the same hold the frames were actually given to ffmpeg
    encode = run.calls[-1]
    assert float(encode[encode.index("-framerate") + 1]) == pytest.approx(1 / explainer_video.HOLD)


# ---------------------------------------------------------------- refusals, before anything runs

def test_a_spec_with_no_steps_is_refused(monkeypatch, tmp_path):
    _engines(monkeypatch, {"svg": Engine()})
    run = Fake()
    with pytest.raises(motion.ContentError, match="no steps"):
        explainer_video.render({"title": "empty", "steps": []}, tmp_path / "out", run=run)
    assert run.calls == []


def test_more_steps_than_the_card_can_hold_is_refused(monkeypatch, tmp_path):
    _engines(monkeypatch, {"svg": Engine()})
    run = Fake()
    with pytest.raises(motion.ContentError, match=str(explainer.MAX_STEPS)):
        explainer_video.render(_spec(explainer.MAX_STEPS + 1), tmp_path / "out", run=run)
    assert run.calls == []


def test_a_frame_the_engine_sized_without_whole_pixels_is_refused(monkeypatch, tmp_path):
    """The canvas is measured from the frames themselves, so a size that cannot be read exactly is
    refused instead of guessed at -- and refused before anything is spawned."""
    class Percent:
        __name__ = "percent_svg"

        def render(self, spec):
            return '<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%"></svg>'

    _engines(monkeypatch, {"svg": Percent()})
    run = Fake()
    with pytest.raises(motion.ContentError, match="whole-pixel"):
        explainer_video.render(_spec(), tmp_path / "out", run=run)
    assert run.calls == []


def test_a_missing_engine_is_refused_with_a_sentence_naming_it(monkeypatch, tmp_path):
    _engines(monkeypatch, {})
    run = Fake()
    ok, why = explainer_video.status()
    assert ok is False and "SVG engine" in why
    with pytest.raises(motion.ContentError, match="SVG engine"):
        explainer_video.render(_spec(), tmp_path / "out", run=run)
    assert run.calls == []


def test_a_missing_tool_is_refused_with_the_reason_it_cannot_run(monkeypatch, tmp_path):
    _engines(monkeypatch, {"svg": Engine()})
    sentence = "ffmpeg is missing, so the frames could not be encoded into a video."
    monkeypatch.setattr(explainer_video.motion, "supported", lambda: (False, sentence))
    assert explainer_video.status() == (False, sentence)
    run = Fake()
    with pytest.raises(motion.ContentError, match="ffmpeg is missing"):
        explainer_video.render(_spec(), tmp_path / "out", run=run)
    assert run.calls == []


def test_status_is_ready_when_the_engine_and_the_tools_are_there(monkeypatch):
    _engines(monkeypatch, {"svg": Engine()})
    assert explainer_video.status() == (True, "")


# ---------------------------------------------------------------- the real thing

REAL = sys.platform == "darwin" and shutil.which("sips") and shutil.which("ffmpeg")
COURSE = "math-analysis"
SECTION_ID = "s-1-2"
TITLE = "Series: Definition and Convergence"


@pytest.fixture
def data(tmp_path, monkeypatch):
    """The app data root swapped for a temp dir (tests/test_g1_explainer.py's pattern): this render
    must not touch the learner's own store, and no env override may point the protocol elsewhere."""
    root = tmp_path / "data"
    monkeypatch.setattr(config, "app_data", lambda: root)
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    yield root


@pytest.mark.skipif(not REAL, reason="needs macOS sips and a real ffmpeg to rasterise and encode")
def test_the_bundled_section_becomes_a_real_mp4(data, tmp_path):
    """The one end-to-end check, and it asserts only what it can measure: the bundled section's own
    frames, a real file, the canvas resolution and the duration the steps and the hold imply."""
    spec = explainer.section_steps(COURSE, SECTION_ID, TITLE, "")
    assert spec and spec["steps"], "the bundled section must have a worked example to step through"
    out = tmp_path / "render"
    manifest = explainer_video.render(spec, out, run=runner.run_command)

    video = out / explainer_video.OUT
    assert video.is_file() and video.stat().st_size > 0
    sizes = [base.png_size(out / f"frame-{k:04d}.png") for k in range(1, len(spec["steps"]) + 1)]
    canvas = (max(width for width, _ in sizes), max(height for _, height in sizes))
    assert all(size == canvas for size in sizes), f"the frames are not on one canvas: {sizes}"
    assert (manifest["width"], manifest["height"]) == canvas

    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        pytest.skip("reading the clip back needs ffprobe")
    probe = runner.run_command([ffprobe, "-v", "error", "-show_entries",
                                "stream=width,height:format=duration",
                                "-of", "json", str(video)], timeout=120)
    read_back = json.loads(probe.stdout)
    stream = read_back["streams"][0]
    assert (stream["width"], stream["height"]) == canvas
    duration = float(read_back["format"]["duration"])
    assert duration == pytest.approx(len(spec["steps"]) * explainer_video.HOLD, abs=0.05)
    assert manifest["duration"] == pytest.approx(len(spec["steps"]) * explainer_video.HOLD, abs=1e-9)
    # and the audio-less clip is the only file of its kind here: no stray frames in the folder
    assert len(list(out.glob("frame-*.png"))) == len(spec["steps"])


def _pixels(png, fmt):
    """A frame's raw pixels, through ffmpeg. `runner.run_command` hands back TEXT, which would
    mangle bytes, so this reads the process directly -- the technique tests/test_content_motion.py
    already uses to look at what was really encoded."""
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(png), "-vf", f"format={fmt}",
                           "-f", "rawvideo", "-pix_fmt", fmt, "-"],
                          capture_output=True, check=True).stdout


@pytest.mark.skipif(not REAL, reason="needs macOS sips and a real ffmpeg to rasterise and encode")
def test_the_picture_does_not_jump_and_no_frame_is_transparent(data, tmp_path):
    """The two defects that every frame-size assertion above passes straight through, both found by
    rendering a picture and *looking at it* rather than by reading the code:

    * padding the frames onto a canvas afterwards made the drawing CLIMB from step to step: `sips`
      pads centred, so a 134-pixel road map landed 33 pixels down while a 194-pixel one landed at
      13. Every frame must therefore share not only a size but a content ORIGIN.
    * the engine's background plate, written as ``width="100%"``, is read by the rasteriser as the
      number 100 -- a 100-unit patch in the corner with the rest left TRANSPARENT, and the encode
      drops alpha, so the diagram would have been dark ink on black. Every pixel must be opaque.
    """
    spec = explainer.section_steps(COURSE, SECTION_ID, TITLE, "")
    out = tmp_path / "render"
    explainer_video.render(spec, out, run=runner.run_command)
    width = base.png_size(out / "frame-0001.png")[0]
    paper = (0xF4, 0xEF, 0xE8)

    origins = []
    for k in range(1, len(spec["steps"]) + 1):
        rgba = _pixels(out / f"frame-{k:04d}.png", "rgba")
        assert {rgba[index * 4 + 3] for index in range(len(rgba) // 4)} == {255}, \
            f"frame {k} has transparent pixels, which the encode would turn black"
        origins.append(next(y for y in range(len(rgba) // (width * 4))
                            if any(tuple(rgba[(y * width + x) * 4:(y * width + x) * 4 + 3]) != paper
                                   for x in range(width))))
    assert len(set(origins)) == 1, f"the drawing moves between steps: first ink rows {origins}"
