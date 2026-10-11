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
"""
from __future__ import annotations

import base64
import json
import os
import re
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
    return None


#: A Chatterbox "voice" is the name of a reference clip under data/content/voices/.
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
        """Run LP's worker once per voice and batch; returns one source WAV per line."""
        audio = lp.audio()
        cfg = config.load()
        if engine == audio.ENGINE_KOKORO and language != "en":
            raise ContentError("The Kokoro engine narrates English only")
        if engine == audio.ENGINE_QWEN3_TTS:
            python, model, flag = audio.qwen_tts_python(), audio.qwen_tts_model(), "--speaker"
        elif engine == audio.ENGINE_CHATTERBOX:
            python, model, flag = audio.chatterbox_python(), audio.chatterbox_model(), "--reference"
        else:
            python, model, flag = audio.kokoro_python(), audio.kokoro_model(), "--voice"
        sources, groups = [None] * len(lines), {}
        for index, row in enumerate(lines):
            groups.setdefault(row["voice"], []).append(index)
        batch = 0
        for voice, indexes in groups.items():
            problem = voice_problem(engine, voice)
            if problem:
                raise ContentError(problem)
            # Chatterbox takes the resolved clip, the other engines take the voice name.
            target = str(reference_for(voice, language)) if engine == audio.ENGINE_CHATTERBOX else voice
            for start in range(0, len(indexes), BATCH):
                batch += 1
                chosen = indexes[start:start + BATCH]
                request, folder = out / f"engine-{batch:02d}.json", out / f"engine-{batch:02d}"
                request.write_text(json.dumps([{"id": lines[i]["id"], "narration": lines[i]["text"]}
                                               for i in chosen], ensure_ascii=False, indent=2) + "\n",
                                   encoding="utf-8")
                # Only the parameters this engine actually reads are passed: a model engine
                # takes --speed, and Chatterbox additionally exposes its own delivery knobs.
                extra = []
                if engine in (audio.ENGINE_KOKORO, audio.ENGINE_CHATTERBOX):
                    extra += ["--speed", str(cfg["narration"]["speed"])]
                if engine == audio.ENGINE_CHATTERBOX:
                    extra += ["--exaggeration", str(cfg["narration"]["exaggeration"]),
                              "--cfg-weight", str(cfg["narration"]["cfg_weight"]),
                              "--temperature", str(cfg["narration"]["temperature"])]
                result = self.run([python, lp.worker(engine), "--model", model, "--scenes", request,
                                   "--out-dir", folder, flag, target, "--language", language, *extra],
                                  timeout=timeout)
                runner.last_json(result.stdout, engine)
                for k, i in enumerate(chosen, 1):
                    sources[i] = folder / f"scene-{k:03d}.wav"
        return sources

    def speak(self, lines, language, out_dir, *, engine, rate=165, tail_silence=0.6,
              stem="line", joined="narration"):
        """Narrate ``lines`` ([{id, text, voice}]) into *out_dir*; returns the cue list."""
        audio = lp.audio()
        self._validate(lines, language)
        cfg = config.load()
        sapi = engine == ENGINE_SAPI
        ffmpeg = None if sapi else config.find_tool(cfg, "ffmpeg")
        if not sapi and not ffmpeg:
            raise ContentError(f"ffmpeg is required for narration ({ffmpeg_fix()})")
        timeout = cfg["jobs"]["timeout"]
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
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
        elif engine in (audio.ENGINE_QWEN3_TTS, audio.ENGINE_KOKORO):
            sources = self._worker_clips(engine, lines, language, out, timeout)
        else:
            raise ContentError(f"Unknown narration engine {engine!r}")
        return self._measure(lines, out, ffmpeg, sources, rate, tail_silence, stem, joined, timeout, sapi=sapi)

    def _measure(self, lines, out, ffmpeg, sources, rate, tail_silence, stem, joined, timeout, *, sapi=False):
        """Per-line 48 kHz mono PCM, padded, measured with LP inspect_wav, then joined.

        With ``sapi`` the engine already writes 48 kHz mono PCM, so padding and joining
        use the stdlib ``wave`` module and ffmpeg is never called.
        """
        audio = lp.audio()
        if type(tail_silence) not in (int, float) or not 0 <= tail_silence <= 3:
            raise ContentError("Tail silence must be 0-3 seconds")
        quiet = [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-n"]
        pad_frames = round(tail_silence * SAMPLE_RATE)
        cues, cursor = [], 0
        for index, row in enumerate(lines, 1):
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
                self.run(quiet + ["-i", source, "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le",
                                  speech], timeout=timeout)
            measured = self._inspect(speech)
            if sapi:
                _pcm_write(padded, _pcm_frames(speech) + b"\x00\x00" * pad_frames)
            else:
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
        lines = [{"id": scene["id"], "text": scene["narration"], "voice": spec["voice"]}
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
