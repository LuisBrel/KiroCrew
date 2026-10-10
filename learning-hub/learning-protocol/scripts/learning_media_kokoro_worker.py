#!/usr/bin/env python3
"""One-shot batch narration worker for the local Kokoro-82M (MLX) engine.

Executed by ``learning_media_audio.synthesize(engine="kokoro-mlx-local")`` with
the host's pinned Kokoro MLX runtime interpreter (mlx + mlx-audio + misaki text
processing). It loads the resident local Kokoro checkpoint once, synthesises
every scene of one narration batch, and writes one PCM WAV per scene at the
engine's native 24 kHz plus a one-line JSON summary on stdout. Progress goes to
stderr.

Nothing is downloaded and nothing leaves the machine: the checkpoint is the
resident local copy (voices included) and no network call is made. The espeak-ng
fallback library whose data ships inside ``espeakng_loader`` is wired up from
this interpreter's own site-packages before mlx_audio is imported.

Usage (run from the Learning Protocol repository root with the runtime python):

    <runtime>/bin/python scripts/learning_media_kokoro_worker.py \
        --model <Kokoro-82M directory with voices/*.safetensors> \
        --scenes <scenes.json: [{"id": ..., "narration": ...}, ...]> \
        --out-dir <new directory> --voice af_heart --language en

Exit codes: 0 success; 2 usage/validation error; 1 generation failure.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

MODEL_ID = "prince-canuma/Kokoro-82M"
DEFAULT_VOICE = "af_heart"
LANGUAGES = {"en": "English"}
SAFETY_PEAK = 0.99  # scale-down-only limiter; never amplifies
LANG_CODES = {"a": "American English", "b": "British English"}


def _voice_lang_code(voice: str) -> str:
    """Kokoro voice names encode locale and gender: af_*/am_* = a, bf_*/bm_* = b."""
    prefix = voice.split("_", 1)[0]
    if prefix not in ("af", "am", "bf", "bm"):
        raise ValueError(
            f"unsupported Kokoro voice {voice!r}; expected an [ab][fm]_name voice "
            "such as af_heart, am_michael, bf_emma or bm_george"
        )
    return prefix[0]


def _validate_request(args) -> list:
    """Validate every input before the heavy imports; returns clean scenes."""
    if args.language not in LANGUAGES:
        raise ValueError(
            f"unsupported language {args.language!r}; supported: "
            + ", ".join(sorted(LANGUAGES))
        )
    _voice_lang_code(args.voice)
    model_dir = Path(args.model)
    if not (model_dir / "config.json").is_file():
        raise ValueError(f"model directory has no config.json: {model_dir}")
    if not (model_dir / "voices" / f"{args.voice}.safetensors").is_file():
        raise ValueError(
            f"model directory has no voice file voices/{args.voice}.safetensors: "
            f"{model_dir}"
        )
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
            raise ValueError(f"scene {identifier!r} needs non-empty narration")
        if len(text) > 2500:
            raise ValueError(f"scene {identifier!r} narration exceeds 2500 characters")
        clean.append({"id": identifier, "narration": text.strip()})
    return clean


def _prepare_espeak_env() -> None:
    """Point phonemizer/misaki at the espeak-ng library and data in this runtime.

    Kokoro's English G2P uses the espeak-ng fallback for out-of-dictionary
    words. ``espeakng_loader`` ships both the dylib and its data directory
    inside the runtime venv; without these two variables the fallback silently
    disables and OOV tokens crash the join. Fail closed when it is absent.
    """
    import importlib.util

    spec = importlib.util.find_spec("espeakng_loader")
    if spec is None or not spec.submodule_search_locations:
        raise RuntimeError(
            "espeakng-loader is not installed in this runtime; "
            "install it with: pip install espeakng-loader"
        )
    base = Path(list(spec.submodule_search_locations)[0])
    if not (base / "espeak-ng-data").is_dir():
        raise RuntimeError(f"espeak-ng data directory missing under {base}")
    library = base / "libespeak-ng.dylib"
    if library.is_file():
        os.environ.setdefault("PHONEMIZER_ESPEAK_LIBRARY", str(library))
    os.environ.setdefault("ESPEAK_DATA_PATH", str(base))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", required=True,
                        help="local Kokoro-82M MLX model directory")
    parser.add_argument("--scenes", required=True,
                        help="JSON file with the narration scenes")
    parser.add_argument("--out-dir", required=True,
                        help="new directory for the per-scene WAV files")
    parser.add_argument("--voice", default=DEFAULT_VOICE)
    parser.add_argument("--language", choices=sorted(LANGUAGES), required=True)
    parser.add_argument("--speed", type=float, default=1.0)
    args = parser.parse_args(argv)

    try:
        scenes = _validate_request(args)
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"kokoro-worker: invalid request: {error}", file=sys.stderr)
        return 2

    if not 0.5 <= args.speed <= 2.0:
        print("kokoro-worker: invalid request: speed must be 0.5-2.0", file=sys.stderr)
        return 2

    # Heavy imports happen only after validation so this module stays
    # importable (and testable) without the runtime environment installed.
    import numpy as np

    try:
        _prepare_espeak_env()
        from mlx_audio.tts.utils import load_model
    except Exception as error:
        print(
            f"kokoro-worker: runtime unavailable: {type(error).__name__}: {error}",
            file=sys.stderr,
        )
        return 1

    out_dir = Path(args.out_dir)
    lang_code = _voice_lang_code(args.voice)
    started = time.monotonic()
    print(
        f"kokoro-worker: loading {MODEL_ID} voice {args.voice} "
        f"({LANG_CODES[lang_code]})...",
        file=sys.stderr, flush=True,
    )
    try:
        model = load_model(Path(args.model))
    except Exception as error:
        print(
            f"kokoro-worker: model load failed: {type(error).__name__}: {error}",
            file=sys.stderr,
        )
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
                    text=scene["narration"], voice=args.voice,
                    speed=args.speed, lang_code=lang_code,
                )
            ]
        except Exception as error:
            print(
                f"kokoro-worker: generation failed for {scene['id']!r}: "
                f"{type(error).__name__}: {error}",
                file=sys.stderr,
            )
            return 1
        if not chunks or any(chunk.size == 0 for chunk in chunks):
            print(
                f"kokoro-worker: engine produced no audio for {scene['id']!r}",
                file=sys.stderr,
            )
            return 1
        samples = chunks[0] if len(chunks) == 1 else np.concatenate(chunks)
        peak = float(np.max(np.abs(samples)))
        limited = peak > SAFETY_PEAK
        if limited:
            samples = samples * (SAFETY_PEAK / peak)
        path = out_dir / f"scene-{index:03d}.wav"
        _write_pcm16(path, samples, 24000)
        results.append({
            "id": scene["id"],
            "path": path.name,
            "frames": int(samples.shape[0]),
            "seconds": round(samples.shape[0] / 24000, 3),
            "peak_before_limiter": round(peak, 6),
            "limiter_applied": limited,
        })
        print(
            f"kokoro-worker: [{index}/{len(scenes)}] {scene['id']} "
            f"{results[-1]['seconds']}s",
            file=sys.stderr, flush=True,
        )
    generate_seconds = time.monotonic() - started

    print(json.dumps({
        "engine": "kokoro-mlx-local",
        "model_id": MODEL_ID,
        "model_dir": str(Path(args.model).resolve()),
        "speaker": args.voice,
        "language": args.language,
        "device": "mlx",
        "sample_rate": 24000,
        "load_seconds": round(load_seconds, 3),
        "generate_seconds": round(generate_seconds, 3),
        "scenes": results,
    }))
    print(
        f"kokoro-worker: wrote {len(results)} scene clips to {out_dir}",
        file=sys.stderr, flush=True,
    )
    return 0


def _write_pcm16(path: Path, samples, sample_rate: int) -> None:
    """Write mono float samples in [-1, 1] as 16-bit PCM without numpy I/O deps."""
    import numpy as np
    import wave

    clipped = np.clip(samples, -1.0, 1.0)
    ints = np.round(clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
        stream.writeframes(ints.tobytes())


if __name__ == "__main__":
    raise SystemExit(main())
