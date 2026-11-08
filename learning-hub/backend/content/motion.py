"""Motion: giving a still frame the movement of a camera, and a set of frames the movement of an idea.

Before this module the app could only hold a picture still in a video. Two things it can do now,
and they are the same trick -- frames in, an mp4 out -- using tools that are already here:

* ``sips`` rasterises an authored SVG **at its own size** (a macOS system tool, like ffmpeg, so it
  costs no dependency). ``qlmanage`` also renders SVG but pads the result to a square, which would
  put a black bar under every diagram, so it is deliberately not used.
* ``ffmpeg`` does the camera push (``zoompan``) and the encoding.

**Nothing here invents a pixel.** The frames are authored -- the app's own SVG engine writes them --
and the motion is arithmetic over those frames. That is the whole reason an animated diagram can be
trusted where a generated video cannot: the labels, the numbers and the shapes are exactly the ones
that were drawn, frame after frame, and the same input always produces the same file.
"""
from __future__ import annotations

import math
import shutil
import sys
from pathlib import Path

from . import config
from .base import ContentError, png_size

#: A slow, careful pace. A still that moves too fast reads as a lurch, not as a camera.
FPS = 25
#: How far the camera pushes in over one shot. Ten percent is visible and stays comfortable.
ZOOM_AMOUNT = 0.10


def _sips() -> str:
    """The macOS SVG rasteriser, or a ContentError that says what is missing and why."""
    if sys.platform != "darwin":
        raise ContentError("Animating an SVG needs `sips`, which only macOS has; on another platform "
                           "render the frames to PNG another way and encode them with ffmpeg.")
    found = shutil.which("sips") or ("/usr/bin/sips" if Path("/usr/bin/sips").is_file() else "")
    if not found:
        raise ContentError("Animating an SVG needs `sips`, and this machine has no sips on PATH.")
    return found


def zoom_filter(width: int, height: int, seconds: float, *, fps: int = FPS,
                amount: float = ZOOM_AMOUNT) -> str:
    """One slow camera push over a still, as a single ffmpeg filter.

    The still is scaled up **first** and the push is a crop out of that larger copy. Zooming the
    original would resample the same few pixels and shimmer along every edge -- the classic
    Ken-Burns artefact -- and doubling is the cheapest scale that hides it.
    """
    if width <= 0 or height <= 0:
        raise ContentError("A frame needs a positive width and height")
    # Every number below becomes part of a filter expression, so refuse the ones that are not
    # real, positive, finite numbers instead of coercing them. `max(0.1, seconds)` used to turn a
    # zero, negative or NaN duration into a fast 0.1-second push while the manifest still said
    # "slow push-in per slide" -- the same mislabelling this module already refuses when the push
    # is too slow. A caller that hands us a string raised a bare TypeError past the ContentError
    # its own GUI catches, so the contract is checked here, once, for every caller.
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or seconds <= 0:
        raise ContentError("A camera push needs a positive, finite number of seconds")
    if isinstance(fps, bool) or not isinstance(fps, int) or fps <= 0:
        raise ContentError("A camera push needs a positive, whole frame rate")
    if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount <= 0:
        raise ContentError("A camera push needs a positive, finite zoom amount")
    frames = max(1, int(round(seconds * fps)))
    step = amount / frames
    # Guard the number that actually reaches ffmpeg, not the float it came from: a step of 4.4e-8 is
    # positive but formats as 0.000000, which would render a static frame while the manifest still
    # claimed a push-in. A slow shot is refused rather than mislabelled.
    rendered = f"{step:.6f}"
    if float(rendered) <= 0:
        raise ContentError("The push is too slow to be visible; shorten the shot or raise the amount")
    return (f"scale={width * 2}:{height * 2}:force_original_aspect_ratio=decrease,"
            f"pad={width * 2}:{height * 2}:(ow-iw)/2:(oh-ih)/2,"
            f"zoompan=z='1+{rendered}*on':d=1:"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={width}x{height}:fps={fps},"
            f"format=yuv420p")


def svg_to_png(run, svg_path, out_path, timeout: int = 120) -> Path:
    """Rasterise one authored SVG to a PNG at the SVG's own size. Raises rather than half-writing."""
    source, target = Path(svg_path), Path(out_path)
    if not source.is_file():
        raise ContentError(f"There is no frame to rasterise: {source.name}")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target.unlink()
    run([_sips(), "-s", "format", "png", str(source), "--out", str(target)], timeout=timeout)
    if not target.is_file() or target.stat().st_size == 0:
        raise ContentError(f"sips rendered nothing for {source.name}")
    return target


def frames_to_video(run, frames, out_path, *, fps: int = FPS, timeout: int = 900,
                    ffmpeg: str | None = None, seconds_each: float | None = None) -> Path:
    """A numbered PNG sequence -> one silent mp4, for a diagram animated frame by frame.

    The frames must all be the same size: ffmpeg would happily pad a mismatch into a stuttering
    clip, and a diagram whose parts jump between sizes is worse than one that does not move.

    ffmpeg is handed the PATTERN ``frame-%04d.png``, not a list, so it reads that whole numbered
    sequence from the directory -- it does not read the list it was given. A gap in the numbering, a
    stale extra frame, or a frame from a second directory would therefore silently shorten,
    substitute or lengthen the video instead of failing. Every one of those is checked here, because
    the alternative is a plausible-looking mp4 that is not the animation that was asked for.

    An existing file at *out_path* is replaced, never re-used: ffmpeg's ``-n`` refuses to overwrite
    and still exits 0, so the leftover file would satisfy the write check below and be reported as
    this render's video.

    *seconds_each* holds every frame for that long, for a sequence that is meant to be READ rather
    than to move: a diagram that fills in one authored step at a time would be gone in a blink at
    25 fps. It is expressed as the input rate (one picture every that many seconds) plus ``fps`` to
    normalise the stream, so the file is still an ordinary constant-rate h264 and no frame has to be
    copied into dozens of files on disk.
    """
    frames = [Path(frame) for frame in frames]
    if not frames:
        raise ContentError("A video needs at least one frame")
    parent = frames[0].parent
    for frame in frames:
        if frame.parent != parent:
            raise ContentError("Every frame must sit in one directory; ffmpeg reads the numbered "
                               f"sequence from one place, and {frame.parent} is not {parent}")
        if not frame.is_file() or frame.stat().st_size == 0:
            raise ContentError(f"Frame {frame.name} is missing or empty")
    for index, frame in enumerate(frames, 1):
        if frame.name != f"frame-{index:04d}.png":
            raise ContentError(f"The frames must be named frame-0001.png upward with no gaps; "
                               f"{frame.name} is not frame-{index:04d}.png")
    on_disk = sorted(parent.glob("frame-*.png"))
    if len(on_disk) != len(frames):
        raise ContentError(f"{parent} holds {len(on_disk)} frame-*.png files but {len(frames)} were "
                           "given; ffmpeg would encode the whole sequence, stale frames and all")
    sizes = {png_size(frame) for frame in frames}
    if len(sizes) != 1:
        raise ContentError(f"The frames are not all the same size: {sorted(sizes)}")
    width, height = sizes.pop()
    ffmpeg = ffmpeg or shutil.which("ffmpeg")
    if not ffmpeg:
        raise ContentError("ffmpeg is not on PATH; set tools.ffmpeg in data/content/config.json "
                           "and pass it in.")
    if seconds_each is not None:
        if type(seconds_each) not in (int, float) or not 0 < seconds_each <= 60:
            raise ContentError("seconds_each must be a number of seconds from 0 to 60")
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    # `-y` with the target removed first, never `-n`, for the reason in the docstring; svg_to_png
    # replaces its own output the same way.
    if target.exists():
        target.unlink()
    rate = str(fps) if seconds_each is None else f"{1 / seconds_each:.6f}"
    # The hold is a rate, so the stream has to be stretched back to `fps` for ordinary players.
    hold = "" if seconds_each is None else f"fps={fps},"
    run([ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
         "-framerate", rate, "-i", str(frames[0].parent / "frame-%04d.png"),
         "-vf", f"{hold}scale={width}:{height}:flags=lanczos,format=yuv420p",
         "-c:v", "libx264", "-crf", "18", "-movflags", "+faststart", str(target)], timeout=timeout)
    if not target.is_file() or target.stat().st_size == 0:
        raise ContentError("ffmpeg wrote no video")
    return target


def supported() -> tuple[bool, str]:
    """Whether motion can run here, and the sentence to show when it cannot."""
    if sys.platform != "darwin":
        return False, "Animated SVG frames need macOS sips; elsewhere use PNG frames and ffmpeg."
    has_sips = bool(shutil.which("sips") or Path("/usr/bin/sips").is_file())
    if not has_sips:
        return False, "sips is missing, so an SVG cannot be turned into frames on this machine."
    has_ffmpeg = bool(shutil.which("ffmpeg") or config.find_tool(config.load(), "ffmpeg"))
    if not has_ffmpeg:
        return False, "ffmpeg is missing, so the frames could not be encoded into a video."
    return True, ""
