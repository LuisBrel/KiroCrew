"""F6 provider for content (PLAN 5.3): the only surface routes and MCP tools call.

``list_backends()``, ``request(course_id, script_id, backend)``,
``job_status(job_id)``, ``list_content(course_id=None)``,
``content_scope(course_id)``, ``save_script(course_id, kind, payload)`` and
``link_variant(course_id, original_id, variant_id, style)``.

Bad input raises ``ContentError`` (a ValueError). A backend that is not ready
is not an error: ``request`` answers ``{"started": false, "state", "detail",
"fix"}`` so the tutor can say plainly what is missing. Everything is written
under ``data/content/``; nothing here downloads, loads a model or calls an LLM.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import threading
import time
import uuid
from pathlib import Path

from . import captions, config, generators, jobs, lp, narration, registry, runner, scripts, styles, variants
from .base import BACKENDS, JOB_ID, SCRIPT_ID, ContentError, check_course, check_id
from .narration import voice_for, voice_problem
from .podcast import voices_for

STYLES = variants.STYLES

#: The narration engines the voice-settings GUI offers. The owner's list: every local model
#: engine the host has a worker, a runtime and a checkpoint for. The pipeline's remaining
#: engines (macOS `say`, Windows SAPI) stay supported but are not advertised, because neither
#: takes direction.
GUI_ENGINES = ("kokoro-mlx-local", "chatterbox-mlx-local", "qwen3-tts-local", "higgs-mlx-local",
               "voxcpm2-mlx-local", "dia-mlx-local")

ENGINE_LABELS = {"kokoro-mlx-local": "Kokoro-82M", "chatterbox-mlx-local": "Chatterbox",
                 "qwen3-tts-local": "Qwen3-TTS", "higgs-mlx-local": "Higgs v2 3B",
                 "voxcpm2-mlx-local": "VoxCPM2", "dia-mlx-local": "Dia (two hosts)"}

#: Which languages each engine can narrate, mirroring the qualification checks in
#: Learning Protocol's ``synthesize`` (Kokoro is English-only; Chatterbox is the
#: multilingual one that carries German).
#: Extra delivery controls an engine actually reads (beyond voice + tail silence). The
#: GUI renders exactly these, so it can never offer a knob the engine ignores.
#: What each engine actually reads. Chatterbox's `speed` is deliberately NOT listed: the app passes it
#: through to the worker, which accepts it, but the installed MLX port ignores it -- measured flat at
#: 0.70 / 1.00 / 1.30 (identical durations, identical file sizes, identical median pitch), while its
#: own port documentation says so. A control that changes nothing is worse than no control.
ENGINE_CONTROLS = {"kokoro-mlx-local": ("speed",), "chatterbox-mlx-local": ("exaggeration", "cfg_weight", "temperature"),
                   "macos-say": ("rate",), "qwen3-tts-local": ("instruct",),
                   "higgs-mlx-local": ("temperature",), "voxcpm2-mlx-local": ("instruct",),
                   # Dia's two speakers come from the script's tags, so it exposes no voice control.
                   "dia-mlx-local": (), "windows-sapi": ("rate",)}

#: What the app has MEASURED about each engine's delivery, in one sentence a learner can act on
#: (docs/MEDIA_WRITING_RULES.md records the renders behind this). A delivery preset is written for the
#: ear, and whether the engine obeys it is not obvious from the control it exposes: Kokoro's speed is a
#: real scalar, qwen3-tts reads a style sentence and re-draws its pacing between takes, and the
#: installed Chatterbox runtime ignores speed outright. Saying so in the voice dialog is the honest
#: thing to do -- the alternative is a promise the learner only discovers in the audio.
ENGINE_DELIVERY_NOTE = {
    "kokoro-mlx-local": "Measured here: a speed multiplier, and a delivery preset really does change "
                        "its pace (0.95 to 1.1 is about ten percent a turn).",
    "qwen3-tts-local": "Measured here: it reads a style direction, not a pace request -- what the "
                       "script says and where it pauses shape the delivery, and its pacing varies "
                       "between takes.",
    "chatterbox-mlx-local": "Measured here: its own delivery knobs work; the speed setting of the "
                            "installed runtime is ignored, so it is not offered.",
    "higgs-mlx-local": "Measured here: temperature only; a delivery preset's other knobs do not reach it.",
    "voxcpm2-mlx-local": "Measured here: a style direction only, and the preset's sentence lands less "
                         "predictably than on the other engines.",
    "dia-mlx-local": "Dia renders the whole exchange in one pass, so per-turn presets and pauses are "
                     "not applied to it at all.",
    "macos-say": "The system voice reads no delivery preset; the rate is the whole control.",
    "windows-sapi": "The system voice reads no delivery preset; the rate is the whole control.",
}

ENGINE_LANGUAGES = {"kokoro-mlx-local": ("en",), "chatterbox-mlx-local": ("en", "de"),
                    "macos-say": ("en", "de"), "qwen3-tts-local": ("en", "de"),
                    "higgs-mlx-local": ("en", "de"), "voxcpm2-mlx-local": ("en", "de"),
                    "dia-mlx-local": ("en",), "windows-sapi": ("en", "de")}

#: A preview is an audition, not a rendering: keep the spoken sample short.
PREVIEW_MAX_CHARS = 300
#: Previews render on a background thread, so the GUI polls a record instead of holding
#: a request open: a cold model load comfortably outlives a proxied request's bound.
PREVIEW_ID = re.compile(r"pv-[0-9a-f]{8}")
PREVIEW_KEEP = 5          # newest previews kept on disk
PREVIEW_ROOT = ".preview"  # under data/content/, so it never looks like a job
_PREVIEW_LOCK = threading.Lock()  # one engine load/generation at a time
#: Admission and creation of a detached content job are one serialized operation.
#: Without this lock two threaded requests can both observe no active job and start
#: two workers even though ``jobs.max_concurrent`` is one.
_JOB_ADMISSION_LOCK = threading.Lock()


def _engine_voices(engine):
    """{language: [voice, ...]} this engine can offer, read from the engine's own files.

    Kokoro ships one ``voices/<name>.safetensors`` per voice, so the list is what
    is actually installed rather than a compiled-in catalogue. An engine whose
    voices are not files (Chatterbox clones from a reference sample) reports an
    empty list and is described by its probe detail instead.
    """
    audio = lp.audio()
    voices = {"en": [], "de": []}
    if engine == audio.ENGINE_KOKORO:
        directory = Path(audio.kokoro_model()) / "voices"
        if directory.is_dir():
            voices["en"] = sorted(path.stem for path in directory.glob("*.safetensors")
                                  if audio.KOKORO_VOICE.fullmatch(path.stem))
            # Kokoro's loader resolves a voice through its OWN cached copy of the voice pack, not
            # through the model directory, and the app runs engines offline (`HF_HUB_OFFLINE=1`).
            # Measured on this machine: the model directory holds 54 voices while that cache holds
            # 2, so offering all 54 meant 52 of them could only fail -- with the hub's own
            # "snapshot is incomplete" error, which is exactly the sort of message a learner should
            # never have to read. The list is therefore what the loader can actually open: the
            # cached set, when there is one to read. A machine whose loader reads the directory
            # (no such cache) keeps the whole list, so nothing regresses.
            cached = _cached_voice_packs("kokoro")
            if cached:
                voices["en"] = [name for name in voices["en"] if name in cached]
    elif engine in (audio.ENGINE_CHATTERBOX, audio.ENGINE_HIGGS, audio.ENGINE_VOXCPM):
        # A Chatterbox, Higgs or VoxCPM2 voice IS a reference clip: the file name carries the language
        # it was recorded in, so "<lang>-<name>.wav" is both the catalogue and the key.
        directory = config.content_root() / "voices"
        if directory.is_dir():
            for path in sorted(directory.glob("*.wav")):
                language, _, name = path.stem.partition("-")
                if name and language in voices:
                    voices[language].append(name)
    elif engine == audio.ENGINE_QWEN3_TTS:
        # A Qwen3-TTS voice is one of the checkpoint's own named speakers, offered for every
        # language it narrates: the speaker and the language are two separate inputs there. The
        # checkpoint's own order is kept, so the voice a fresh choice lands on is the first the
        # checkpoint lists (a female one, Vivian) rather than whatever sorts first.
        speakers = list(audio.QWEN_TTS_SPEAKERS)
        voices["en"], voices["de"] = list(speakers), list(speakers)
    return voices


def _cached_voice_packs(hint):
    """Names of the voice files an engine's loader has cached locally, or an empty set.

    A pure file read, like every other probe here: the hub cache is where a loader that downloads
    voice packs looks first, and it honours ``HF_HOME``/``HF_HUB_CACHE`` when the operator moved it.
    *hint* keeps the search to the snapshot whose repository name carries that engine's name, so a
    cache full of unrelated models is never mistaken for one of ours.
    """
    root = os.environ.get("HF_HUB_CACHE") or os.environ.get("HUGGINGFACE_HUB_CACHE")
    if not root:
        home = os.environ.get("HF_HOME")
        root = str(Path(home) / "hub") if home else str(Path.home() / ".cache" / "huggingface" / "hub")
    found = set()
    try:
        # The cache spells a repository the way its owner did (``models--prince-canuma--Kokoro-82M``),
        # so the match is case-insensitive: matching on case would silently find nothing and put the
        # whole unusable list back.
        for repo in Path(root).glob("models--*"):
            if hint.lower() not in repo.name.lower():
                continue
            for snapshot in (repo / "snapshots").iterdir() if (repo / "snapshots").is_dir() else ():
                for voice in (snapshot / "voices").glob("*.safetensors") \
                        if (snapshot / "voices").is_dir() else ():
                    found.add(voice.stem)
    except OSError:
        return set()
    return found


def settings():
    """What the voice-settings GUI edits: the effective settings and each engine's
    readiness plus the voices it can actually offer per language. Never writes.

    ``delivery_presets`` is the one table of named delivery presets, offered so the popup
    can turn a temperature into one click; ``style_presets`` and ``lengths`` are the same idea for
    the choices a learner makes before anything is written. A preset is a shortcut over the knobs below it,
    never a setting of its own: choosing one writes the knob values, and the knobs are
    still the only thing the pipeline reads.
    """
    cfg = config.load()
    engines = []
    for engine in GUI_ENGINES:
        state, detail, fix, model_id = narration.engine_probe(engine)
        engines.append({"engine": engine, "label": ENGINE_LABELS.get(engine, engine),
                        "state": state, "detail": detail, "fix": fix, "model_id": model_id,
                        "languages": list(ENGINE_LANGUAGES.get(engine, ())),
                        "controls": list(ENGINE_CONTROLS.get(engine, ())),
                        "delivery_note": ENGINE_DELIVERY_NOTE.get(engine, ""),
                        "voices": _engine_voices(engine)})
    return {"settings": {"narration": dict(cfg["narration"]), "podcast": dict(cfg["podcast"])},
            "engines": engines,
            "defaults": {"narration": dict(config.DEFAULTS["narration"]),
                         "podcast": dict(config.DEFAULTS["podcast"])},
            "podcast_voices": ["voice_a", "voice_b", "voice_a_de", "voice_b_de"],
            "delivery_presets": {name: dict(values) for name, values in config.DELIVERY_PRESETS.items()},
            # The pre-generation choices, published the same way and for the same reason: the GUI
            # renders what this table holds, so a style or a length the backend does not know can
            # never be offered, and its wording lives in exactly one place (content/styles.py).
            "style_presets": styles.style_view(),
            "lengths": styles.length_view(),
            # What the panel starts from, and what this learner chose last time (empty = the
            # defaults above), so the interface never keeps a preference of its own.
            "style_defaults": styles.defaults_view(),
            # What a generated artifact should look like: the look of a picture, the size of a deck and
            # the shape of a diagram, published the same way and for the same reason.
            "generator_presets": {"image_styles": generators.image_view(), "deck_sizes": generators.deck_view(),
                                  "diagram_kinds": generators.diagram_view()},
            "generator_defaults": generators.defaults_view(),
            "create": dict(cfg["create"]),
            # The caption checker is not a maker, so it is published here rather than in the maker
            # list: the Library asks for it against one finished job.
            "captions": captions.status()}


def save_settings(patch):
    """Persist GUI edits (narration + podcast only), refusing anything unknown.

    A delivery preset is never stored here: the popup applies a preset to the knobs and
    posts those knob values, so the knobs stay the one saved source of a delivery setting,
    and a preset name arriving as a setting key is refused like any other unknown key.
    """
    if not isinstance(patch, dict):
        raise ContentError("settings must be an object")
    allowed = {"narration": tuple(config.DEFAULTS["narration"]), "podcast": tuple(config.DEFAULTS["podcast"]),
               "create": tuple(config.DEFAULTS["create"]), "captions": tuple(config.DEFAULTS["captions"])}
    trimmed = {}
    for section, values in patch.items():
        if section not in allowed:
            raise ContentError(f"This endpoint sets {', '.join(sorted(allowed))} only; got {section!r}")
        if not isinstance(values, dict):
            raise ContentError(f"Setting section {section!r} must be an object")
        for key in values:
            if key not in allowed[section]:
                raise ContentError(f"Unknown setting {section}.{key}")
        trimmed[section] = values
    cfg = config.save(trimmed)
    return {"saved": True, "settings": {"narration": dict(cfg["narration"]),
                                         "podcast": dict(cfg["podcast"]), "create": dict(cfg["create"]),
                                         "captions": dict(cfg["captions"])}}


def _preview_text(value):
    if not isinstance(value, str) or not value.strip():
        raise ContentError("preview.text must be the sentence to speak")
    text = value.strip()
    if len(text) > PREVIEW_MAX_CHARS:
        raise ContentError(f"preview.text must be at most {PREVIEW_MAX_CHARS} characters")
    return text


def _preview_engine_and_voice(payload):
    """(engine, language, text, voice) for a preview request, or a ContentError."""
    engine = config.ENGINE_ALIASES.get(str(payload.get("engine") or "").strip(), "")
    if engine not in GUI_ENGINES:
        raise ContentError("preview.engine must be " + " or ".join(GUI_ENGINES))
    language = str(payload.get("language") or "en").strip()
    if language not in ENGINE_LANGUAGES.get(engine, ()):
        raise ContentError(f"The {engine} engine cannot narrate {language!r}")
    text = _preview_text(payload.get("text"))
    voice = str(payload.get("voice") or "").strip()
    problem = voice_problem(engine, voice)
    if problem:
        raise ContentError(problem)
    state = narration.engine_probe(engine)
    if state[0] != "ready":
        raise ContentError(state[2] or state[1] or f"The {engine} engine is not ready")
    return engine, language, text, voice


def _render_line(engine, language, text, voice):
    """Render ONE line the way a real job would, into a scratch folder; return the WAV.

    This used to build its own command line for the engine workers, and that copy of the pipeline
    fell behind the pipeline: a preview of Higgs or VoxCPM2 ran on the **Kokoro** runtime with a
    Kokoro flag and could never succeed, on any route, in any language (measured: both engines
    narrate fine through the pipeline while every preview of them failed with the worker's own
    argparse error, which is the error the learner was shown). The audition now goes through the
    narration backend itself -- the same call a job makes, with the learner's own saved knobs and
    delivery -- so there is no second command line left to drift, and a preview refuses exactly what
    a render refuses.
    """
    with _PREVIEW_LOCK:
        cfg = config.load()
        root = config.content_root() / PREVIEW_ROOT
        root.mkdir(parents=True, exist_ok=True)
        work = Path(tempfile.mkdtemp(prefix="line-", dir=root))
        try:
            spoken = narration.Narration().speak([{"id": "preview", "text": text, "voice": voice}],
                                                language, work, engine=engine,
                                                rate=cfg["narration"]["rate"], tail_silence=0,
                                                stem="preview", joined="preview")
            cue = next((row for row in spoken.get("cues") or [] if isinstance(row, dict)), None)
            clip = work / str((cue or {}).get("audio_path") or "preview.wav")
            if not clip.is_file() or clip.stat().st_size == 0:
                raise ContentError("The engine returned no audio for the preview")
            return {"content_type": "audio/wav", "name": "preview.wav", "data": clip.read_bytes(),
                    "engine": engine, "voice": voice, "language": language,
                    "seconds": (cue or {}).get("seconds"), "model_id": (cue or {}).get("model_id")}
        finally:
            shutil.rmtree(work, ignore_errors=True)


def preview(payload):
    """Render one short line with the chosen engine/voice so the GUI can audition it.

    Runs the same Learning Protocol worker the real pipeline runs, into a scratch
    folder that is removed before returning, so a preview can never be mistaken
    for a job output. Returns the WAV bytes for the caller to serve.

    Blocking: use start_preview() from the GUI, which renders on a thread and hands
    back a record to poll. This shape stays for scripts and curl.
    """
    if not isinstance(payload, dict):
        raise ContentError("preview must be an object")
    engine, language, text, voice = _preview_engine_and_voice(payload)
    return _render_line(engine, language, text, voice)


def _preview_root():
    root = config.content_root() / PREVIEW_ROOT
    root.mkdir(parents=True, exist_ok=True)
    return root


def _preview_dir(preview_id):
    if not isinstance(preview_id, str) or not PREVIEW_ID.fullmatch(preview_id):
        raise ContentError("Unknown preview id")
    directory = _preview_root() / preview_id
    if not directory.is_dir():
        raise ContentError("Unknown preview id")
    return directory


def _write_preview_state(directory, **fields):
    """Rewrite the preview's record atomically, keeping the fields already there."""
    path = directory / "state.json"
    state = {}
    if path.is_file():
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            state = {}
    state.update(fields)
    scratch = path.with_name(path.name + ".tmp")
    scratch.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(scratch, path)
    return state


def _prune_previews(root):
    """Keep only the newest PREVIEW_KEEP previews; an audition is not evidence."""
    entries = [path for path in root.iterdir() if path.is_dir() and PREVIEW_ID.fullmatch(path.name)]
    entries.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    for stale in entries[PREVIEW_KEEP:]:
        state_file = stale / "state.json"
        if state_file.is_file():
            try:
                data = json.loads(state_file.read_text(encoding="utf-8"))
                if data.get("state") == "running":
                    continue
            except Exception:
                pass
        shutil.rmtree(stale, ignore_errors=True)


def _render_preview_worker(directory, engine, voice, language, text):
    """Render one queued preview on its own thread and record the outcome.

    Every step is inside the try and every failure writes a terminal state, because the popup polls
    the record until it says something: a record left ``running`` is one the learner waits on for two
    minutes and then gives up on (and the two steps that used to sit outside the try -- loading the
    audio module and writing the state -- are exactly the kind that can leave it there). An
    unexpected crash records a sentence for the learner AND the raw reason beside it, so the fault is
    still diagnosable without a traceback being read out to somebody who just wanted to hear a voice.
    """
    try:
        sample = _render_line(engine, language, text, voice)
        (directory / "sample.wav").write_bytes(sample["data"])
        _write_preview_state(directory, state="ready", seconds=sample.get("seconds"),
                             model_id=sample.get("model_id"), error=None, diagnostic=None)
    except ContentError as exc:
        # A sentence the backend wrote for a person: this engine cannot narrate that language, the
        # voice is not installed here, the model is missing. It is the answer, so it is what is shown.
        #
        # The one exception is a worker that exited non-zero: that message is the worker's own
        # machine-readable complaint (a traceback line, a hub error, a missing file), not a sentence
        # written for a learner -- so it becomes the diagnostic and a plain line is shown instead.
        text = str(exc)[:500]
        if text.startswith("python failed") or "\n" in text:
            _write_preview_state(directory, state="failed",
                                 error=f"The {engine} engine could not narrate this line on this "
                                       "computer. Pick another voice or engine.",
                                 diagnostic=text)
        else:
            _write_preview_state(directory, state="failed",
                                 error=text[:300] or "The preview could not be made.")
    except Exception as exc:  # noqa: BLE001 - a failure here must not look like a broken engine
        _write_preview_state(directory, state="failed",
                             error=f"The {engine} preview could not be made on this computer.",
                             diagnostic=f"{type(exc).__name__}: {exc}"[:500])


def start_preview(payload):
    """Queue one audition and return its record at once; the GUI polls preview_status()."""
    if not isinstance(payload, dict):
        raise ContentError("preview must be an object")
    engine, language, text, voice = _preview_engine_and_voice(payload)
    root = _preview_root()
    _prune_previews(root)
    ident = "pv-" + os.urandom(4).hex()
    directory = root / ident
    directory.mkdir()
    state = _write_preview_state(directory, preview_id=ident, state="running", error=None,
                                 engine=engine, voice=voice, language=language, seconds=None,
                                 created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    threading.Thread(target=_render_preview_worker, args=(directory, engine, voice, language, text),
                     name=f"preview-{ident}", daemon=True).start()
    return {"preview": state, "audio_url": f"/api/content/previews/{ident}/audio"}


def preview_status(preview_id):
    """One preview's record, for the GUI to poll while it renders."""
    directory = _preview_dir(preview_id)
    path = directory / "state.json"
    if not path.is_file():
        raise ContentError("Unknown preview id")
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ContentError(f"The preview record is unreadable ({exc})") from None
    return {"preview": state, "audio_url": f"/api/content/previews/{preview_id}/audio"}


def preview_audio(preview_id):
    """The rendered WAV of a finished preview, or a ContentError while it is not ready."""
    directory = _preview_dir(preview_id)
    clip = directory / "sample.wav"
    if not clip.is_file():
        state = _write_preview_state(directory) if (directory / "state.json").is_file() else {}
        if state.get("state") == "failed":
            raise ContentError(state.get("error") or "The preview failed")
        raise ContentError("The preview is still rendering")
    return {"content_type": "audio/wav", "name": f"{preview_id}.wav", "data": clip.read_bytes()}


def list_backends():
    """One BackendStatus row per backend, in GUI order. Never raises, never writes."""
    return registry.statuses()


def save_script(course_id, kind, payload):
    return scripts.save(course_id, kind, payload)


def read_script(course_id, script_id):
    """One saved script with its words, for the studio's review step.

    ``scripts.load`` validates the id format, the course binding and the kind, and reads
    the file through the bounded JSON reader, so this adds no new trust surface.
    """
    record = scripts.load(course_id, script_id)
    payload = record.get("payload") if isinstance(record.get("payload"), dict) else {}
    scope = payload.get("scope")
    return {"script_id": record["script_id"], "course_id": record["course_id"],
            "kind": record["kind"], "title": payload.get("title") or payload.get("alt", ""),
            "created_at": record["created_at"], "sha256": record["sha256"],
            "scope": scope if isinstance(scope, str) and scope else "course",
            "payload": payload}


def link_variant(course_id, original_id, variant_id, style):
    return variants.link(course_id, original_id, variant_id, style)


def job_status(job_id):
    check_id(job_id, JOB_ID, "job id")
    return jobs.status(job_id)


def _scope_for(record, scope):
    """The part of the course a job is for: the caller's choice, else the script's, else the whole course.

    Validated here rather than trusted: a job that carried a made-up part would be grouped under a
    heading the guide does not have.
    """
    import practice
    if scope is None:
        scope = (record.get("payload") or {}).get("scope") or "course"
    try:
        return practice.check_scope(scope)
    except ValueError as exc:
        raise ContentError(str(exc)) from None

def list_content(course_id=None):
    if course_id is not None:
        check_course(course_id)
    script_rows = scripts.list_scripts(course_id)
    scopes = {row["script_id"]: row.get("scope") or "course" for row in script_rows}
    rows = jobs.list_jobs(course_id)
    for row in rows:
        # The part of the course a job was made from, read from the script it rendered: the
        # job can be grouped long after its creation (and that creation's own record) is gone.
        # A job with no script left, or one whose script carries none, is the whole course --
        # never an error.
        row["scope"] = (row.get("scope") or scopes.get(row.get("script_id")) or "course")
    return {"course_id": course_id, "jobs": rows, "scripts": script_rows,
            "variants": variants.list_links(course_id)}


def content_scope(course_id):
    """The parts of the course a creation can come from: the guide's own unit/section tree.

    One row per unit and, inside it, one per section the guide publishes, in the guide's
    own order, each with the plain title a picker can show. A course whose guide is simply
    not built is an answer, not an error: ``state: "unavailable"`` with the guide's own
    plain detail and no units, so the picker can offer only the whole course and say why.
    The guide publishes no ``fix`` of its own, so that field is ``None``.
    """
    check_course(course_id)
    import practice
    listing = practice.list_sets(course_id)
    guide = listing.get("guide") if isinstance(listing, dict) else None
    guide = guide if isinstance(guide, dict) else {}
    if guide.get("state") != "ready":
        return {"course_id": course_id, "state": "unavailable",
                "detail": guide.get("detail") or "This course's study guide is not ready.",
                "fix": guide.get("fix"), "units": []}
    units = [{"id": unit.get("id"), "label": unit.get("title") or unit.get("id") or "",
              "sections": [{"id": section.get("id"), "label": section.get("title") or section.get("id") or ""}
                           for section in (unit.get("sections") or [])]}
             for unit in (guide.get("outline") or [])]
    return {"course_id": course_id, "state": "ready", "detail": "", "fix": None, "units": units}


def _voice_spec(cfg, payload):
    narration = cfg["narration"]
    return {"engine": narration["engine"], "rate": narration["rate"], "tail_silence": narration["tail_silence"],
            "language": payload["language"]}


def _image_ref(course_id, job_id):
    job = jobs.status(job_id)
    if job["course_id"] != course_id or job["backend"] != "image" or job["status"] != "completed" \
            or "image" not in job.get("sha256", {}):
        raise ContentError(f"Slide image {job_id} is not a completed image job of this course")
    return {"image_job": job_id, "image_sha256": job["sha256"]["image"]}


def build_spec(course_id, backend, record, cfg, silent=False):
    """Everything a render needs, frozen at request time (later config edits do not change a job)."""
    payload = record["payload"]
    spec = {"kind": backend, "course_id": course_id, "script_id": record["script_id"],
            "script_sha256": record["sha256"], "title": payload.get("title", "")}
    if backend == "narration":
        spec.update(_voice_spec(cfg, payload), scenes=payload["scenes"],
                    voice=voice_for(cfg, payload["language"]))
    elif backend == "podcast":
        engine = cfg["narration"]["engine"]
        if engine == lp.audio().ENGINE_DIA:
            # Dia renders the exchange in one pass and takes its two speakers from the script's tags,
            # so a voice pair is neither required nor meaningful here -- and asking for one would
            # refuse the only backend this engine exists for.
            if payload["language"] not in lp.audio().DIA_LANGUAGES:
                raise ContentError("Dia is English only; it cannot narrate " + repr(payload["language"]))
            spec.update(_voice_spec(cfg, payload), turns=payload["turns"], names=payload["names"],
                        concept=payload.get("concept", ""), voices=None)
        else:
            spec.update(_voice_spec(cfg, payload), turns=payload["turns"], names=payload["names"],
                        concept=payload.get("concept", ""), voices=voices_for(cfg, payload["language"]))
    elif backend == "image":
        image = cfg["image"]
        seed = payload["seed"]
        if seed is None:
            seed = int(record["sha256"][:8], 16) % (2 ** 31)
        spec.update(engine="qwen-image", model_id=image["model_id"], model_id_verified=False,
                    loader=image["loader"], steps=image["steps"], size=payload["size"] or image["size"],
                    seed=seed, prompt=payload["prompt"], negative_prompt=payload["negative_prompt"],
                    alt=payload["alt"], caption=payload["caption"])
    else:
        slides = []
        for slide in payload["slides"]:
            image = slide["image"]
            source = _image_ref(course_id, image["job_id"]) if "job_id" in image else {"color": image["color"]}
            slides.append({"id": slide["id"], "narration": slide["narration"], **source})
        spec.update(_voice_spec(cfg, payload), slides=slides, voice=voice_for(cfg, payload["language"]),
                    generated_video=False)
        # A silent deck's own switch rides on the spec only when it is ON, so a job asked for a
        # narrated deck is exactly the spec it was before this route existed.
        if silent:
            spec["silent"] = True
    return spec


def request(course_id, script_id, backend, *, scope=None, silent=False):
    """Start one job from a saved script, only when the backend is ready.

    *scope* is the part of the course this was asked for, in ``practice``'s own vocabulary. The
    caller owns it (the learnable choice is made on the creation, not by the tutor), and it is
    recorded on the JOB -- not on the tutor's script, whose digest and identity belong to what the
    tutor wrote. A job with no scope of its own reads as the whole course.

    *silent* is the narrated-slides backend's own switch: the deck's slides are drawn as frames
    carrying their own words and no narration is spoken, so the job has neither a track nor
    subtitles. It travels to the job spec the way *scope* travels to the job record, and it is
    refused for a backend that has nothing to switch off -- a silent picture or a silent quiz is
    not a thing.
    """
    check_course(course_id)
    if backend not in BACKENDS:
        raise ContentError(f"Unknown content backend {backend!r}; choose one of {', '.join(BACKENDS)}")
    if backend == "variant":
        raise ContentError("Variants are written by the tutor and linked with link_variant; nothing renders them.")
    if type(silent) is not bool:
        raise ContentError("silent must be true or false")
    if silent and backend != "narrated-slides":
        raise ContentError("Only narrated-slides renders a deck's own words instead of speaking them; "
                           f"a silent {backend} is not a thing.")
    check_id(script_id, SCRIPT_ID, "script id")
    record = scripts.load(course_id, script_id)
    wanted = scripts.BACKEND_KINDS[backend]
    if record["kind"] != wanted:
        raise ContentError(f"The {backend} backend renders {wanted} scripts; this one is {record['kind']}.")
    state = registry.status_of(backend)
    if state["state"] != "ready":
        return {"started": False, "backend": backend, "state": state["state"], "detail": state["detail"],
                "fix": state["fix"]}
    cfg = config.load()
    # The capacity check, queued record and launch are one critical section. The
    # worker detaches immediately, so holding this lock through launcher() does not
    # hold it for the render itself; it prevents two simultaneous calls from both
    # passing the capacity check before either job becomes visible.
    with _JOB_ADMISSION_LOCK:
        if jobs.active_count() >= cfg["jobs"]["max_concurrent"]:
            raise ContentError("Another content job is still running; try again when it finishes.")
        job = jobs.create(course_id, backend, build_spec(course_id, backend, record, cfg, silent=silent),
                          deadline_seconds=cfg["jobs"]["deadline"],
                          scope=_scope_for(record, scope), silent=silent)
        try:
            registry.launcher()(job["job_id"])
        except Exception as exc:  # the job must not sit queued until its deadline
            stored = jobs.load(job["job_id"])
            if stored["status"] in ("queued", "running"):
                stored["status"], stored["error"] = "failed", f"The worker could not start: {exc}"[:500]
                jobs.save(stored, "failed")
    result = jobs.status(job["job_id"])
    result["started"] = True
    return result


# ---------------------------------------------------------------------------
# C1 additions (PLAN 5.1 C1 scope addition, round 4): output files, transcript,
# owner review. Additive only: nothing above this line changed.

import hashlib as _hashlib
import os as _os
import re as _re
import stat as _stat
from pathlib import Path as _Path

from .base import now_iso as _now_iso

#: Output role -> file suffixes it may have. A role outside this map is never served.
OUTPUT_ROLES = {"audio": (".wav", ".mp3", ".m4a"), "subtitles": (".srt", ".vtt"), "transcript": (".md", ".txt"),
                "image": (".png",), "video": (".mp4",), "cues": (".json",), "prompt": (".json",),
                "manifest": (".json",), "receipt": (".json",),
                # The caption check writes its own evidence into the job: the report (what was heard,
                # per scene, with word times) and word-timed subtitles beside the scene-level ones.
                "captions": (".json",), "captions_srt": (".srt",)}
#: The learner's review of a finished job: decision -> the job's ``review`` value.
REVIEW_DECISIONS = {"accept": "reviewed", "reject": "rejected"}
REJECTED_LABEL = "Rejected - you marked this output as not usable; it is kept for reference only."
MAX_OUTPUT_BYTES = 1024 * 1024 * 1024
MAX_TRANSCRIPT_BYTES = 256 * 1024
_PLAIN_NAME = _re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}")
_CHUNK = 1024 * 1024


def _output_name(job, role):
    """The plain file name of *role* in *job*'s own folder, or a refusal."""
    if role not in OUTPUT_ROLES:
        raise ContentError("Unknown output role; choose one of " + ", ".join(OUTPUT_ROLES))
    rel = (job.get("outputs") or {}).get(role)
    if rel is None:
        raise KeyError(f"This content job has no {role} output")
    prefix = f"{job['course_id']}/{job['job_id']}/"
    name = rel[len(prefix):] if isinstance(rel, str) and rel.startswith(prefix) else ""
    if not _PLAIN_NAME.fullmatch(name) or _Path(name).suffix.lower() not in OUTPUT_ROLES[role]:
        raise ContentError("This output is not a plain file of its own job folder")
    return name


def _open_verified(job, role):
    """Open one output for reading: inside its job folder, a regular file, no symlink, digest intact.

    Returns ``(handle, size, name)``; the caller closes the handle. The digest is
    checked on the very handle that is returned, so a file swapped after the check
    is not the file that is served."""
    name = _output_name(job, role)
    directory = jobs.job_dir(job["course_id"], job["job_id"])
    path = directory / name
    try:
        before = _os.lstat(path)
        # Exact: a junction or link anywhere on the way (job folder, course folder) moves the
        # resolved file away from <content root>/<course>/<job>/<name> and is refused.
        expected = config.content_root().resolve(strict=True) / job["course_id"] / job["job_id"] / name
        inside_dir = path.resolve(strict=True) == expected
    except OSError:
        raise ContentError(f"The {role} output is missing") from None
    if directory.is_symlink() or _stat.S_ISLNK(before.st_mode) or not _stat.S_ISREG(before.st_mode) or not inside_dir:
        raise ContentError("This output is not a plain file of its own job folder")
    handle = open(path, "rb")
    try:
        opened = _os.fstat(handle.fileno())
        if (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino):
            raise ContentError("The output changed while it was opened; try again")
        if opened.st_size > MAX_OUTPUT_BYTES:
            raise ContentError("This output is too large to serve")
        expected = (job.get("sha256") or {}).get(role)
        if expected is not None:
            digest = _hashlib.sha256()
            for block in iter(lambda: handle.read(_CHUNK), b""):
                digest.update(block)
            if digest.hexdigest() != expected:
                raise ContentError(f"The {role} output changed after it was rendered; it is not served")
            handle.seek(0)
        return handle, opened.st_size, name
    except BaseException:
        handle.close()
        raise


def open_output(job_id, role):
    """One finished output of a job, for the files route: ``{handle, size, name, role, job_id, course_id}``."""
    job = jobs.load(job_id)
    if jobs.view(job)["status"] != "completed":
        raise ContentError("This content job has no finished output yet")
    handle, size, name = _open_verified(job, role)
    return {"handle": handle, "size": size, "name": name, "role": role, "job_id": job_id,
            "course_id": job["course_id"]}


def _script_words(job):
    """The words a job reads aloud, from its frozen spec; None for an image."""
    try:
        spec = jobs.read_spec(job)
    except ContentError:
        return None
    title = str(spec.get("title") or "").strip()
    if job.get("backend") == "podcast":
        names = spec.get("names") if isinstance(spec.get("names"), dict) else {}
        lines = [f"{names.get(t.get('speaker'), t.get('speaker'))}: {' '.join(str(t.get('text', '')).split())}"
                 for t in spec.get("turns") or [] if isinstance(t, dict)]
    elif job.get("backend") in ("narration", "narrated-slides"):
        rows = spec.get("scenes") if job.get("backend") == "narration" else spec.get("slides")
        lines = [" ".join(str(r.get("narration", "")).split()) for r in rows or [] if isinstance(r, dict)]
    else:
        return None
    body = "\n\n".join(line for line in lines if line)
    return (f"{title}\n\n{body}" if title else body) or None


def _transcript(job):
    """(text, source): the job's transcript file when it rendered one, else its script's words."""
    if jobs.view(job)["status"] == "completed" and "transcript" in (job.get("outputs") or {}):
        try:
            handle, size, _ = _open_verified(job, "transcript")
            with handle:
                if size <= MAX_TRANSCRIPT_BYTES:
                    return handle.read().decode("utf-8"), "file"
        except (ContentError, KeyError, UnicodeDecodeError, OSError):
            pass
    words = _script_words(job)
    return (words, "script") if words else (None, None)


def job_view(job_id):
    """``job_status`` plus ``transcript`` (text or None) and ``transcript_source`` (file | script | None)."""
    job = jobs.load(job_id)
    shown = jobs.view(job)
    shown["transcript"], shown["transcript_source"] = _transcript(job)
    if shown.get("status") == "completed" and shown.get("review") == "rejected":
        shown["label"] = REJECTED_LABEL
    return shown


def review_job(job_id, decision):
    """The learner's accept or reject of a finished job, bound to the bytes it rendered.

    ``accept`` -> review ``reviewed``, ``reject`` -> ``rejected``; either moves the
    job out of ``candidate``. Every recorded output must still hash to its digest.
    Repeating the current decision changes nothing; a different one replaces it."""
    if decision not in REVIEW_DECISIONS:
        raise ContentError("decision must be accept or reject")
    job = jobs.load(job_id)
    if jobs.view(job)["status"] != "completed":
        raise ContentError("Only a finished content job can be reviewed")
    for role in sorted(job.get("sha256") or {}):
        handle, _, _ = _open_verified(job, role)
        handle.close()
    target = REVIEW_DECISIONS[decision]
    unchanged = job.get("review") == target
    if not unchanged:
        job["review"] = target
        job["review_record"] = {"decision": decision, "by": "owner", "at": _now_iso(),
                                "sha256": dict(job.get("sha256") or {})}
        jobs.save(job, target)
    shown = job_view(job_id)
    shown["unchanged"] = unchanged
    return shown


def _job_title(job):
    """The job's authored title from its frozen spec, or None; never a reason to refuse a delete."""
    try:
        spec = jobs.read_spec(job)
    except ContentError:
        return None
    title = spec.get("title") if isinstance(spec, dict) else None
    return title if isinstance(title, str) and title.strip() else None


def _folder_size(folder):
    """``(files, bytes)`` of a job folder by walking it: no hashing, so the receipt is honest."""
    files = total = 0
    if not folder.is_dir() or folder.is_symlink():
        return files, total
    for root, _dirs, names in os.walk(folder):
        for name in names:
            path = Path(root) / name
            try:
                if path.is_file() and not path.is_symlink():
                    total += path.stat().st_size
                    files += 1
            except OSError:
                continue
    return files, total


def delete_job(course_id, job_id):
    """The owner's delete of one finished content job: recoverable, receipted and never destructive.

    The course comes from the ledger's ``created`` line and must equal the route's
    course; the **stored** status must be ``completed`` or ``failed`` (a queued or
    running job's worker would recreate ``job.json`` in a moved-away folder, while
    ``view`` masks an overdue one as failed). The job folder is then *moved* -- never
    unlinked -- into ``<course>/.trash-<utc>/``, and only afterwards is one
    ``deleted`` line appended to ``jobs.jsonl``. Move before append: the crash window
    leaves the bytes in the trash and the ledger untouched, so no record is lost.
    """
    check_course(course_id)
    check_id(job_id, JOB_ID, "job id")                 # the pattern, before any path is built
    course = jobs.course_of(job_id)                    # the ledger's created line, else KeyError (404)
    if course != course_id or jobs.is_deleted(job_id):
        raise KeyError("Unknown content job")          # unknown, another course, or already deleted
    job = jobs.load(job_id)                            # proves job.json exists and matches its folder
    if job.get("status") not in ("completed", "failed"):
        raise ContentError("Only a finished content job can be deleted.")
    folder = jobs.job_dir(course_id, job_id)
    if folder.is_symlink():
        raise ContentError("Content symlinks are not allowed")
    files, total = _folder_size(folder)
    title = _job_title(job)                            # read before the move: spec.json travels with it
    trashed_to = None
    if folder.is_dir():
        trash_root = config.content_root() / course_id / f".trash-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}"
        trash_root.mkdir(parents=True, exist_ok=True)
        destination = trash_root / job_id
        if destination.exists():
            # A second delete inside the same second must not clobber the first.
            destination = trash_root / f"{job_id}-{uuid.uuid4().hex[:8]}"
        shutil.move(str(folder), str(destination))     # moved, never unlinked
        trashed_to = str(destination)
        try:  # best effort: the trash folder describes itself even without the ledger
            jobs.write_json(destination / "deleted.json", {
                "job_id": job_id, "course_id": course_id, "backend": job.get("backend"),
                "deleted_at": _now_iso(), "by": "owner", "trashed_to": trashed_to})
        except OSError:
            pass
    jobs.mark_deleted(job, trashed_to=trashed_to)      # append-only, and only after the move
    return {"job_id": job_id, "course_id": course_id, "backend": job.get("backend"), "removed": True,
            "title": title, "files": files, "bytes": total, "trashed_to": trashed_to,
            "recoverable": True, "at": _now_iso()}
