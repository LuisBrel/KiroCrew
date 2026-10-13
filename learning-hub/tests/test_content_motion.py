"""Motion: the camera push a still gets, and the frames-to-video step a diagram will use.

No real sips or ffmpeg runs here -- the point is that the *instructions* are right, and that a bad
input is refused before anything is spawned. The end-to-end render is driven through the slides
engine's own tests and, once, by hand in the running app.
"""
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from content import base, motion  # noqa: E402


class Fake:
    """A runner that records the commands and writes the file the command was asked to produce."""

    def __init__(self, write=None):
        self.calls = []
        self.write = write

    def __call__(self, command, timeout=None, **kwargs):
        self.calls.append([str(part) for part in command])
        if self.write is not None:
            self.write()
        return type("R", (), {"stdout": "", "returncode": 0})()


# ---------------------------------------------------------------- the camera push

def test_the_push_names_the_output_size_and_ramps_with_the_frame_number():
    one = motion.zoom_filter(1280, 720, 4.0)
    assert "s=1280x720" in one and "fps=25" in one
    assert "force_original_aspect_ratio=increase" in one
    # the zoom must depend on `on` (the OUTPUT frame), never on a constant
    assert "z='1+" in one and "*on'" in one
    assert one.rstrip().endswith("format=yuv420p")
    # a longer shot steps by less, so the same push takes longer rather than moving faster
    step = lambda f: float(f.split("z='1+")[1].split("*on'")[0])   # noqa: E731
    slow, fast = motion.zoom_filter(1280, 720, 8.0), motion.zoom_filter(1280, 720, 2.0)
    assert step(slow) < step(fast)
    assert step(slow) * 8 * 25 == pytest.approx(motion.ZOOM_AMOUNT, rel=0.02)


def test_a_frame_with_no_size_is_refused():
    with pytest.raises(motion.ContentError):
        motion.zoom_filter(0, 720, 3.0)


# ---------------------------------------------------------------- rasterising an authored SVG

def test_an_svg_is_rasterised_by_sips_at_its_own_size(tmp_path, monkeypatch):
    monkeypatch.setattr(motion.sys, "platform", "darwin")
    monkeypatch.setattr(motion.shutil, "which",
                        lambda name: "/usr/bin/sips" if name == "sips" else None)
    svg = tmp_path / "frame.svg"
    svg.write_text("<svg xmlns='http://www.w3.org/2000/svg' width='10' height='10'/>",
                   encoding="utf-8")
    out = tmp_path / "frame.png"
    run = Fake(write=lambda: out.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 40))
    assert motion.svg_to_png(run, svg, out) == out
    assert run.calls[0][:4] == ["/usr/bin/sips", "-s", "format", "png"], run.calls[0]
    assert "--out" in run.calls[0] and str(out) in run.calls[0]
    # a second call replaces rather than appends
    out.write_bytes(b"old")
    motion.svg_to_png(run, svg, out)
    assert out.stat().st_size > 3


def test_rasterising_says_what_is_missing_instead_of_failing_oddly(tmp_path, monkeypatch):
    svg = tmp_path / "frame.svg"
    svg.write_text("<svg/>", encoding="utf-8")
    # another platform gets a sentence that names the tool, not a confusing spawn failure
    monkeypatch.setattr(motion.sys, "platform", "linux")
    with pytest.raises(motion.ContentError, match="macOS"):
        motion.svg_to_png(Fake(), svg, tmp_path / "out.png")
    # a real source that sips renders nothing for must not pass as success
    monkeypatch.setattr(motion.sys, "platform", "darwin")
    monkeypatch.setattr(motion.shutil, "which", lambda name: "/usr/bin/sips")
    with pytest.raises(motion.ContentError, match="rendered nothing"):
        motion.svg_to_png(Fake(), svg, tmp_path / "out.png")


def test_a_missing_frame_is_refused_before_anything_is_spawned(tmp_path):
    run = Fake()
    with pytest.raises(motion.ContentError, match="no frame to rasterise"):
        motion.svg_to_png(run, tmp_path / "gone.svg", tmp_path / "out.png")
    assert run.calls == []


# ---------------------------------------------------------------- frames -> video

def _png(path, width, height, base):
    path.write_bytes(base.solid_png(width, height))
    return path


def test_frames_must_all_be_the_same_size(tmp_path):
    good = _png(tmp_path / "frame-0001.png", 640, 360, base)
    other = _png(tmp_path / "frame-0002.png", 800, 360, base)
    with pytest.raises(motion.ContentError, match="not all the same size"):
        motion.frames_to_video(Fake(), [good, other], tmp_path / "out.mp4")


def test_frames_to_video_encodes_the_sequence_it_was_given(tmp_path):
    frames = [_png(tmp_path / f"frame-{n:04d}.png", 320, 180, base) for n in (1, 2, 3)]
    out = tmp_path / "out.mp4"
    run = Fake(write=lambda: out.write_bytes(b"mp4"))
    assert motion.frames_to_video(run, frames, out, fps=12) == out
    command = run.calls[0]
    assert "-framerate" in command and command[command.index("-framerate") + 1] == "12"
    assert str(tmp_path / "frame-%04d.png") in command, command
    assert "+faststart" in command and "libx264" in command


def test_no_frames_and_a_bad_frame_are_both_refused(tmp_path):
    with pytest.raises(motion.ContentError, match="at least one frame"):
        motion.frames_to_video(Fake(), [], tmp_path / "out.mp4")
    empty = tmp_path / "frame-0001.png"
    empty.write_bytes(b"")
    with pytest.raises(motion.ContentError, match="missing or empty"):
        motion.frames_to_video(Fake(), [empty], tmp_path / "out.mp4")
    notpng = tmp_path / "frame-0002.png"
    notpng.write_bytes(b"this is not a png at all")
    with pytest.raises(motion.ContentError, match="not a PNG"):
        motion.frames_to_video(Fake(), [notpng], tmp_path / "out.mp4")


def test_supported_says_what_this_machine_can_do(monkeypatch):
    monkeypatch.setattr(motion.sys, "platform", "linux")
    ok, why = motion.supported()
    assert ok is False and "macOS" in why
    monkeypatch.setattr(motion.sys, "platform", "darwin")
    monkeypatch.setattr(motion.shutil, "which", lambda name: "/usr/bin/sips")
    assert motion.supported() == (True, "")
