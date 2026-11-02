# Content generation

**The tutor writes a script; the Content studio turns it into narration, a two-voice
podcast, an image or narrated slides on this machine only, and every output stays a
"candidate" until you review it. Nothing is downloaded and no remote service is
called.** Code: `backend/content/` (B2), routes `backend/content_routes.py` and course
tools `mcp/course.py` (C1), the Content studio and Library views (C2).

## Backends and states

Models are chosen on the target machine at install, not in this package: every model id,
runtime and folder below starts unset, and the video model behind Make narrated video
belongs to the owner-configured Learning Protocol worker on that machine.

| Backend | Script kind (tutor writes) | Engine | Outputs |
|---|---|---|---|
| `narration` | `narration` `{title?, language, scenes:[{id, narration, pause? 0-3 s, delivery? calm\|warm\|lively}]}` (1-50 scenes) | `macos-say` (default), `qwen3-tts-local`, `kokoro-mlx-local`, `chatterbox-mlx-local`, `higgs-mlx-local`, `voxcpm2-mlx-local` | audio, subtitles, cues |
| `podcast` | `podcast` `{title, language, concept?, names?:{A,B}, turns:[{speaker A\|B, text, pause? 0-3 s}]}` (2-80 turns) | narration engine, two configured voices | audio, subtitles, transcript, cues |
| `image` | `image-brief` `{prompt, alt, negative_prompt?, caption?, size?, seed?}` | a local venv (pruna/diffusers) **or** a running local ComfyUI | image, prompt |
| `narrated-slides` | `slides` `{title, language, slides:[{id, narration, image?}]}` (1-30) | narration + ffmpeg still-image mux; **silent** (see below) draws each slide's own words with the guide's SVG engine and encodes them with ffmpeg | video, subtitles, audio, manifest — or **video, manifest** when silent |
| `variant` | none (links an existing item) | — | a link with one of 7 styles |

Every job also writes a `receipt`. The 7 "Explain it differently" styles are analogy,
simpler, step-by-step, visual, story, socratic and exam-style.

## Course Radio

Course Radio uses the `podcast` backend, but only when the learner asks for an episode.
The Library groups completed episodes by course scope, offers speed and download, and
uses the job's own cue file to let a transcript line seek the audio. No background or
automatic episode generation exists.

The optional `radio-feature` writing method makes the script deliberately tighter than an
open-ended conversation: one concrete listener situation, one central question, one
explanation, one worked or concrete example, one misconception tested aloud and one
transfer question. It removes greetings, repeated definitions, repeated roadmaps and a
second full recap. Short, Medium and Long remain explicit choices, so the learner can
request a focused two-minute item or a longer five-to-eight-minute feature.

Each backend reports one state, shown as a pill in the Content studio:
`ready` (Ready), `not-installed` (Not installed), `not-configured` (Needs setup),
`unsupported-platform` (Not on this computer), `error` (Problem). Every state other
than `ready` carries a `detail` and a copyable `fix`; a ready row's one action opens the
Write dialog, which asks the tutor for a new script (or reviews one already saved) and
starts the job only after the learner approves it. The dialog names the model that will
write the script and lets the learner change it before sending.

Rules the code enforces:

- Outputs only under `<app data>/content/`:
  `<course>/<job>/{spec.json, job.json, receipt.json, outputs}` plus the append-only
  `jobs.jsonl`; variant links in `variants.json`.
- Probing a backend (`status()`) only checks paths and `PATH`; it never downloads,
  loads a model or writes a file.
- Every engine subprocess runs with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` and
  a hard timeout; the image worker sets both before any import and loads local files
  only.
- Narrated slides are their own kind and are never registered as generated video.
- **A slide deck can be asked for without narration** (`POST …/content/create {kind: "video",
  silent: true}`, offered in the Content studio). A silent deck cannot simply drop the audio: the
  words ARE the audio in a narrated deck, so a silent one draws each slide's own text as its own
  frame with the study guide's SVG engine and holds every frame `SILENT_SECONDS` long enough to
  read (`content/motion.frames_to_video(..., seconds_each=…)`). Its manifest says `"audio": null`,
  `"silent": true`, and still `"generated_video": false`; nothing else about the kind changes, and a
  deck asked for without `silent` renders exactly as it always did. The frames stay in the job
  folder, so the deck can also be read one picture at a time.
  Two things about the frames are the engine's, not the deck's, and are left as the engine drew
  them: they are its own card size (720 px wide, ~190–300 px tall — it ignores a width hint), and
  each carries the engine's own one-line note under the picture. Scaling the card or stripping the
  note would mean editing the engine's output, which this app does not do.
- An image model id is never assumed: unset means `not-configured`, and receipts record
  `model_id_verified: false`.
- One active job at a time by default. A completed job is labelled "Candidate - check it
  against your sources before relying on it." Review (accept or reject) is in the
  Content studio and Owner tools; rejected items are kept out of the Library.

## How a job runs

1. The tutor calls `save_content_script` (course MCP tool) → `content.api.save_script`.
2. The Content studio (or the tutor's `request_content`) posts
   `POST /courses/<id>/content/jobs {script_id, backend}`.
3. A detached worker (`python -B -m content run <job>`) renders; the studio polls
   `GET /content/jobs/<jid>` and shows the job without a reload.
4. Files are served by `GET /content/jobs/<jid>/files/<role>` (SRT as `text/vtt`);
   `POST /content/jobs/<jid>/review {decision: accept|reject}` records your review.

Course MCP tools (`mcp/course.py`): `get_weak_areas`, `save_practice_set`,
`save_content_script`, `request_content`, `content_job_status`, `link_variant`.
Conductor (`mcp/conductor.py`): `list_content_backends`, `request_content`,
`content_job_status`, `list_content`, plus the study tools.

## Configuration

File: `<learning-hub app>/data/content/config.json` (app storage; absent = defaults;
never shipped, never created by reading). Unknown keys are refused, so a typo shows as
an `error` row instead of a silent default. Every key, with its default:

- `narration.engine` = `macos-say` (aliases `say`; or `windows-sapi` (alias `sapi`), `qwen3-tts`, `kokoro`, `chatterbox`, `higgs`, `voxcpm`).
  The value that ships as the fallback is the OS voice, because a machine with no model runtime must
  still narrate; the value this app actually uses is its saved `data/content/config.json`, and on this
  host that is `qwen3-tts-local` with `Serena` for both languages and the podcast pairs `Serena` /
  `Ryan`. Nothing is removed by that choice: all five engines stay installed and switchable in one click.
  On Windows set `windows-sapi`: it uses the built-in System.Speech voices, downloads nothing
  and needs no ffmpeg (narrated slides still need ffmpeg and ffprobe on PATH). List the voices
  with `powershell -NoProfile -Command "Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices().VoiceInfo.Name"`
  and set `voice_en` (and `podcast.voice_a`/`voice_b`) to two of them, e.g. `Microsoft Zira Desktop`
  and `Microsoft David Desktop`. Image generation stays unsupported on Windows.
- `chatterbox` (`chatterbox-mlx-local`) is the reference-clip model engine: `en` and `de`, and it owns the
  delivery knobs `narration.speed`, `narration.exaggeration`, `narration.cfg_weight` and
  `narration.temperature`.
- `qwen3-tts` (`qwen3-tts-local`) is the plain-language model engine: `en` and `de`, its nine named
  speakers (`Vivian`, `Serena`, `Ono_Anna`, `Sohee`, `Ryan`, …) are what `narration.voice_en` and
  `voice_de` name, and the style it reads is a sentence, not a number (`narration.instruct` below).
  The voice-settings popup offers the model engines `kokoro`, `chatterbox`, `qwen3-tts`, `higgs` and `voxcpm2`;
  `macos-say` and `windows-sapi` are set in this file instead, because neither takes direction.
- `higgs` (`higgs-mlx-local`) is the Higgs Audio v2 3B engine: `en` and `de`, cloned from the same
  `data/content/voices/<language>-<voice>.wav` reference clips Chatterbox uses, and it reads one
  delivery control, `narration.temperature`. It needs **two** local directories -- the 3B checkpoint
  (`~/Models/tts/higgs-audio-v2-3B-mlx-q6`) and its audio codec
  (`~/Models/tts/higgs-audio-v2-tokenizer`, which holds `audio_tokenizer/`) -- because the MLX port
  resolves an unset codec by downloading it, which the offline host forbids. The engine is not
  offered when either directory is missing.
- `voxcpm` (`voxcpm2-mlx-local`) is VoxCPM2: `en` and `de`, 48 kHz output, cloned from the same
+  `data/content/voices/<language>-<voice>.wav` clips, and *also* described in words — it reads the
+  same `narration.instruct` sentence Qwen3-TTS does, so a preset's sentence shapes how the cloned
+  voice lands. Its checkpoint is `~/Models/speech/VoxCPM2-8bit` (LM layers 8-bit, the audio decoder
+  at full precision) driven by the shared MLX runtime (`LEARNING_VOXCPM_PYTHON` /
+  `LEARNING_VOXCPM_MODEL` override both).
- `narration.instruct` = "Speak like a patient teacher explaining something you enjoy: clear, warm
  and unhurried, with a small lift on the important word." (text, up to 300 characters, may be
  empty). It is the style direction the Qwen3-TTS worker is invoked with (`--instruct`): how to say
  the words, not how fast. A scene that names a `delivery` preset is given that preset's own
  sentence instead, and a line that names none keeps this one. Engines that read no such control
  never see it.
- The pre-generation choices are two more read-only tables in `backend/content/styles.py`, published by
  the same settings route as `style_presets` and `lengths`. A **style** is a method sentence the tutor is
  given (fifteen named styles; the seven "explain it differently" variant ids among them, each keeping the
  short clause an existing link was written with), and a **length** is real counts -- Short 3-4 narration
  scenes or 8-10 podcast turns, Medium 5-6 or 12-16, Long 7-8 or 18-20 -- with the spoken minutes derived
  from the word budget. The tables state what each length cannot do as well as what it can, and
  `tests/test_content_styles.py` refuses any brief that repeats a debunked idea (learning styles, the
  learning pyramid, left/right brain, the goldfish attention span, the Mozart effect, binaural beats).
- Several styles can be combined: `styles` is a list (up to `styles.MAX_STYLES`, currently three,
  refused beyond that with a labelled error rather than truncated). A style written for two hosts is
  dropped for a single voice, duplicates are refused, and the chosen set is canonicalised to the
  table's own order before it is stored or written into the brief, so the same chips always produce
  the same words.
- The choices are remembered in the app's own settings (`create.length`, `create.styles`,
  `create.focus`) and written back through the same `POST /api/content/settings` the voice popup
  uses, so they follow the learner between devices rather than living in one browser. Empty means
  "nothing chosen", and the panel then shows the table's defaults (`style_defaults`: Medium, and one
  everyday picture before each new term).
- A focus that is left empty is not a gap: the brief simply asks about the topic of the card, and the
  panel says so under the field.
- Engines that read direction as words take it **per scene** (`--instruct` list in the request file
  for Qwen3-TTS and VoxCPM2), so a lesson whose scenes use calm, warm and lively directions is still
  ONE worker call and ONE model load per voice. Measured on the app: three presets, 13.1 s of audio
  in 9.2 s wall (1.4x realtime, one `engine-01` group) where it used to be three loads. Engines whose
  delivery is a knob (Kokoro speed, Chatterbox's three knobs) still run one call per (voice,
  delivery), because the knob is a property of the call.
- A creation accepts optional `style` and `length` keys (`POST /courses/<id>/content/create`); the card
  stores them and the tutor's brief carries both. A style written for two hosts is only offered to a
  podcast and is never stored for a single voice.
- The delivery presets `calm`, `warm` and `lively` are one table in `backend/content/config.py`,
  published to the popup as `delivery_presets`: each carries the numeric knobs *and* the style
  sentence above. The popup's preset buttons write whichever of those the chosen engine reads
  (speed or the Chatterbox knobs for Kokoro and Chatterbox, the sentence for Qwen3-TTS), so a
  preset is a shortcut over the controls and never a second place a value lives.
- `narration.voice_en` = `Samantha`, `narration.voice_de` = `Anna`
- `narration.rate` = 165 (80-250), `narration.tail_silence` = 0.6 (0-3 s)
- `podcast.voice_a`, `podcast.voice_b`, `podcast.voice_a_de`, `podcast.voice_b_de` =
  unset (both voices of a language must be set and different)
- `image.model_id` = unset, `image.python` = unset, `image.model_dir` = unset
- `image.loader` = `pruna` (or `diffusers`), `image.steps` = 30 (1-200),
  `image.size` = 1024 (512, 768, 1024 or 1328)
- `tools.ffmpeg`, `tools.ffprobe` = unset (found on `PATH`)
- `jobs.max_concurrent` = 1 (1-4), `jobs.timeout` = 1800 s per engine call,
  `jobs.deadline` = 7200 s per job

Environment overrides: `LEARNING_IMAGE_PYTHON` (`image.python`), `LEARNING_IMAGE_MODEL`
(`image.model_dir`), `LEARNING_IMAGE_MODEL_ID` (`image.model_id`); the Learning
Protocol's own `LEARNING_QWEN_TTS_PYTHON`, `LEARNING_QWEN_TTS_MODEL`,
`LEARNING_KOKORO_PYTHON` and `LEARNING_KOKORO_MODEL` for the two model narration engines.

Example:

```json
{
  "narration": {"engine": "macos-say", "voice_en": "Samantha", "voice_de": "Anna", "rate": 165, "tail_silence": 0.6},
  "podcast":   {"voice_a": "Samantha", "voice_b": "Daniel", "voice_a_de": "Anna", "voice_b_de": "Markus"},
  "image":     {"model_id": "<the Pruna Qwen-Image id you installed>", "python": "~/Models/runtimes/<image-venv>/bin/python",
                "model_dir": "~/Models/image/<checkpoint folder>", "loader": "pruna", "steps": 30, "size": 1024},
  "tools":     {"ffmpeg": null, "ffprobe": null},
  "jobs":      {"max_concurrent": 1, "timeout": 1800, "deadline": 7200}
}
```

## The image maker, two ways

`image.loader` chooses how a picture is drawn, and both paths are local and offline:

- `pruna` or `diffusers` — the original path: `image.python` is a venv with torch + diffusers (and
  pruna for the first), `image.model_dir` holds a diffusers folder with `model_index.json`, and the
  worker loads it there.
- **`comfyui`** — the path for a machine whose checkpoints are ComfyUI-format single files: point
  `image.endpoint` at a local ComfyUI (for example `http://127.0.0.1:8000`) and `image.python` at any
  python3 (the worker needs only the standard library). The app hands that server the workflow in
  `learning-protocol/scripts/learning_media_comfy_workflow.json` — a template the operator can edit,
  whose checkpoint names are the files their own library holds — fills in the prompt, size, steps and
  seed, waits for the picture and keeps it. `status()` proves readiness by asking the server for its
  version, never by loading a model, and the receipt records the endpoint and the server's own file
  name while it keeps saying `model_id_verified: false`: the app cannot know which checkpoint a server
  loaded.
- The shipped template is Qwen-Image 2.1 int8 with Pruna's 8-step LoRA, the pair measured here at
  ~52-66 s for a 1024 px diagram. **Its weights are `qwen-research` (non-commercial)**; the licence
  applies to the checkpoint, not to this app. `image.model_id` is a label either way and must look
  like an id (letters, digits, `.`, `_`, `/`, `-`), not a sentence.

## Presets for the things that are generated

One more read-only table beside the styles: `backend/content/generators.py`, published as
`generator_presets` with `generator_defaults`. A preset is a shortcut that *writes* the thing it stands
for, never a second place a value lives, and an empty choice is the behaviour that existed before the
table did (the tests compare the unchosen brief byte for byte).

- **Look** (a picture): five styles for teaching diagrams — clean diagram, everyday photo, labelled
  figure, side by side, steps in a row — each with the prompt fragment it appends, the negative prompt
  it adds and the square size it wants. The Studio's image row offers them in its Customize dialog
  (the row shows Length and Style only where they apply, so a picture shows Look alone).
- **How many** (a deck): quick / standard / deep, which the tutor is asked for as a sentence
  ("20 questions with model answers and four choices each"). Offered in the composer's **Create**
  menu as a **How many** row when Flashcards or Quiz is pointed at. With no focus the deck is still
  built from the study guide rather than asked for, so the preset shapes the brief only when a focus
  exists.
- **Shape** (a diagram): the six kinds the tutor's own brief already named, offered as a **Shape**
  row when Diagram is pointed at.
- Every row keeps a **Let the tutor decide** default and a row shows only for the kind about to be
  created, so the menu never carries a choice a kind cannot use. All three are remembered in the
  `create` section of the settings (`create.image_style`, `create.deck_size`, `create.diagram_kind`),
  accepted by `POST /courses/<id>/content/create`, and sent only for their own kind — nothing chosen
  sends no key at all, so the request is byte for byte the one it always was.

## Dia: a two-host dialogue in one pass

`dia-mlx-local` is a **dialogue** engine, not a voice: it renders a whole exchange from one script that
carries `[S1]`/`[S2]` tags, so the turns overlap in the model's own performance instead of being cut
together afterwards. That makes it the one engine here that belongs to the **podcast** backend and not
to narration:

- Selecting it makes the podcast maker ready with **no voice pair** (`podcast.voice_a`/`voice_b` are
  neither read nor required), the narration maker reports *not configured* with the reason, and the
  script's speaker turns become the tags — a learner never sees a tag in a caption or a transcript.
- One generation means one audio stream, so **per-turn times are not measured** and the manifest says
  so (`one_pass_dialogue: true`, `turn_times: not measured`). Run **Check captions** when word or turn
  timings are wanted: the aligner gives them from the finished audio.
- It is **English only** (the model's own card and this port's gate), 44.1 kHz native, and the dialog
  port needs `mlx-community/descript-audio-codec-44khz` in the local Hugging Face cache — all of it
  offline. Paths: `~/Models/tts/dia-1.6b`, the shared MLX runtime, `LEARNING_DIA_PYTHON` /
  `LEARNING_DIA_MODEL` to override.

## Checking what the audio actually says

A finished narration or podcast can be transcribed locally on request, which writes two more files
into its job folder and records them as outputs:

- `POST /api/courses/<course>/content/jobs/<job>/captions` with an empty object. It needs a finished
  job and a configured recogniser; anything else is refused with the reason.
- The Library offers it as **Check captions** on a finished audio item, and reports the result as a
  percentage of the script's words that were heard. When a check has run, the item also offers
  **Word-timed subtitles** (served as WebVTT, like the other subtitle track).
- `captions.json` holds the transcript, the per-word times, and a per-scene comparison
  (`expected`, `matched`, `missing`, `extra`, `said`) plus a summary; `captions.srt` is a word-timed
  subtitle track grouped into short lines that break at pauses.
- The comparison is against the *script's* own cue windows, so a scene that was never spoken shows
  up as missing rather than being averaged away. Spelling that sounds the same (`neighbour` /
  `neighbor`, `colour` / `color`) is folded on both sides, because it is the same word spoken.
- Settings: `captions.python` (the ASR runtime interpreter), `captions.model_dir` (a local
  recogniser) and optionally `captions.aligner_dir` (a forced aligner). With an aligner configured,
  the word times come from the aligner -- the words we *meant* -- and the report says which of the
  two produced them. Measured on this Mac: `whisper-large-v3-turbo-asr-fp16` transcribes 26 s of
  narration in ~3.7 s, and `Qwen3-ForcedAligner-0.6B` adds ~1.6 s for script-exact times.

## Tests (from `learning-hub/`)

The suite needs `pytest`, `playwright` and `aiohttp` (see `requirements-dev.txt`; the debate and
end-to-end UI suites import aiohttp for their local proxy). The app's own `requirements.txt` is
runtime only.

```bash
python -m pytest tests/test_content_core.py tests/test_content_narration.py tests/test_content_podcast.py tests/test_content_image.py tests/test_content_slides.py tests/test_content_variants.py -q -p no:cacheprovider
python -m pytest tests/test_content_routes.py -q -p no:cacheprovider
python -m pytest tests/ui/test_ui_practice.py tests/ui/test_e2e_journey.py -q -p no:cacheprovider
```

Every test uses B2's fakes (`content.registry.use(content.fakes.fake_backends(...),
launcher=content.runner.execute)`); the real say/ffmpeg cases skip with a reason when
those tools are absent.

## NOT CHECKED (Mac setup, all to run on the Mac)

1. `which ffmpeg ffprobe` (else `brew install ffmpeg`): unblocks narration, podcast,
   narrated slides.
2. `ffmpeg -hide_banner -encoders | grep 264` shows `libx264` (slides use `libx264` and
   `aac`).
3. `say -v '?'` lists `Samantha` (en_US) and `Anna` (de_DE), plus a second English and a
   second German voice for the podcast pairs.
4. Qwen3-TTS runtime (`~/Models/runtimes/agentic-voice-qwen3-tts/bin/python`,
   `~/Models/speech/Qwen3-TTS-12Hz-1.7B-CustomVoice/config.json`) and Kokoro
   (`~/Models/runtimes/learning-kokoro-mlx/bin/python`, `~/Models/tts/kokoro-82m`)
   exist, and whether `qwen_tts` / `mlx_audio` reach the network when given a local
   folder.
5. VoxCPM2: `~/Models/speech/VoxCPM2-8bit/config.json` present, and whether the shared MLX
   runtime's `voxcpm2` loader stays offline when the checkpoint is local.
6. Higgs v2 3B runtime paths: `~/Models/runtimes/learning-kokoro-mlx/bin/python`,
   `~/Models/tts/higgs-audio-v2-3B-mlx-q6/config.json` **and**
   `~/Models/tts/higgs-audio-v2-tokenizer/audio_tokenizer/config.json` (the codec is a
   separate download). German via a Higgs clone is set up but has not been listened to.
7. The exact model id of the Pruna-optimised Qwen-Image build (base `Qwen/Qwen-Image`
   or a `PrunaAI/…` repackage; both unverified), set in `image.model_id`.
6. The image venv holds `torch`, a `diffusers` with the Qwen-Image pipeline and, for
   `loader: pruna`, `pruna`; that `pruna` supports Apple `mps`.
7. `image.model_dir` contains `model_index.json`, and loading with `HF_HUB_OFFLINE=1`
   stays offline.
8. Peak unified memory at 1024² and seconds per image at 30 steps; the weights' licence.
9. Dry worker check, no model load:
   `<image.python> -B backend/content/workers/qwen_image_worker.py --model-dir <dir> --model-id <id> --request <request.json> --out /tmp/check.png --validate-only`
   prints `{"engine": "qwen-image", "validated": true, ...}`.
10. `python -m pytest tests/test_content_narration.py tests/test_content_podcast.py tests/test_content_slides.py -q -p no:cacheprovider -rs`
    runs the 3 real say/ffmpeg cases instead of skipping them.
11. The conductor's `list_content_backends`: every row reads `ready` or names its fix.

Also not checked: any real engine run (`say`, ffmpeg/ffprobe, the TTS workers, the image
worker beyond `--validate-only`); `runner.spawn` starting a real detached worker on
macOS; two processes writing `jobs.jsonl` at once (appends are locked per process only);
real playback of audio, video or subtitles in the GUI. The D1 journey generated one
narration through the real routes with the fake backend only.
