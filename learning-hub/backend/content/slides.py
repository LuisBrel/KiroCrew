"""Narrated-slides backend: still images plus narration, muxed with ffmpeg.

Output kind is ``narrated-slides``. It is never registered as generated video:
nothing here writes to Learning Protocol's media catalogue or its ``output/``
folder, and every manifest says ``generated_video: false`` (R13 ruling on the
owner's 2026-09-14 video-model-only rule, A4 D1). Slide images come from
completed image jobs of the same course, or are a plain colour card.

A deck may also be asked for **silently** (``spec["silent"]``), which is the other half of
this backend: the narration is not spoken and no slide image is used either. Each slide
becomes ONE frame drawn by the study guide's own SVG engine and carrying that slide's own
words -- ``svg_inline`` folds the engine's stylesheet into presentation attributes so ``sips``
can rasterise the picture, and ``motion.frames_to_video`` holds every frame for
``SILENT_SECONDS``. Nothing is invented: the words are the script's and the picture is the
engine's. So a silent deck is written without audio at all -- no ``narration.wav`` and no
``.srt`` -- the manifest says ``"audio": null``, and its ``duration`` is measured back off the
finished file rather than derived from the hold. Nothing on the narrated path changes.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import sys
from pathlib import Path

from . import config, jobs, motion, registry, runner
from .base import ContentError, make_status, solid_png
from .narration import ffmpeg_fix, srt

KIND = "narrated-slides"
LABEL = "Narrated slides - not generated video"
#: What a silent deck says it is. "Narrated" would be a plain lie about a deck with no voice at
#: all: its words are read on the slide, so the label names that instead.
SILENT_LABEL = "Slide deck, no narration - not generated video"
WIDTH, HEIGHT = 1280, 720
#: How long each slide of a silent deck is held. A silent deck has nothing spoken, so there are
#: no cue times to take a duration from -- no audio track decides how long a slide stays on
#: screen. Six seconds is the pace that is left: long enough to read a sentence or two, short
#: enough to keep the deck moving. The manifest records the hold each frame was given.
SILENT_SECONDS = 6.0

_SVG_ROOT = re.compile(r"<svg\b[^>]*>")
# Either quote style, like the explainer's own frames: the engine writes double quotes today, and
# an SVG that used single quotes is still one this module must be able to size.
_SIDE = re.compile(r"""\b(width|height)=["']([^"']+)["']""")


def _fit() -> str:
    """The still as it has always been framed: the whole picture, letterboxed, never cropped."""
    return (f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
            f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,format=yuv420p")


def hex_rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def _engine():
    """The study guide's own SVG engine, or None when this copy of the app has none."""
    try:
        import render_bridge
        return render_bridge.load_engines().get("svg")
    except Exception:  # noqa: BLE001 - an engine that will not load is simply absent
        return None


def _side(root: str, name: str) -> int:
    """The root ``<svg>`` element's own ``width``/``height`` in whole pixels; refuse anything else.

    The canvas is measured from the frames themselves rather than assumed, exactly as the
    explainer's own frames are: a size that cannot be read exactly is refused instead of guessed
    at, and the rasteriser is never asked to resize anything either.
    """
    value = dict(_SIDE.findall(root)).get(name, "")
    try:
        number = float(value)
    except ValueError:
        number = -1.0
    if number <= 0 or number != int(number):
        raise ContentError(f"The engine drew a frame with no whole-pixel {name} ({value!r}); "
                           "a frame that cannot be sized exactly is refused rather than guessed at.")
    return int(number)


def slide_words(slide) -> str:
    """The slide's own words: the script's ``narration``, which is what that slide says."""
    return " ".join(str(slide.get("narration") or slide.get("text") or "").split())


def frame_spec(title, slide, index, count):
    """The visual spec of frame *index*: the deck's own title above the slide's own words.

    Drawn by the study guide's own SVG engine, in its own title-with-one-card shape, so a silent
    slide is the same picture vocabulary as every other diagram this app makes and the words
    inside it are the slide's own rather than a caption written around them.
    """
    text = slide_words(slide)
    return {"kind": "concept_map",
            "root": str(title or "").strip() or f"Slide {index} of {count}",
            "title": f"Slide {index} of {count}",
            "alt_text": text,
            "nodes": [{"label": text or f"Slide {index}"}]}


class NarratedSlides:
    name = KIND
    engine = "ffmpeg-slides"

    def __init__(self, run=None):
        self.run = run or runner.run_command

    def status(self):
        cfg = config.load()
        missing = [tool for tool in ("ffmpeg", "ffprobe") if not config.find_tool(cfg, tool)]
        narration = registry.get("narration").status()
        if narration["state"] == "unsupported-platform":
            return make_status(self.name, self.engine, "unsupported-platform",
                               "Needs narration: " + narration["detail"], narration["fix"])
        if missing:
            return make_status(self.name, self.engine, "not-installed",
                               " and ".join(missing) + " not on PATH; they mux and check the slides.", ffmpeg_fix())
        if narration["state"] != "ready":
            return make_status(self.name, self.engine, narration["state"],
                               "Needs narration: " + narration["detail"], narration["fix"])
        return make_status(self.name, self.engine, "ready",
                           f"Still images plus {narration['engine']} narration. {LABEL}; never registered "
                           "in the video catalogue."
                           + (" Slides will move (a slow camera push)."
                              if cfg["slides"]["motion"] else ""))

    def _image(self, slide, course_id, out, index):
        if "image_job" in slide:
            source = jobs.job_dir(course_id, slide["image_job"]) / "image.png"
            if not source.is_file() or jobs.sha256(source) != slide["image_sha256"]:
                raise ContentError(f"The image for slide {slide['id']} changed or is missing")
            return source
        card = out / f"slide-{index:03d}.png"
        card.write_bytes(solid_png(WIDTH, HEIGHT, hex_rgb(slide.get("color", "#1f2937"))))
        return card

    def _probe(self, ffprobe, path, timeout):
        """The check LP's probe_video makes, through this backend's runner."""
        result = self.run([ffprobe, "-v", "error", "-show_entries",
                           "stream=codec_type,width,height:format=duration", "-of", "json", path], timeout=timeout)
        try:
            data = json.loads(result.stdout or "{}")
            duration = float(data.get("format", {}).get("duration", 0))
        except (TypeError, ValueError):
            raise ContentError("Cannot read the narrated-slides file back") from None
        if not math.isfinite(duration) or duration <= 0 or not any(
                stream.get("codec_type") == "video" and stream.get("width", 0) > 0 and stream.get("height", 0) > 0
                for stream in data.get("streams", [])):
            raise ContentError("The narrated-slides file has no non-empty video stream")
        return duration

    def render(self, spec, out_dir):
        if spec.get("silent"):
            return self._silent(spec, out_dir)
        out = Path(out_dir)
        cfg = config.load()
        ffmpeg, ffprobe = config.find_tool(cfg, "ffmpeg"), config.find_tool(cfg, "ffprobe")
        if not ffmpeg or not ffprobe:
            raise ContentError(f"ffmpeg and ffprobe are required ({ffmpeg_fix()})")
        timeout = cfg["jobs"]["timeout"]
        slides = spec["slides"]
        lines = [{"id": slide["id"], "text": slide["narration"], "voice": spec["voice"]} for slide in slides]
        audio = registry.get("narration").speak(lines, spec["language"], out, engine=spec["engine"],
                                                rate=spec["rate"], tail_silence=spec["tail_silence"],
                                                stem="slide", joined="narration")
        # `-y`, never `-n`: ffmpeg refuses to overwrite an existing file with `-n` and still exits 0,
        # so a previous attempt's clip left in this folder would be handed back as this render's
        # output -- and the probe below would happily measure it. A re-render replaces.
        quiet = [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
        clips = []
        for index, (slide, cue) in enumerate(zip(slides, audio["cues"]), 1):
            clip = out / f"clip-{index:03d}.mp4"
            clip.unlink(missing_ok=True)
            # A slide changes only if `slides.motion` says so, and that setting is OFF by default on
            # purpose: VIDEO_MODEL_ONLY.md bans "slideshows or camera motion over a still image" as a
            # substitute for scene animation, so moving a slide is the owner's call to make, not a
            # default this backend may quietly take. With the setting off the picture is fitted
            # exactly as it always was.
            seconds = max(0.5, float(cue["end"]) - float(cue["start"]))
            view = (motion.zoom_filter(WIDTH, HEIGHT, seconds) if cfg["slides"]["motion"]
                    else _fit())
            self.run(quiet + ["-loop", "1", "-i", self._image(slide, spec["course_id"], out, index),
                              "-i", out / cue["audio_path"], "-vf",
                              view, "-c:v", "libx264", "-crf", "18", "-c:a", "aac", "-b:a", "160k",
                              "-shortest", clip],
                     timeout=timeout)
            clips.append(clip.name)
        listing = out / "clips.concat.txt"
        listing.write_text("".join(f"file '{name}'\n" for name in clips), encoding="utf-8", newline="\n")
        video = out / f"{KIND}.mp4"
        video.unlink(missing_ok=True)
        self.run(quiet + ["-f", "concat", "-safe", "1", "-i", listing, "-c", "copy",
                          "-movflags", "+faststart", video], timeout=timeout)
        duration = self._probe(ffprobe, video, timeout)
        (out / f"{KIND}.srt").write_text(srt(audio["cues"]), encoding="utf-8", newline="\n")
        manifest = {"schema_version": 1, "kind": KIND, "label": LABEL, "generated_video": False,
                    "registered_in_video_catalogue": False,
                    "motion": "slow push-in per slide" if cfg["slides"]["motion"] else "still",
                    "title": spec.get("title", ""),
                    "language": spec["language"], "engine": spec["engine"], "voice": spec["voice"],
                    "duration": duration, "width": WIDTH, "height": HEIGHT,
                    "slides": [{"id": slide["id"], "image": slide.get("image_job") or slide.get("color", "#1f2937"),
                                "start": cue["start"], "end": cue["end"]}
                               for slide, cue in zip(slides, audio["cues"])],
                    "review_status": "candidate-requires-watching"}
        (out / "slides.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                         encoding="utf-8", newline="\n")
        return {"video": f"{KIND}.mp4", "subtitles": f"{KIND}.srt", "audio": "narration.wav",
                "manifest": "slides.json"}

    def _silent(self, spec, out_dir):
        """The deck's own words as frames, held ``SILENT_SECONDS`` each, in one silent mp4.

        Refusals come first and before anything that could write a frame: a deck with no slides, a
        copy of the app with no study-guide SVG engine, and a machine without the tools this needs.
        A frame whose size cannot be read exactly is refused rather than guessed at, and a set of
        frames that does not come back one size is refused by the encoder itself (its own message
        names the sizes) rather than padded into a stuttering clip.
        """
        import svg_inline   # backend/svg_inline.py, the same restyling the explainer's frames use

        cfg = config.load()
        slides = spec.get("slides")
        slides = slides if isinstance(slides, list) else []
        if not slides:
            raise ContentError("This deck has no slides, so there is no word to draw.")
        engine = _engine()
        if engine is None:
            raise ContentError("The study guide's SVG engine is not installed with this copy of "
                               "Learning Hub, so the slides' own words cannot be drawn; nothing here "
                               "invents a frame.")
        # What a silent deck actually needs, asked directly rather than through `motion.supported()`:
        # that answers for the camera push and reads ffmpeg from PATH only, while this render uses the
        # app's own configured tool -- so it would refuse a deck on a machine whose ffmpeg is configured
        # in `tools.ffmpeg` instead of sitting on PATH (measured), and its sentence is about frames
        # moving rather than about a deck. Each missing piece is named here instead.
        # Asked exactly as the rasteriser asks it (`motion._sips` falls back to /usr/bin/sips), so a
        # Mac with the tool present but not on PATH is not refused a deck it could draw.
        sips = shutil.which("sips") or ("/usr/bin/sips" if Path("/usr/bin/sips").is_file() else "")
        if sys.platform != "darwin" or not sips:
            raise ContentError("A silent deck draws each slide with sips, the macOS rasteriser, and "
                               + ("this is not macOS." if sys.platform != "darwin"
                                  else "this machine has no sips on PATH."))
        ffprobe = config.find_tool(cfg, "ffprobe")
        if not ffprobe:
            raise ContentError(f"ffprobe is required to measure the finished deck ({ffmpeg_fix()})")
        # The app's own configured tool, not merely whatever is first on PATH: `tools.ffmpeg` exists
        # so a machine can name the binary it wants, and asking PATH alone refused decks on a machine
        # whose ffmpeg is configured instead (measured).
        ffmpeg = config.find_tool(cfg, "ffmpeg")
        if not ffmpeg:
            raise ContentError("A silent deck needs ffmpeg to encode its frames; it is not on PATH and "
                               f"tools.ffmpeg is not set ({ffmpeg_fix()})")
        timeout = cfg["jobs"]["timeout"]

        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        # frames_to_video is handed the PATTERN frame-%04d.png and reads the whole numbered sequence
        # from this folder, so a frame left behind by an earlier attempt would be encoded as part of
        # this one.
        for stale in (*out.glob("frame-*.svg"), *out.glob("frame-*.png")):
            stale.unlink()

        title = str(spec.get("title") or "")
        svgs, sizes = [], []
        for index, slide in enumerate(slides, 1):
            svg = engine.render(frame_spec(title, slide, index, len(slides)))
            root = _SVG_ROOT.search(svg)
            if root is None:
                raise ContentError("The engine drew something that is not an SVG, so slide "
                                   f"{index} cannot be rasterised.")
            svgs.append(svg)
            sizes.append((_side(root.group(0), "width"), _side(root.group(0), "height")))
        # One canvas for the whole set, exactly as the explainer's frames get one: ffmpeg takes every
        # frame at a single size and the tallest slide sizes it. The canvas is grown INSIDE the SVG
        # (svg_inline.fitted), anchored to the top left, so the rasteriser is never asked to pad or
        # to resize anything.
        canvas = (max(width for width, _ in sizes), max(height for _, height in sizes))
        # An even canvas, because the encode is yuv420p and libx264 refuses an odd dimension outright:
        # the engine's card is 188 px plus 21 per wrapped line, so its height is odd as often as not
        # (measured: 6 of 15 sampled sentences), and an odd deck failed to encode at all -- "height not
        # divisible by 2", with a zero-byte mp4 left behind. Rounding UP costs one row of the guide's
        # own paper at the bottom and nothing else.
        canvas = ((canvas[0] + 1) // 2 * 2, (canvas[1] + 1) // 2 * 2)

        frames = []
        for index, raw in enumerate(svgs, 1):
            # Fit first, style second: the background plate is sized from the picture's own numbers,
            # so it has to be sized after the canvas is fixed -- otherwise the last strip of a taller
            # frame would be left transparent, which the encode turns black.
            fitted = svg_inline.rasterisable(svg_inline.fitted(raw, *canvas))
            sheet = out / f"frame-{index:04d}.svg"
            sheet.write_text(fitted, encoding="utf-8", newline="\n")
            frames.append(motion.svg_to_png(self.run, sheet, out / f"frame-{index:04d}.png"))
        # The canvas is what the frames were fitted to; this is what they actually came out as. The
        # manifest states the measurement, not the request, so a rasteriser that disagreed with the
        # picture could not put a number in the manifest that no frame has.
        measured = {motion.png_size(frame) for frame in frames}
        if len(measured) != 1:
            raise ContentError(f"The frames came out at more than one size ({sorted(measured)}); ffmpeg "
                               "takes the set at a single size and would refuse it.")
        width, height = measured.pop()
        video = motion.frames_to_video(self.run, frames, out / f"{KIND}.mp4",
                                       seconds_each=SILENT_SECONDS, ffmpeg=ffmpeg)
        # The duration is the finished file's own, measured with ffprobe through the same probe the
        # narrated path uses. The number the slides and the hold imply is what the file was ASKED
        # for, not what it holds, so it is never the number written down.
        duration = self._probe(ffprobe, video, timeout)
        manifest = {"schema_version": 1, "kind": KIND, "label": SILENT_LABEL, "silent": True,
                    "generated_video": False, "registered_in_video_catalogue": False,
                    "title": title, "language": spec.get("language", ""),
                    # Nothing was spoken, so no narration.wav and no .srt exist beside this file and
                    # the manifest says so rather than leaving the field out for a reader to fill in.
                    "audio": None,
                    "engine": f"{getattr(engine, '__name__', 'guide_html.svg')} (the study guide's own "
                              "SVG engine; no model)",
                    "seconds_each": SILENT_SECONDS, "fps": motion.FPS,
                    "width": width, "height": height, "duration": duration,
                    "file": video.name,
                    "slides": [{"id": slide.get("id"), "text": slide_words(slide),
                                "frame": f"frame-{index:04d}.png", "seconds": SILENT_SECONDS}
                               for index, slide in enumerate(slides, 1)],
                    "review_status": "candidate-requires-watching"}
        (out / "slides.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                         encoding="utf-8", newline="\n")
        return {"video": f"{KIND}.mp4", "manifest": "slides.json"}
