"""Unified CLI for course compilation, Agent Skills, and learner-state operations."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


def _run(path: Path, args: Iterable[str]) -> int:
    env = dict(os.environ)
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    return subprocess.run([PYTHON, str(path), *map(str, args)], cwd=ROOT, env=env).returncode


def _course(args: argparse.Namespace) -> int:
    command = args.course_command
    if command == "prepare":
        return _run(ROOT / "scripts" / "prepare_synthesis_job.py", [args.course_slug, *args.extra])
    if command == "publish":
        return _run(ROOT / "scripts" / "publish_course.py", [args.course_slug, *args.extra])
    if command == "pipeline":
        return _run(ROOT / "scripts" / "run_course_pipeline.py", [args.course_slug, *args.extra])
    mapped = "vocab-ledger" if command == "vocab-ledger" else command
    forwarded = [mapped]
    if getattr(args, "course_slug", None):
        forwarded.append(args.course_slug)
    forwarded.extend(args.extra)
    return _run(ROOT / "coursepack_cli.py", forwarded)


def _workspace(args: argparse.Namespace) -> int:
    if args.workspace_command == "init":
        return _run(ROOT / "scripts" / "init_workspace.py", [args.target, *args.extra])
    if args.workspace_command == "validate":
        return _run(ROOT / "scripts" / "validate_workspace.py", ["--workspace", args.target, *args.extra])
    if args.workspace_command == "backup":
        return _run(ROOT / "scripts" / "backup_workspace.py", ["--workspace", args.target, *args.extra])
    raise AssertionError(args.workspace_command)


def _source(args: argparse.Namespace) -> int:
    scripts = {
        "audit": "audit_source_skill.py",
        "bootstrap": "bootstrap_from_book_skill.py",
        "diff": "diff_source_skills.py",
    }
    return _run(ROOT / "scripts" / scripts[args.source_command], args.extra)


def _skills(args: argparse.Namespace) -> int:
    if args.skills_command == "install":
        return _run(ROOT / "scripts" / "install_skills.py", args.extra)
    if args.skills_command == "render-assistants":
        return _run(ROOT / "scripts" / "render_assistant_setup.py", args.extra)
    raise AssertionError(args.skills_command)


def _direct(args: argparse.Namespace) -> int:
    script_map = {
        "doctor": "doctor.py",
        "progress": "progress_cli.py",
        "reviews": "review_scheduler.py",
        "session": "session_cli.py",
        "session-lifecycle": "session_lifecycle.py",
        "rag": "prepare_rag_corpus.py",
        "report": "export_progress_report.py",
        "validate-package": "validate_package.py",
        "bench": "run_static_benchmarks.py",
        "smoke": "smoke_test.py",
        "registry": "course_registry.py",
        "migrate": "migrate_legacy_university.py",
        "courses-audit": "audit_courses.py",
    }
    return _run(ROOT / "scripts" / script_map[args.command], args.extra)


def _add_remainder(sub: argparse.ArgumentParser) -> None:
    """Mark a forwarding parser. Unknown arguments are collected by parse_known_args."""
    sub.set_defaults(extra=[])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aion",
        description="Compile source material into study packs and run an evidence-based learning workspace.",
        epilog="Use `aion <command> --help` and the repository QUICKSTART.md for complete examples.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    workspace = commands.add_parser("workspace", help="Initialize, validate, or back up learner workspaces")
    wsp = workspace.add_subparsers(dest="workspace_command", required=True)
    for name in ("init", "validate", "backup"):
        p = wsp.add_parser(name)
        p.add_argument("target")
        _add_remainder(p)

    course = commands.add_parser("course", help="Course intake, synthesis handoff, build, QA, and publication")
    csp = course.add_subparsers(dest="course_command", required=True)
    list_parser = csp.add_parser("list")
    list_parser.set_defaults(course_slug=None, extra=[])
    for name in ("bootstrap", "intake", "transcribe", "validate", "build", "render", "roadmap",
                 "prepare", "publish", "pipeline", "factory", "gates", "quality"):
        p = csp.add_parser(name)
        p.add_argument("course_slug")
        _add_remainder(p)
    ledger = csp.add_parser("vocab-ledger")
    ledger.add_argument("course_slug", help="First CEFR course slug")
    _add_remainder(ledger)

    source = commands.add_parser("source", help="Audit and bootstrap Agent Skills generated from sources")
    ssp = source.add_subparsers(dest="source_command", required=True)
    for name in ("audit", "bootstrap", "diff"):
        p = ssp.add_parser(name)
        _add_remainder(p)

    skills = commands.add_parser("skills", help="Install Forge skills or render assistant setup instructions")
    skp = skills.add_subparsers(dest="skills_command", required=True)
    for name in ("install", "render-assistants"):
        p = skp.add_parser(name)
        _add_remainder(p)

    for name, help_text in (
        ("doctor", "Check dependencies, skills, and workspace health"),
        ("progress", "Read or update evidence-gated topic progress"),
        ("reviews", "Schedule and inspect spaced reviews"),
        ("session", "Create and close structured session receipts"),
        ("session-lifecycle", "Governed session lifecycle (submit/evaluate/confirm) with tamper-evident journal"),
        ("rag", "Prepare a retrieval corpus"),
        ("report", "Export a learner progress report"),
        ("registry", "Inspect all configured and generated courses"),
        ("migrate", "Import a legacy University harness into this layout"),
        ("courses-audit", "Validate every configured course content contract"),
        ("validate-package", "Run static package validation"),
        ("bench", "Validate behavioral benchmark definitions"),
        ("smoke", "Run the complete local validation suite"),
    ):
        p = commands.add_parser(name, help=help_text)
        _add_remainder(p)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args, extra = parser.parse_known_args(argv)
    args.extra = list(extra)
    if args.command == "course":
        return _course(args)
    if args.command == "workspace":
        return _workspace(args)
    if args.command == "source":
        return _source(args)
    if args.command == "skills":
        return _skills(args)
    return _direct(args)
