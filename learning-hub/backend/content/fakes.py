"""Deterministic fakes for every content backend and engine subprocess.

For tests and GUI previews only; production code never selects them. Inject
with ``registry.use(fake_backends("ready"))`` or pass ``FakeRun()`` as the
``run`` of a real backend. ``FakeStatus`` drives every GUI state.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import wave
from array import array
from pathlib import Path

from .base import BACKENDS, ContentError, make_status, solid_png

RATE = 48000


def sine_wav(path, seconds=1.0, rate=RATE, freq=440.0, amplitude=0.3):
    """A mono 16-bit sine WAV; loud enough to pass LP inspect_wav, never clipped."""
    frames = int(seconds * rate)
    samples = array("h", (int(amplitude * 32767 * math.sin(2 * math.pi * freq * i / rate)) for i in range(frames)))
    _write_wav(path, samples, rate)


def _write_wav(path, samples, rate=RATE):
    with wave.open(str(path), "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(rate)
        stream.writeframes(samples.tobytes())


def _read_wav(path):
    with wave.open(str(path), "rb") as stream:
        return array("h", stream.readframes(stream.getnframes())), stream.getframerate()


def fake_srt(count):
    return "\n\n".join(f"{i}\n00:00:0{i - 1},000 --> 00:00:0{i - 1},900\nline {i}" for i in range(1, count + 1)) + "\n"


class FakeStatus:
    """A backend frozen in one state whose render writes small deterministic files."""

    def __init__(self, name, state="ready", *, engine="fake", detail=None, fix=None, model_id=None, fail=None):
        if name not in BACKENDS:
            raise ValueError(f"Unknown backend {name!r}")
        self.name, self.state, self.engine = name, state, engine
        self.detail, self.fix, self.model_id, self.fail = detail, fix, model_id, fail
        self.rendered, self.spoken = [], []

    def status(self):
        return make_status(self.name, self.engine, self.state, self.detail or f"Fake {self.name}: {self.state}.",
                           self.fix if self.fix is not None else (None if self.state == "ready" else "fake fix"),
                           self.model_id)

    def speak(self, lines, language, out_dir, *, engine, rate=165, tail_silence=0.6, stem="line",
              joined="narration"):
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        self.spoken.append([dict(line) for line in lines])
        cues, cursor, everything = [], 0, array("h")
        for index, line in enumerate(lines, 1):
            name = f"{stem}-{index:03d}.wav"
            sine_wav(out / name, 0.5, freq=330.0 + 110 * (line.get("speaker") == "B"))
            samples, _ = _read_wav(out / name)
            everything.extend(samples)
            cues.append({"id": line["id"], "text": line["text"], "voice": line["voice"],
                         "speaker": line.get("speaker"), "start": cursor / RATE,
                         "speech_end": (cursor + len(samples)) / RATE, "end": (cursor + len(samples)) / RATE,
                         "frames": len(samples), "audio_path": name})
            cursor += len(samples)
        _write_wav(out / f"{joined}.wav", everything)
        return {"audio": f"{joined}.wav", "cues": cues, "total_frames": cursor, "total_duration": cursor / RATE,
                "sample_rate": RATE, "timing_method": "fake"}

    def render(self, spec, out_dir):
        out = Path(out_dir)
        self.rendered.append(spec)
        if self.fail:
            raise ContentError(self.fail)
        if self.name in ("narration", "podcast"):
            stem = "narration" if self.name == "narration" else "podcast"
            sine_wav(out / f"{stem}.wav")
            (out / f"{stem}.srt").write_text(fake_srt(1), encoding="utf-8", newline="\n")
            (out / "cues.json").write_text(json.dumps({"kind": self.name, "fake": True}) + "\n", encoding="utf-8")
            roles = {"audio": f"{stem}.wav", "subtitles": f"{stem}.srt", "cues": "cues.json"}
            if self.name == "podcast":
                (out / "transcript.md").write_text("# Fake podcast\n", encoding="utf-8", newline="\n")
                roles["transcript"] = "transcript.md"
            return roles
        if self.name == "image":
            (out / "image.png").write_bytes(solid_png(64, 64))
            (out / "prompt.json").write_text(json.dumps({"fake": True, "model_id_verified": False}) + "\n",
                                             encoding="utf-8")
            return {"image": "image.png", "prompt": "prompt.json"}
        if self.name == "narrated-slides":
            (out / "narrated-slides.mp4").write_bytes(b"FAKE-NARRATED-SLIDES")
            (out / "narrated-slides.srt").write_text(fake_srt(1), encoding="utf-8", newline="\n")
            (out / "slides.json").write_text(json.dumps({"kind": "narrated-slides", "generated_video": False}) + "\n",
                                             encoding="utf-8")
            return {"video": "narrated-slides.mp4", "subtitles": "narrated-slides.srt", "manifest": "slides.json"}
        raise ContentError("Variants have no render step")


def fake_backends(state="ready", **states):
    """{name: FakeStatus} for every backend; ``states`` overrides one, e.g. image="not-configured"."""
    table = {}
    for name in BACKENDS:
        key = name.replace("-", "_")
        table[name] = FakeStatus(name, states.get(key, "ready" if name == "variant" else state))
    return table


class FakeRun:
    """Stands in for ``runner.run_command``: say, ffmpeg, ffprobe and the engine workers.

    Every call is recorded in ``calls`` (argv as strings) so tests can assert the
    exact commands. ``fail_on`` names a tool (or worker file name) that exits 1.
    """

    VOICES = {"Samantha": "en_US", "Daniel": "en_GB", "Karen": "en_AU", "Anna": "de_DE", "Markus": "de_DE"}

    def __init__(self, voices=None, tone=0.8, fail_on=None):
        self.voices = dict(self.VOICES if voices is None else voices)
        self.tone, self.fail_on, self.calls = tone, fail_on, []

    def __call__(self, args, *, timeout, cwd=None):
        args = [str(a) for a in args]
        self.calls.append(args)
        if not isinstance(timeout, (int, float)) or timeout <= 0:
            raise AssertionError("every engine call needs a hard timeout")
        tool = Path(args[0]).name
        script = next((Path(a).name for a in args[1:3] if a.endswith(".py")), "")
        if self.fail_on and self.fail_on in (tool, script):
            raise ContentError(f"{self.fail_on} failed (rc=1): fake failure")
        stdout = ""
        if tool == "say":
            stdout = self._say(args)
        elif tool.startswith("ffmpeg"):
            self._ffmpeg(args)
        elif tool.startswith("ffprobe"):
            stdout = json.dumps({"streams": [{"codec_type": "video", "width": 1280, "height": 720},
                                             {"codec_type": "audio"}], "format": {"duration": "2.4"}})
        elif "tts_worker" in script or "kokoro_worker" in script:
            stdout = self._tts_worker(args, "qwen3-tts-local" if "qwen" in script else "kokoro-mlx-local")
        elif script == "qwen_image_worker.py":
            stdout = self._image_worker(args)
        else:
            raise AssertionError(f"FakeRun has no fake for {args[:2]}")
        return subprocess.CompletedProcess(args, 0, stdout, "")

    @staticmethod
    def _value(args, flag):
        return args[args.index(flag) + 1]

    def _say(self, args):
        if args[1:3] == ["-v", "?"]:
            return "".join(f"{name:<24}{locale}    # Hello from {name}.\n" for name, locale in self.voices.items())
        if self._value(args, "-v") not in self.voices:
            raise ContentError(f"say failed (rc=1): voice {self._value(args, '-v')} not found")
        sine_wav(self._value(args, "-o"), self.tone, rate=22050)
        return ""

    def _ffmpeg(self, args):
        out = Path(args[-1])
        if "-n" in args and out.exists():
            # Real ffmpeg refuses to overwrite an existing output and STILL exits 0, leaving the old
            # bytes in place (measured). This double used to raise instead, which is precisely why
            # the tests could not tell a stale artifact from a fresh one -- and why a caller that
            # trusted the file passed. It now behaves like the tool it stands in for: it writes
            # nothing and reports success, so anything that trusts the leftover file fails here.
            return ""
        if "-f" in args and self._value(args, "-f") == "concat":
            listing = Path(self._value(args, "-i"))
            names = re.findall(r"file '([^']+)'", listing.read_text(encoding="utf-8"))
            if out.suffix == ".wav":
                joined = array("h")
                for name in names:
                    joined.extend(_read_wav(listing.parent / name)[0])
                _write_wav(out, joined)
            else:
                out.write_bytes(b"".join((listing.parent / name).read_bytes() for name in names))
        elif "-loop" in args:
            out.write_bytes(b"FAKE-CLIP:" + Path(args[args.index("-loop") + 3]).name.encode())
        elif "-af" in args:
            pad = int(re.search(r"apad=pad_len=(\d+)", self._value(args, "-af"))[1])
            samples, rate = _read_wav(self._value(args, "-i"))
            samples.extend([0] * pad)
            _write_wav(out, samples, rate)
        else:
            sine_wav(out, self.tone)

    def _tts_worker(self, args, engine):
        folder = Path(self._value(args, "--out-dir"))
        if folder.exists():
            raise ContentError("worker failed (rc=2): output directory already exists")
        scenes = json.loads(Path(self._value(args, "--scenes")).read_text(encoding="utf-8"))
        folder.mkdir(parents=True)
        for index, _scene in enumerate(scenes, 1):
            sine_wav(folder / f"scene-{index:03d}.wav", self.tone, rate=24000)
        return json.dumps({"engine": engine, "scenes": len(scenes), "device": "fake"}) + "\n"

    def _image_worker(self, args):
        request = json.loads(Path(self._value(args, "--request")).read_text(encoding="utf-8"))
        Path(self._value(args, "--out")).write_bytes(solid_png(request["size"], request["size"]))
        return json.dumps({"engine": "qwen-image", "device": "fake", "seconds": 0.0}) + "\n"
