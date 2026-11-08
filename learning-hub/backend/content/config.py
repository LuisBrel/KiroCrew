"""Content-backend settings: ``data/content/config.json`` plus a few env overrides.

The file lives in the app's own data folder (``storage: true``), so it survives
app updates and never ships in the install candidate. Unknown keys are refused
rather than ignored, so a typo shows up as an ``error`` row in the GUI instead
of silently falling back to a default. Reading the settings never creates a
file or a folder.

``DELIVERY_PRESETS`` is the one place the GUI's named delivery presets are
defined. A preset is a *shortcut over the knobs*: it names values for the
narration knobs below, and it is never a second place a value can live, so the
knobs stay the only thing the pipeline reads.
"""
from __future__ import annotations

import copy
import json
import math
import os
import re
import shutil
import threading
from pathlib import Path
from urllib.parse import urlsplit

from . import generators as generator_table
from . import styles as style_table
from .base import ContentError

APP_ROOT = Path(__file__).resolve().parents[2]
MAX_CONFIG_BYTES = 64 * 1024
IMAGE_SIZES = (512, 768, 1024, 1328)
_LOCK = threading.RLock()
ENGINE_ALIASES = {"macos-say": "macos-say", "say": "macos-say",
                  "windows-sapi": "windows-sapi", "sapi": "windows-sapi",
                  "qwen3-tts": "qwen3-tts-local", "qwen3-tts-local": "qwen3-tts-local",
                  "kokoro": "kokoro-mlx-local", "kokoro-mlx-local": "kokoro-mlx-local",
                  "chatterbox": "chatterbox-mlx-local", "chatterbox-mlx-local": "chatterbox-mlx-local",
                  "higgs": "higgs-mlx-local", "higgs-mlx-local": "higgs-mlx-local",
                  "voxcpm": "voxcpm2-mlx-local", "voxcpm2": "voxcpm2-mlx-local",
                  "voxcpm2-mlx-local": "voxcpm2-mlx-local",
                  "dia": "dia-mlx-local", "dia-mlx-local": "dia-mlx-local"}
DEFAULTS = {
    # `rate` is words-per-minute for the OS voices only; the model engines take a
    # `speed` multiplier instead, and Chatterbox additionally exposes its own delivery
    # controls. They are stored here because they are what the worker is invoked with.
    # The shipped fallback is the OS voice, because a machine without a model runtime must still be
    # able to narrate; the *saved* setting is what the app actually uses, and this app's saved
    # setting is Qwen3-TTS (see README). Nothing here removes an engine: all five stay available.
    #
    # `instruct` is the plain-language style direction Qwen3-TTS reads (its worker's
    # --instruct): the one control that says *how* to say the words rather than how fast. It may
    # be empty, and an engine that reads no such knob never sees it.
    "narration": {"engine": "macos-say", "voice_en": "Samantha", "voice_de": "Anna",
                  "rate": 165, "tail_silence": 0.6, "speed": 1.0,
                  "exaggeration": 0.5, "cfg_weight": 0.5, "temperature": 0.8,
                  "instruct": "Speak like a patient teacher explaining something you enjoy: "
                              "clear, warm and unhurried, with a small lift on the important word."},
    "podcast": {"voice_a": None, "voice_b": None, "voice_a_de": None, "voice_b_de": None},
    # The pre-generation choices are remembered here rather than in the browser, so the same
    # choices follow the learner between devices. Empty means "nothing chosen": the panel then
    # shows the table's own defaults (content/styles.py), which stay the single source of them.
    "create": {"length": "", "styles": [], "focus": "",
               # What a generated artifact should look like. Empty means "nothing chosen", which is
               # the behaviour that existed before content/generators.py did.
               "image_style": "", "deck_size": "", "diagram_kind": ""},
    "image": {"model_id": None, "python": None, "model_dir": None, "loader": "pruna",
              "steps": 30, "size": 1024,
              # The comfyui loader renders through a ComfyUI server that is already running here
              # rather than through diffusers: the local address it answers on.
              "endpoint": None},
    "tools": {"ffmpeg": None, "ffprobe": None},
    # The caption checker: an ASR runtime interpreter, a local recogniser, and optionally a
    # forced aligner that times the words the script meant. Unset means the capability reports
    # not-configured; nothing is downloaded for it.
    "captions": {"python": None, "model_dir": None, "aligner_dir": None},
    # Whether a narrated SLIDE may move. Off, and it must stay off until the owner says otherwise:
    # learning-protocol/docs/learning-media/VIDEO_MODEL_ONLY.md bans "slideshows or camera motion
    # over a still image" as a substitute for scene animation, and a slide that pushes in is exactly
    # that route. A narrated slide deck was already permitted as its own honest kind (never
    # registered as generated video); making it move is a separate decision, and this is where it
    # is recorded. The capability itself lives in content/motion.py either way.
    "slides": {"motion": False},
    "jobs": {"max_concurrent": 1, "timeout": 1800, "deadline": 7200},
}
#: Named delivery presets: a preset maps its name to the *knob values* it stands for, so
#: choosing one writes those knobs rather than being stored beside them. A script scene or
#: a podcast turn may name one (``"delivery": "warm"``) and the narration backend reads the
#: preset's values for that group of lines. A preset may also carry an ``instruct`` string: it is
#: the same shortcut expressed in the one control Qwen3-TTS reads (plain-language style
#: direction), and an engine without that control simply never receives the key. Every numeric
#: value must stay inside the ranges ``_validate`` enforces on the matching knob, or a preset
#: could save a file the next read refuses; ``tests/test_content_settings.py`` holds that check.
DELIVERY_PRESETS = {
    "calm": {"speed": 0.95, "exaggeration": 0.35, "cfg_weight": 0.6, "temperature": 0.7,
             "instruct": "Speak slowly and calmly, unhurried, with a steady reassuring tone and "
                         "small pauses between thoughts."},
    "warm": {"speed": 1.0, "exaggeration": 0.5, "cfg_weight": 0.5, "temperature": 0.8,
             "instruct": "Speak warmly and encouragingly, like a patient teacher who is glad to "
                         "explain this and wants it to land."},
    "lively": {"speed": 1.1, "exaggeration": 0.8, "cfg_weight": 0.4, "temperature": 1.0,
               "instruct": "Speak with energy and momentum, brighter and a little quicker, lifting "
                           "the key words as if the idea is exciting."},
}
#: Environment overrides; Qwen3-TTS and Kokoro paths keep Learning Protocol's own
#: variables (LEARNING_QWEN_TTS_PYTHON/MODEL, LEARNING_KOKORO_PYTHON/MODEL),
#: which its helpers read directly.
ENV = {("image", "python"): "LEARNING_IMAGE_PYTHON", ("image", "model_dir"): "LEARNING_IMAGE_MODEL",
       ("image", "model_id"): "LEARNING_IMAGE_MODEL_ID"}
MODEL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,199}")
VOICE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._()'-]{0,63}")


def local_http_endpoint(value) -> bool:
    """Whether *value* is a plain HTTP URL on the loopback interface.

    Prefix matching admitted hosts such as ``localhost.example.net``. The exact
    parsed hostname, scheme and absence of credentials/path/query/fragment are
    checked here so a mutable DNS name cannot turn a local setting into a remote
    request.
    """
    if not isinstance(value, str) or not value or len(value) > 2048:
        return False
    try:
        parsed = urlsplit(value)
        parsed.port
    except ValueError:
        return False
    return (
        parsed.scheme == "http"
        and parsed.hostname in ("127.0.0.1", "localhost", "::1")
        and parsed.username is None
        and parsed.password is None
        and parsed.path in ("", "/")
        and not parsed.query
        and not parsed.fragment
    )


def app_data() -> Path:
    """The app's data folder (same root study_timer._app_data resolves)."""
    return APP_ROOT / "data"


def content_root() -> Path:
    return app_data() / "content"


def config_path() -> Path:
    return content_root() / "config.json"


_which = shutil.which


def find_tool(cfg, name):
    """tools.<name> when set and present, else the command on PATH, else None."""
    configured = cfg["tools"].get(name)
    if configured:
        return configured if Path(configured).is_file() else None
    return _which(name)


def keys():
    """Every accepted dotted key with its default, for docs and the Mac setup notes."""
    return {f"{section}.{key}": value for section, values in DEFAULTS.items() for key, value in values.items()}


def load() -> dict:
    """Defaults merged with config.json and env overrides. Raises ContentError on a bad file."""
    merged = copy.deepcopy(DEFAULTS)
    path = config_path()
    if path.is_file():
        if path.stat().st_size > MAX_CONFIG_BYTES:
            raise ContentError("data/content/config.json is larger than 64 KB")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            raise ContentError(f"data/content/config.json is not valid JSON ({exc})") from None
        if not isinstance(data, dict):
            raise ContentError("data/content/config.json must hold an object")
        for section, values in data.items():
            if section not in DEFAULTS or not isinstance(values, dict):
                raise ContentError(f"Unknown setting section {section!r} in data/content/config.json")
            for key, value in values.items():
                if key not in DEFAULTS[section]:
                    raise ContentError(f"Unknown setting {section}.{key} in data/content/config.json")
                merged[section][key] = value
    for (section, key), name in ENV.items():
        value = (os.environ.get(name) or "").strip()
        if value:
            merged[section][key] = value
    return _validate(merged)


def _bad(key, why):
    return ContentError(f"Setting {key} {why}")


def _text(value, key, pattern=None):
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise _bad(key, "must be text or null")
    value = value.strip()
    if pattern is not None and not pattern.fullmatch(value):
        raise _bad(key, "has unsupported characters")
    return value


def _path(value, key):
    value = _text(value, key)
    return None if value is None else str(Path(value).expanduser())


def _int(value, key, low, high):
    if type(value) is not int or not low <= value <= high:
        raise _bad(key, f"must be a whole number from {low} to {high}")
    return value


def _validate(cfg):
    n, p, i, s, j = (cfg[k] for k in ("narration", "podcast", "image", "tools", "jobs"))
    if n["engine"] not in ENGINE_ALIASES:
        raise _bad("narration.engine",
                   "must be macos-say, windows-sapi, qwen3-tts, kokoro, chatterbox, higgs, voxcpm2 or dia")
    n["engine"] = ENGINE_ALIASES[n["engine"]]
    for key in ("voice_en", "voice_de"):
        n[key] = _text(n[key], f"narration.{key}", VOICE)
    n["rate"] = _int(n["rate"], "narration.rate", 80, 250)
    tail = n["tail_silence"]
    if type(tail) not in (int, float) or not math.isfinite(tail) or not 0 <= tail <= 3:
        raise _bad("narration.tail_silence", "must be 0-3 seconds")
    for key, low, high in (("speed", 0.5, 2.0), ("exaggeration", 0.0, 2.0),
                           ("cfg_weight", 0.0, 1.0), ("temperature", 0.1, 2.0)):
        value = n[key]
        if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
            raise _bad(f"narration.{key}", f"must be {low}-{high}")
    # The style direction may be empty (use the engine's own delivery), which is why it is not
    # put through `_text`: that helper refuses a blank string.
    instruct = n["instruct"]
    if not isinstance(instruct, str) or len(instruct) > 300:
        raise _bad("narration.instruct", "must be text up to 300 characters")
    n["instruct"] = instruct.strip()
    for key in p:
        p[key] = _text(p[key], f"podcast.{key}", VOICE)
    c = cfg["create"]
    if not isinstance(c, dict):
        raise _bad("create", "must be an object")
    length = c.get("length")
    if length is None:
        length = ""
    if not isinstance(length, str) or length not in ("", *style_table.LENGTHS):
        raise _bad("create.length", "must be empty or one of " + ", ".join(style_table.LENGTHS))
    chosen = c.get("styles")
    if chosen is None:
        chosen = []
    if not isinstance(chosen, list) or any(not isinstance(key, str) for key in chosen):
        raise _bad("create.styles", "must be a list of style names")
    if len(chosen) != len(set(chosen)):
        raise _bad("create.styles", "must not repeat a style")
    unknown = [key for key in chosen if key not in style_table.STYLE_PRESETS]
    if unknown:
        raise _bad("create.styles", "unknown style " + ", ".join(unknown))
    if len(chosen) > style_table.MAX_STYLES:
        raise _bad("create.styles", f"at most {style_table.MAX_STYLES} styles can be combined")
    focus = c.get("focus")
    if focus is None:
        focus = ""
    if not isinstance(focus, str) or len(focus) > 500:
        raise _bad("create.focus", "must be text up to 500 characters")
    for key, table in (("image_style", generator_table.IMAGE_STYLES),
                       ("deck_size", generator_table.DECK_SIZES),
                       ("diagram_kind", generator_table.DIAGRAM_KINDS)):
        chosen_preset = c.get(key)
        if chosen_preset is None:
            chosen_preset = ""
        if not isinstance(chosen_preset, str) or (chosen_preset and chosen_preset not in table):
            raise _bad(f"create.{key}", "must be empty or one of " + ", ".join(table))
        c[key] = chosen_preset
    c.update(length=length, styles=list(chosen), focus=focus.strip())
    i["model_id"] = _text(i["model_id"], "image.model_id", MODEL_ID)
    i["python"] = _path(i["python"], "image.python")
    i["model_dir"] = _path(i["model_dir"], "image.model_dir")
    if i["loader"] not in ("pruna", "diffusers", "comfyui"):
        raise _bad("image.loader", "must be pruna, diffusers or comfyui")
    if i["loader"] == "comfyui":
        endpoint = i.get("endpoint")
        if endpoint is not None and not local_http_endpoint(endpoint):
            raise _bad("image.endpoint", "must be a local http address like http://127.0.0.1:8000")
        i["endpoint"] = endpoint
    i["steps"] = _int(i["steps"], "image.steps", 1, 200)
    if i["size"] not in IMAGE_SIZES or type(i["size"]) is not int:
        raise _bad("image.size", "must be one of " + ", ".join(map(str, IMAGE_SIZES)))
    for key in ("ffmpeg", "ffprobe"):
        s[key] = _path(s[key], f"tools.{key}")
    for key in ("python", "model_dir", "aligner_dir"):
        cfg["captions"][key] = _path(cfg["captions"][key], f"captions.{key}")
    j["max_concurrent"] = _int(j["max_concurrent"], "jobs.max_concurrent", 1, 4)
    # A boolean, and deliberately nothing cleverer: this one records a policy decision, so a typo
    # that reads as truthy must not quietly switch a banned route on.
    if type(cfg["slides"]["motion"]) is not bool:
        raise _bad("slides.motion", "must be true or false")
    j["timeout"] = _int(j["timeout"], "jobs.timeout", 30, 86400)
    j["deadline"] = _int(j["deadline"], "jobs.deadline", 60, 172800)
    return cfg


def save(patch: dict) -> dict:
    """Merge *patch* into the stored settings file and write it back, validated.

    Only known sections and keys are accepted, so a typo is refused here exactly
    as ``load`` refuses it on read; the merged result is validated with the same
    rules before anything is written, and the file is replaced atomically so a
    half-written config can never be read back. Values are stored in canonical
    form (engine aliases resolved). Returns the effective settings, so a caller
    can echo what is now in force.
    """
    if not isinstance(patch, dict):
        raise ContentError("settings must be an object")
    from . import jobs
    with _LOCK:
        path = config_path()
        stored = {}
        if path.is_file():
            if path.stat().st_size > MAX_CONFIG_BYTES:
                raise ContentError("data/content/config.json is larger than 64 KB")
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, ValueError) as exc:
                raise ContentError(f"data/content/config.json is not valid JSON ({exc})") from None
            if not isinstance(data, dict):
                raise ContentError("data/content/config.json must hold an object")
            stored = data
        for section, values in patch.items():
            if section not in DEFAULTS:
                raise ContentError(f"Unknown setting section {section!r}")
            if not isinstance(values, dict):
                raise ContentError(f"Setting section {section!r} must be an object")
            target = stored.setdefault(section, {})
            for key, value in values.items():
                if key not in DEFAULTS[section]:
                    raise ContentError(f"Unknown setting {section}.{key}")
                target[key] = value
        merged = copy.deepcopy(DEFAULTS)
        for section, values in stored.items():
            merged[section].update(values)
        merged = _validate(merged)
        clean = {section: {key: merged[section][key] for key in values} for section, values in stored.items()}
        if not clean:
            return load()
        jobs.write_json(path, clean)
        return load()
