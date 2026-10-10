#!/usr/bin/env python3
"""Transcribe course media into deterministic sidecar text files.

The built-in engine uses the local `whisper` CLI when available. Any other transcription
engine can be supplied with --command-template or UNIVERSITY_TRANSCRIBE_COMMAND. The
template is tokenized without a shell and must write to {output}.
"""

from __future__ import annotations

import argparse
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.gen_utils import get_course_path, list_available_courses

MEDIA_EXTS = {".mp4", ".mov", ".m4v", ".mkv", ".mp3", ".m4a", ".wav"}
IGNORED_DIRS = {
    ".git", ".study_cache", "__pycache__", "study_outputs", "study_pack", "generated", "output"
}


def sidecar_path(media: Path) -> Path:
    """Return the canonical transcript path while retaining the media suffix."""
    return media.with_name(media.name + ".transcript.txt")


def transcript_candidates(media: Path) -> list[Path]:
    return [
        sidecar_path(media),
        media.with_suffix(".transcript.txt"),
        media.with_suffix(".txt"),
    ]


def existing_transcript(media: Path) -> Path | None:
    for candidate in transcript_candidates(media):
        if candidate.is_file() and candidate.stat().st_size:
            return candidate
    return None


def discover_media(course_dir: Path) -> list[Path]:
    result = []
    for path in sorted(course_dir.rglob("*")):
        if path.is_symlink() or not path.is_file() or path.suffix.lower() not in MEDIA_EXTS:
            continue
        rel = path.relative_to(course_dir)
        if any(part.startswith(".") or part in IGNORED_DIRS for part in rel.parts[:-1]):
            continue
        result.append(path)
    return result


def _template_command(template: str, media: Path, output: Path, *, model: str,
                      language: str) -> list[str]:
    if "{output}" not in template:
        raise RuntimeError(
            "Transcription command template must contain the {output} placeholder so the "
            f"harness knows where the transcript is written; got: {template!r}"
        )
    if "{input}" not in template:
        raise RuntimeError(
            "Transcription command template must contain the {input} placeholder for the "
            f"media file; got: {template!r}"
        )
    values = {
        "input": str(media),
        "output": str(output),
        "model": model,
        "language": language,
    }
    return [token.format(**values) for token in shlex.split(template)]


def _run_whisper(media: Path, output: Path, *, model: str, language: str) -> None:
    whisper = shutil.which("whisper")
    if not whisper:
        raise RuntimeError(
            "No transcription engine found. Install the whisper CLI or set "
            "UNIVERSITY_TRANSCRIBE_COMMAND/--command-template."
        )
    with tempfile.TemporaryDirectory(prefix="university-whisper-") as raw:
        out_dir = Path(raw)
        command = [
            whisper,
            str(media),
            "--model", model,
            "--output_format", "txt",
            "--output_dir", str(out_dir),
        ]
        if language and language.lower() != "auto":
            command += ["--language", language]
        subprocess.run(command, check=True)
        generated = out_dir / f"{media.stem}.txt"
        if not generated.is_file():
            matches = list(out_dir.glob("*.txt"))
            if len(matches) != 1:
                raise RuntimeError("Whisper completed but did not produce one transcript")
            generated = matches[0]
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(generated, output)


def transcribe(media: Path, output: Path, *, template: str | None, model: str,
               language: str) -> None:
    if template:
        output.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            _template_command(template, media, output, model=model, language=language),
            check=True,
        )
    else:
        _run_whisper(media, output, model=model, language=language)
    if not output.is_file() or not output.stat().st_size:
        raise RuntimeError(f"Transcription command did not create a non-empty {output}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course_slug", nargs="?")
    parser.add_argument("--input-dir", type=Path,
                        help="Explicit course folder; transcripts are written beside source media.")
    parser.add_argument("--list", action="store_true", help="List courses")
    parser.add_argument("--pending", action="store_true", help="Only list media status")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--model", default="medium")
    parser.add_argument("--language", default="auto")
    parser.add_argument(
        "--command-template",
        default=os.environ.get("UNIVERSITY_TRANSCRIBE_COMMAND"),
        help="Command tokens containing {input} and {output}; optional {model}/{language}",
    )
    args = parser.parse_args()
    if args.list:
        print("\n".join(list_available_courses()))
        return 0
    if not args.course_slug and not args.input_dir:
        parser.error("provide course_slug or --input-dir unless --list is used")

    course_dir = (args.input_dir if args.input_dir else Path(get_course_path(args.course_slug)))
    course_dir = course_dir.expanduser().resolve()
    if not course_dir.is_dir():
        raise SystemExit(f"Course folder not found: {course_dir}")
    media_files = discover_media(course_dir)
    if not media_files:
        print("No supported media files found.")
        return 0

    pending = []
    for media in media_files:
        found = existing_transcript(media)
        status = f"transcribed: {found.relative_to(course_dir)}" if found else "pending"
        print(f"{media.relative_to(course_dir)} - {status}")
        if not found or args.overwrite:
            pending.append(media)
    if args.pending or not pending:
        return 0

    failures = []
    for media in pending:
        output = sidecar_path(media)
        try:
            print(f"Transcribing {media.relative_to(course_dir)}")
            transcribe(
                media,
                output,
                template=args.command_template,
                model=args.model,
                language=args.language,
            )
            print(f"Created {output.relative_to(course_dir)}")
        except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
            failures.append(f"{media.relative_to(course_dir)}: {exc}")
    if failures:
        print("Transcription failures:", file=sys.stderr)
        for failure in failures:
            print(f"- {failure}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
