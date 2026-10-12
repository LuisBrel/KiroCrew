#!/usr/bin/env python3
"""One-shot batch narration worker for the local Qwen3-TTS CustomVoice engine.

Executed by ``learning_media_audio.synthesize(engine="qwen3-tts-local")`` with
the host's Qwen3-TTS runtime interpreter (torch + the official ``qwen_tts``
package installed). It loads the resident local CustomVoice checkpoint once,
synthesises every scene of one narration batch in a single call, and writes
one PCM WAV per scene at the engine's native sample rate plus a one-line JSON
summary on stdout. Progress goes to stderr.

Nothing is downloaded and nothing leaves the machine: the checkpoint is the
resident local copy and no network call is made.

Usage (run from the Learning Protocol repository root with the runtime python):

    <runtime>/bin/python scripts/learning_media_qwen_tts_worker.py \
        --model <Qwen3-TTS-12Hz-1.7B-CustomVoice directory> \
        --scenes <scenes.json: [{"id": ..., "narration": ...}, ...]> \
        --out-dir <new directory> --speaker Ryan --language en

Exit codes: 0 success; 2 usage/validation error; 1 generation failure.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

MODEL_ID = "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice"
SPEAKERS = (
    "Vivian", "Serena", "Uncle_Fu", "Dylan", "Eric",
    "Ryan", "Aiden", "Ono_Anna", "Sohee",
)
LANGUAGES = {"en": "English", "de": "German"}
SAFETY_PEAK = 0.99  # scale-down-only limiter; never amplifies


def _validate_request(args) -> list:
    """Validate every input before the heavy imports; returns clean scenes."""
    if args.speaker not in SPEAKERS:
        raise ValueError(
            f"unsupported speaker {args.speaker!r}; supported: {', '.join(SPEAKERS)}"
        )
    if args.language not in LANGUAGES:
        raise ValueError(
            f"unsupported language {args.language!r}; supported: "
            + ", ".join(sorted(LANGUAGES))
        )
    model_dir = Path(args.model)
    if not (model_dir / "config.json").is_file():
        raise ValueError(f"model directory has no config.json: {model_dir}")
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
        scene = {"id": identifier, "narration": text.strip()}
        style = row.get("instruct")
        if style is not None:
            if not isinstance(style, str) or len(style) > 300:
                raise ValueError(f"scene {identifier!r} instruct must be text up to 300 characters")
            if style.strip():
                scene["instruct"] = style.strip()
        clean.append(scene)
    return clean


def _load_model(model_dir: str, device: str):
    """Load the checkpoint once; mirrors the host voice service settings."""
    import torch
    from qwen_tts import Qwen3TTSModel

    dtype = torch.float16 if device == "mps" else torch.float32
    return Qwen3TTSModel.from_pretrained(str(model_dir), device_map=device, dtype=dtype)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", required=True,
                        help="local Qwen3-TTS CustomVoice model directory")
    parser.add_argument("--scenes", required=True,
                        help="JSON file with the narration scenes")
    parser.add_argument("--out-dir", required=True,
                        help="new directory for the per-scene WAV files")
    parser.add_argument("--speaker", required=True)
    parser.add_argument("--language", choices=sorted(LANGUAGES), required=True)
    parser.add_argument("--instruct", default="",
                        help="optional style instruction for the speaker")
    args = parser.parse_args(argv)

    try:
        scenes = _validate_request(args)
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"qwen3-tts-worker: invalid request: {error}", file=sys.stderr)
        return 2

    # Heavy imports happen only after validation so this module stays
    # importable (and testable) without the runtime environment installed.
    import numpy as np
    import soundfile as sf
    import torch

    out_dir = Path(args.out_dir)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    started = time.monotonic()
    print(f"qwen3-tts-worker: loading {MODEL_ID} on {device}...", file=sys.stderr, flush=True)
    try:
        try:
            model = _load_model(args.model, device)
        except Exception as first_error:
            if device != "mps":
                raise
            print(
                f"qwen3-tts-worker: MPS load failed ({first_error}); retrying on CPU",
                file=sys.stderr, flush=True,
            )
            device = "cpu"
            model = _load_model(args.model, device)
        load_seconds = time.monotonic() - started

        started = time.monotonic()
        # One entry per scene: its own direction when it has one, otherwise the job's. An empty
        # instruction is kept as an empty string so the list stays aligned with `text`.
        styles = [scene.get("instruct") or (args.instruct or "") for scene in scenes]
        wavs, sample_rate = model.generate_custom_voice(
            text=[scene["narration"] for scene in scenes],
            speaker=[args.speaker] * len(scenes),
            language=[LANGUAGES[args.language]] * len(scenes),
            instruct=styles if any(styles) else None,
        )
        generate_seconds = time.monotonic() - started
    except Exception as error:
        print(
            f"qwen3-tts-worker: generation failed: {type(error).__name__}: {error}",
            file=sys.stderr,
        )
        return 1

    if len(wavs) != len(scenes):
        print(
            f"qwen3-tts-worker: engine returned {len(wavs)} clips for "
            f"{len(scenes)} scenes",
            file=sys.stderr,
        )
        return 1

    out_dir.mkdir(parents=True)
    results = []
    for index, (scene, wav) in enumerate(zip(scenes, wavs), 1):
        samples = np.asarray(wav, dtype=np.float32)
        peak = float(np.max(np.abs(samples))) if samples.size else 0.0
        limited = peak > SAFETY_PEAK
        if limited:
            samples = samples * (SAFETY_PEAK / peak)
        path = out_dir / f"scene-{index:03d}.wav"
        sf.write(str(path), samples, sample_rate, subtype="PCM_16")
        results.append({
            "id": scene["id"],
            "path": path.name,
            "frames": int(samples.shape[0]),
            "seconds": round(samples.shape[0] / sample_rate, 3),
            "peak_before_limiter": round(peak, 6),
            "limiter_applied": limited,
        })
        print(
            f"qwen3-tts-worker: [{index}/{len(scenes)}] {scene['id']} "
            f"{results[-1]['seconds']}s",
            file=sys.stderr, flush=True,
        )

    print(json.dumps({
        "engine": "qwen3-tts-local",
        "model_id": MODEL_ID,
        "model_dir": str(Path(args.model).resolve()),
        "speaker": args.speaker,
        "language": args.language,
        "scene_instructs": [style for style in styles if style],
        "device": device,
        "sample_rate": int(sample_rate),
        "load_seconds": round(load_seconds, 3),
        "generate_seconds": round(generate_seconds, 3),
        "scenes": results,
    }))
    print(
        f"qwen3-tts-worker: wrote {len(results)} scene clips to {out_dir}",
        file=sys.stderr, flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
