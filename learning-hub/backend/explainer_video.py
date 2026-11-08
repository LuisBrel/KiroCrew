"""The step-by-step explainer as a file: the card's own frames, encoded into one mp4.

``explainer.py`` draws one authored frame per step and the card plays them in the browser; a learner
who wants to keep the walkthrough, or watch it away from the app, has had nothing to download. This
is the missing half: the same frames, held ``HOLD`` seconds each, in one mp4 beside them.

Nothing here invents a pixel and no model is involved. The road map and each step's own caption are
exactly what the study guide's own SVG engine drew for that step -- ``explainer.road_map`` builds the
spec, the engine renders it, and the frames are that output, rasterised and held. The exact
equations are NOT in these frames: they stay in the card as MathML (``explainer.frames_view``),
because a formula baked into a picture cannot be read aloud by a screen reader, copied or checked.

So this is a teaching aid, not a scene, and it is never registered as generated video: the manifest
says ``generated_video: false`` and nothing here touches Learning Protocol's media catalogue. The
owner's 2026-09-14 rule permits compositing exact labels and captions, and forbids passing a still
(or a camera move over one) off as scene animation -- which is why the frames are the app's own and
the manifest says plainly what they are.

``status()`` answers whether this machine can render one at all; ``render(spec, out_dir)`` writes
only inside ``out_dir``: ``frame-%04d.svg`` and ``frame-%04d.png`` per step, then ``explainer.mp4``
and the honest ``explainer.json``. Every subprocess goes through the app's runner (``run``).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import explainer
import render_bridge
import svg_inline
from content import config as content_config
from content import motion, runner
from content.base import ContentError

#: How long each step's frame is held. The road map is meant to be READ, step by step: at 25 fps an
#: unslowed sequence is gone before a learner can read the caption, which is the whole point.
HOLD = 2.5
KIND = "explainer-road-map"
OUT = "explainer.mp4"
MANIFEST = "explainer.json"

_SVG_ROOT = re.compile(r"<svg\b[^>]*>")
# Either quote style: the engine writes double quotes today, and an SVG that used single quotes is
# still one this module must be able to size rather than refuse as if it had no size at all.
_SIDE = re.compile(r"""\b(width|height)=["']([^"']+)["']""")


def _engine():
    """The study guide's own SVG engine, or None when this copy of the app has none."""
    try:
        return render_bridge.load_engines().get("svg")
    except Exception:  # noqa: BLE001 - an engine that will not load is simply absent
        return None


def _side(root: str, name: str) -> int:
    """The root ``<svg>`` element's own ``width``/``height`` in whole pixels; refuse anything else.

    The canvas is measured from the frames themselves rather than assumed, because the road map
    grows a line taller as more steps are revealed -- so a size that cannot be read exactly is
    refused instead of guessed at, and the frames stay the engine's own picture size.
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


def status():
    """``(ok, why)``: whether a road map can be drawn AND encoded here, and the plain sentence when
    it cannot. Names the one piece that is missing and why that stops the render."""
    ready, why = motion.supported()
    if not ready:
        return False, why
    if _engine() is None:
        return False, ("The study guide's SVG engine is not installed with this copy of Learning Hub, "
                       "so the road map cannot be drawn. The frames are that engine's own pictures, "
                       "and this route invents none, so there is nothing to encode without it.")
    return True, ""


def render(spec, out_dir, run=None) -> dict:
    """The explainer *spec* -> ``out_dir``: the frames, ``explainer.mp4`` and ``explainer.json``.

    Returns the manifest. Refuses (``ContentError``) an absent engine, a spec with no steps, one
    with more than ``explainer.MAX_STEPS`` steps, and a missing rasteriser or encoder -- all before
    anything that could write a frame.
    """
    steps = spec.get("steps") if isinstance(spec, dict) else None
    steps = steps if isinstance(steps, list) else []
    if not steps:
        raise ContentError("This explainer has no steps, so there is no frame to encode.")
    if len(steps) > explainer.MAX_STEPS:
        raise ContentError(f"An explainer carries at most {explainer.MAX_STEPS} steps; "
                           f"this one asks for {len(steps)}.")
    engine = _engine()
    if engine is None:
        raise ContentError("The study guide's SVG engine is not installed with this copy of Learning "
                           "Hub, so the road map cannot be drawn; nothing here invents a frame.")
    ready, why = motion.supported()
    if not ready:
        raise ContentError(why)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    # frames_to_video is handed the PATTERN frame-%04d.png and reads the whole sequence from this
    # folder, so a frame left behind by an earlier attempt would be encoded as part of this one.
    for stale in (*out.glob("frame-*.svg"), *out.glob("frame-*.png")):
        stale.unlink()

    svgs, sizes = [], []
    for k in range(1, len(steps) + 1):
        svg = engine.render(explainer.road_map(spec, k))
        root = _SVG_ROOT.search(svg)
        if root is None:
            raise ContentError("The engine drew something that is not an SVG, so frame "
                               f"{k} cannot be rasterised.")
        svgs.append(svg)
        sizes.append((_side(root.group(0), "width"), _side(root.group(0), "height")))
    # One canvas for the whole set: ffmpeg takes every frame at a single size, and the tallest
    # frame sizes them all. The canvas is grown INSIDE the SVG, anchored to the top left, rather
    # than padded onto the picture afterwards: the rasteriser pads centred (measured -- a 134-pixel
    # road map sat 33 pixels down a 234-pixel frame while a 194-pixel one sat at 13, so the drawing
    # climbed 20 pixels between two steps), and it never gets to resize anything this way either.
    canvas = (max(width for width, _ in sizes), max(height for _, height in sizes))
    canvas = ((canvas[0] + 1) // 2 * 2, (canvas[1] + 1) // 2 * 2)

    run = run or runner.run_command
    frames = []
    for k, raw in enumerate(svgs, 1):
        # Fit first, style second: the background plate is sized from the picture's own numbers, so
        # it has to be sized after the canvas is fixed or the last strip of the taller frames would
        # be left transparent -- which the encode turns black.
        svg = svg_inline.rasterisable(svg_inline.fitted(raw, *canvas))
        sheet = out / f"frame-{k:04d}.svg"
        sheet.write_text(svg, encoding="utf-8", newline="\n")
        frames.append(motion.svg_to_png(run, sheet, out / f"frame-{k:04d}.png"))
    # The app's own configured tool, not merely whatever is first on PATH: `tools.ffmpeg` exists so a
    # machine can name the binary it wants, and a caller that forgets to pass it silently ignores that
    # setting. None still falls back to PATH, which is what frames_to_video already does.
    video = motion.frames_to_video(run, frames, out / OUT, seconds_each=HOLD,
                                   ffmpeg=content_config.find_tool(content_config.load(), "ffmpeg"))

    manifest = {
        "schema_version": 1,
        "kind": KIND,
        "generated_video": False,
        "registered_in_video_catalogue": False,
        "title": str(spec.get("title") or spec.get("section_title") or "")[:300],
        "source": spec.get("source") if spec.get("source") in explainer.SOURCES else "worked-example",
        "steps": len(frames),
        "seconds_each": HOLD,
        "fps": motion.FPS,
        "width": canvas[0],
        "height": canvas[1],
        # From the frames that were written and the hold they were given, nothing else.
        "duration": round(len(frames) * HOLD, 6),
        "equations": "in the card (MathML); these frames carry the road map and each step's caption",
        "engine": f"{getattr(engine, '__name__', 'guide_html.svg')} (the study guide's own SVG engine; no model)",
        "file": video.name,
        "review_status": "candidate-requires-watching",
    }
    (out / MANIFEST).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                encoding="utf-8", newline="\n")
    return manifest
