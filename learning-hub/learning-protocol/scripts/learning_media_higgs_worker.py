#!/usr/bin/env python3
"""One-shot batch narration worker for the local Higgs Audio v2 3B (MLX) engine.

Executed by ``learning_media_audio.synthesize(engine="higgs-mlx-local")`` with the
host's pinned MLX runtime interpreter (mlx + mlx-audio). It loads the resident local
Higgs v2 3B checkpoint and its audio codec once, synthesises every scene of one
narration batch, and writes one PCM WAV per scene at 24 kHz plus a one-line JSON
summary on stdout. Progress goes to stderr.

REFERENCE VOICE, NOT A NAMED SPEAKER: like the Chatterbox engine, the MLX Higgs port
clones from a clip rather than offering a speaker list, so the caller passes the
already-resolved ``--reference`` WAV (optionally with its ``--reference-text``
transcript) and every scene is synthesised from that voice.

OFFLINE: the host runs every engine child with ``HF_HUB_OFFLINE=1``, and the *uploaded*
CLI path is not usable that way -- ``HiggsAudioServer`` resolves the codec with
``snapshot_download`` unless an explicit local ``codec_path`` is given. This worker
therefore always passes the local model and codec directories, and refuses to start
when either is missing rather than reaching for the network.

Usage (run from the Learning Protocol repository root with the runtime python):

    <runtime>/bin/python scripts/learning_media_higgs_worker.py \
        --model <Higgs v2 3B MLX directory> --codec <codec directory> \
        --scenes <scenes.json> --out-dir <new directory> \
        --reference <reference.wav> --language en [--temperature 0.7]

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

MODEL_ID = "mlx-community/higgs-audio-v2-3B-mlx-q6"
CODEC_ID = "mlx-community/higgs-audio-v2-tokenizer"
ENGINE = "higgs-mlx-local"
SAMPLE_RATE = 24000
FRAMES_PER_SECOND = 25  # the checkpoint's own frame rate
SAFETY_PEAK = 0.99  # scale-down-only limiter; never amplifies
REFERENCE_SUFFIX = re.compile(r"^(?P<language>[a-z]{2})-(?P<name>[a-z0-9][a-z0-9-]{0,40})$")

#: The checkpoint's own language tag set. German is on the card, so both host languages are here;
#: duplicated so a bad request is refused before the heavy imports run.
LANGUAGES = {"en": "English", "de": "German"}


def _speaker_name(reference: Path) -> str:
    """The readable voice name a reference file carries, e.g. ``en-house-female`` -> house-female."""
    match = REFERENCE_SUFFIX.match(reference.stem)
    return match["name"] if match else reference.stem


def _frame_cap(text: str) -> int:
    """A generous hard cap for one scene, in frames, so a long line can never truncate silently.

    Higgs stops at ``max_new_frames`` and reports it; the sampler runs at 25 frames per second, so
    the cap is an estimate of the spoken seconds (a teaching pace, ~13 characters per second) plus
    two and a half seconds of headroom, never below 12 s and never above 96 s.
    """
    seconds = len(text) / 13.0 + 2.5
    return max(300, min(int(round(seconds * FRAMES_PER_SECOND)), 96 * FRAMES_PER_SECOND))


def _validate_request(args) -> list:
    """Validate every input before the heavy imports; returns clean scenes."""
    if args.language not in LANGUAGES:
        raise ValueError("unsupported language %r; supported: %s"
                         % (args.language, ", ".join(sorted(LANGUAGES))))
    model_dir = Path(args.model)
    if not (model_dir / "config.json").is_file():
        raise ValueError(f"model directory has no config.json: {model_dir}")
    codec_dir = Path(args.codec)
    if not (codec_dir / "audio_tokenizer" / "config.json").is_file():
        raise ValueError(
            f"codec directory has no audio_tokenizer/config.json: {codec_dir} "
            "(the codec is a separate download from the model)"
        )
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
        clean.append({"id": identifier, "narration": text.strip()})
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
    parser.add_argument("--model", required=True, help="local Higgs v2 3B MLX model directory")
    parser.add_argument("--codec", required=True,
                        help="local Higgs audio codec directory (holds audio_tokenizer/)")
    parser.add_argument("--scenes", required=True, help="JSON file with the narration scenes")
    parser.add_argument("--out-dir", required=True, help="new directory for the per-scene WAV files")
    parser.add_argument("--reference", required=True,
                        help="reference WAV whose voice every scene is synthesised with")
    parser.add_argument("--reference-text", default="", dest="reference_text",
                        help="optional transcript of the reference clip (improves alignment)")
    parser.add_argument("--language", choices=sorted(LANGUAGES), required=True)
    parser.add_argument("--temperature", type=float, default=0.7,
                        help="sampling temperature; the port's own default is 0.7")
    args = parser.parse_args(argv)

    try:
        scenes = _validate_request(args)
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"higgs-worker: invalid request: {error}", file=sys.stderr)
        return 2
    if not 0.1 <= args.temperature <= 2.0:
        print("higgs-worker: invalid request: temperature must be 0.1-2.0", file=sys.stderr)
        return 2

    # Heavy imports happen only after validation so this module stays importable (and testable)
    # without the runtime environment installed.
    import numpy as np

    try:
        from mlx_audio.tts.models.higgs_audio import HiggsAudioServer
    except Exception as error:
        print(f"higgs-worker: runtime unavailable: {type(error).__name__}: {error}", file=sys.stderr)
        return 1

    reference = Path(args.reference).resolve()
    out_dir = Path(args.out_dir)
    speaker = _speaker_name(reference)
    started = time.monotonic()
    print(f"higgs-worker: loading {MODEL_ID} with the local codec, cloning {reference.name}...",
          file=sys.stderr, flush=True)
    try:
        server = HiggsAudioServer.from_pretrained(str(Path(args.model).resolve()),
                                                  codec_path=str(Path(args.codec).resolve()),
                                                  tokenizer_path=str(Path(args.model).resolve()))
        # The reference is encoded once and reused by every later generate() call.
        server.prepare_reference(str(reference), args.reference_text or "")
    except Exception as error:
        print(f"higgs-worker: model load failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    load_seconds = time.monotonic() - started

    out_dir.mkdir(parents=True, exist_ok=False)
    results = []
    generate_started = time.monotonic()
    for index, scene in enumerate(scenes, 1):
        cap = _frame_cap(scene["narration"])
        try:
            generated = server.generate(scene["narration"], max_new_frames=cap,
                                        temperature=args.temperature)
        except Exception as error:
            print(f"higgs-worker: generation failed for {scene['id']!r}: "
                  f"{type(error).__name__}: {error}", file=sys.stderr)
            return 1
        samples = np.asarray(generated.pcm, dtype=np.float32).reshape(-1)
        if samples.size == 0:
            print(f"higgs-worker: engine produced no audio for {scene['id']!r}", file=sys.stderr)
            return 1
        peak = float(np.max(np.abs(samples)))
        limited = peak > SAFETY_PEAK
        if limited:
            samples = samples * (SAFETY_PEAK / peak)
        path = out_dir / f"scene-{index:03d}.wav"
        _write_pcm16(path, samples, SAMPLE_RATE)
        stop_reason = str(getattr(generated, "stop_reason", "") or "")
        results.append({"id": scene["id"], "path": path.name, "frames": int(samples.shape[0]),
                        "seconds": round(samples.shape[0] / SAMPLE_RATE, 3),
                        "frame_cap": cap, "stop_reason": stop_reason,
                        "truncated": stop_reason.startswith("max-frames"),
                        "peak_before_limiter": round(peak, 6), "limiter_applied": limited})
        print(f"higgs-worker: [{index}/{len(scenes)}] {scene['id']} "
              f"{results[-1]['seconds']}s ({stop_reason or 'stop'})", file=sys.stderr, flush=True)
    generate_seconds = time.monotonic() - generate_started

    print(json.dumps({
        "engine": ENGINE,
        "model_id": MODEL_ID,
        "model_dir": str(Path(args.model).resolve()),
        "codec_id": CODEC_ID,
        "codec_dir": str(Path(args.codec).resolve()),
        "speaker": speaker,
        "reference_wav": str(reference),
        "reference_sha256": hashlib.sha256(reference.read_bytes()).hexdigest(),
        "language": args.language,
        "device": "mlx",
        "sample_rate": SAMPLE_RATE,
        "temperature": args.temperature,
        "load_seconds": round(load_seconds, 3),
        "generate_seconds": round(generate_seconds, 3),
        "real_time_factor": round(generate_seconds / max(sum(r["seconds"] for r in results), 1e-6), 3),
        "scenes": results,
    }))
    print(f"higgs-worker: wrote {len(results)} scene clips to {out_dir}", file=sys.stderr, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
