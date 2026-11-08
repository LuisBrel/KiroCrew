"""Narration backend: Learning Protocol's local TTS engines behind an LH-owned wrapper.

Engines: ``macos-say`` (default), ``windows-sapi``, ``qwen3-tts-local`` and
``kokoro-mlx-local``, the latter two through LP's own worker scripts run as
subprocesses under their runtime interpreters. Output goes to the job folder
under ``data/content/``; LP's ``synthesize()`` and its ``output/`` gate are
never used (A4 D2).

``windows-sapi`` is Windows' built-in speech engine (System.Speech through
Windows PowerShell 5.1): no model download, no third-party package. It writes
48 kHz mono 16-bit PCM directly, so it is padded and joined here with the
stdlib ``wave`` module and needs no ffmpeg. Learner text reaches it only
through a UTF-8 file in the job folder; the command line carries a fixed
script plus a base64 JSON payload of paths, voice and rate.

``speak()`` is shared: the podcast backend calls it with two voices and the
narrated-slides backend with one line per slide.

A line may carry two optional delivery hints: ``pause`` (seconds of silence after that
line, falling back to the job's ``tail_silence``) and ``delivery`` (a preset name from
``config.DELIVERY_PRESETS``, whose knob values replace the job-level ones for that group
of lines). A line with neither is read exactly as it was before the hints existed. The
engines that read no delivery knob at all (the two OS voices and Qwen3-TTS) ignore a
preset rather than refuse it, and the drop is recorded in the result; refusing would fail
an otherwise renderable script (``macos-say`` is the default engine) for a hint the engine
has no knob to apply.
"""
from __future__ import annotations

import base64
import json
import math
import os
import re
import shutil
import sys
import wave
from pathlib import Path

from . import config, lp, runner
from .base import ContentError, make_status

SAY = "/usr/bin/say"
SAMPLE_RATE = 48000
BATCH = 50  # LP validate_scenes and its workers accept 1-50 scenes per call
SAY_LINE = re.compile(r"^(.+?)\s+([a-z]{2}_[A-Z]{2})\s+#")
SAY_FIX = 'Set narration.voice_en (and voice_de) in data/content/config.json to voices listed by: say -v "?"'
FFMPEG_FIX = "brew install ffmpeg"
FFMPEG_FIX_WINDOWS = ("Install ffmpeg for Windows (it ships ffprobe) and put it on PATH, or set tools.ffmpeg "
                      "and tools.ffprobe in data/content/config.json to the two .exe paths.")

ENGINE_SAPI = "windows-sapi"
ENGINE_DIA = "dia-mlx-local"   # one-pass two-host dialogue, not a single voice
SAPI_TIMEOUT = 180  # seconds per line: PowerShell start, Add-Type and one Speak() to a file
SAPI_LIST_VOICES = ('powershell -NoProfile -Command "Add-Type -AssemblyName System.Speech; '
                    '(New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices().VoiceInfo.Name"')
SAPI_FIX = ("Set narration.voice_en (and voice_de) in data/content/config.json to Windows voices listed by: "
            + SAPI_LIST_VOICES)
SAPI_SETUP_FIX = ('On Windows set narration.engine to "windows-sapi" and narration.voice_en to an installed '
                  'Windows voice (for example "Microsoft Zira Desktop") in data/content/config.json.')
#: Fixed PowerShell scripts. Nothing learner-written is ever interpolated into them:
#: SAPI_SPEAK takes only a base64 JSON payload (text-file path, output path, voice, rate)
#: and reads the narration text from that UTF-8 file.
SAPI_VOICES_SCRIPT = (
    "$ErrorActionPreference = 'Stop'; [Console]::OutputEncoding = [Text.Encoding]::UTF8; "
    "Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
    "try { foreach ($v in $s.GetInstalledVoices()) { if ($v.Enabled) { "
    "[Console]::Out.WriteLine($v.VoiceInfo.Name + [char]9 + $v.VoiceInfo.Culture.Name) } } } "
    "finally { $s.Dispose() }")
SAPI_SPEAK_SCRIPT = (
    "$ErrorActionPreference = 'Stop'; "
    "$r = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('@PAYLOAD@')) | ConvertFrom-Json; "
    "Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
    "try { $s.SelectVoice([string]$r.voice); $s.Rate = [int]$r.rate; "
    "$f = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(48000, "
    "[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono); "
    "$s.SetOutputToWaveFile([string]$r.out, $f); "
    "$s.Speak([IO.File]::ReadAllText([string]$r.text, [Text.Encoding]::UTF8)) } "
    "finally { $s.Dispose() }")


def line_hints(row):
    """The optional delivery hints of a script scene or a podcast turn.

    ``pause`` is the silence after that line; ``delivery`` names a preset from
    ``config.DELIVERY_PRESETS``. A row with neither returns an empty map, so the caller can
    splat the result into a narration line and a script without hints stays byte-for-byte
    what it was before the hints existed.
    """
    return {key: row[key] for key in ("pause", "delivery") if key in row}


def _pause_seconds(value, what):
    """*value* seconds of silence, 0-3, or a labelled ContentError naming the key it came from."""
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 3:
        raise ContentError(f"{what} must be 0-3 seconds")
    return value


def _platform():
    return sys.platform


def _system_root() -> Path:
    return Path(os.environ.get("SystemRoot") or r"C:\Windows")


def powershell_path() -> Path:
    """Windows PowerShell 5.1 by absolute path, so PATH cannot substitute another program."""
    return _system_root() / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"


def speech_assembly_dir() -> Path:
    """Where .NET Framework 4 keeps the System.Speech assembly in the global assembly cache."""
    return _system_root() / "Microsoft.NET" / "assembly" / "GAC_MSIL" / "System.Speech"


def sapi_rate(words_per_minute):
    """LH's 80-250 words-per-minute rate mapped onto SAPI's -10..10 scale (165 wpm -> 0)."""
    return max(-10, min(10, round((words_per_minute - 165) / 17)))


def ffmpeg_fix():
    return FFMPEG_FIX_WINDOWS if _platform() == "win32" else FFMPEG_FIX


def voice_fix(engine):
    return SAPI_FIX if engine == ENGINE_SAPI else SAY_FIX


def _pcm_frames(path):
    """Raw frames of a 48 kHz mono 16-bit PCM WAV; ContentError for anything else."""
    try:
        with wave.open(str(path), "rb") as stream:
            shape = (stream.getnchannels(), stream.getsampwidth(), stream.getframerate(), stream.getcomptype())
            if shape != (1, 2, SAMPLE_RATE, "NONE"):
                raise ContentError(f"{Path(path).name} is not 48 kHz mono 16-bit PCM")
            return stream.readframes(stream.getnframes())
    except (wave.Error, EOFError, OSError) as exc:
        raise ContentError(f"{Path(path).name} is not readable PCM audio ({exc})") from None


def _pcm_write(path, frames):
    """Write 48 kHz mono 16-bit PCM; refuses an existing file like ffmpeg -n does."""
    try:
        with open(path, "xb") as handle, wave.open(handle, "wb") as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(SAMPLE_RATE)
            stream.writeframes(frames)
    except FileExistsError:
        raise ContentError(f"{Path(path).name} already exists") from None


def _is_file(path):
    return Path(path).is_file()


def _exists(path):
    return Path(path).exists()


def engine_probe(engine):
    """(state, detail, fix, model_id) for one TTS engine: paths and which() only."""
    audio = lp.audio()
    plat = _platform()
    if engine == ENGINE_SAPI:
        if plat != "win32":
            return ("unsupported-platform", f"Windows speech (SAPI) runs only on Windows; this host is {plat}.",
                    None, None)
        shell = powershell_path()
        if not _is_file(shell):
            return "not-installed", f"{shell} is missing.", "Restore Windows PowerShell 5.1.", None
        if not _exists(speech_assembly_dir()):
            return ("not-installed", f"The .NET System.Speech assembly is missing ({speech_assembly_dir()}).",
                    "Turn on .NET Framework 4.8 in Windows Features.", None)
        return "ready", "Windows SAPI (System.Speech)", None, None
    if engine == audio.ENGINE_MACOS_SAY:
        if plat != "darwin":
            return ("unsupported-platform", f"macOS say runs only on a Mac; this host is {plat}.",
                    SAPI_SETUP_FIX if plat == "win32" else None, None)
        if not _is_file(SAY):
            return "not-installed", f"{SAY} is missing.", "Restore the macOS speech tools (say).", None
        return "ready", "macOS say", None, None
    if engine == audio.ENGINE_QWEN3_TTS:
        if plat not in ("darwin", "linux"):
            return "unsupported-platform", f"Qwen3-TTS runs on macOS or Linux; this host is {plat}.", None, \
                audio.QWEN_TTS_MODEL_ID
        python, model, model_id = audio.qwen_tts_python(), audio.qwen_tts_model(), audio.QWEN_TTS_MODEL_ID
        env = "LEARNING_QWEN_TTS_PYTHON / LEARNING_QWEN_TTS_MODEL"
        needed = (python, str(Path(model) / "config.json"), str(audio.QWEN_TTS_WORKER))
    elif engine == audio.ENGINE_KOKORO:
        if plat != "darwin":
            return "unsupported-platform", f"Kokoro MLX runs only on Apple silicon; this host is {plat}.", \
                None, audio.KOKORO_MODEL_ID
        python, model, model_id = audio.kokoro_python(), audio.kokoro_model(), audio.KOKORO_MODEL_ID
        env = "LEARNING_KOKORO_PYTHON / LEARNING_KOKORO_MODEL"
        needed = (python, model, str(audio.KOKORO_WORKER))
    elif engine == audio.ENGINE_CHATTERBOX:
        if plat != "darwin":
            return ("unsupported-platform",
                    f"Chatterbox MLX runs only on Apple silicon; this host is {plat}.",
                    None, audio.CHATTERBOX_MODEL_ID)
        python, model = audio.chatterbox_python(), audio.chatterbox_model()
        needed = (python, str(Path(model) / "config.json"), str(audio.CHATTERBOX_WORKER))
        missing = [path for path in needed if not _exists(path)]
        if missing:
            return ("not-installed", "Missing: " + ", ".join(missing),
                    "Install the runtime and checkpoint on the Mac, or set "
                    "LEARNING_CHATTERBOX_PYTHON / LEARNING_CHATTERBOX_MODEL.", audio.CHATTERBOX_MODEL_ID)
        return "ready", f"{engine} runtime and local checkpoint present", None, audio.CHATTERBOX_MODEL_ID
    elif engine == audio.ENGINE_HIGGS:
        if plat != "darwin":
            return ("unsupported-platform",
                    f"Higgs MLX runs only on Apple silicon; this host is {plat}.",
                    None, audio.HIGGS_MODEL_ID)
        python, model, codec = audio.higgs_python(), audio.higgs_model(), audio.higgs_codec()
        # The checkpoint and its codec are two separate downloads, so both are probed: the port
        # refuses to load without the codec and would otherwise reach for the network.
        needed = (python, str(Path(model) / "config.json"),
                  str(Path(codec) / "audio_tokenizer" / "config.json"), str(audio.HIGGS_WORKER))
        missing = [path for path in needed if not _exists(path)]
        if missing:
            return ("not-installed", "Missing: " + ", ".join(missing),
                    "Install the runtime, the checkpoint and its codec on the Mac, or set "
                    "LEARNING_HIGGS_PYTHON / LEARNING_HIGGS_MODEL / LEARNING_HIGGS_CODEC.",
                    audio.HIGGS_MODEL_ID)
        return "ready", f"{engine} runtime, local checkpoint and codec present", None, audio.HIGGS_MODEL_ID
    elif engine == audio.ENGINE_DIA:
        if plat != "darwin":
            return ("unsupported-platform",
                    f"Dia MLX runs only on Apple silicon; this host is {plat}.", None, audio.DIA_MODEL_ID)
        python, model = audio.dia_python(), audio.dia_model()
        needed = (python, str(Path(model) / "config.json"), str(Path(model) / "model.safetensors"),
                  str(audio.DIA_WORKER))
        missing = [path for path in needed if not _exists(path)]
        if missing:
            return ("not-installed", "Missing: " + ", ".join(missing),
                    "Install the runtime and the Dia checkpoint on the Mac, or set "
                    "LEARNING_DIA_PYTHON / LEARNING_DIA_MODEL.", audio.DIA_MODEL_ID)
        return ("ready", f"{engine} runtime and dialogue checkpoint present", None, audio.DIA_MODEL_ID)
    elif engine == audio.ENGINE_VOXCPM:
        if plat != "darwin":
            return ("unsupported-platform",
                    f"VoxCPM2 MLX runs only on Apple silicon; this host is {plat}.",
                    None, audio.VOXCPM_MODEL_ID)
        python, model = audio.voxcpm_python(), audio.voxcpm_model()
        needed = (python, str(Path(model) / "config.json"), str(audio.VOXCPM_WORKER))
        missing = [path for path in needed if not _exists(path)]
        if missing:
            return ("not-installed", "Missing: " + ", ".join(missing),
                    "Install the runtime and checkpoint on the Mac, or set "
                    "LEARNING_VOXCPM_PYTHON / LEARNING_VOXCPM_MODEL.", audio.VOXCPM_MODEL_ID)
        return "ready", f"{engine} runtime and local checkpoint present", None, audio.VOXCPM_MODEL_ID
    else:
        return "error", f"Unknown narration engine {engine!r}.", None, None
    missing = [path for path in needed if not _exists(path)]
    if missing:
        return ("not-installed", "Missing: " + ", ".join(missing),
                f"Install the runtime and checkpoint on the Mac, or set {env}.", model_id)
    return "ready", f"{engine} runtime and local checkpoint present", None, model_id


def voice_problem(engine, voice):
    """Why *voice* cannot work with *engine*, from static rules only; None when it can."""
    audio = lp.audio()
    if not voice:
        return "no voice is set"
    if engine == audio.ENGINE_QWEN3_TTS and voice not in audio.QWEN_TTS_SPEAKERS:
        return f"{voice} is not a Qwen3-TTS speaker ({', '.join(audio.QWEN_TTS_SPEAKERS)})"
    if engine == audio.ENGINE_KOKORO and not audio.KOKORO_VOICE.fullmatch(voice):
        return f"{voice} is not a Kokoro voice name like af_heart"
    if engine == audio.ENGINE_CHATTERBOX and not CHATTERBOX_VOICE.fullmatch(voice or ""):
        return f"{voice} is not a Chatterbox voice name like house-female"
    if engine == audio.ENGINE_HIGGS and not CHATTERBOX_VOICE.fullmatch(voice or ""):
        return f"{voice} is not a Higgs voice name like house-female"
    if engine == audio.ENGINE_VOXCPM and not CHATTERBOX_VOICE.fullmatch(voice or ""):
        return f"{voice} is not a VoxCPM2 voice name like house-female"
    if engine == audio.ENGINE_DIA:
        # Dia's two speakers come from the [S1]/[S2] tags in the script, not from a voice setting.
        return "Dia takes its two speakers from the script's [S1]/[S2] tags, so it has no voice setting"
    return None


#: A Chatterbox, Higgs or VoxCPM2 "voice" is the name of a reference clip under
#: data/content/voices/.
CHATTERBOX_VOICE = re.compile(r"[a-z0-9][a-z0-9-]{0,40}")


def reference_for(voice, language):
    """The local reference WAV a Chatterbox voice name resolves to for *language*.

    Chatterbox v3 ships no built-in speaker, so a voice is the clipping source: the
    file convention is ``data/content/voices/<language>-<voice>.wav``.
    """
    path = config.content_root() / "voices" / f"{language}-{voice}.wav"
    if not path.is_file():
        raise ContentError(
            f"No {language} reference clip called {voice!r}: expected "
            f"data/content/voices/{language}-{voice}.wav"
        )
    return path


def voice_for(cfg, language):
    voice = cfg["narration"]["voice_de" if language == "de" else "voice_en"]
    problem = voice_problem(cfg["narration"]["engine"], voice)
    if problem:
        key = "narration.voice_de" if language == "de" else "narration.voice_en"
        raise ContentError(f"{key}: {problem}. {voice_fix(cfg['narration']['engine'])}")
    return voice


def srt(cues, label=None) -> str:
    """SubRip text for *cues*; *label(cue)* prefixes each caption (podcast speakers)."""
    stamp = lp.audio().timestamp
    blocks = []
    for index, cue in enumerate(cues, 1):
        text = " ".join(cue["text"].split())
        if label:
            text = f"{label(cue)}: {text}"
        blocks.append(f"{index}\n{stamp(cue['start'])} --> {stamp(cue['speech_end'])}\n{text}")
    return "\n\n".join(blocks) + "\n"


class Narration:
    name = "narration"
    engine = "macos-say"

    def __init__(self, run=None):
        self.run = run or runner.run_command

    def status(self):
        cfg = config.load()
        engine = self.engine = cfg["narration"]["engine"]
        state, detail, fix, model_id = engine_probe(engine)
        if state != "ready":
            return make_status(self.name, engine, state, detail, fix, model_id)
        if engine == ENGINE_DIA:
            # Dia is a dialogue engine: it is ready for a podcast, but a single-voice narration is not
            # its shape, so this says where it belongs rather than asking for a voice it has none of.
            return make_status(self.name, engine, "not-configured",
                               "Dia renders a two-host dialogue in one pass, not one voice: make a "
                               "podcast with it, or set narration.engine to a voice engine "
                               "(qwen3-tts, kokoro, chatterbox, higgs or voxcpm2) to narrate a script.",
                               None, model_id)
        if engine != ENGINE_SAPI and not config.find_tool(cfg, "ffmpeg"):
            return make_status(self.name, engine, "not-installed",
                               "ffmpeg is not on PATH; it measures and joins the narration.", ffmpeg_fix(),
                               model_id)
        voice_en, voice_de = cfg["narration"]["voice_en"], cfg["narration"]["voice_de"]
        problem = voice_problem(engine, voice_en)
        if problem:
            return make_status(self.name, engine, "not-configured", f"narration.voice_en: {problem}.",
                               voice_fix(engine), model_id)
        german = f"German voice {voice_de}" if voice_de and not voice_problem(engine, voice_de) \
            else "no German voice set"
        return make_status(self.name, engine, "ready",
                           f"{engine}: English voice {voice_en}, {german}. Each job checks its voice "
                           "against the installed list.", None, model_id)

    # ------------------------------------------------------------------ speak
    def _validate(self, lines, language):
        audio = lp.audio()
        if language not in ("en", "de"):
            raise ContentError("Narration language must be en or de")
        if not isinstance(lines, list) or not lines:
            raise ContentError("Nothing to narrate")
        for start in range(0, len(lines), BATCH):
            chunk = lines[start:start + BATCH]
            try:
                audio.validate_scenes([{"id": row["id"], "narration": row["text"]} for row in chunk])
            except (KeyError, TypeError):
                raise ContentError("Each narration line needs id and text") from None
            except ValueError as exc:
                raise ContentError(str(exc)) from None
        if len({row["id"] for row in lines}) != len(lines):
            raise ContentError("Narration line ids must be unique")

    @staticmethod
    def _check_hints(lines):
        """Validate the optional per-line ``pause`` (0-3 s) and ``delivery`` (a preset name).

        A line without them keeps the job's own tail silence and knob values. An unknown
        preset is refused for every engine, before any engine is chosen, so a bad hint is
        reported as the labelled ContentError it is rather than as a worker failure.
        """
        for index, row in enumerate(lines, 1):
            if "pause" in row:
                _pause_seconds(row["pause"], f"Line {index} pause")
            preset = row.get("delivery")
            if preset is not None and preset not in config.DELIVERY_PRESETS:
                raise ContentError(f"Line {index} delivery must be one of "
                                   + ", ".join(config.DELIVERY_PRESETS))

    def _say_voices(self):
        listing = self.run([SAY, "-v", "?"], timeout=60).stdout or ""
        found = {}
        for line in listing.splitlines():
            match = SAY_LINE.match(line)
            if match:
                found[match[1].strip()] = match[2]
        return found

    @staticmethod
    def _sapi_command(script):
        return [powershell_path(), "-NoProfile", "-NonInteractive", "-Command", script]

    def _sapi_voices(self):
        """{voice name: culture like en-US} for every enabled SAPI voice."""
        listing = self.run(self._sapi_command(SAPI_VOICES_SCRIPT), timeout=60).stdout or ""
        found = {}
        for line in listing.splitlines():
            name, _, culture = line.strip().partition("\t")
            if name and culture:
                found[name.strip()] = culture.strip()
        return found

    def _sapi_speak(self, voice, rate, text_path, target):
        """One SAPI Speak() of *text_path* into *target* (48 kHz mono PCM); text never in argv."""
        if Path(target).exists():
            raise ContentError(f"{Path(target).name} already exists")
        payload = json.dumps({"text": str(text_path), "out": str(target), "voice": voice,
                              "rate": sapi_rate(rate)}, ensure_ascii=True)
        encoded = base64.b64encode(payload.encode("utf-8")).decode("ascii")
        self.run(self._sapi_command(SAPI_SPEAK_SCRIPT.replace("@PAYLOAD@", encoded)), timeout=SAPI_TIMEOUT)
        if not Path(target).is_file():
            raise ContentError(f"Windows speech wrote no audio for {Path(text_path).name}")

    def _worker_clips(self, engine, lines, language, out, timeout):
        """Run LP's worker once per (voice, delivery) group and batch; one source WAV per line.

        A line's ``delivery`` names a preset in ``config.DELIVERY_PRESETS``; the group's
        knobs are that preset's values. A line without a delivery keeps the job-level knobs
        exactly as before, and each group is passed only the knobs its engine reads.

        Returns ``(sources, notes)``: one source WAV per line, plus what the workers reported
        about their own output -- a scene that hit the engine's generation cap (``truncated``)
        or one the worker had to scale down (``clipped``). An engine that reports neither
        leaves the sets empty, so a silent cut can never go unmentioned.
        """
        audio = lp.audio()
        cfg = config.load()
        job_knobs = cfg["narration"]
        if engine == audio.ENGINE_KOKORO and language != "en":
            raise ContentError("The Kokoro engine narrates English only")
        if engine == audio.ENGINE_QWEN3_TTS:
            python, model, flag = audio.qwen_tts_python(), audio.qwen_tts_model(), "--speaker"
        elif engine == audio.ENGINE_CHATTERBOX:
            python, model, flag = audio.chatterbox_python(), audio.chatterbox_model(), "--reference"
        elif engine == audio.ENGINE_HIGGS:
            python, model, flag = audio.higgs_python(), audio.higgs_model(), "--reference"
        elif engine == audio.ENGINE_VOXCPM:
            python, model, flag = audio.voxcpm_python(), audio.voxcpm_model(), "--reference"
        else:
            python, model, flag = audio.kokoro_python(), audio.kokoro_model(), "--voice"
        sources, groups = [None] * len(lines), {}
        notes = {"truncated": set(), "clipped": set()}
        # An engine that takes its delivery *per line* is grouped by voice alone: the direction
        # travels inside the request file, so a lesson with five different presets still costs one
        # model load instead of five. Engines whose delivery is a knob are grouped by (voice,
        # delivery) as before, because the knob is a property of the worker call.
        per_line = engine in (audio.ENGINE_QWEN3_TTS, audio.ENGINE_VOXCPM)
        for index, row in enumerate(lines):
            key = (row["voice"],) if per_line else (row["voice"], row.get("delivery"))
            groups.setdefault(key, []).append(index)
        batch = 0
        for group_key, indexes in groups.items():
            voice, delivery = (group_key[0], None) if per_line else group_key
            problem = voice_problem(engine, voice)
            if problem:
                raise ContentError(problem)
            knobs = config.DELIVERY_PRESETS[delivery] if delivery else job_knobs
            # The clone engines take the resolved clip, the others take the voice name.
            target = (str(reference_for(voice, language))
                      if engine in (audio.ENGINE_CHATTERBOX, audio.ENGINE_HIGGS,
                                    audio.ENGINE_VOXCPM) else voice)
            for start in range(0, len(indexes), BATCH):
                batch += 1
                chosen = indexes[start:start + BATCH]
                request, folder = out / f"engine-{batch:02d}.json", out / f"engine-{batch:02d}"
                rows = []
                for i in chosen:
                    row = {"id": lines[i]["id"], "narration": lines[i]["text"]}
                    if per_line:
                        # The line's own preset sentence, or the job's direction; the worker keeps
                        # one entry per scene, in the order it was given.
                        line_delivery = lines[i].get("delivery")
                        line_knobs = config.DELIVERY_PRESETS[line_delivery] if line_delivery else job_knobs
                        style = str(line_knobs.get("instruct") or job_knobs.get("instruct") or "").strip()
                        if style:
                            row["instruct"] = style
                    rows.append(row)
                request.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                # Only the parameters this engine actually reads are passed: a model engine
                # takes --speed, and Chatterbox additionally exposes its own delivery knobs.
                extra = []
                if engine in (audio.ENGINE_KOKORO, audio.ENGINE_CHATTERBOX):
                    extra += ["--speed", str(knobs["speed"])]
                if engine == audio.ENGINE_CHATTERBOX:
                    extra += ["--exaggeration", str(knobs["exaggeration"]),
                              "--cfg-weight", str(knobs["cfg_weight"]),
                              "--temperature", str(knobs["temperature"])]
                if engine == audio.ENGINE_QWEN3_TTS and not per_line:
                    style = str(knobs.get("instruct") or job_knobs.get("instruct") or "").strip()
                    if style:
                        extra += ["--instruct", style]
                if engine == audio.ENGINE_HIGGS:
                    # Higgs reads the sampling temperature and nothing else, and its codec is a
                    # second local directory the worker must be handed (it cannot resolve it
                    # offline). Everything else in a preset is not a knob this engine has.
                    extra += ["--codec", audio.higgs_codec(), "--temperature", str(knobs["temperature"])]
                shutil.rmtree(folder, ignore_errors=True)
                result = self.run([python, lp.worker(engine), "--model", model, "--scenes", request,
                                   "--out-dir", folder, flag, target, "--language", language, *extra],
                                  timeout=timeout)
                summary = runner.last_json(result.stdout, engine)
                # A summary's ``scenes`` is a list on the workers that describe their own output
                # (a count on some older fakes), so read it defensively rather than assume.
                rows = summary.get("scenes")
                if isinstance(rows, list):
                    for row in rows:
                        if not isinstance(row, dict):
                            continue
                        if row.get("truncated"):
                            notes["truncated"].add(row.get("id"))
                        if row.get("limiter_applied"):
                            notes["clipped"].add(row.get("id"))
                for k, i in enumerate(chosen, 1):
                    sources[i] = folder / f"scene-{k:03d}.wav"
        return sources, notes

    def speak(self, lines, language, out_dir, *, engine, rate=165, tail_silence=0.6,
              stem="line", joined="narration"):
        """Narrate ``lines`` ([{id, text, voice, pause?, delivery?}]) into *out_dir*.

        Returns the cue list. Each line is followed by its own ``pause`` seconds of silence
        (the job's ``tail_silence`` when it has none), and a ``delivery`` preset replaces the
        job-level knobs for the lines that share it.
        """
        audio = lp.audio()
        self._validate(lines, language)
        self._check_hints(lines)
        cfg = config.load()
        sapi = engine == ENGINE_SAPI
        ffmpeg = None if sapi else config.find_tool(cfg, "ffmpeg")
        if not sapi and not ffmpeg:
            raise ContentError(f"ffmpeg is required for narration ({ffmpeg_fix()})")
        timeout = cfg["jobs"]["timeout"]
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        notes = {"truncated": set(), "clipped": set()}
        if engine == audio.ENGINE_DIA:
            # One call renders a whole tagged exchange, so a line-by-line narration is not its shape:
            # say where it belongs instead of rendering something the caller did not ask for.
            raise ContentError("Dia renders a two-host dialogue in one pass; make a podcast with it "
                               "instead of a single-voice narration.")
        if engine in (audio.ENGINE_MACOS_SAY, ENGINE_SAPI):
            if type(rate) is not int or not 80 <= rate <= 250:
                raise ContentError("Speech rate must be 80-250 words per minute")
            available = self._sapi_voices() if sapi else self._say_voices()
            separator = "-" if sapi else "_"
            for voice in {row["voice"] for row in lines}:
                if voice not in available or available[voice].split(separator)[0] != language:
                    raise ContentError(f"Voice {voice!r} is not an installed {language} voice. "
                                       f"{voice_fix(engine)}")
            sources = None
        # Chatterbox is in this branch because it is a model engine with an LP worker, exactly
        # like the other two: `_worker_clips` has always handled it (reference clip, delivery
        # knobs), but leaving it out here refused every Chatterbox render -- the engine the GUI
        # offers and the only one that carries German AND the three delivery knobs -- with
        # "Unknown narration engine". No other engine's behaviour changes.
        elif engine in (audio.ENGINE_QWEN3_TTS, audio.ENGINE_KOKORO, audio.ENGINE_CHATTERBOX,
                        audio.ENGINE_HIGGS, audio.ENGINE_VOXCPM):
            sources, notes = self._worker_clips(engine, lines, language, out, timeout)
        else:
            raise ContentError(f"Unknown narration engine {engine!r}")
        result = self._measure(lines, out, ffmpeg, sources, rate, tail_silence, stem, joined, timeout, sapi=sapi)
        # A worker that had to stop at its own generation cap, or scale a clip down, says so in its
        # summary; that is the learner's business, so it travels with the cues instead of the log.
        if notes["truncated"]:
            result["truncated"] = sorted(notes["truncated"])
        if notes["clipped"]:
            result["clipped"] = sorted(notes["clipped"])
        # These engines read no delivery knob at all: macOS `say` and Windows SAPI take only a
        # voice and a words-per-minute rate. A preset on them is therefore ignored rather than
        # refused -- refusing would fail an otherwise renderable script (macos-say is the default
        # engine) for a hint the engine cannot use -- and the drop is recorded, so it is never
        # silent. The model engines stay out of this list: Kokoro reads speed, Qwen3-TTS and
        # VoxCPM2 read the preset's own style sentence and Higgs reads its temperature, so on them
        # a preset is applied, at least in part.
        if engine in (audio.ENGINE_MACOS_SAY, ENGINE_SAPI):
            ignored = sorted({row["delivery"] for row in lines if row.get("delivery")})
            if ignored:
                result["delivery_ignored"] = ignored
        return result

    def _measure(self, lines, out, ffmpeg, sources, rate, tail_silence, stem, joined, timeout, *, sapi=False):
        """Per-line 48 kHz mono PCM, padded, measured with LP inspect_wav, then joined.

        Each line is padded with its own ``pause`` seconds of silence, or the job's
        ``tail_silence`` when the line carries none.

        With ``sapi`` the engine already writes 48 kHz mono PCM, so padding and joining
        use the stdlib ``wave`` module and ffmpeg is never called.
        """
        audio = lp.audio()
        if type(tail_silence) not in (int, float) or not 0 <= tail_silence <= 3:
            raise ContentError("Tail silence must be 0-3 seconds")
        # `-y`, never `-n`: ffmpeg refuses to overwrite an existing file with `-n` and still exits 0,
        # so a stale clip left in the job folder by an earlier attempt would be measured and served as
        # this render's own audio. Every target below is removed first, so the bytes read back are the
        # bytes this run just wrote (the same pattern as slides/motion).
        quiet = [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
        cues, cursor = [], 0
        for index, row in enumerate(lines, 1):
            pad_frames = round(_pause_seconds(row["pause"] if "pause" in row else tail_silence,
                                              f"Line {index} pause") * SAMPLE_RATE)
            name = f"{stem}-{index:03d}"
            text_path = out / f"{name}.txt"
            text_path.write_text(row["text"], encoding="utf-8", newline="\n")
            speech, padded = out / f"{name}.speech.wav", out / f"{name}.wav"
            if sapi:
                self._sapi_speak(row["voice"], rate, text_path, speech)
            else:
                if sources is None:
                    source = out / f"{name}.aiff"
                    self.run([SAY, "-v", row["voice"], "-r", str(rate), "-f", text_path, "-o", source],
                             timeout=180)
                else:
                    source = sources[index - 1]
                speech.unlink(missing_ok=True)
                self.run(quiet + ["-i", source, "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le",
                                  speech], timeout=timeout)
            measured = self._inspect(speech)
            if sapi:
                _pcm_write(padded, _pcm_frames(speech) + b"\x00\x00" * pad_frames)
            else:
                padded.unlink(missing_ok=True)
                self.run(quiet + ["-i", speech, "-af", f"apad=pad_len={pad_frames}", "-c:a", "pcm_s16le", padded],
                         timeout=timeout)
            final = self._inspect(padded)
            if final["frames"] != measured["frames"] + pad_frames:
                raise ContentError("Padded audio frame count does not match its measured speech")
            cues.append({"id": row["id"], "text": row["text"], "voice": row["voice"],
                         "speaker": row.get("speaker"), "start": cursor / SAMPLE_RATE,
                         "speech_end": (cursor + measured["frames"]) / SAMPLE_RATE,
                         "end": (cursor + final["frames"]) / SAMPLE_RATE, "frames": final["frames"],
                         "audio_path": padded.name, "sha256": final["sha256"],
                         "rms_dbfs": measured["rms_dbfs"], "peak": measured["peak"]})
            cursor += final["frames"]
        target = out / f"{joined}.wav"
        if sapi:
            _pcm_write(target, b"".join(_pcm_frames(out / c["audio_path"]) for c in cues))
        else:
            listing = out / f"{joined}.concat.txt"
            listing.write_text("".join(f"file '{c['audio_path']}'\n" for c in cues), encoding="utf-8")
            target.unlink(missing_ok=True)
            self.run(quiet + ["-f", "concat", "-safe", "1", "-i", listing, "-c:a", "pcm_s16le", target],
                     timeout=timeout)
        total = self._inspect(target)
        if total["frames"] != cursor:
            raise ContentError("Joined narration differs from the sum of its lines")
        # The joined PCM is the master, but it is far too large to hand a player:
        # six minutes of 48 kHz mono is ~36 MB, which a slow link cannot stream inside
        # the host's proxied-request bound. The audio role is therefore a small AAC
        # file, and the PCM master stays beside it, unserved, for re-encoding or review.
        served = target
        if not sapi:
            compressed = out / f"{joined}.m4a"
            compressed.unlink(missing_ok=True)
            self.run(quiet + ["-i", target, "-c:a", "aac", "-b:a", "96k", "-ac", "1", compressed],
                     timeout=timeout)
            if not compressed.is_file() or compressed.stat().st_size == 0:
                raise ContentError("The compressed narration was not written")
            served = compressed
        return {"audio": served.name, "audio_sha256": lp.audio().sha256(served),
                "master": target.name, "master_sha256": total["sha256"], "cues": cues,
                "total_frames": cursor, "total_duration": cursor / SAMPLE_RATE,
                "sample_rate": SAMPLE_RATE, "timing_method": "measured-pcm-line-boundaries"}

    @staticmethod
    def _inspect(path):
        try:
            return lp.audio().inspect_wav(path)
        except ValueError as exc:
            raise ContentError(f"{Path(path).name}: {exc}") from None
        except (OSError, EOFError) as exc:
            raise ContentError(f"{Path(path).name} is not readable PCM audio ({exc})") from None

    # ----------------------------------------------------------------- render
    def render(self, spec, out_dir):
        out = Path(out_dir)
        # A scene's optional pause/delivery ride along on its line; a scene with neither
        # produces the same line it always did.
        lines = [{"id": scene["id"], "text": scene["narration"], "voice": spec["voice"], **line_hints(scene)}
                 for scene in spec["scenes"]]
        result = self.speak(lines, spec["language"], out, engine=spec["engine"], rate=spec["rate"],
                            tail_silence=spec["tail_silence"], stem="scene", joined="narration")
        (out / "narration.srt").write_text(srt(result["cues"]), encoding="utf-8", newline="\n")
        cues = {"schema_version": 1, "kind": "narration", "engine": spec["engine"], "voice": spec["voice"],
                "language": spec["language"], "title": spec.get("title", ""), "phoneme_alignment": False,
                "review_status": "candidate-requires-listening", **result}
        (out / "cues.json").write_text(json.dumps(cues, indent=2, ensure_ascii=False) + "\n",
                                       encoding="utf-8", newline="\n")
        return {"audio": result["audio"], "subtitles": "narration.srt", "cues": "cues.json"}
