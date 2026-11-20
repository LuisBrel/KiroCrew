"""Motion: the camera push a still gets, and the frames-to-video step a diagram will use.

No real sips or ffmpeg runs here -- the point is that the *instructions* are right, and that a bad
input is refused before anything is spawned. The end-to-end render is driven through the slides
engine's own tests and, once, by hand in the running app.
"""
import pathlib
import shutil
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

def test_the_push_letterboxes_and_ramps_with_the_frame_number():
    """LETTERBOX, never a cover-crop. Every picture this app makes is square (IMAGE_SIZES are
    512/768/1024/1328), so "increase" + crop on a doubled canvas would throw away the top and bottom
    22% of a diagram -- its title, and the labels along the bottom edge. The still path has always
    letterboxed; a slide that moves must frame the picture the same way."""
    one = motion.zoom_filter(1280, 720, 4.0)
    assert "s=1280x720" in one and "fps=25" in one
    assert "force_original_aspect_ratio=decrease" in one and "pad=" in one
    assert "force_original_aspect_ratio=increase" not in one and "crop=" not in one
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


def test_a_nonpositive_or_nonnumeric_duration_is_refused():
    """A zero, negative, NaN or non-numeric duration used to reach the filter as a silent 0.1 s
    push -- the manifest would still read "slow push-in per slide" -- or as a bare TypeError that
    escaped the ContentError the GUI renders. Every one of them is now refused by name."""
    for bad in (0, -5, 0.0, float("nan"), float("inf"), "4", None, True):
        with pytest.raises(motion.ContentError):
            motion.zoom_filter(1280, 720, bad)


def test_a_zero_frame_rate_or_zoom_amount_is_refused():
    """`fps=0` reached ffmpeg as a literal `fps=0`, which real ffmpeg rejects; refuse it here so
    the failure names the knob instead of surfacing as an encode exit code."""
    with pytest.raises(motion.ContentError):
        motion.zoom_filter(1280, 720, 3.0, fps=0)
    with pytest.raises(motion.ContentError):
        motion.zoom_filter(1280, 720, 3.0, amount=0)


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
    path.parent.mkdir(parents=True, exist_ok=True)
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
    notpng = tmp_path / "frame-0001.png"
    notpng.write_bytes(b"this is not a png at all")
    with pytest.raises(motion.ContentError, match="not a PNG"):
        motion.frames_to_video(Fake(), [notpng], tmp_path / "out.mp4")


def test_an_existing_output_is_replaced_not_returned_as_success(tmp_path):
    """ffmpeg's `-n` refuses to overwrite an existing file and STILL exits 0 (measured: rc=0, the
    old bytes left in place). A leftover mp4 from an earlier attempt would therefore pass the
    "did it write a video" check and be handed back as this render's output. The target is removed
    and ffmpeg told `-y` instead, so an encode that writes nothing is a refusal, not a success."""
    frames = [_png(tmp_path / f"frame-{n:04d}.png", 320, 180, base) for n in (1, 2)]
    out = tmp_path / "out.mp4"
    out.write_bytes(b"a stale clip from an earlier attempt")
    run = Fake()  # records the command and writes nothing, exactly like a refused encode
    with pytest.raises(motion.ContentError, match="wrote no video"):
        motion.frames_to_video(run, frames, out)
    assert not out.exists(), "the stale output was still there when ffmpeg would have run"
    assert "-y" in run.calls[0] and "-n" not in run.calls[0], run.calls[0]


def test_supported_says_what_this_machine_can_do(monkeypatch):
    monkeypatch.setattr(motion.sys, "platform", "linux")
    ok, why = motion.supported()
    assert ok is False and "macOS" in why
    monkeypatch.setattr(motion.sys, "platform", "darwin")
    monkeypatch.setattr(motion.shutil, "which", lambda name: "/usr/bin/" + name)
    assert motion.supported() == (True, "")
    # a Mac with sips but no ffmpeg cannot encode anything, and says so
    monkeypatch.setattr(motion.shutil, "which", lambda name: "/usr/bin/sips" if name == "sips" else None)
    monkeypatch.setattr(motion.config, "find_tool", lambda cfg, name: None)
    ok, why = motion.supported()
    assert ok is False and "ffmpeg" in why


def test_a_push_too_slow_to_be_visible_is_refused():
    """A step that formats as 0.000000 would render a static frame while the manifest claimed a
    push-in. Refuse it instead of quietly producing a still labelled as movement."""
    with pytest.raises(motion.ContentError, match="too slow"):
        motion.zoom_filter(1280, 720, 90000)


def test_a_gap_in_the_numbering_is_refused(tmp_path):
    """ffmpeg reads the whole numbered sequence, so a gap silently shortens the video."""
    a = _png(tmp_path / "frame-0001.png", 320, 180, base)
    c = _png(tmp_path / "frame-0003.png", 320, 180, base)
    with pytest.raises(motion.ContentError, match="no gaps"):
        motion.frames_to_video(Fake(), [a, c], tmp_path / "out.mp4")


def test_a_stale_frame_in_the_directory_is_refused(tmp_path):
    """A frame nobody listed would still be encoded -- at whatever size it happens to be."""
    frames = [_png(tmp_path / f"frame-{n:04d}.png", 320, 180, base) for n in (1, 2)]
    _png(tmp_path / "frame-0003.png", 800, 600, base)
    with pytest.raises(motion.ContentError, match="stale frames"):
        motion.frames_to_video(Fake(), frames, tmp_path / "out.mp4")


def test_frames_from_two_directories_are_refused(tmp_path):
    a = _png(tmp_path / "one" / "frame-0001.png", 320, 180, base)
    b = _png(tmp_path / "two" / "frame-0002.png", 320, 180, base)
    with pytest.raises(motion.ContentError, match="one directory"):
        motion.frames_to_video(Fake(), [a, b], tmp_path / "out.mp4")


# ---------------------------------------------------------------- the real thing

REAL = sys.platform == "darwin" and shutil.which("ffmpeg")


def _striped_png(path, size, top, bottom):
    """A square PNG whose FIRST row is *top* and LAST row is *bottom*, grey between.

    `base.solid_png` writes one flat colour, which cannot show a crop: this can. Nothing about the
    picture is special -- it is only unmistakable.
    """
    import struct
    import zlib

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    rows = []
    for y in range(size):
        rgb = top if y == 0 else (bottom if y == size - 1 else (128, 128, 128))
        rows.append(b"\x00" + bytes(rgb) * size)
    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))
    return path


def _row_colour(ffmpeg, video, y, x=0):
    """The colour of one pixel of the first frame, read straight back out of ffmpeg.

    `format=rgb24` comes FIRST because the encoded clip is yuv420p, which needs even dimensions: a
    one-pixel-tall crop of a yuv frame is refused outright.
    """
    import subprocess
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", str(video), "-vf",
                          f"format=rgb24,crop=1:1:{x}:{y}", "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return tuple(raw[:3])


@pytest.mark.skipif(not REAL, reason="needs a real ffmpeg to encode and re-read a frame")
def test_a_real_push_keeps_the_whole_picture(tmp_path):
    """The gate a code review said was missing: a REAL encode, on a picture whose top and bottom rows
    are unmistakable, proving the push letterboxes instead of cover-cropping.

    This is not theoretical. Every picture this app produces is square, so the earlier
    `force_original_aspect_ratio=increase` + `crop` scaled a 1024² diagram to 2560² and then cut it
    to 2560x1440 -- silently discarding the top and bottom 22%, title and bottom labels included,
    while the manifest still said "slow push-in per slide". Substring assertions on the filter could
    not see that; only the frame can.
    """
    import subprocess

    ffmpeg = shutil.which("ffmpeg")
    picture = _striped_png(tmp_path / "slide.png", 256, (255, 0, 0), (0, 255, 0))
    out = tmp_path / "clip.mp4"
    subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-loop", "1",
                    "-i", str(picture), "-vf", motion.zoom_filter(320, 180, 1.0),
                    "-t", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)], check=True)
    # The picture's own first and last rows are still in the frame, so nothing was cropped away.
    # Compared by channel ORDER, not brightness: the encode is yuv420p and dims the colours.
    # x=160 is the middle of the 320-wide frame, where the picture sits; x=0 is the letterbox bar.
    top, bottom = _row_colour(ffmpeg, out, 0, x=160), _row_colour(ffmpeg, out, 179, x=160)
    assert top[0] > top[1] + 30 and top[0] > top[2] + 30, f"the picture's top row is gone: {top}"
    assert bottom[1] > bottom[0] + 30 and bottom[1] > bottom[2] + 30, f"its bottom row is gone: {bottom}"
    # and the sides are letterboxed, not stretched to the edge
    assert _row_colour(ffmpeg, out, 90, x=0) == (0, 0, 0), "expected a letterbox bar down the side"
