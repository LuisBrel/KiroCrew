#!/usr/bin/env python3
"""One-shot batch narration worker for the local Chatterbox multilingual (MLX) engine.

Executed by ``learning_media_audio.synthesize(engine="chatterbox-mlx-local")`` with the
host's pinned MLX runtime interpreter (mlx + mlx-audio). It loads the resident local
Chatterbox v3 multilingual checkpoint once, synthesises every scene of one narration
batch, and writes one PCM WAV per scene at the engine's native 24 kHz plus a one-line
JSON summary on stdout. Progress goes to stderr.

REFERENCE VOICE, NOT A NAMED SPEAKER: the MLX v3 checkpoint ships no built-in voice
(no ``conds.safetensors``), so Chatterbox is always driven by a reference clip -- the
caller passes the already-resolved ``--reference`` WAV and every scene is cloned from
it. That is why this worker has no voice catalogue: the voice IS the reference file,
and the reference's own name is what the receipt reports as ``speaker``.

Nothing is downloaded and nothing leaves the machine. In particular the S3 tokenizer
that ``mlx_audio`` resolves on load must already be in the local Hugging Face cache:
the host runs every engine child with ``HF_HUB_OFFLINE=1``, so a missing cache entry
fails loudly instead of reaching the network. The clip is watermarked by Chatterbox's
own Perth watermarker, as the model requires.

Usage (run from the Learning Protocol repository root with the runtime python):

    <runtime>/bin/python scripts/learning_media_chatterbox_worker.py \
        --model <Chatterbox v3 directory> --scenes <scenes.json> --out-dir <new dir> \
        --reference <reference.wav> --language en

Exit codes: 0 success; 2 usage/validation error; 1 generation failure.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

MODEL_ID = "mlx-community/chatterbox-multilingual-v3"
SAMPLE_RATE = 24000
SAFETY_PEAK = 0.99  # scale-down-only limiter; never amplifies
REFERENCE_SUFFIX = re.compile(r"^(?P<language>[a-z]{2})-(?P<name>[a-z0-9][a-z0-9-]{0,40})$")

#: Mirrors ``mlx_audio``'s own ``SUPPORTED_LANGUAGES`` for this checkpoint; duplicated
#: so the request can be refused before the heavy imports run.
LANGUAGES = {"ar": "Arabic", "da": "Danish", "de": "German", "el": "Greek", "en": "English",
             "es": "Spanish", "fi": "Finnish", "fr": "French", "he": "Hebrew", "hi": "Hindi",
             "it": "Italian", "ja": "Japanese", "ko": "Korean", "ms": "Malay", "nl": "Dutch",
             "no": "Norwegian", "pl": "Polish", "pt": "Portuguese", "ru": "Russian",
             "sv": "Swedish", "sw": "Swahili", "tr": "Turkish", "zh": "Chinese"}


def _speaker_name(reference: Path) -> str:
    """The readable voice name a reference file carries, e.g. ``en-house-female`` -> house-female."""
    match = REFERENCE_SUFFIX.match(reference.stem)
    return match["name"] if match else reference.stem


def _validate_request(args) -> list:
    """Validate every input before the heavy imports; returns clean scenes."""
    if args.language not in LANGUAGES:
        raise ValueError("unsupported language %r; supported: %s"
                         % (args.language, ", ".join(sorted(LANGUAGES))))
    model_dir = Path(args.model)
    if not (model_dir / "config.json").is_file():
        raise ValueError(f"model directory has no config.json: {model_dir}")
    reference = Path(args.reference)
    if not reference.is_file():
        raise ValueError(f"no reference clip to clone: {reference}")
    out_dir = Path(args.out_dir)
    if out_dir.exists():
        raise ValueError(f"output directory already exists: {out_dir}")
    scenes = json.loads(Path(args.scenes).read_text(encoding="utf-8"))
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= 50:
        raise ValueError("scenes file must contain a list of 1-50 scenes")
    clean = []
    for row in scenes:
        if not isinstance(row, dict):
            raise ValueError("each scene must be an object with id and narration")
        identifier, text = row.get("id"), row.get("narration")
        if not isinstance(identifier, str) or not identifier:
            raise ValueError("each scene needs a non-empty id")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"scene {identifier!r} has no narration text")
        clean.append({"id": identifier, "narration": text})
    return clean


def _write_pcm16(path: Path, samples, sample_rate: int) -> None:
    """Write mono float samples in [-1, 1] as 16-bit PCM without numpy I/O deps."""
    import numpy as np
    import wave

    clipped = np.clip(samples, -1.0, 1.0)
    ints = np.round(clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
        stream.writeframes(ints.tobytes())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", required=True,
                        help="local Chatterbox multilingual MLX model directory")
    parser.add_argument("--scenes", required=True, help="JSON file with the narration scenes")
    parser.add_argument("--out-dir", required=True, help="new directory for the per-scene WAV files")
    parser.add_argument("--reference", required=True,
                        help="reference WAV cloned for every scene (Chatterbox v3 ships no voice)")
    parser.add_argument("--language", choices=sorted(LANGUAGES), required=True)
    parser.add_argument("--exaggeration", type=float, default=0.5,
                        help="expressive intensity; 0.5 is the model's own default")
    parser.add_argument("--cfg-weight", type=float, default=0.5, dest="cfg_weight")
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--speed", type=float, default=1.0)
    args = parser.parse_args(argv)

    try:
        scenes = _validate_request(args)
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"chatterbox-worker: invalid request: {error}", file=sys.stderr)
        return 2
    if not 0.5 <= args.speed <= 2.0:
        print("chatterbox-worker: invalid request: speed must be 0.5-2.0", file=sys.stderr)
        return 2

    # Heavy imports happen only after validation so this module stays importable
    # (and testable) without the runtime environment installed.
    import numpy as np

    try:
        from mlx_audio.tts.utils import load_model
    except Exception as error:
        print(f"chatterbox-worker: runtime unavailable: {type(error).__name__}: {error}",
              file=sys.stderr)
        return 1

    reference = Path(args.reference)
    out_dir = Path(args.out_dir)
    speaker = _speaker_name(reference)
    started = time.monotonic()
    print(f"chatterbox-worker: loading {MODEL_ID} cloning {reference.name}...", file=sys.stderr, flush=True)
    try:
        model = load_model(Path(args.model))
    except Exception as error:
        print(f"chatterbox-worker: model load failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    load_seconds = time.monotonic() - started

    results = []
    started = time.monotonic()
    out_dir.mkdir(parents=True)
    for index, scene in enumerate(scenes, 1):
        try:
            chunks = [
                np.asarray(result.audio, dtype=np.float32).reshape(-1)
                for result in model.generate(
                    text=scene["narration"], ref_audio=str(reference), lang_code=args.language,
                    exaggeration=args.exaggeration, cfg_weight=args.cfg_weight,
                    temperature=args.temperature, speed=args.speed,
                )
            ]
        except Exception as error:
            print(f"chatterbox-worker: generation failed for {scene['id']!r}: "
                  f"{type(error).__name__}: {error}", file=sys.stderr)
            return 1
        if not chunks or any(chunk.size == 0 for chunk in chunks):
            print(f"chatterbox-worker: engine produced no audio for {scene['id']!r}", file=sys.stderr)
            return 1
        samples = chunks[0] if len(chunks) == 1 else np.concatenate(chunks)
        peak = float(np.max(np.abs(samples)))
        limited = peak > SAFETY_PEAK
        if limited:
            samples = samples * (SAFETY_PEAK / peak)
        path = out_dir / f"scene-{index:03d}.wav"
        _write_pcm16(path, samples, SAMPLE_RATE)
        results.append({"id": scene["id"], "path": path.name, "frames": int(samples.shape[0]),
                        "seconds": round(samples.shape[0] / SAMPLE_RATE, 3),
                        "peak_before_limiter": round(peak, 6), "limiter_applied": limited})
        print(f"chatterbox-worker: [{index}/{len(scenes)}] {scene['id']} "
              f"{results[-1]['seconds']}s", file=sys.stderr, flush=True)
    generate_seconds = time.monotonic() - started

    print(json.dumps({
        "engine": "chatterbox-mlx-local",
        "model_id": MODEL_ID,
        "model_dir": str(Path(args.model).resolve()),
        "speaker": speaker,
        "reference_wav": str(reference.resolve()),
        "reference_sha256": hashlib.sha256(reference.read_bytes()).hexdigest(),
        "language": args.language,
        "device": "mlx",
        "sample_rate": SAMPLE_RATE,
        "load_seconds": round(load_seconds, 3),
        "generate_seconds": round(generate_seconds, 3),
        "real_time_factor": round(generate_seconds / max(sum(r["seconds"] for r in results), 1e-6), 3),
        "scenes": results,
    }))
    print(f"chatterbox-worker: wrote {len(results)} scene clips to {out_dir}", file=sys.stderr, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
