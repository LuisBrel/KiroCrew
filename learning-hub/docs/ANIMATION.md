# Animation in the Learning Hub app

Why this file exists: the 0.13.8 entry ended with "See `docs/` and the walkthrough artefacts" and
no such document had been written, so the reference dangled. This is the document it meant. It
records the owner's ruling that governs every animation route, the routes that were actually
weighed and what each one really costs, the prototype and model evidence that exists today, and
the one decision that is still the owner's to make.

## The owner's ruling (2026-09-14), quoted verbatim

From the bundled `learning-protocol/docs/learning-media/VIDEO_MODEL_ONLY.md`, under **Hard rule**:

> All newly produced character performances, scenes and animated concept illustrations must use a
> video-generation model. Never substitute hand drawing, LLM-written SVG/canvas art, procedural
> puppets, scripted rigs, drawing APIs, slideshows or camera motion over a still image as scene
> animation. A video model may generate a cartoon/anime visual style; the ban concerns the creation
> route, not the appearance.

The paragraph immediately after it (line 7 of that file) is the permission this app's routes are
measured against:

> Code may orchestrate models, edit footage, composite exact labels/equations, add captions,
> synchronize reviewed narration and provide interactive controls. Exact static mathematical
> plots/tables and document typography remain educational tools, not a fallback animated scene. Do
> not delete course books, learner records, numerical exercises or historical evidence.

And the sentence that makes a missing capability a *stopped* capability rather than a substituted
one:

> No accepted model adapter means unavailable, not a silent drawing fallback. Poor model output
> means reject, simplify the shot or retry a permitted model. It does not authorize switching back
> to drawing. Provider spending, downloads and publication retain their existing authorization
> boundaries.

## Where each route sits against that ruling

The ruling bans two different things and permits a third, so the question for any route is which
one it is:

- **Scene animation** — character performances, scenes, animated concept illustrations. A
  video-generation model must make it. Hand drawing, authored SVG/canvas art, rigs, slideshows and
  camera motion over a still are all banned *as scene animation*.
- **Compositing exact material** — code may composite exact labels and equations, add captions and
  synchronize reviewed narration. Exact static plots, tables and document typography stay
  educational tools, not an animated scene.
- **Unavailable** — no adapter means unavailable. It never means silently falling back to drawing.

Two consequences for this app:

1. A **narrated slide deck is not a scene animation**, and this app has never pretended otherwise:
   the `narrated-slides` kind is its own honest kind, its manifest says `generated_video: false`,
   and it is never written to Learning Protocol's media catalogue. Giving that deck a **camera push
   over a still image** is, however, the ruling's own phrase — which is why it is off until the
   owner says otherwise (see "The open decision" below) and not a default any backend takes.
2. **Frames the app authored itself are compositing, not drawing at render time.** The
   camera-push and frames-to-video routes below never draw a scene: they move and encode frames
   that were authored as content, exactly as document typography and exact plots are authored. That
   is the band `motion.py` is built to sit in, and why it produces the same bytes for the same
   input where a diffusion model cannot.

## Routes considered, and what each really costs

| Route | What it is | Real dependency cost | Status |
| --- | --- | --- | --- |
| ffmpeg-only motion | `sips` rasterises authored SVG frames, `ffmpeg` moves and encodes them | **zero new dependencies** — both are system tools this app already requires, and `motion.supported()` refuses the route when either is missing | implemented in `backend/content/motion.py`, unit-tested |
| Manim CE | element-level diagram animation in Python | **one pip dependency, MIT licence**; wants `Text` because this machine has no LaTeX | not installed, not needed for any shipped kind |
| MiniMax H3 (image-to-video) | the installed video model, through ComfyUI | **already installed**; no new dependency; non-deterministic and minutes of sampling per clip | installed; route test run 2026-10-13, verdict below |
| Node build chains (Remotion, Motion Canvas, three.js) | animation as a web build | a Node toolchain, and a browser in the render path | rejected |
| Puppeteer / headless browser | render by screenshotting a page | a browser in the render path | rejected |
| PyMuPDF | PDF-side rasterising | AGPL licence | rejected |
| Pillow as an encoder | write the motion with Pillow | writes no mp4 | rejected |

The reason to prefer the cheap route is not thrift. Every dependency is a thing that can be missing
on a learner's machine, and every licence is a thing that can be wrong for what they do with the
result. Zero-dependency ffmpeg motion is also **deterministic** — the same frames always encode to
the same bytes — which is what lets a finished clip be reviewed and named by hash. A diffusion model
cannot promise that, so its output stays a candidate by construction.

## What is implemented today

- **`backend/content/motion.py`** — the whole engine, and nothing here invents a pixel:
  - `zoom_filter(width, height, seconds)` — one slow camera push as a single ffmpeg filter, ramped
    on the output frame number so a longer shot moves more slowly rather than faster. It scales the
    still **up** first and crops the push out of that bigger copy, which is what hides the
    Ken-Burns shimmer. It letterboxes (never cover-crops) so a square diagram keeps its title and
    its bottom labels.
  - `svg_to_png` — rasterises an authored SVG **at its own size** with `sips`. `qlmanage` also
    renders SVG but pads the result to a square, which would put a black bar under every diagram,
    so it is deliberately not used.
  - `frames_to_video` — a numbered PNG sequence to one silent mp4. ffmpeg is handed the pattern
    `frame-%04d.png`, so it reads the whole sequence from the directory and not the list it was
    given; the function therefore checks that the caller supplied a contiguous `frame-0001.png`
    upward sequence in one directory with nothing stale beside it, and refuses rather than encoding
    a plausible-looking video of the wrong frames.
  - `supported()` — the sentence to show a learner when this machine cannot run the route.
- **`backend/content/slides.py`** — the narrated-slides backend uses the push **only** when
  `slides.motion` is true. Its manifest records `"motion": "still"` or `"slow push-in per slide"`,
  and `generated_video` stays `false` either way, because moving a slide does not make it generated
  video.
- **`slides.motion`** in `data/content/config.json` — **false by default**, and validated as a real
  boolean so a truthy typo (`"yes please"`) cannot switch the route on. The reasoning is written
  beside it in `backend/content/config.py` so it cannot be lost.

## Verified prototype evidence (2026-10-13)

The mechanism was built end to end once, by hand, before any of it was wired into a backend:

- **24 authored SVG frames** → `svg_to_png`/`sips` (**0.37 s total**) → `ffmpeg` → a real
  **900×480 H.264 mp4**. Probed afterwards: `h264`, 900×480, `nb_frames=24`, `duration=2.000000 s`
  — about **1 s of compute for 2 s of motion**, plus a GIF.
- **Element-level motion confirmed frame by frame**: a kernel window slides left to right across the
  diagram and the caption changes under it. The labels are the ones that were drawn, in every frame.
- Artefacts kept on the owner's machine, beside the other walkthrough evidence rather than in this
  repository: `lh-walkthrough/70-animation-prototype.mp4` and `70-animation-prototype.gif`, with
  `71-animation-last-frame.png`. The folder is the owner's walkthrough folder and stays outside the
  checkout.

This is evidence that the *mechanism* is real. It is not an accepted teaching artefact, and nothing
built from it has been registered anywhere.

## The local video-model route: tested, with its verdict

The owner's permitted route for generated footage is the installed local video model. It was
exercised once, on 2026-10-13, because a ruling about generated footage should rest on a file that
exists rather than on an inventory entry.

- **What ran** — MiniMax H3 image-to-video through the ComfyUI server at `127.0.0.1:8000`: the
  installed `minimax_h3_fl2va_pruned_int8_convrot.safetensors` with its 4-step LoRA, 832×480,
  `length=124` frames (24 fps), fixed seed, a text-free prompt, and a still first frame that was a
  deliberately unforgiving test image — a dark technical diagram carrying a title, `A`/`B`/`C`
  labels, a numeric annotation (`x = 0.00  y = 1.00  m = 2.5 kg  r = 3.14`) and a 14-pixel caption.
- **What came out** — a real file that plays, in **564 s** (~9 min 24 s) of wall clock:
  `832x480`, H.264 `yuv420p`, 24 fps, **124 frames**, 5.167 s, with an AAC audio stream at 32 kHz
  stereo. The audio stream exists but is **effectively silent** (`mean_volume: -91.0 dB,
  max_volume: -80.8 dB`), so the workflow's joint audio output produced nothing usable here.
- **The verdict: not usable for teaching a diagram.** The title and the `A`/`B`/`C` labels survived
  and stayed legible, but the **numeric annotation drifted** — `m = 2.5` became `m = 2.4` and
  `r = 3.14` became `r = 3.13` by the last frame — a hallucinated arc appeared, the circle kept
  floating off position, and the 14-pixel caption degraded further into an illegible blur. A learner
  reading a number at two different moments would read two different numbers.

That result reinforces the ruling rather than contradicting it: labels and numbers that must be
*exactly* right belong in compositing (line 7), and generated footage is for the parts where a
model's invention is the point — atmospheric and scene inserts. This route stays open and unretired
for that use; it is simply not the way to animate a diagram that carries numbers.

## The open decision

`slides.motion` is off, and **this document does not decide it** — the owner does. The engine is
built and tested either way, so the answer is a policy choice, not a rebuild. Exactly one of:

1. **Let narrated slides move** — set `slides.motion: true` in `data/content/config.json` and record
   the reasoning in this file. The built, tested route becomes live: a slow camera push per slide,
   still declared `generated_video: false` and still never registered in the video catalogue.
   Argument for: a narrated deck is its own honest kind and never claims to be scene animation.
   Argument against: "camera motion over a still image" is the ruling's own phrase.
2. **Keep slides still, and build animation as a new content kind** — this is the conservative
   reading. `slides.motion` stays `false`, and animation ships instead as a separate kind classified
   under line 7's "composite exact labels/equations" band: authored frames only, `generated_video:
   false`, and never registered in the video catalogue. The integration map for a new kind already
   exists (the declaration sites, the tests that pin the kind lists, and the wiring checklist
   recorded in the install ledger).
3. **Route all motion through the installed video model** — close the authored-frame route entirely
   and make every animation a generated clip. The route works but is non-deterministic, minutes per
   clip, and drifted the numbers in its own test above.

Until the owner answers, `slides.motion` stays `false`: the app ships a still, and the manifest says
so. The switch lives in one place, `data/content/config.json` (`"slides": {"motion": false}`),
validated by `backend/content/config.py` and asserted by `tests/test_content_slides.py`.

## Known limits of the engine as shipped

An independent read-only review of `motion.py`, `slides.py`, `config.py` and their tests returned
**no-ship for turning motion on** — the camera push and the sequence guards were rated sound, and the
switch is off, so nothing below is live. They are recorded here because a limit nobody wrote down is
a limit somebody will trip over.

- **Fixed in 0.13.9:** `frames_to_video` could hand back a *stale* mp4. ffmpeg's `-n` refuses to
  overwrite an existing file and still exits **0** (measured, not assumed), so an old file passed the
  "did it write a video" check. Both it and the narrated-slides backend now remove the target and pass
  `-y`, and tests pin it.
- **A flat colour card has nothing to push in on.** With `slides.motion: true`, a slide that is only a
  colour card (no image job) encodes frames that are byte-identical, while the manifest still says
  `"slow push-in per slide"`. Fix this before choosing option 1: the honest manifest for such a slide
  is a still.
- **`motion.supported()` disagrees with the backend that would use it.** It resolves ffmpeg from PATH
  only (ignoring `tools.ffmpeg`), and it additionally demands `sips`, which the camera-push route does
  not need. `slides.status()`/`config.find_tool()` is the readiness answer the app actually shows. The
  function has no caller in the app today; it is documentation-with-tests until a kind calls it.
- **`frames_to_video` takes the ffmpeg path as an argument** rather than reading `tools.ffmpeg` itself.
  No backend calls it yet, so this is a wiring note for whoever builds the kind that does.
- **`base.png_size` reads 24 header bytes**, so a *truncated* PNG whose signature and IHDR survive is
  accepted as a valid size. That is the property `image.py` has always relied on, unchanged here.
- **The too-slow-push guard is about formatting.** It refuses a step that would be sent to ffmpeg as
  `0.000000`; it does not measure how far the shot moves, so a shot whose configured seconds differ
  from the real clip length can still end up visually static. `slides.py` passes the cue's own
  duration, so the two agree on that path.
- **The narration and podcast backends still pass `-n`** for their own ffmpeg muxes. That is the same
  stale-file trade-off, deliberately pinned by `tests/test_content_narration.py` as a "never overwrite"
  convention, and this release did not change it.

## What this document does not claim

- No animated content kind is registered anywhere. Nothing built by this engine is in Learning
  Protocol's media catalogue, and no job writes to the video catalogue.
- `slides.motion` is off in the shipped app, so **no live narrated slide moves today**.
- The 900×480 prototype is evidence that the mechanism works, not an approved teaching artefact.
- The MiniMax H3 clip is a *route test*, not a published clip: it is a candidate, it stays
  unregistered, and its "not usable for teaching" verdict is about a diagram that carries numbers —
  not a verdict on generated footage for atmospheric or scene inserts.
- Nothing above is a claim about the quality of *teaching*. Watching an animation has never been
  and is not evidence of mastery.
