#!/usr/bin/env python3
"""One-shot batch narration worker for the local VoxCPM2 (MLX) engine.

Executed by ``learning_media_audio.synthesize(engine="voxcpm2-mlx-local")`` with the
host's pinned MLX runtime interpreter (mlx + mlx-audio). It loads the resident local
VoxCPM2 checkpoint once, synthesises every scene of one narration batch, and writes one
PCM WAV per scene at the checkpoint's own 48 kHz plus a one-line JSON summary on stdout.
Progress goes to stderr.

TWO WAYS TO SOUND: VoxCPM2 can clone a voice from a reference clip (``--reference``,
optionally with its ``--reference-text`` transcript) and it can be *described* in words --
``--instruct "a warm, patient female teacher, unhurried"`` -- because the port turns that
description into the checkpoint's own condition. The caller passes the reference clip the
engine's voice name resolved to, and the description the delivery preset (or the job's
style direction) carries; either may be absent, and the two are not exclusive.

Nothing is downloaded and nothing leaves the machine: the checkpoint is the resident local
copy, the tokenizer resolves from it, and the host runs every engine child with
``HF_HUB_OFFLINE=1`` so a missing file fails loudly instead of reaching the network.

Usage (run from the Learning Protocol repository root with the runtime python):

    <runtime>/bin/python scripts/learning_media_voxcpm_worker.py \
        --model <VoxCPM2 MLX directory> --scenes <scenes.json> --out-dir <new dir> \
        --language en [--reference <clip.wav>] [--instruct "how it should sound"]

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

MODEL_ID = "mlx-community/VoxCPM2-8bit"
ENGINE = "voxcpm2-mlx-local"
FALLBACK_SAMPLE_RATE = 48000
SAFETY_PEAK = 0.99  # scale-down-only limiter; never amplifies
REFERENCE_SUFFIX = re.compile(r"^(?P<language>[a-z]{2})-(?P<name>[a-z0-9][a-z0-9-]{0,40})$")

#: The languages this host qualified the engine for; the checkpoint itself advertises more.
LANGUAGES = {"en": "English", "de": "German"}


def _speaker_name(reference: Path) -> str:
    """The readable voice name a reference file carries, or ``described`` when none was given."""
    if reference is None:
        return "described"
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
    if args.reference and not Path(args.reference).is_file():
        raise ValueError(f"no reference clip to clone: {args.reference}")
    if not args.reference and not (args.instruct or "").strip():
        raise ValueError("pass a --reference clip, an --instruct description, or both: "
                         "this engine has no built-in speaker")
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
        scene = {"id": identifier, "narration": text.strip()}
        style = row.get("instruct")
        if style is not None:
            if not isinstance(style, str) or len(style) > 300:
                raise ValueError(f"scene {identifier!r} instruct must be text up to 300 characters")
            if style.strip():
                scene["instruct"] = style.strip()
        clean.append(scene)
    return clean


def _write_pcm16(path: Path, samples, sample_rate: int) -> None:
    """Write mono float samples in [-1, 1] as 16-bit PCM (soundfile is not installed here)."""
    import numpy as np
    import wave

    clipped = np.clip(samples, -1.0, 1.0)
    ints = np.round(clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
        stream.writeframes(ints.tobytes())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", required=True, help="local VoxCPM2 MLX model directory")
    parser.add_argument("--scenes", required=True, help="JSON file with the narration scenes")
    parser.add_argument("--out-dir", required=True, help="new directory for the per-scene WAV files")
    parser.add_argument("--language", choices=sorted(LANGUAGES), required=True)
    parser.add_argument("--reference", default="",
                        help="optional reference WAV whose voice is cloned")
    parser.add_argument("--reference-text", default="", dest="reference_text",
                        help="optional transcript of the reference clip")
    parser.add_argument("--instruct", default="",
                        help="optional description of how the voice should sound")
    parser.add_argument("--inference-steps", type=int, default=10, dest="inference_steps",
                        help="diffusion steps; the port's own default is 10")
    args = parser.parse_args(argv)

    try:
        scenes = _validate_request(args)
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"voxcpm-worker: invalid request: {error}", file=sys.stderr)
        return 2
    if not 2 <= args.inference_steps <= 60:
        print("voxcpm-worker: invalid request: inference steps must be 2-60", file=sys.stderr)
        return 2

    # Heavy imports happen only after validation so this module stays importable (and testable)
    # without the runtime environment installed.
    import numpy as np

    try:
        from mlx_audio.tts.utils import load_model
    except Exception as error:
        print(f"voxcpm-worker: runtime unavailable: {type(error).__name__}: {error}", file=sys.stderr)
        return 1

    out_dir = Path(args.out_dir)
    reference = Path(args.reference).resolve() if args.reference else None
    speaker = _speaker_name(reference)
    style = (args.instruct or "").strip()
    started = time.monotonic()
    print(f"voxcpm-worker: loading {MODEL_ID}"
          + (f", cloning {reference.name}" if reference else ", describing the voice")
          + "...", file=sys.stderr, flush=True)
    try:
        model = load_model(Path(args.model))
    except Exception as error:
        print(f"voxcpm-worker: model load failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    load_seconds = time.monotonic() - started

    out_dir.mkdir(parents=True, exist_ok=False)
    results = []
    generate_started = time.monotonic()
    sample_rate = FALLBACK_SAMPLE_RATE
    for index, scene in enumerate(scenes, 1):
        request = {"ref_audio": str(reference)} if reference else {}
        if reference and args.reference_text:
            request["ref_text"] = args.reference_text
        # The scene's own description wins over the caller's; the batch still costs one model load.
        scene_style = scene.get("instruct") or style
        if scene_style:
            request["instruct"] = scene_style
        request["inference_timesteps"] = args.inference_steps
        try:
            # The port yields one GenerationResult per generated segment; a long line can arrive
            # in several, so they are joined in order into the one clip this scene writes.
            chunks = []
            for result in model.generate(scene["narration"], **request):
                audio = getattr(result, "audio", None)
                if audio is None:
                    continue
                sample_rate = int(getattr(result, "sample_rate", None) or sample_rate)
                chunks.append(np.asarray(audio, dtype=np.float32).reshape(-1))
        except Exception as error:
            print(f"voxcpm-worker: generation failed for {scene['id']!r}: "
                  f"{type(error).__name__}: {error}", file=sys.stderr)
            return 1
        if not chunks:
            print(f"voxcpm-worker: engine produced no audio for {scene['id']!r}", file=sys.stderr)
            return 1
        samples = chunks[0] if len(chunks) == 1 else np.concatenate(chunks)
        peak = float(np.max(np.abs(samples)))
        limited = peak > SAFETY_PEAK
        if limited:
            samples = samples * (SAFETY_PEAK / peak)
        path = out_dir / f"scene-{index:03d}.wav"
        _write_pcm16(path, samples, sample_rate)
        results.append({"id": scene["id"], "path": path.name, "frames": int(samples.shape[0]),
                        "seconds": round(samples.shape[0] / sample_rate, 3), "pieces": len(chunks),
                        "peak_before_limiter": round(peak, 6), "limiter_applied": limited})
        print(f"voxcpm-worker: [{index}/{len(scenes)}] {scene['id']} "
              f"{results[-1]['seconds']}s", file=sys.stderr, flush=True)
    generate_seconds = time.monotonic() - generate_started

    print(json.dumps({
        "engine": ENGINE,
        "model_id": MODEL_ID,
        "model_dir": str(Path(args.model).resolve()),
        "speaker": speaker,
        "reference_wav": str(reference) if reference else None,
        "reference_sha256": hashlib.sha256(reference.read_bytes()).hexdigest() if reference else None,
        "instruct": style or None,
        "scene_instructs": [row.get("instruct") for row in scenes if row.get("instruct")],
        "language": args.language,
        "device": "mlx",
        "sample_rate": sample_rate,
        "inference_steps": args.inference_steps,
        "load_seconds": round(load_seconds, 3),
        "generate_seconds": round(generate_seconds, 3),
        "real_time_factor": round(generate_seconds / max(sum(r["seconds"] for r in results), 1e-6), 3),
        "scenes": results,
    }))
    print(f"voxcpm-worker: wrote {len(results)} scene clips to {out_dir}", file=sys.stderr, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
