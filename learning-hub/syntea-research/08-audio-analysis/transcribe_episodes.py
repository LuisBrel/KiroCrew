#!/usr/bin/env python3
"""Create local ASR transcripts for the downloaded Radio Syntea episodes.

Usage:
    python transcribe_episodes.py 9 10 11 12

The script intentionally refuses to keep a placeholder-only result. Whisper output
is private research evidence, not an official or publication-grade transcript.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
import time
import wave
from pathlib import Path

import mlx.core as mx
import numpy as np
from mlx_audio.stt import load

ROOT = Path(__file__).resolve().parent
TRANSCRIPTS = ROOT / "transcripts"
DOWNLOADS = Path("/Users/luisbrel/Downloads")
MODEL = Path("/Users/luisbrel/Models/speech/whisper-large-v3-turbo-asr-fp16")
PLACEHOLDER = "AI generated."


def episode_source(number: int) -> Path:
    matches = sorted(DOWNLOADS.glob(
        f"Introduction to Computer Vision - Episode {number} - AI generated - *.mp3"))
    if len(matches) != 1:
        raise RuntimeError(f"Episode {number}: expected one source MP3, found {len(matches)}")
    return matches[0]


def decode(source: Path) -> np.ndarray:
    """Decode bounded local audio to the model's 16 kHz mono float waveform."""
    with tempfile.TemporaryDirectory(prefix="syntea-asr-") as temp:
        wav_path = Path(temp) / "episode.wav"
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", "-i", str(source),
                "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(wav_path),
            ],
            check=True,
        )
        with wave.open(str(wav_path), "rb") as wav:
            if wav.getframerate() != 16000 or wav.getnchannels() != 1 \
                    or wav.getsampwidth() != 2:
                raise RuntimeError("Decoded audio is not 16 kHz mono s16le")
            pcm = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
    return pcm.astype(np.float32) / 32768.0


def transcribe(model, number: int) -> None:
    source = episode_source(number)
    started = time.monotonic()
    waveform = decode(source)
    result = model.generate(mx.array(waveform), language="en")
    text = str(getattr(result, "text", "")).strip()
    if text == PLACEHOLDER or len(text.split()) < 100:
        raise RuntimeError(f"Episode {number}: ASR returned an unusable short transcript")
    payload = {
        "episode": number,
        "file": source.name,
        "seconds": round(time.monotonic() - started, 3),
        "text": text,
        "segments": list(getattr(result, "segments", [])),
        "language": str(getattr(result, "language", "en")),
    }
    target = TRANSCRIPTS / f"episode-{number:02d}.json"
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                         encoding="utf-8")
    os.replace(temporary, target)
    (TRANSCRIPTS / f"episode-{number:02d}.txt").write_text(text + "\n", encoding="utf-8")
    print(f"episode {number:02d}: {len(text.split())} words in "
          f"{payload['seconds']:.1f}s", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("episodes", nargs="+", type=int)
    args = parser.parse_args()
    TRANSCRIPTS.mkdir(parents=True, exist_ok=True)
    model = load(str(MODEL), strict=True)
    for number in sorted(set(args.episodes)):
        if not 1 <= number <= 16:
            raise SystemExit("Episode numbers must be between 1 and 16")
        transcribe(model, number)


if __name__ == "__main__":
    main()
