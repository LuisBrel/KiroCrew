#!/usr/bin/env python3
"""Draft batch dialogue worker for the local Dia-1.6B (MLX) engine.

Dia (nari-labs) generates a WHOLE EXCHANGE in one pass from a transcript that
carries ``[S1]`` / ``[S2]`` speaker tags, instead of one clip per turn like the
turn-taking podcast path. This worker follows
``learning_media_chatterbox_worker.py`` so it can be adopted as-is: validation
before heavy imports, one PCM WAV per scene, one JSON summary line on stdout,
exit codes 0 success / 2 invalid request / 1 generation failure.

TWO THINGS THE CALLER MUST KNOW
  1. Dia is ENGLISH ONLY (upstream card + this runtime's own gate). A request for
     any other language is refused rather than silently mangled.
  2. The MLX port builds its DAC decoder from the hub id
     ``mlx-community/descript-audio-codec-44khz`` inside ``Model.__init__``, so that
     codec must already be in the local Hugging Face cache: the host runs engine
     children with ``HF_HUB_OFFLINE=1``.

Native output rate is 44.1 kHz (NOT 24 kHz like Chatterbox/Kokoro), so the caller
must read ``sample_rate`` from the summary rather than assume.

Usage:

    <runtime>/bin/python dia_worker_draft.py --model <Dia dir> --scenes <scenes.json> \
        --out-dir <new dir> --language en
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

MODEL_ID = "mlx-community/Dia-1.6B-fp16"
SAMPLE_RATE = 44100  # DiaConfig.model.sample_rate; verified against the local config.json
SAFETY_PEAK = 0.99  # scale-down-only limiter; never amplifies
#: Dia's own card: English generation only. Duplicated so a request can be refused
#: before the heavy imports run.
LANGUAGES = {"en": "English"}
SPEAKER_TAG = re.compile(r"\[(S\d+)\]")
ANY_TAG = re.compile(r"\[[^\]]*\]")


def _validate_request(args) -> list:
    """Validate every input before the heavy imports; returns clean scenes."""
    if args.language not in LANGUAGES:
        raise ValueError("Dia is English only; unsupported language %r (supported: en)"
                         % args.language)
    model_dir = Path(args.model)
    for needed in ("config.json", "model.safetensors"):
        if not (model_dir / needed).is_file():
            raise ValueError(f"model directory has no {needed}: {model_dir}")
    out_dir = Path(args.out_dir)
    if out_dir.exists():
        raise ValueError(f"output directory already exists: {out_dir}")
    reference = getattr(args, "ref_audio", None)
    if reference is not None and not Path(reference).is_file():
        raise ValueError(f"no reference clip to condition on: {reference}")
    if reference is not None and not (args.ref_text or "").strip():
        raise ValueError("--ref-audio needs --ref-text (the clip's own transcript)")
    if not 0.0 < args.temperature <= 5.0:
        raise ValueError("temperature must be in (0, 5]")
    if not 0.0 < args.top_p <= 1.0:
        raise ValueError("top_p must be in (0, 1]")
    if args.max_tokens is not None and args.max_tokens < 1:
        raise ValueError("max_tokens must be >= 1")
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
        # Dia has exactly two speakers; a third tag or a stray bracket would be read
        # ALOUD as text (the model's best-known failure mode), so refuse it here.
        unknown = [tag for tag in SPEAKER_TAG.findall(text)
                   if tag not in ("S1", "S2")]
        if unknown:
            raise ValueError(f"scene {identifier!r} uses unsupported speaker tag "
                             f"[{unknown[0]}]; Dia has only [S1] and [S2]")
        stray = [t for t in ANY_TAG.findall(text) if not SPEAKER_TAG.fullmatch(t)]
        if stray:
            raise ValueError(f"scene {identifier!r} contains a bracket that is not a "
                             f"speaker tag ({stray[0]}); it would be spoken aloud")
        speakers = {tag for tag in SPEAKER_TAG.findall(text)}
        clean.append({"id": identifier, "narration": text,
                      "speakers": sorted(speakers) or [], "dialogue": len(speakers) > 1})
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


@contextlib.contextmanager
def _stdout_kept_for_json():
    """Point the OS-level stdout at stderr while the model runs.

    The MLX Dia port prints its own ``EOS detected at step N for channel 0`` line to
    **stdout**, which would corrupt the single-line JSON summary this worker owes its
    caller (the same reason the Chatterbox worker can print a summary unguarded only
    because that port stays quiet). Progress chatter is exactly where it belongs --
    on stderr -- and stdout carries the summary alone.
    """
    sys.stdout.flush()
    saved = os.dup(1)
    try:
        os.dup2(2, 1)
        yield
    finally:
        sys.stdout.flush()
        os.dup2(saved, 1)
        os.close(saved)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", required=True, help="local Dia-1.6B MLX model directory")
    parser.add_argument("--scenes", required=True, help="JSON file with the dialogue scenes")
    parser.add_argument("--out-dir", required=True, help="new directory for the per-scene WAV files")
    parser.add_argument("--language", choices=sorted(LANGUAGES), required=True)
    parser.add_argument("--temperature", type=float, default=1.3, help="sampling temperature")
    parser.add_argument("--top-p", type=float, default=0.95, dest="top_p")
    parser.add_argument("--max-tokens", type=int, default=None, dest="max_tokens",
                        help="audio tokens per generated segment; default = the checkpoint's own cap")
    parser.add_argument("--ref-audio", default=None, dest="ref_audio",
                        help="optional clip the dialogue is conditioned on (tone/emotion)")
    parser.add_argument("--ref-text", default=None, dest="ref_text",
                        help="the reference clip's transcript; required with --ref-audio")
    parser.add_argument("--seed", type=int, default=None,
                        help="fix the MLX sampling seed so a take can be reproduced")
    args = parser.parse_args(argv)

    try:
        scenes = _validate_request(args)
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"dia-worker: invalid request: {error}", file=sys.stderr)
        return 2

    # Heavy imports happen only after validation so this module stays importable
    # (and testable) without the runtime environment installed.
    import numpy as np

    try:
        import mlx.core as mx
        from mlx_audio.tts.utils import load_model
    except Exception as error:
        print(f"dia-worker: runtime unavailable: {type(error).__name__}: {error}",
              file=sys.stderr)
        return 1

    if args.seed is not None:
        mx.random.seed(args.seed)

    out_dir = Path(args.out_dir)
    started = time.monotonic()
    print(f"dia-worker: loading {MODEL_ID} from {args.model}...", file=sys.stderr, flush=True)
    try:
        with _stdout_kept_for_json():
            model = load_model(Path(args.model))
            native_rate = int(getattr(model, "sample_rate", SAMPLE_RATE))
    except Exception as error:
        print(f"dia-worker: model load failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    load_seconds = time.monotonic() - started

    cap = args.max_tokens
    if cap is None:
        try:
            cap = int(model.config.data.audio_length)
        except Exception:
            cap = None

    results = []
    started = time.monotonic()
    out_dir.mkdir(parents=True)
    for index, scene in enumerate(scenes, 1):
        chunk_started = time.monotonic()
        try:
            chunks, segments, tokens = [], 0, 0
            with _stdout_kept_for_json():
                for result in model.generate(
                    text=scene["narration"], temperature=args.temperature, top_p=args.top_p,
                    max_tokens=args.max_tokens, ref_audio=args.ref_audio, ref_text=args.ref_text,
                ):
                    audio = np.asarray(result.audio, dtype=np.float32).reshape(-1)
                    if audio.size:
                        chunks.append(audio)
                    segments += 1
                    tokens = max(tokens, int(getattr(result, "token_count", 0) or 0))
        except Exception as error:
            print(f"dia-worker: generation failed for {scene['id']!r}: "
                  f"{type(error).__name__}: {error}", file=sys.stderr)
            return 1
        if not chunks:
            print(f"dia-worker: engine produced no audio for {scene['id']!r}", file=sys.stderr)
            return 1
        samples = chunks[0] if len(chunks) == 1 else np.concatenate(chunks)
        peak = float(np.max(np.abs(samples)))
        limited = peak > SAFETY_PEAK
        if limited:
            samples = samples * (SAFETY_PEAK / peak)
        path = out_dir / f"scene-{index:03d}.wav"
        _write_pcm16(path, samples, native_rate)
        truncated = bool(cap and tokens >= cap)
        results.append({"id": scene["id"], "path": path.name, "frames": int(samples.shape[0]),
                        "seconds": round(samples.shape[0] / native_rate, 3),
                        "segments": segments, "audio_tokens": tokens,
                        "truncated": truncated,
                        "speakers": scene["speakers"], "dialogue": scene["dialogue"],
                        "clip_seconds": round(time.monotonic() - chunk_started, 3),
                        "peak_before_limiter": round(peak, 6), "limiter_applied": limited})
        print(f"dia-worker: [{index}/{len(scenes)}] {scene['id']} "
              f"{results[-1]['seconds']}s in {results[-1]['segments']} segment(s)"
              f"{' TRUNCATED' if truncated else ''}", file=sys.stderr, flush=True)
    generate_seconds = time.monotonic() - started

    dialogue_scenes = sum(1 for row in results if row["dialogue"])
    print(json.dumps({
        "engine": "dia-mlx-local",
        "model_id": MODEL_ID,
        "model_dir": str(Path(args.model).resolve()),
        "speaker": "S1+S2 (dialogue)", "dialogue": True,
        "reference_wav": str(Path(args.ref_audio).resolve()) if args.ref_audio else None,
        "reference_sha256": (hashlib.sha256(Path(args.ref_audio).read_bytes()).hexdigest()
                             if args.ref_audio else None),
        "language": args.language,
        "device": "mlx",
        "sample_rate": native_rate,
        "temperature": args.temperature, "top_p": args.top_p,
        "seed": args.seed, "max_tokens": cap,
        "load_seconds": round(load_seconds, 3),
        "generate_seconds": round(generate_seconds, 3),
        "real_time_factor": round(
            generate_seconds / max(sum(r["seconds"] for r in results), 1e-6), 3),
        "scenes_total": len(results), "scenes_with_dialogue": dialogue_scenes,
        "scenes_truncated": sum(1 for r in results if r["truncated"]),
        "scenes": results,
    }))
    print(f"dia-worker: wrote {len(results)} scene clips to {out_dir}", file=sys.stderr, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
