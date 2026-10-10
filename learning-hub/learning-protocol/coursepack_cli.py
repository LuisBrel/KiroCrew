#!/usr/bin/env python3
"""University Course Toolkit CLI.

Examples (use `py` if `python3`/`python` is unavailable on your machine):
  python aion.py course list
  python aion.py course bootstrap german_a1 --name "German A1" --language de
  python aion.py course transcribe artificial_intelligence --pending
  python aion.py course intake artificial_intelligence
  python aion.py course validate artificial_intelligence --content /path/study_package.json
  python aion.py course build math_analysis                      # offline Study_Guide.html (default)
  python aion.py course build math_analysis --publish            # ... and publish it to the app
  python aion.py course build math_analysis --format docx        # Word export
  python aion.py course build artificial_intelligence study_guide workbook revision assessment
  python aion.py course render artificial_intelligence
  python aion.py course render artificial_intelligence --scan-only
  python aion.py course roadmap artificial_intelligence
  python aion.py course vocab-ledger german_a1 german_a2 german_b1 german_b2
  python aion.py course factory my_new_course                    # any sources -> gated guide (see docs)
  python aion.py course gates my_new_course                      # quality gates on a built course
  python aion.py course quality my_new_course                    # scorecard: gates + rubric, named fixes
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

from tools.gen_utils import get_assets_dir, get_course_path, get_output_dir, list_available_courses

PYTHON = sys.executable


def _run(script: str, *args: str) -> int:
    command = [PYTHON, str(ROOT / "tools" / script), *map(str, args)]
    # Force UTF-8 in the child so tools that print non-ASCII (emoji roadmap banners,
    # accented course names, math glyphs) do not crash on a Windows cp1252 console.
    env = dict(os.environ)
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    return subprocess.run(command, cwd=ROOT, env=env).returncode


def build_format(args) -> str:
    """`course build` output: html unless `--format docx` is given or DOCX doc types are named."""
    fmt = getattr(args, "format", None)
    if fmt == "html" and args.doc_types:
        raise SystemExit("Doc types name DOCX documents; use --format docx, or drop them for the HTML guide.")
    return fmt or ("docx" if args.doc_types else "html")


def run_command(args) -> int:
    if args.command == "list":
        for slug in list_available_courses():
            print(slug)
        return 0
    if args.command == "vocab-ledger":
        # Cross-level vocabulary audit over several slugs in CEFR order.
        call = list(args.slugs)
        if args.seen_out:
            call += ["--seen-out", str(args.seen_out)]
        if args.report:
            call += ["--report", str(args.report)]
        return _run("vocab_ledger.py", *call)
    if args.command == "bootstrap":
        # Create a starter COURSE_PROJECT.md with an inferred course_type from a subject.
        call = [args.course_slug]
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
        if getattr(args, "institution", None):
            call += ["--institution", args.institution]
        if getattr(args, "assessment_type", None):
            call += ["--assessment-type", args.assessment_type]
        return _run("bootstrap_course.py", *call)
    slug = args.course_slug
    if not Path(get_course_path(slug)).is_dir():
        print(f"Course not found: {slug}", file=sys.stderr)
        return 2
    if args.command in ("factory", "gates", "quality"):
        # Course factory: any sources -> contract (model step) -> gated HTML guide + quality gates;
        # quality = the scorecard (the six gates plus the rubric, with a named fix for each miss).
        call = [args.command, slug]
        for flag, value in (("--content", args.content), ("--output-dir", args.output_dir)):
            if value:
                call += [flag, str(value)]
        if args.command == "quality" and args.no_run:
            call.append("--no-run")
        if args.command == "factory":
            call += ["--from-stage", args.from_stage, "--to-stage", args.to_stage]
            if args.publish:
                call.append("--publish")
            if args.data_root:
                call += ["--data-root", str(args.data_root)]
        return _run("course_factory/pipeline.py", *call)
    if args.command == "intake":
        call = [slug]
        if args.output_dir:
            call += ["--output-dir", str(args.output_dir)]
        return _run("course_intake.py", *call)
    if args.command == "transcribe":
        call = [slug]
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
        content = args.content or Path(get_course_path(slug)) / "study_package.json"
        assets = Path(get_assets_dir(slug))
        research_manifest = Path(get_course_path(slug)) / "research_sources.json"
        if research_manifest.is_file():
            code = _run(
                "validate_research_sources.py",
                str(research_manifest),
                "--report",
                str(assets / "research_source_validation.json"),
            )
            if code != 0:
                return code
        manifest = args.manifest or assets / "intake" / "manifest.json"
        call = [str(content), "--course-slug", slug, "--report", str(assets / "validation_report.json")]
        if manifest.is_file():
            call += ["--manifest", str(manifest)]
        return _run("validate_study_package.py", *call)
    if args.command == "build":
        # HTML is the default learner guide (ruling): one offline Study_Guide.html gated by the
        # atom-ID coverage check. DOCX stays as an export: `--format docx`, or name DOCX doc types.
        fmt = build_format(args)
        if fmt == "html":
            call = [slug, "--format", "html"]
            if args.publish:
                call.append("--publish")
            if args.data_root:
                call += ["--data-root", str(args.data_root)]
        else:
            if args.publish or args.data_root:
                print("--publish and --data-root apply to --format html only", file=sys.stderr)
                return 2
            # Forward doc-types verbatim (including an EMPTY list). build_docs.py treats an
            # empty list as "default 4 docs" AND uses that same emptiness to auto-skip an
            # empty Worked_Examples.docx for conceptual courses. Substituting an explicit
            # 4-name list here would defeat that content-based auto-skip.
            call = [slug, *args.doc_types, "--format", "docx"]
        if args.content:
            call += ["--content", str(args.content)]
        if args.manifest:
            call += ["--manifest", str(args.manifest)]
        if args.output_dir:
            call += ["--output-dir", str(args.output_dir)]
        return _run("build_docs.py", *call)
    if args.command == "render":
        call = [slug, *map(str, args.docx_files)]
        if args.input_dir:
            call += ["--input-dir", str(args.input_dir)]
        if args.output_dir:
            call += ["--output-dir", str(args.output_dir)]
        if args.dpi:
            call += ["--dpi", str(args.dpi)]
        if getattr(args, "scan_only", False):
            call.append("--scan-only")
        return _run("render_docs.py", *call)
    if args.command == "roadmap":
        return _run("roadmap_creator.py", slug)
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
        "  4. Build the study guide (offline HTML)\n"
        "  5. Render DOCX pages for visual QA\n"
        "  6. Generate roadmap\n"
    )
    action = input("Choose an action: ").strip()
    namespace = argparse.Namespace(
        course_slug=slug,
        output_dir=None,
        content=None,
        manifest=None,
        doc_types=[],
        format=None,
        publish=False,
        data_root=None,
        docx_files=[],
        input_dir=None,
        dpi=150,
        pending=False,
        overwrite=False,
        model="medium",
        language="auto",
        command_template=None,
        scan_only=False,
    )
    namespace.command = {
        "1": "transcribe", "2": "intake", "3": "validate", "4": "build",
        "5": "render", "6": "roadmap",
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
    intake.add_argument("course_slug")
    intake.add_argument("--output-dir", type=Path)
    transcribe = sub.add_parser("transcribe")
    transcribe.add_argument("course_slug")
    transcribe.add_argument("--pending", action="store_true")
    transcribe.add_argument("--overwrite", action="store_true")
    transcribe.add_argument("--model", default="medium")
    transcribe.add_argument("--language", default="auto")
    transcribe.add_argument("--command-template")
    validate = sub.add_parser("validate")
    validate.add_argument("course_slug")
    validate.add_argument("--content", type=Path)
    validate.add_argument("--manifest", type=Path)
    build = sub.add_parser("build", help="Build the study guide: offline HTML by default, DOCX with --format docx")
    build.add_argument("course_slug")
    build.add_argument("doc_types", nargs="*",
                       choices=["study_guide", "workbook", "revision", "assessment"],
                       help="DOCX documents (implies --format docx)")
    build.add_argument("--format", choices=["html", "docx"], default=None,
                       help="html (default): one offline Study_Guide.html, coverage-gated; docx: Word export")
    build.add_argument("--publish", action="store_true",
                       help="html: also copy the gated guide into <app data>/guides/<course_id>/")
    build.add_argument("--data-root", type=Path, help="html --publish: the app data folder")
    build.add_argument("--content", type=Path)
    build.add_argument("--manifest", type=Path)
    build.add_argument("--output-dir", type=Path)
    render = sub.add_parser("render")
    render.add_argument("course_slug")
    render.add_argument("docx_files", nargs="*", type=Path)
    render.add_argument("--input-dir", type=Path)
    render.add_argument("--output-dir", type=Path)
    render.add_argument("--dpi", type=int, default=150)
    render.add_argument("--scan-only", action="store_true",
                        help="OOXML QA scan without LibreOffice (pseudo-LaTeX / path leaks).")
    roadmap = sub.add_parser("roadmap")
    roadmap.add_argument("course_slug")
    ledger = sub.add_parser("vocab-ledger",
                            help="Cross-level vocabulary audit for a CEFR family (e.g. german_a1 german_a2 ...)")
    ledger.add_argument("slugs", nargs="+")
    ledger.add_argument("--seen-out", type=Path)
    ledger.add_argument("--report", type=Path)
    bootstrap = sub.add_parser("bootstrap",
                               help="Create a starter COURSE_PROJECT.md; infers course_type from the subject")
    bootstrap.add_argument("course_slug")
    bootstrap.add_argument("--name")
    bootstrap.add_argument("--code", default="")
    bootstrap.add_argument("--type", choices=["auto", "conceptual", "procedural", "hybrid", "language"],
                           default="auto")
    bootstrap.add_argument("--language", default="de")
    bootstrap.add_argument("--force", action="store_true")
    bootstrap.add_argument("--institution", help="Institution line (default: IU); 'none' for self-study")
    bootstrap.add_argument("--assessment-type", help="exam (default), case_study, project, 'no formal assessment'")
    from tools.course_factory import STAGES
    for name, text in (("factory", "Course factory: intake -> model brief -> (model writes the contract) -> "
                                   "validate -> HTML build -> quality gates; exit 3 waits for the model"),
                       ("gates", "Quality gates on a built course: coverage, structure, priorities, exam signals, "
                                 "diagrams, method cards"),
                       ("quality", "Course quality scorecard: the six gates plus the rubric (validation, key points, "
                                   "glossary, delimited math, teaching depth, Python checks, renderer sync), "
                                   "each miss with a named fix")):
        p = sub.add_parser(name, help=text)
        p.add_argument("course_slug")
        p.add_argument("--content", type=Path)
        p.add_argument("--output-dir", type=Path)
        if name == "factory":
            p.add_argument("--from-stage", choices=STAGES, default="intake")
            p.add_argument("--to-stage", choices=STAGES, default="gates")
            p.add_argument("--publish", action="store_true", help="publish only after GATES OK")
            p.add_argument("--data-root", type=Path, help="--publish: the app data folder")
        if name == "quality":
            p.add_argument("--no-run", action="store_true", help="do not execute the Python checks again")
    return root


def main() -> int:
    args = parser().parse_args()
    return interactive() if args.command is None else run_command(args)


if __name__ == "__main__":
    raise SystemExit(main())
