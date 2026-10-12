#!/usr/bin/env python3
"""One-shot local speech-to-text worker: what the audio actually says, with word times.

Run by Learning Hub's captions module with the ASR runtime interpreter (``captions.python``: a venv
holding mlx-audio, the same package family the narration engines use). It validates the request
before any heavy import, transcribes one local audio file **offline**, and prints one JSON record on
stdout plus progress on stderr.

Two jobs, one pass:

* ``words`` -- per-word start/end from the recogniser, which is what turns scene-level subtitles into
  word-timed ones;
* ``text`` -- the transcript, which is what lets the app say whether the audio says what the script
  says (the comparison itself happens in the app, not here, so it can be tested without a model).

An optional ``--aligner`` runs a forced aligner over the *script* text instead, which gives word times
for the words we meant rather than the words the recogniser heard; it is used only when the caller
passes a model directory, and the record says which of the two produced the timings.

Nothing is downloaded: HF_HUB_OFFLINE and TRANSFORMERS_OFFLINE are forced on before any Hugging Face
import, and only local directories are accepted.

Usage:
    <runtime>/bin/python -B captions_worker.py --audio <file.wav|m4a> --script <script.json> \\
        --out <captions.json> --language en --model <whisper dir> [--aligner <aligner dir>]

``--script`` is ``[{"id": "scene-1", "text": "..."}]``: the words we asked for, in order.

Exit codes: 0 success; 2 invalid request; 1 runtime or transcription failure.
"""
from __future__ import annotations

import os

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

ENGINE = "whisper-mlx-stt"
ALIGNER_ENGINE = "qwen3-forced-aligner"
MAX_SCRIPT_CHARS = 60_000


def _validate_request(args) -> list:
    """Validate every input before the heavy imports; returns the clean script rows."""
    if args.language not in ("en", "de"):
        raise ValueError(f"unsupported language {args.language!r}; supported: en, de")
    audio = Path(args.audio)
    if not audio.is_file():
        raise ValueError(f"no audio file to transcribe: {audio}")
    model = Path(args.model)
    if not model.is_dir():
        raise ValueError(f"model directory not found: {model}")
    if args.aligner and not Path(args.aligner).is_dir():
        raise ValueError(f"aligner directory not found: {args.aligner}")
    out = Path(args.out)
    if out.exists():
        raise ValueError(f"output file already exists: {out}")
    rows = json.loads(Path(args.script).read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("script file must contain a list of scenes")
    clean, total = [], 0
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"]:
            raise ValueError("each scene needs an id")
        text = row.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"scene {row['id']!r} has no text")
        total += len(text)
        clean.append({"id": row["id"], "text": text.strip()})
    if total > MAX_SCRIPT_CHARS:
        raise ValueError(f"script exceeds {MAX_SCRIPT_CHARS} characters")
    return clean


def _words(segments) -> list:
    """Every ``{word, start, end}`` the model reported, in order, with the punctuation kept.

    Two shapes arrive here and both are read, because a shape that is silently dropped makes an
    optional pass look like it ran: the recogniser nests words inside its segments
    (``segment["words"]``), while the forced aligner returns a FLAT list of ``{text, start, end}``
    items -- one per word. Anything else is ignored rather than guessed at.
    """
    found = []
    for segment in segments or []:
        if not isinstance(segment, dict):
            continue
        nested = segment.get("words")
        if not isinstance(nested, list):
            # The flat aligner shape: the segment IS the word.
            nested = [segment] if segment.get("text") is not None else []
        for word in nested:
            if not isinstance(word, dict):
                continue
            text = str(word.get("word") or word.get("text") or "").strip()
            start, end = word.get("start"), word.get("end")
            if not text or start is None or end is None:
                continue
            found.append({"word": text, "start": round(float(start), 3), "end": round(float(end), 3)})
    return found


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--audio", required=True, help="audio file to transcribe (any ffmpeg-readable file)")
    parser.add_argument("--script", required=True, help="JSON list of {id, text} the audio was meant to say")
    parser.add_argument("--out", required=True, help="new JSON file to write the transcript and word times to")
    parser.add_argument("--language", choices=("en", "de"), required=True)
    parser.add_argument("--model", required=True, help="local ASR model directory")
    parser.add_argument("--aligner", default="", help="optional local forced-aligner directory")
    args = parser.parse_args(argv)

    try:
        script = _validate_request(args)
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"captions-worker: invalid request: {error}", file=sys.stderr)
        return 2

    # Heavy imports happen only after validation so this module stays importable (and testable)
    # without the runtime environment installed.
    try:
        from mlx_audio.stt.utils import load_model
    except Exception as error:
        print(f"captions-worker: runtime unavailable: {type(error).__name__}: {error}", file=sys.stderr)
        return 1

    started = time.monotonic()
    print(f"captions-worker: loading {Path(args.model).name}...", file=sys.stderr, flush=True)
    try:
        model = load_model(Path(args.model))
    except Exception as error:
        print(f"captions-worker: model load failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    load_seconds = time.monotonic() - started

    started = time.monotonic()
    try:
        result = model.generate(str(args.audio), language=args.language, word_timestamps=True)
    except TypeError:
        # Some loaders take no word_timestamps keyword; the transcript is still worth having.
        result = model.generate(str(args.audio), language=args.language)
    except Exception as error:
        print(f"captions-worker: transcription failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    transcribe_seconds = time.monotonic() - started

    segments = list(getattr(result, "segments", None) or [])
    text = str(getattr(result, "text", "") or "").strip()
    source = ENGINE
    if args.aligner:
        # A forced aligner times the words we MEANT rather than the words heard. It is optional
        # because it is a second model load, and it is honest about which one produced the times.
        try:
            aligner = load_model(Path(args.aligner))
            aligned = aligner.generate(str(args.audio), text=" ".join(row["text"] for row in script),
                                       language=args.language)
            aligned_segments = list(getattr(aligned, "segments", None) or [])
            if _words(aligned_segments):
                segments, source = aligned_segments, ALIGNER_ENGINE
        except Exception as error:  # the transcript stands even when the aligner cannot run
            print(f"captions-worker: aligner failed, keeping the recogniser's times: "
                  f"{type(error).__name__}: {error}", file=sys.stderr)

    words = _words(segments)
    record = {
        "engine": source,
        "model_id": Path(args.model).name,
        "model_dir": str(Path(args.model).resolve()),
        "aligner_dir": str(Path(args.aligner).resolve()) if args.aligner else None,
        "language": args.language,
        "audio": str(Path(args.audio).resolve()),
        "audio_sha256": hashlib.sha256(Path(args.audio).read_bytes()).hexdigest(),
        "text": text,
        "words": words,
        "segments": [{"start": round(float(s.get("start") or 0), 3), "end": round(float(s.get("end") or 0), 3),
                      "text": str(s.get("text") or "").strip()}
                     for s in segments if isinstance(s, dict)],
        "script": script,
        "load_seconds": round(load_seconds, 3),
        "transcribe_seconds": round(transcribe_seconds, 3),
        "word_times": bool(words),
    }
    Path(args.out).write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: record[key] for key in ("engine", "model_id", "language", "word_times",
                                                   "load_seconds", "transcribe_seconds")}))
    print(f"captions-worker: {len(words)} words, wrote {args.out}", file=sys.stderr, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
