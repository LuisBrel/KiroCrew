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
    `seconds_each` holds every frame that long, for a sequence that is meant to be **read**: the
    explainer's steps are held 2.5 s each, expressed as the input rate plus `fps`, so the file stays
    an ordinary constant-rate h264 and no frame has to be copied into dozens of files on disk.
  - `svg_to_png(..., canvas=(w, h), pad_color=...)` pads a rasterised picture onto one canvas, which
    is what lets a set of frames that differ by a few pixels become a single video.
  - `supported()` — the sentence to show a learner when this machine cannot run the route.
- **`backend/svg_inline.py`** — the guide's SVG engine keeps its colours, stroke widths and font
  sizes in a `<style>` block; a rasteriser without a stylesheet turns that picture into black shapes
  with invisible labels. This folds the stylesheet into presentation attributes, so the file version
  of a guide picture is the same picture, and the engine stays the single source of the values.
- **`backend/explainer_video.py`** — a finished step-by-step explainer, encoded: one frame per step,
  held 2.5 s each, written only inside that creation's own folder, with a manifest that says what the
  file is (`generated_video: false`, `registered_in_video_catalogue: false`, and the `equations` note).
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

## The decision (2026-10-13): compositing, not scene animation

The owner was asked to choose between the three routes below and delegated it back with "do whatever
you think is best". This is the decision, and it is **route 2**:

- **`slides.motion` stays `false`.** A narrated slide deck does not move and its manifest keeps
  saying `"motion": "still"`. The switch stays exactly where the owner can flip it, and this app does
  not take camera motion over a still image as scene animation -- not even for a deck that calls
  itself "not generated video".
- **Animation ships as its own artifact, built from the app's own authored frames**: the road map of
  a finished **step-by-step explainer**, encoded into an mp4, one frame per step. It sits in line 7's
  band -- "composite exact labels/equations, add captions" -- it is declared `generated_video: false`,
  it is never written to Learning Protocol's media catalogue, and it invents no pixel: the frames are
  the ones the card is already showing.
- **The video model stays where the ruling puts it**: generated footage for atmospheric and scene
  inserts. Its own test above is why it is not the way to animate a diagram that carries numbers.

Why this one, and not the other two:

1. **It is the reading the ruling can actually carry.** A moving slide deck is the banned phrase read
   literally, and routing *all* motion through the video model would make the capability unusable for
   teaching: the model drifted a number in its own test, is non-deterministic, and takes nine minutes
   a clip. Compositing authored frames is the one route that is both permitted and exact.
2. **It makes the already-built engine real.** `motion.frames_to_video` had no production caller: it
   was reviewed, tested and unreachable. This is that caller, so the code that shipped in 0.13.8 now
   does something a learner can see, and the road map is deterministic -- the same spec always
   encodes the same bytes.
3. **It costs nothing new.** `sips` and `ffmpeg` are already required by the app; no pip package, no
   Node build, no browser in the render path.
4. **It cannot disagree with the card.** The render takes the same spec the card renders, so the file
   and the picture beside it cannot drift apart -- and the manifest records what the file is rather
   than what it might be mistaken for.

What it does **not** show: the exact equations. The card renders them as MathML, and MathML cannot be
rasterised on this route (measured below), so the video carries the road map and each step's own
caption. The manifest says so in its `equations` field.

### The three routes, as they were put to the owner

1. Let narrated slides move (`slides.motion: true`) -- **not taken**: it is the banned phrase, and a
   flat colour card has nothing to push in on, so it would encode a still clip while the manifest
   claimed a push (see "Known limits").
2. Animation as its own artifact from authored frames -- **taken**.
3. Route all motion through the installed video model -- **not taken**: its own test drifted the
   numbers, and nine minutes a clip is not a teaching route.

### How one frame is made, and the two walls found on the way

The frames come from the study guide's own SVG engine, which draws the road map the card already
shows. Two things stopped a faithful rasterisation, and both were found by rendering a picture and
*looking at it* rather than by reading code:

- **`sips` ignores an SVG `<style>` block.** The first rasterised road map came back as solid black
  chevrons with invisible labels, because the engine keeps its colours and font sizes in a stylesheet.
  `backend/svg_inline.py` folds that stylesheet into presentation attributes (resolving
  `var(--x, fallback)`, `currentColor` and `rgba()` on the way) and puts the frame on the guide's own
  paper. The engine's stylesheet stays the single source of the values; a change there follows through.
- **`sips` rasterises no `foreignObject` and no MathML at all** (measured: a frame containing both
  came back with only its plain SVG text). That is why the video has no equations, and why that is
  stated rather than worked around.

A third, smaller wall: the engine's road map grows a line taller as more steps are revealed (194, 214,
214 and 234 pixels for the four steps of one real worked example), and ffmpeg is handed every frame at
one size. The frames are therefore padded onto a common canvas with `sips`'s own `--padToHeightWidth`
in the paper colour, and the encode then has one size to work with. Each frame is held for 2.5 s
(`motion.frames_to_video(seconds_each=...)`), so the video reads rather than flickers.

## Known limits of the engine as shipped

An independent read-only review of `motion.py`, `slides.py`, `config.py` and their tests returned
**no-ship for turning motion on** -- the camera push and the sequence guards were rated sound, and the
switch is off, so most of what follows is latent. It is recorded because a limit nobody wrote down is
a limit somebody will trip over.

- **Fixed (0.13.9, completed 0.13.10): a stale file could pass as a fresh render.** ffmpeg's `-n`
  refuses to overwrite an existing file and still exits **0** (measured, not assumed), so an old file
  satisfied the "did it write it" check. `frames_to_video`, the narrated-slides backend, and the
  narration and podcast backends now all remove their target and pass `-y`, and tests pin it.
  `narration._pcm_write` (the non-ffmpeg SAPI path) still *refuses* an existing file outright, which
  is loud and not this bug class.
- **A flat colour card has nothing to push in on.** With `slides.motion: true`, a slide that is only a
  colour card encodes frames that are byte-identical while the manifest still says a push was used.
  Fix that before ever taking route 1 above.
- **`motion.supported()` disagrees with the backend that would use it.** It resolves ffmpeg from PATH
  only (ignoring `tools.ffmpeg`) and additionally demands `sips`, which the camera-push route does not
  need. `slides.status()`/`config.find_tool()` is the readiness answer the app actually shows, and the
  explainer render asks for the configured tool rather than that function.
- **`frames_to_video` takes the ffmpeg path as an argument** instead of reading `tools.ffmpeg` itself.
  A caller that forgets to pass the configured tool silently falls back to PATH.
- **The video carries no equations.** MathML is not rasterisable on this route (measured), so the
  frames hold the road map and each step's caption and the manifest says so in `equations`.
- **`base.png_size` reads 24 header bytes**, so a *truncated* PNG whose signature and IHDR survive is
  accepted as a valid size. That is the property `image.py` has always relied on, unchanged here.
- **The too-slow-push guard is about formatting.** It refuses a step that would reach ffmpeg as
  `0.000000`; it does not measure how far the shot moves, so a shot whose configured seconds differ
  from the real clip length can still end up visually static. `slides.py` passes the cue's own
  duration, so the two agree on that path.

## What this document does not claim

- No animated content **kind** exists, and nothing here is registered anywhere: the explainer video
  is a file inside the explainer creation's own folder, it is not a content backend, and it is never
  written to Learning Protocol's media catalogue or to any video catalogue.
- `slides.motion` is off in the shipped app, so **no live narrated slide moves today**.
- The 900×480 prototype is evidence that the mechanism works, not an approved teaching artefact.
- The MiniMax H3 clip is a *route test*, not a published clip: it is a candidate, it stays
  unregistered, and its "not usable for teaching" verdict is about a diagram that carries numbers —
  not a verdict on generated footage for atmospheric or scene inserts.
- Nothing above is a claim about the quality of *teaching*. Watching an animation has never been
  and is not evidence of mastery.
