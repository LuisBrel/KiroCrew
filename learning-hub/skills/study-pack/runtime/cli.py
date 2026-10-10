#!/usr/bin/env python3
"""University Course Toolkit CLI.

Examples (use `py` if `python3`/`python` is unavailable on your machine):
  py cli.py intake --input-dir "/path/to/course"
  py cli.py validate --input-dir "/path/to/course"
  py cli.py build --input-dir "/path/to/course"
  py cli.py build --input-dir "/path/to/course" --format html
  py cli.py render --input-dir "/path/to/course/study_pack" --scan-only
  py cli.py list
  py cli.py bootstrap german_a1 --name "German A1" --language de
  py cli.py transcribe artificial_intelligence --pending
  py cli.py intake artificial_intelligence
  py cli.py validate artificial_intelligence --content /path/study_package.json
  py cli.py build artificial_intelligence study_guide workbook revision assessment
  py cli.py render artificial_intelligence
  py cli.py render artificial_intelligence --scan-only
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.gen_utils import (
    get_course_path,
    get_output_dir,
    list_available_courses,
)

PYTHON = sys.executable


def _run(script: str, *args: str) -> int:
    command = [PYTHON, str(ROOT / "tools" / script), *map(str, args)]
    # Force UTF-8 in the child so tools that print non-ASCII (accented course names
    # and math glyphs) do not crash on a Windows cp1252 console.
    env = dict(os.environ)
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    return subprocess.run(command, cwd=ROOT, env=env).returncode


def _course_dir(args) -> Path | None:
    if getattr(args, "input_dir", None):
        return args.input_dir.expanduser().resolve()
    slug = getattr(args, "course_slug", None)
    if slug:
        return Path(get_course_path(slug)).resolve()
    return None


def _resolved_path(value: Path | None) -> Path | None:
    return value.expanduser().resolve() if value is not None else None


def _pack_root(args, course_dir: Path) -> Path:
    if getattr(args, "output_dir", None):
        return args.output_dir.expanduser().resolve()
    if getattr(args, "input_dir", None):
        return course_dir / "study_pack"
    return Path(get_output_dir(args.course_slug)).resolve()


def run_command(args) -> int:
    if args.command == "list":
        for slug in list_available_courses():
            print(slug)
        return 0
    if args.command == "bootstrap":
        # Create a starter COURSE_PROJECT.md with an inferred course_type from a subject.
        call = [args.course_slug] if args.course_slug else []
        if args.input_dir:
            call += ["--input-dir", str(args.input_dir.expanduser().resolve())]
        if args.name:
            call += ["--name", args.name]
        if args.code:
            call += ["--code", args.code]
        if args.type:
            call += ["--type", args.type]
        if args.language:
            call += ["--language", args.language]
        if args.force:
            call.append("--force")
        return _run("bootstrap_course.py", *call)
    slug = getattr(args, "course_slug", None)
    course_dir = _course_dir(args)
    if args.command == "build" and args.input_dir and slug:
        # argparse assigns the first positional token to course_slug because the
        # compatibility slug is optional. In path mode that token is a requested
        # document type, so reclassify it before forwarding to build_docs.py.
        args.doc_types = [slug, *args.doc_types]
        slug = None
    if args.command == "render" and args.input_dir and slug:
        # The same ambiguity applies to the first positional DOCX filename.
        args.docx_files = [Path(slug), *args.docx_files]
        slug = None
    if args.command in {"intake", "transcribe", "validate", "build", "render"}:
        if course_dir is None or not course_dir.is_dir():
            print(f"Course folder not found: {course_dir}", file=sys.stderr)
            return 2
    if args.command == "intake":
        call = [slug] if slug else []
        if args.input_dir:
            call += ["--input-dir", str(course_dir)]
            call += ["--output-dir", str(_pack_root(args, course_dir) / "assets" / "intake")]
        elif args.output_dir:
            call += ["--output-dir", str(_pack_root(args, course_dir) / "assets" / "intake")]
        return _run("course_intake.py", *call)
    if args.command == "transcribe":
        call = [slug] if slug else []
        if args.input_dir:
            call += ["--input-dir", str(course_dir)]
        if args.pending:
            call.append("--pending")
        if args.overwrite:
            call.append("--overwrite")
        if args.model:
            call += ["--model", args.model]
        if args.language:
            call += ["--language", args.language]
        if args.command_template:
            call += ["--command-template", args.command_template]
        return _run("transcribe_media.py", *call)
    if args.command == "validate":
        pack_root = _pack_root(args, course_dir)
        assets = pack_root / "assets"
        content = _resolved_path(args.content) or next(
            (candidate for candidate in (
                assets / "study_package.json",
                course_dir / "study_package.json",
            ) if candidate.is_file()),
            assets / "study_package.json",
        )
        manifest = _resolved_path(args.manifest) or assets / "intake" / "manifest.json"
        call = [str(content)]
        if slug:
            call += ["--course-slug", slug]
        call += ["--course-dir", str(course_dir), "--output-dir", str(pack_root),
                 "--report", str(assets / "validation_report.json")]
        if manifest.is_file():
            call += ["--manifest", str(manifest)]
        return _run("validate_study_package.py", *call)
    if args.command == "build":
        # Forward doc-types verbatim (including an EMPTY list). build_docs.py treats an
        # empty list as "one unified Study Guide" AND uses that same emptiness to auto-skip an
        # empty Worked_Examples.docx for conceptual courses. Substituting an explicit
        # 4-name list here would defeat that content-based auto-skip.
        pack_root = _pack_root(args, course_dir)
        call = ([slug] if slug else []) + list(args.doc_types)
        if args.input_dir:
            call += ["--input-dir", str(course_dir)]
        if args.content:
            call += ["--content", str(_resolved_path(args.content))]
        if args.manifest:
            call += ["--manifest", str(_resolved_path(args.manifest))]
        if args.overwrite:
            call.append("--overwrite")
        if getattr(args, "format", None):
            call += ["--format", args.format]
        call += ["--output-dir", str(pack_root)]
        return _run("build_docs.py", *call)
    if args.command == "render":
        render_input = (args.input_dir.expanduser().resolve()
                        if args.input_dir else Path(get_output_dir(slug)).resolve())
        render_output = (args.output_dir.expanduser().resolve()
                         if args.output_dir else render_input / "assets" / "render")
        call = ([slug] if slug else []) + [str(_resolved_path(path)) for path in args.docx_files]
        call += ["--input-dir", str(render_input), "--output-dir", str(render_output)]
        if args.dpi:
            call += ["--dpi", str(args.dpi)]
        if getattr(args, "scan_only", False):
            call.append("--scan-only")
        return _run("render_docs.py", *call)
    return 2


def interactive() -> int:
    courses = list_available_courses()
    if not courses:
        print(f"No course folders found in {ROOT / 'input'}")
        return 1
    print("\nUNIVERSITY COURSE TOOLKIT\n")
    for idx, slug in enumerate(courses, start=1):
        print(f"  {idx}. {slug.replace('_', ' ').title()}")
    raw = input("\nChoose a course number (or q): ").strip().lower()
    if raw == "q":
        return 0
    try:
        slug = courses[int(raw) - 1]
    except (ValueError, IndexError):
        print("Invalid course selection.")
        return 2
    print(
        "\n  1. Show/transcribe pending media\n"
        "  2. Prepare complete source intake\n"
        "  3. Validate study_package.json\n"
        "  4. Generate all DOCX documents\n"
        "  5. Render DOCX pages for visual QA\n"
    )
    action = input("Choose an action: ").strip()
    namespace = argparse.Namespace(
        course_slug=slug,
        output_dir=None,
        content=None,
        manifest=None,
        overwrite=False,
        doc_types=[],
        docx_files=[],
        input_dir=None,
        dpi=150,
        pending=False,
        model="medium",
        language="auto",
        command_template=None,
        scan_only=False,
    )
    namespace.command = {
        "1": "transcribe", "2": "intake", "3": "validate", "4": "build",
        "5": "render",
    }.get(action)
    if not namespace.command:
        print("Invalid action.")
        return 2
    return run_command(namespace)


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    sub = root.add_subparsers(dest="command")
    sub.add_parser("list")
    intake = sub.add_parser("intake")
    intake.add_argument("course_slug", nargs="?")
    intake.add_argument("--input-dir", type=Path)
    intake.add_argument("--output-dir", type=Path)
    transcribe = sub.add_parser("transcribe")
    transcribe.add_argument("course_slug", nargs="?")
    transcribe.add_argument("--input-dir", type=Path)
    transcribe.add_argument("--pending", action="store_true")
    transcribe.add_argument("--overwrite", action="store_true")
    transcribe.add_argument("--model", default="medium")
    transcribe.add_argument("--language", default="auto")
    transcribe.add_argument("--command-template")
    validate = sub.add_parser("validate")
    validate.add_argument("course_slug", nargs="?")
    validate.add_argument("--input-dir", type=Path)
    validate.add_argument("--output-dir", type=Path)
    validate.add_argument("--content", type=Path)
    validate.add_argument("--manifest", type=Path)
    build = sub.add_parser("build")
    build.add_argument("course_slug", nargs="?")
    build.add_argument("--input-dir", type=Path)
    build.add_argument("doc_types", nargs="*",
                       choices=["study_guide", "workbook", "revision", "assessment"])
    build.add_argument("--content", type=Path)
    build.add_argument("--manifest", type=Path)
    build.add_argument("--output-dir", type=Path)
    build.add_argument("--overwrite", action="store_true",
                       help="Replace an existing generated run in --output-dir")
    build.add_argument("--format", choices=["docx", "html"], default=None,
                       help="docx (default here): Study_Guide.docx; html: one offline Study_Guide.html, coverage-gated")
    render = sub.add_parser("render")
    render.add_argument("course_slug", nargs="?")
    render.add_argument("docx_files", nargs="*", type=Path)
    render.add_argument("--input-dir", type=Path)
    render.add_argument("--output-dir", type=Path)
    render.add_argument("--dpi", type=int, default=150)
    render.add_argument("--scan-only", action="store_true",
                        help="OOXML QA scan without LibreOffice (pseudo-LaTeX / path leaks).")
    bootstrap = sub.add_parser("bootstrap",
                               help="Create a starter COURSE_PROJECT.md; infers course_type from the subject")
    bootstrap.add_argument("course_slug", nargs="?")
    bootstrap.add_argument("--input-dir", type=Path)
    bootstrap.add_argument("--name")
    bootstrap.add_argument("--code", default="")
    bootstrap.add_argument("--type", choices=["auto", "conceptual", "procedural", "hybrid", "language"],
                           default="auto")
    bootstrap.add_argument("--language", default="de")
    bootstrap.add_argument("--force", action="store_true")
    return root


def main() -> int:
    args = parser().parse_args()
    return interactive() if args.command is None else run_command(args)


if __name__ == "__main__":
    raise SystemExit(main())
