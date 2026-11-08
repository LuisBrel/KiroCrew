#!/usr/bin/env python3
"""Explicit macOS-local narration engines with PCM-measured scene timing.

Three engines, all local, no network provider, no model download performed by
this module, no voice substitution and no phoneme-sync claim:

- ``macos-say`` (baseline): /usr/bin/say with an installed system voice.
- ``qwen3-tts-local``: the resident Qwen3-TTS CustomVoice checkpoint,
  synthesised through the host's Qwen3-TTS runtime interpreter via
  ``learning_media_qwen_tts_worker.py``.
- ``kokoro-mlx-local``: the resident
  Kokoro-82M MLX checkpoint with its pinned narrator voices, synthesised
  through the host's pinned Kokoro MLX runtime interpreter via
  ``learning_media_kokoro_worker.py``. English narration only.

This module reads only scene IDs and narration; other lesson fields remain the
renderer's responsibility.
"""
from __future__ import annotations
import argparse
from array import array
import hashlib
import json
import math
import os
import platform
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import wave

LP_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_RATE = 48000

ENGINE_MACOS_SAY = "macos-say"
ENGINE_QWEN3_TTS = "qwen3-tts-local"
ENGINE_KOKORO = "kokoro-mlx-local"
#: Chatterbox multilingual (MLX) clones a REFERENCE CLIP rather than selecting a named
#: speaker: the v3 checkpoint ships no built-in voice, so a "voice" here is the name of a
#: reference WAV the caller resolves and passes in.
ENGINE_CHATTERBOX = "chatterbox-mlx-local"
#: Higgs Audio v2 3B (MLX) also clones a reference clip, and additionally needs its own audio
#: codec directory: the checkpoint and the codec are two separate downloads.
ENGINE_HIGGS = "higgs-mlx-local"
#: VoxCPM2 clones a reference clip too, and *additionally* accepts a written description of how
#: the voice should sound, which is why it carries the `instruct` control as well.
ENGINE_VOXCPM = "voxcpm2-mlx-local"
#: Dia renders a WHOLE two-host exchange in one pass from ``[S1]``/``[S2]`` tagged text, rather than
#: one clip per turn: it is the dialogue engine, not a voice, and it is English only.
ENGINE_DIA = "dia-mlx-local"
ENGINES = (ENGINE_MACOS_SAY, ENGINE_QWEN3_TTS, ENGINE_KOKORO, ENGINE_CHATTERBOX, ENGINE_HIGGS,
           ENGINE_VOXCPM, ENGINE_DIA)
ENGINE = ENGINE_MACOS_SAY  # backward-compatible alias for the original baseline
DEFAULT_VOICES = {ENGINE_MACOS_SAY: "Samantha", ENGINE_QWEN3_TTS: "Ryan",
                  ENGINE_KOKORO: "af_heart", ENGINE_CHATTERBOX: "house-female",
                  ENGINE_HIGGS: "house-female", ENGINE_VOXCPM: "house-female",
                  ENGINE_DIA: "dia"}

# Host-local Qwen3-TTS engine paths, rooted at $HOME so no personal path is baked
# into the package (the validator flags a hard-coded /Users/<name> token). Override
# with the environment variables when the runtime venv or the checkpoint live
# elsewhere; the engine fails closed when any of them is missing.
QWEN_TTS_PYTHON_DEFAULT = str(Path.home() / "Models/runtimes/agentic-voice-qwen3-tts/bin/python")
QWEN_TTS_MODEL_DEFAULT = str(Path.home() / "Models/speech/Qwen3-TTS-12Hz-1.7B-CustomVoice")
QWEN_TTS_WORKER = Path(__file__).resolve().parent / "learning_media_qwen_tts_worker.py"
QWEN_TTS_SPEAKERS = (
    "Vivian", "Serena", "Uncle_Fu", "Dylan", "Eric",
    "Ryan", "Aiden", "Ono_Anna", "Sohee",
)
QWEN_TTS_MODEL_ID = "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice"
QWEN_TTS_TIMEOUT = 1800  # seconds: model load + one batched synthesis

# Host-local Kokoro MLX engine paths and voice contract. The voice must match
# the engine's own naming (af_/am_ American, bf_/bm_ British); the worker fails
# closed when the named voice file is missing from the checkpoint directory.
# Override the runtime or the checkpoint with the environment variables when
# they live elsewhere.
KOKORO_PYTHON_DEFAULT = str(Path.home() / "Models/runtimes/learning-kokoro-mlx/bin/python")
KOKORO_MODEL_DEFAULT = str(Path.home() / "Models/tts/kokoro-82m")
KOKORO_WORKER = Path(__file__).resolve().parent / "learning_media_kokoro_worker.py"
KOKORO_VOICE = re.compile(r"[ab][fm]_[a-z0-9_]{1,32}")
KOKORO_MODEL_ID = "prince-canuma/Kokoro-82M"
KOKORO_TIMEOUT = 1800  # seconds: model load + one batched synthesis

# Chatterbox shares the MLX runtime interpreter with Kokoro -- both run on mlx-audio --
# so one provisioned venv carries both engines and no second environment is needed.
CHATTERBOX_PYTHON_DEFAULT = str(Path.home() / "Models/runtimes/learning-kokoro-mlx/bin/python")
CHATTERBOX_MODEL_DEFAULT = str(Path.home() / "Models/tts/chatterbox-multilingual-v3")
CHATTERBOX_WORKER = Path(__file__).resolve().parent / "learning_media_chatterbox_worker.py"
CHATTERBOX_MODEL_ID = "mlx-community/chatterbox-multilingual-v3"
#: The languages this checkpoint was qualified for here (it advertises more than this).
CHATTERBOX_LANGUAGES = ("en", "de")
CHATTERBOX_TIMEOUT = 1800  # seconds: model load + one batched synthesis

# Higgs Audio v2 3B shares the same MLX runtime interpreter (mlx-audio 0.5.0 carries its loader),
# but its weights and its audio codec are two separate local directories; both must be present.
HIGGS_PYTHON_DEFAULT = str(Path.home() / "Models/runtimes/learning-kokoro-mlx/bin/python")
HIGGS_MODEL_DEFAULT = str(Path.home() / "Models/tts/higgs-audio-v2-3B-mlx-q6")
HIGGS_CODEC_DEFAULT = str(Path.home() / "Models/tts/higgs-audio-v2-tokenizer")
HIGGS_WORKER = Path(__file__).resolve().parent / "learning_media_higgs_worker.py"
HIGGS_MODEL_ID = "mlx-community/higgs-audio-v2-3B-mlx-q6"
HIGGS_CODEC_ID = "mlx-community/higgs-audio-v2-tokenizer"
#: The languages this checkpoint was qualified for here (its card advertises more than this).
HIGGS_LANGUAGES = ("en", "de")
HIGGS_TIMEOUT = 1800  # seconds: model load + one batched synthesis

# VoxCPM2 shares the MLX runtime interpreter as well; its checkpoint is the 8-bit conversion that
# keeps the LM layers quantised and the audio decoder at full precision.
VOXCPM_PYTHON_DEFAULT = str(Path.home() / "Models/runtimes/learning-kokoro-mlx/bin/python")
VOXCPM_MODEL_DEFAULT = str(Path.home() / "Models/speech/VoxCPM2-8bit")
VOXCPM_WORKER = Path(__file__).resolve().parent / "learning_media_voxcpm_worker.py"
VOXCPM_MODEL_ID = "mlx-community/VoxCPM2-8bit"
#: The languages this checkpoint was qualified for here (its card advertises many more).
VOXCPM_LANGUAGES = ("en", "de")
VOXCPM_TIMEOUT = 1800  # seconds: model load + one batched synthesis

# Dia shares the MLX runtime and needs the descript audio codec in the local Hugging Face cache
# (its port builds the decoder from a hub id; the host runs children offline).
DIA_PYTHON_DEFAULT = str(Path.home() / "Models/runtimes/learning-kokoro-mlx/bin/python")
DIA_MODEL_DEFAULT = str(Path.home() / "Models/tts/dia-1.6b")
DIA_WORKER = Path(__file__).resolve().parent / "learning_media_dia_worker.py"
DIA_MODEL_ID = "mlx-community/Dia-1.6B-fp16"
DIA_LANGUAGES = ("en",)
DIA_TIMEOUT = 1800

#: Which languages each engine narrates here. A caller that has to explain a missing language can
#: then say whether the engine cannot narrate it at all or the voices were simply left unset.
ENGINE_LANGUAGES = {ENGINE_MACOS_SAY: ("en", "de"), ENGINE_QWEN3_TTS: ("en", "de"),
                    ENGINE_KOKORO: ("en",), ENGINE_CHATTERBOX: CHATTERBOX_LANGUAGES,
                    ENGINE_HIGGS: HIGGS_LANGUAGES, ENGINE_VOXCPM: VOXCPM_LANGUAGES}


def run(args, timeout=180):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=timeout)


def voices():
    if sys.platform != "darwin" or not Path("/usr/bin/say").is_file():
        raise ValueError("This explicit baseline requires macOS say; no fallback is configured")
    result = {}
    for line in run(["/usr/bin/say", "-v", "?"]).stdout.splitlines():
        match = re.match(r"^(.+?)\s+([a-z]{2}_[A-Z]{2})\s+#", line)
        if match:
            result[match[1].strip()] = match[2]
    return result


def qwen_tts_python():
    return (os.environ.get("LEARNING_QWEN_TTS_PYTHON") or "").strip() or QWEN_TTS_PYTHON_DEFAULT


def qwen_tts_model():
    return (os.environ.get("LEARNING_QWEN_TTS_MODEL") or "").strip() or QWEN_TTS_MODEL_DEFAULT


def kokoro_python():
    return (os.environ.get("LEARNING_KOKORO_PYTHON") or "").strip() or KOKORO_PYTHON_DEFAULT


def kokoro_model():
    return (os.environ.get("LEARNING_KOKORO_MODEL") or "").strip() or KOKORO_MODEL_DEFAULT


def chatterbox_python():
    return (os.environ.get("LEARNING_CHATTERBOX_PYTHON") or "").strip() or CHATTERBOX_PYTHON_DEFAULT


def chatterbox_model():
    return (os.environ.get("LEARNING_CHATTERBOX_MODEL") or "").strip() or CHATTERBOX_MODEL_DEFAULT


def higgs_python():
    return (os.environ.get("LEARNING_HIGGS_PYTHON") or "").strip() or HIGGS_PYTHON_DEFAULT


def higgs_model():
    return (os.environ.get("LEARNING_HIGGS_MODEL") or "").strip() or HIGGS_MODEL_DEFAULT


def higgs_codec():
    return (os.environ.get("LEARNING_HIGGS_CODEC") or "").strip() or HIGGS_CODEC_DEFAULT


def voxcpm_python():
    return (os.environ.get("LEARNING_VOXCPM_PYTHON") or "").strip() or VOXCPM_PYTHON_DEFAULT


def voxcpm_model():
    return (os.environ.get("LEARNING_VOXCPM_MODEL") or "").strip() or VOXCPM_MODEL_DEFAULT


def dia_python():
    return (os.environ.get("LEARNING_DIA_PYTHON") or "").strip() or DIA_PYTHON_DEFAULT


def dia_model():
    return (os.environ.get("LEARNING_DIA_MODEL") or "").strip() or DIA_MODEL_DEFAULT


def default_voice(engine):
    try:
        return DEFAULT_VOICES[engine]
    except KeyError:
        raise ValueError(f"Unsupported narration engine {engine!r}; supported: {', '.join(ENGINES)}") from None


def validate_scenes(value):
    rows = value.get("scenes") if isinstance(value, dict) else value
    if not isinstance(rows, list) or not 1 <= len(rows) <= 50:
        raise ValueError("Supply 1–50 narration scenes")
    result, ids = [], set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Each scene requires id and narration")
        identifier, text = row.get("id"), row.get("narration")
        if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", identifier) or identifier in ids:
            raise ValueError("Scene IDs must be unique simple identifiers")
        if not isinstance(text, str) or not text.strip() or len(text) > 2500:
            raise ValueError("Each narration must contain 1–2500 characters")
        if "[[" in text or any(ord(c) < 32 and c not in "\n\t" for c in text):
            raise ValueError("Narration cannot include speech-control markup or control characters")
        result.append({"id": identifier, "narration": text.strip()})
        ids.add(identifier)
    if sum(len(row["narration"]) for row in result) > 30000:
        raise ValueError("Narration exceeds the 30000-character batch limit")
    return result


def prepare_output(path):
    path = Path(path).expanduser()
    if not path.is_absolute():
        path = LP_ROOT / path
    owned = LP_ROOT / "output"
    resolved = path.resolve()
    if resolved == owned.resolve() or not resolved.is_relative_to(owned.resolve()):
        raise ValueError("Audio outputs must use a new subdirectory of Learning Protocol output/")
    if any(part.is_symlink() for part in [path, *path.parents]):
        raise ValueError("Output paths cannot contain symlinks")
    path.mkdir(parents=True, exist_ok=False)
    return path


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inspect_wav(path):
    with wave.open(str(path), "rb") as stream:
        if stream.getnchannels() != 1 or stream.getsampwidth() != 2 or stream.getframerate() != SAMPLE_RATE or stream.getcomptype() != "NONE":
            raise ValueError("Expected 48 kHz mono 16-bit PCM")
        frames = stream.getnframes()
        samples = array("h", stream.readframes(frames))
    if sys.byteorder != "little":
        samples.byteswap()
    if frames < SAMPLE_RATE // 10 or len(samples) != frames:
        raise ValueError("Narration is empty, truncated or too short")
    peak = max(abs(x) for x in samples)
    rms = math.sqrt(sum(x*x for x in samples) / frames) / 32768
    if peak >= 32760:
        raise ValueError("Narration contains clipped or near-full-scale samples")
    if rms < 0.001:
        raise ValueError("Narration is silent or effectively inaudible")
    return {"frames": frames, "duration": frames / SAMPLE_RATE, "peak": peak / 32768,
            "rms_dbfs": 20 * math.log10(rms), "sha256": sha256(path)}


def timestamp(seconds):
    milliseconds = round(seconds * 1000)
    hours, remainder = divmod(milliseconds, 3600000)
    minutes, remainder = divmod(remainder, 60000)
    seconds, milliseconds = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"


def _run_qwen_worker(scenes, voice, language, out):
    """Batch-synthesise every scene with the local Qwen3-TTS runtime.

    Runs ``learning_media_qwen_tts_worker.py`` once with the host runtime
    interpreter; the worker loads the checkpoint, writes one native-rate WAV
    per scene into ``<out>/engine/`` and prints a JSON summary on stdout.
    Fails closed with a ValueError when the engine is not fully present.
    """
    python, model = qwen_tts_python(), qwen_tts_model()
    missing = [path for path in (python, model, str(QWEN_TTS_WORKER)) if not Path(path).exists()]
    if missing:
        raise ValueError(
            "Qwen3-TTS narration engine unavailable — missing: " + ", ".join(missing)
            + ". Set LEARNING_QWEN_TTS_PYTHON / LEARNING_QWEN_TTS_MODEL or use engine "
            + f"'{ENGINE_MACOS_SAY}'."
        )
    work = out / "engine"
    scenes_path = out / "scenes.request.json"
    scenes_path.write_text(json.dumps(scenes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    command = [
        python, str(QWEN_TTS_WORKER),
        "--model", model, "--scenes", str(scenes_path),
        "--out-dir", str(work), "--speaker", voice, "--language", language,
    ]
    try:
        result = run(command, timeout=QWEN_TTS_TIMEOUT)
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or "").strip().splitlines()
        raise ValueError(
            f"Qwen3-TTS worker failed (rc={error.returncode}): "
            + (detail[-1] if detail else "no stderr output")
        ) from error
    summary = None
    for line in (result.stdout or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                summary = json.loads(line)
            except ValueError:
                continue
    if not summary or summary.get("engine") != ENGINE_QWEN3_TTS:
        raise ValueError("Qwen3-TTS worker produced no engine summary on stdout")
    return summary


def _run_kokoro_worker(scenes, voice, language, out):
    """Batch-synthesise every scene with the pinned local Kokoro MLX runtime.

    Runs ``learning_media_kokoro_worker.py`` once with the host Kokoro runtime
    interpreter; the worker loads the checkpoint, writes one 24 kHz WAV per
    scene into ``<out>/engine/`` and prints a JSON summary on stdout. Fails
    closed with a ValueError when the engine is not fully present.
    """
    python, model = kokoro_python(), kokoro_model()
    missing = [path for path in (python, model, str(KOKORO_WORKER)) if not Path(path).exists()]
    if missing:
        raise ValueError(
            "Kokoro narration engine unavailable — missing: " + ", ".join(missing)
            + ". Set LEARNING_KOKORO_PYTHON / LEARNING_KOKORO_MODEL or use engine "
            + f"'{ENGINE_MACOS_SAY}'."
        )
    work = out / "engine"
    scenes_path = out / "scenes.request.json"
    scenes_path.write_text(json.dumps(scenes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    command = [
        python, str(KOKORO_WORKER),
        "--model", model, "--scenes", str(scenes_path),
        "--out-dir", str(work), "--voice", voice, "--language", language,
    ]
    try:
        result = run(command, timeout=KOKORO_TIMEOUT)
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or "").strip().splitlines()
        raise ValueError(
            f"Kokoro worker failed (rc={error.returncode}): "
            + (detail[-1] if detail else "no stderr output")
        ) from error
    summary = None
    for line in (result.stdout or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                summary = json.loads(line)
            except ValueError:
                continue
    if not summary or summary.get("engine") != ENGINE_KOKORO:
        raise ValueError("Kokoro worker produced no engine summary on stdout")
    return summary


def _run_chatterbox_worker(scenes, voice, language, out, reference):
    """Batch-synthesise every scene by cloning *reference* with the local Chatterbox runtime.

    Runs ``learning_media_chatterbox_worker.py`` once with the host MLX interpreter; the
    worker loads the checkpoint, clones the reference clip for every scene, writes one
    24 kHz WAV per scene into ``<out>/engine/`` and prints a JSON summary on stdout.
    Fails closed with a ValueError when the engine or the reference is not present.
    """
    python, model = chatterbox_python(), chatterbox_model()
    missing = [path for path in (python, model, str(CHATTERBOX_WORKER), str(reference))
               if not Path(path).exists()]
    if missing:
        raise ValueError(
            "Chatterbox narration engine unavailable -- missing: " + ", ".join(missing)
            + ". Set LEARNING_CHATTERBOX_PYTHON / LEARNING_CHATTERBOX_MODEL or use engine "
            + f"'{ENGINE_MACOS_SAY}'."
        )
    work = out / "engine"
    scenes_path = out / "scenes.request.json"
    scenes_path.write_text(json.dumps(scenes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    command = [python, str(CHATTERBOX_WORKER), "--model", model, "--scenes", str(scenes_path),
               "--out-dir", str(work), "--reference", str(reference), "--language", language]
    try:
        result = run(command, timeout=CHATTERBOX_TIMEOUT)
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or "").strip().splitlines()
        raise ValueError(
            f"Chatterbox worker failed (rc={error.returncode}): "
            + (detail[-1] if detail else "no stderr output")
        ) from error
    summary = None
    for line in (result.stdout or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                summary = json.loads(line)
            except ValueError:
                continue
    if not summary or summary.get("engine") != ENGINE_CHATTERBOX:
        raise ValueError("Chatterbox worker produced no engine summary on stdout")
    return summary


def _run_higgs_worker(scenes, voice, language, out, reference):
    """Batch-synthesise every scene with the voice cloned from *reference* by Higgs v2 3B.

    Same shape as the Chatterbox runner, with one difference that matters offline: the codec must
    be handed over explicitly, because the MLX port would otherwise resolve it through
    ``snapshot_download`` and fail under ``HF_HUB_OFFLINE=1``. Fails closed with a ValueError when
    the runtime, the checkpoint, the codec or the reference clip is missing.
    """
    python, model, codec = higgs_python(), higgs_model(), higgs_codec()
    missing = [path for path in (python, model, codec, str(HIGGS_WORKER), str(reference))
               if not Path(path).exists()]
    if missing:
        raise ValueError(
            "Higgs narration engine unavailable -- missing: " + ", ".join(missing)
            + ". Set LEARNING_HIGGS_PYTHON / LEARNING_HIGGS_MODEL / LEARNING_HIGGS_CODEC or use "
            + f"engine '{ENGINE_MACOS_SAY}'."
        )
    work = out / "engine"
    scenes_path = out / "scenes.request.json"
    scenes_path.write_text(json.dumps(scenes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    command = [python, str(HIGGS_WORKER), "--model", model, "--codec", codec,
               "--scenes", str(scenes_path), "--out-dir", str(work),
               "--reference", str(reference), "--language", language]
    try:
        result = run(command, timeout=HIGGS_TIMEOUT)
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or "").strip().splitlines()
        raise ValueError(
            f"Higgs worker failed (rc={error.returncode}): "
            + (detail[-1] if detail else "no stderr output")
        ) from error
    summary = None
    for line in (result.stdout or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                summary = json.loads(line)
            except ValueError:
                continue
    if not summary or summary.get("engine") != ENGINE_HIGGS:
        raise ValueError("Higgs worker produced no engine summary on stdout")
    return summary


def _run_voxcpm_worker(scenes, voice, language, out, reference, instruct=""):
    """Batch-synthesise every scene with VoxCPM2, cloning *reference* and describing the voice.

    VoxCPM2 is the one engine here that takes both a clip and a written description: the clip is
    the voice, and ``instruct`` (when the caller has one) says how that voice should land. Fails
    closed with a ValueError when the runtime, the checkpoint or the reference clip is missing.
    """
    python, model = voxcpm_python(), voxcpm_model()
    missing = [path for path in (python, model, str(VOXCPM_WORKER), str(reference))
               if not Path(path).exists()]
    if missing:
        raise ValueError(
            "VoxCPM2 narration engine unavailable -- missing: " + ", ".join(missing)
            + ". Set LEARNING_VOXCPM_PYTHON / LEARNING_VOXCPM_MODEL or use engine "
            + f"'{ENGINE_MACOS_SAY}'."
        )
    work = out / "engine"
    scenes_path = out / "scenes.request.json"
    scenes_path.write_text(json.dumps(scenes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    command = [python, str(VOXCPM_WORKER), "--model", model, "--scenes", str(scenes_path),
               "--out-dir", str(work), "--language", language, "--reference", str(reference)]
    if (instruct or "").strip():
        command += ["--instruct", instruct.strip()]
    try:
        result = run(command, timeout=VOXCPM_TIMEOUT)
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or "").strip().splitlines()
        raise ValueError(
            f"VoxCPM2 worker failed (rc={error.returncode}): "
            + (detail[-1] if detail else "no stderr output")
        ) from error
    summary = None
    for line in (result.stdout or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                summary = json.loads(line)
            except ValueError:
                continue
    if not summary or summary.get("engine") != ENGINE_VOXCPM:
        raise ValueError("VoxCPM2 worker produced no engine summary on stdout")
    return summary


def _run_dia_worker(scenes, language, out, *, temperature=None):
    """Render a whole tagged dialogue in one pass with Dia, or say why it cannot.

    The caller passes ONE scene whose ``narration`` carries ``[S1]``/``[S2]`` tags: that is the model's
    own script format, and the tags are never spoken aloud. Fails closed with a ValueError when the
    runtime, the checkpoint or the worker is missing, and refuses any language but English.
    """
    if language not in DIA_LANGUAGES:
        raise ValueError("Dia is English only; it cannot narrate " + repr(language))
    python, model = dia_python(), dia_model()
    missing = [path for path in (python, model, str(DIA_WORKER)) if not Path(path).exists()]
    if missing:
        raise ValueError(
            "Dia narration engine unavailable -- missing: " + ", ".join(missing)
            + ". Set LEARNING_DIA_PYTHON / LEARNING_DIA_MODEL, or use engine " + f"'{ENGINE_MACOS_SAY}'."
        )
    work = out / "engine"
    scenes_path = out / "scenes.request.json"
    scenes_path.write_text(json.dumps(scenes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    command = [python, str(DIA_WORKER), "--model", model, "--scenes", str(scenes_path),
               "--out-dir", str(work), "--language", language]
    if temperature is not None:
        command += ["--temperature", str(temperature)]
    try:
        result = run(command, timeout=DIA_TIMEOUT)
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or "").strip().splitlines()
        raise ValueError(f"Dia worker failed (rc={error.returncode}): "
                         + (detail[-1] if detail else "no stderr output")) from error
    summary = None
    for line in (result.stdout or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                summary = json.loads(line)
            except ValueError:
                continue
    if not summary or summary.get("engine") != ENGINE_DIA:
        raise ValueError("Dia worker produced no engine summary on stdout")
    return summary


def synthesize(scenes, voice, language, output_dir, tail_silence=0.6, rate=165, engine=ENGINE_MACOS_SAY,
               reference=None):
    scenes = validate_scenes(scenes)
    if engine not in ENGINES:
        raise ValueError(f"Unsupported narration engine {engine!r}; supported: {', '.join(ENGINES)}")
    if language not in ("en", "de"):
        raise ValueError("This engine is qualified for explicit en or de selection only")
    available = None
    if engine == ENGINE_MACOS_SAY:
        available = voices()
        if voice not in available or available[voice].split("_")[0] != language:
            raise ValueError("Select an available local voice matching the requested language")
        if not isinstance(rate, int) or not 80 <= rate <= 250:
            raise ValueError("Speech rate must be 80–250 words per minute")
    elif engine == ENGINE_QWEN3_TTS:
        if voice not in QWEN_TTS_SPEAKERS:
            raise ValueError("Select a supported Qwen3-TTS speaker: " + ", ".join(QWEN_TTS_SPEAKERS))
        rate = None
    elif engine == ENGINE_CHATTERBOX:
        if language not in CHATTERBOX_LANGUAGES:
            raise ValueError("The Chatterbox engine is qualified for "
                             + " and ".join(CHATTERBOX_LANGUAGES) + " selection only")
        if not reference or not Path(reference).is_file():
            raise ValueError("Chatterbox clones a reference clip; pass reference=<a local WAV>")
        rate = None
    elif engine == ENGINE_HIGGS:
        if language not in HIGGS_LANGUAGES:
            raise ValueError("The Higgs engine is qualified for "
                             + " and ".join(HIGGS_LANGUAGES) + " selection only")
        if not reference or not Path(reference).is_file():
            raise ValueError("Higgs clones a reference clip; pass reference=<a local WAV>")
        rate = None
    elif engine == ENGINE_VOXCPM:
        if language not in VOXCPM_LANGUAGES:
            raise ValueError("The VoxCPM2 engine is qualified for "
                             + " and ".join(VOXCPM_LANGUAGES) + " selection only")
        if not reference or not Path(reference).is_file():
            raise ValueError("VoxCPM2 clones a reference clip; pass reference=<a local WAV>")
        rate = None
    elif engine == ENGINE_DIA:
        if language not in DIA_LANGUAGES:
            raise ValueError("The Dia engine is qualified for English selection only")
        rate = None
    else:
        if language != "en":
            raise ValueError("The Kokoro engine is qualified for explicit en selection only")
        if not KOKORO_VOICE.fullmatch(voice):
            raise ValueError(
                "Select a supported Kokoro narrator voice matching [ab][fm]_name "
                "(for example af_heart, am_michael, bf_emma, bm_george)"
            )
        rate = None
    if not isinstance(tail_silence, (int, float)) or not math.isfinite(tail_silence) or not 0 <= tail_silence <= 3:
        raise ValueError("Tail silence must be 0–3 seconds")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("ffmpeg is required; no audio fallback is configured")
    if engine in (ENGINE_QWEN3_TTS, ENGINE_KOKORO, ENGINE_CHATTERBOX, ENGINE_HIGGS, ENGINE_VOXCPM, ENGINE_DIA):
        if engine == ENGINE_QWEN3_TTS:
            engine_python, engine_model, engine_worker = qwen_tts_python(), qwen_tts_model(), QWEN_TTS_WORKER
            engine_label, engine_env = "Qwen3-TTS", "LEARNING_QWEN_TTS_PYTHON / LEARNING_QWEN_TTS_MODEL"
        elif engine == ENGINE_KOKORO:
            engine_python, engine_model, engine_worker = kokoro_python(), kokoro_model(), KOKORO_WORKER
            engine_label, engine_env = "Kokoro", "LEARNING_KOKORO_PYTHON / LEARNING_KOKORO_MODEL"
        elif engine == ENGINE_CHATTERBOX:
            engine_python, engine_model = chatterbox_python(), chatterbox_model()
            engine_worker = CHATTERBOX_WORKER
            engine_label, engine_env = "Chatterbox", "LEARNING_CHATTERBOX_PYTHON / LEARNING_CHATTERBOX_MODEL"
        elif engine == ENGINE_HIGGS:
            engine_python, engine_model = higgs_python(), higgs_model()
            engine_worker = HIGGS_WORKER
            engine_label, engine_env = "Higgs", ("LEARNING_HIGGS_PYTHON / LEARNING_HIGGS_MODEL / "
                                                 "LEARNING_HIGGS_CODEC")
        elif engine == ENGINE_DIA:
            engine_python, engine_model = dia_python(), dia_model()
            engine_worker = DIA_WORKER
            engine_label, engine_env = "Dia", "LEARNING_DIA_PYTHON / LEARNING_DIA_MODEL"
        else:
            engine_python, engine_model = voxcpm_python(), voxcpm_model()
            engine_worker = VOXCPM_WORKER
            engine_label, engine_env = "VoxCPM2", "LEARNING_VOXCPM_PYTHON / LEARNING_VOXCPM_MODEL"
        needed = [engine_python, engine_model, str(engine_worker)]
        if engine == ENGINE_HIGGS:
            needed.append(higgs_codec())
        missing = [path for path in needed if not Path(path).exists()]
        if missing:
            raise ValueError(
                f"{engine_label} narration engine unavailable — missing: " + ", ".join(missing)
                + f". Set {engine_env} or use engine " + f"'{ENGINE_MACOS_SAY}'."
            )
    out = prepare_output(output_dir)
    started = time.monotonic()
    if engine == ENGINE_QWEN3_TTS:
        engine_batch = _run_qwen_worker(scenes, voice, language, out)
    elif engine == ENGINE_KOKORO:
        engine_batch = _run_kokoro_worker(scenes, voice, language, out)
    elif engine == ENGINE_CHATTERBOX:
        engine_batch = _run_chatterbox_worker(scenes, voice, language, out, reference)
    elif engine == ENGINE_HIGGS:
        engine_batch = _run_higgs_worker(scenes, voice, language, out, reference)
    elif engine == ENGINE_VOXCPM:
        engine_batch = _run_voxcpm_worker(scenes, voice, language, out, reference)
    elif engine == ENGINE_DIA:
        engine_batch = _run_dia_worker(scenes, language, out)
    else:
        engine_batch = None
    cues, cursor = [], 0
    pad_frames = round(tail_silence * SAMPLE_RATE)
    for index, scene in enumerate(scenes, 1):
        stem = f"scene-{index:03d}"
        text_path = out / f"{stem}.txt"
        speech, padded = out / f"{stem}.speech.wav", out / f"{stem}.wav"
        text_path.write_text(scene["narration"], encoding="utf-8")
        tick = time.monotonic()
        if engine == ENGINE_MACOS_SAY:
            raw = out / f"{stem}.aiff"
            run(["/usr/bin/say", "-v", voice, "-r", str(rate), "-f", str(text_path), "-o", str(raw)])
            source = raw
        else:
            source = out / "engine" / f"{stem}.wav"
        run([ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-n", "-i", str(source), "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(speech)])
        measured = inspect_wav(speech)
        run([ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-n", "-i", str(speech), "-af", f"apad=pad_len={pad_frames}", "-c:a", "pcm_s16le", str(padded)])
        final = inspect_wav(padded)
        if final["frames"] != measured["frames"] + pad_frames:
            raise ValueError("Padded audio frame count does not match its measured speech")
        cues.append({"id": scene["id"], "text": scene["narration"], "start": cursor / SAMPLE_RATE,
            "speech_end": (cursor + measured["frames"]) / SAMPLE_RATE,
            "end": (cursor + final["frames"]) / SAMPLE_RATE,
            "speech_duration": measured["duration"], "duration": final["duration"],
            "start_frame": cursor, "speech_frames": measured["frames"], "frames": final["frames"],
            "audio_path": padded.name, "sha256": final["sha256"], "speech_sha256": measured["sha256"],
            "text_sha256": hashlib.sha256(scene["narration"].encode()).hexdigest(),
            "generation_seconds": time.monotonic() - tick, "rms_dbfs": measured["rms_dbfs"], "peak": measured["peak"]})
        cursor += final["frames"]
    concat = out / "concat.txt"
    concat.write_text("".join(f"file 'scene-{i:03d}.wav'\n" for i in range(1, len(cues)+1)))
    joined = out / "narration.wav"
    run([ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-n", "-f", "concat", "-safe", "1", "-i", str(concat), "-c:a", "pcm_s16le", str(joined)])
    measured_joined = inspect_wav(joined)
    if measured_joined["frames"] != cursor:
        raise ValueError("Joined narration differs from the scene-frame total")
    subtitles = "\n\n".join(f"{i}\n{timestamp(c['start'])} --> {timestamp(c['speech_end'])}\n{' '.join(c['text'].split())}" for i, c in enumerate(cues, 1)) + "\n"
    (out / "narration.srt").write_text(subtitles, encoding="utf-8")
    receipt = {"schema_version": 1, "engine": engine, "voice": voice, "voice_locale": available[voice] if available else None, "language": language,
        "os_version": platform.mac_ver()[0], "adapter_sha256": sha256(__file__),
        "rate_wpm": rate, "sample_rate": SAMPLE_RATE, "channels": 1, "tail_silence": pad_frames / SAMPLE_RATE,
        "timing_method": "measured-pcm-scene-boundaries", "phoneme_alignment": False, "narrator": "offscreen",
        "scenes": cues, "total_frames": cursor, "total_duration": cursor / SAMPLE_RATE,
        "audio_path": joined.name, "audio_sha256": measured_joined["sha256"],
        "subtitle_path": "narration.srt", "subtitle_sha256": sha256(out / "narration.srt"),
        "generation_seconds": time.monotonic() - started, "review_status": "candidate-requires-listening-and-final-mux-review"}
    if engine_batch is not None:
        if engine == ENGINE_QWEN3_TTS:
            receipt["worker_sha256"] = sha256(QWEN_TTS_WORKER)
            batch_model_id, batch_model_dir = QWEN_TTS_MODEL_ID, qwen_tts_model()
        elif engine == ENGINE_CHATTERBOX:
            receipt["worker_sha256"] = sha256(CHATTERBOX_WORKER)
            batch_model_id, batch_model_dir = CHATTERBOX_MODEL_ID, chatterbox_model()
        elif engine == ENGINE_HIGGS:
            receipt["worker_sha256"] = sha256(HIGGS_WORKER)
            batch_model_id, batch_model_dir = HIGGS_MODEL_ID, higgs_model()
        elif engine == ENGINE_VOXCPM:
            receipt["worker_sha256"] = sha256(VOXCPM_WORKER)
            batch_model_id, batch_model_dir = VOXCPM_MODEL_ID, voxcpm_model()
        elif engine == ENGINE_DIA:
            receipt["worker_sha256"] = sha256(DIA_WORKER)
            batch_model_id, batch_model_dir = DIA_MODEL_ID, dia_model()
        else:
            receipt["worker_sha256"] = sha256(KOKORO_WORKER)
            batch_model_id, batch_model_dir = KOKORO_MODEL_ID, kokoro_model()
        receipt["engine_batch"] = {
            "model_id": engine_batch.get("model_id", batch_model_id),
            "model_dir": engine_batch.get("model_dir", batch_model_dir),
            "speaker": engine_batch.get("speaker", voice),
            "device": engine_batch.get("device"),
            "engine_sample_rate": engine_batch.get("sample_rate"),
            "load_seconds": engine_batch.get("load_seconds"),
            "generate_seconds": engine_batch.get("generate_seconds"),
            "scenes": engine_batch.get("scenes"),
        }
    (out / "cues.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scenes", type=Path, required=True)
    parser.add_argument("--voice", required=True)
    parser.add_argument("--language", choices=["en", "de"], required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--tail-silence", type=float, default=0.6)
    parser.add_argument("--rate", type=int, default=165)
    parser.add_argument("--engine", choices=ENGINES, default=ENGINE_MACOS_SAY,
                        help="narration engine: macos-say (baseline), qwen3-tts-local or kokoro-mlx-local")
    args = parser.parse_args()
    result = synthesize(json.loads(args.scenes.read_text()), args.voice, args.language, args.output_dir, args.tail_silence, args.rate, args.engine)
    print(json.dumps({"engine": result["engine"], "voice": result["voice"], "total_duration": result["total_duration"], "generation_seconds": result["generation_seconds"], "audio_sha256": result["audio_sha256"]}))

if __name__ == "__main__":
    main()
