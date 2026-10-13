"""Narrated-slides backend: still images plus narration, muxed with ffmpeg.

Output kind is ``narrated-slides``. It is never registered as generated video:
nothing here writes to Learning Protocol's media catalogue or its ``output/``
folder, and every manifest says ``generated_video: false`` (R13 ruling on the
owner's 2026-09-14 video-model-only rule, A4 D1). Slide images come from
completed image jobs of the same course, or are a plain colour card.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from . import config, jobs, motion, registry, runner
from .base import ContentError, make_status, solid_png
from .narration import ffmpeg_fix, srt

KIND = "narrated-slides"
LABEL = "Narrated slides - not generated video"
WIDTH, HEIGHT = 1280, 720


def _fit() -> str:
    """The still as it has always been framed: the whole picture, letterboxed, never cropped."""
    return (f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
            f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,format=yuv420p")


def hex_rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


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
