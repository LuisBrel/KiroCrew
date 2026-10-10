#!/usr/bin/env python3
"""Run the deterministic stages of the source-to-mastery course factory."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Sequence

from _common import atomic_write_json, safe_slug, sha256_file, utc_now

CODE_ROOT = Path(__file__).resolve().parents[1]
# Data root for input/ and output/. UNIVERSITY_ROOT moves it, resolved exactly as tools/gen_utils.py
# does; the code this script runs (scripts/, tools/, coursepack_cli.py) and its cwd stay at CODE_ROOT.
ROOT = Path(
    os.environ.get("UNIVERSITY_ROOT", Path(__file__).resolve().parents[1])
).expanduser().resolve()
PYTHON = sys.executable
STAGES = ["intake", "prepare", "validate", "gap_review", "build", "qa", "roadmap", "publish"]


def _run(command: Sequence[str], stage: str, log: list[dict]) -> int:
    started = utc_now()
    env = dict(os.environ)
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    print(f"\n=== {stage.upper()} ===")
    print("+", " ".join(map(str, command)))
    result = subprocess.run(list(map(str, command)), cwd=CODE_ROOT, env=env)
    log.append({
        "stage": stage,
        "command": list(map(str, command)),
        "started_at": started,
        "ended_at": utc_now(),
        "returncode": result.returncode,
        "status": "pass" if result.returncode == 0 else "fail",
    })
    return result.returncode


def _selected(from_stage: str, to_stage: str) -> list[str]:
    start = STAGES.index(from_stage)
    end = STAGES.index(to_stage)
    if end < start:
        raise SystemExit("--to-stage must not precede --from-stage")
    return STAGES[start:end + 1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course_slug")
    parser.add_argument("--workspace", help="Initialized learner workspace; required for publish")
    parser.add_argument("--content", type=Path)
    parser.add_argument("--book-skill-dir", type=Path)
    parser.add_argument("--from-stage", choices=STAGES, default="intake")
    parser.add_argument("--to-stage", choices=STAGES, default="publish")
    parser.add_argument("--full-render", action="store_true", help="Render DOCX pages with the available renderer after scan-only QA")
    parser.add_argument("--doc-type", action="append", choices=["study_guide", "workbook", "revision", "assessment"])
    parser.add_argument("--no-artifact-copy", action="store_true")
    parser.add_argument("--research-authorization", default="", help="Explicit learner permission for research expansion; absent means source-only")
    parser.add_argument("--require-model-gap-review", action="store_true", help="Stop after preparing a bounded grounded-model review; no provider is silently called")
    args = parser.parse_args()
    args.course_slug = safe_slug(args.course_slug)

    course_dir = ROOT / "input" / args.course_slug
    if not course_dir.is_dir():
        raise SystemExit(f"Course not found: {course_dir}")
    output_dir = ROOT / "output" / args.course_slug
    assets = output_dir / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    content = (args.content or course_dir / "study_package.json").resolve()
    stages = _selected(args.from_stage, args.to_stage)
    log: list[dict] = []
    prepare_command = [PYTHON, CODE_ROOT / "scripts" / "prepare_synthesis_job.py", args.course_slug]
    if args.research_authorization.strip():
        prepare_command.extend(["--research-authorization", args.research_authorization])
    run = {
        "schema_version": "1.0",
        "course_slug": args.course_slug,
        "started_at": utc_now(),
        "requested_stages": stages,
        "workspace": args.workspace,
        "content": str(content),
        "content_sha256": sha256_file(content) if content.is_file() else None,
        "phase_results": log,
        "grounding_mode": "verified_expansion" if args.research_authorization.strip() else "source_only",
        "status": "running",
    }
    log_path = assets / "pipeline-run.json"

    def finish(status: str, returncode: int, next_action: str) -> int:
        run["status"] = status
        run["ended_at"] = utc_now()
        run["next_action"] = next_action
        atomic_write_json(log_path, run, backup=False)
        print(f"\nPipeline log: {log_path}")
        print(f"Status: {status}")
        print(f"Next action: {next_action}")
        return returncode

    for stage in stages:
        if stage == "intake":
            code = _run([PYTHON, CODE_ROOT / "coursepack_cli.py", "intake", args.course_slug], stage, log)
        elif stage == "prepare":
            code = _run(prepare_command, stage, log)
        elif stage == "validate":
            if not content.is_file():
                _run(prepare_command, "prepare-missing-contract", log)
                return finish(
                    "waiting-for-model-synthesis",
                    3,
                    f"Use the generated synthesis-job.md to create {content}; then resume with --from-stage validate.",
                )
            research_manifest = course_dir / "research_sources.json"
            if research_manifest.is_file():
                code = _run(
                    [
                        PYTHON,
                        CODE_ROOT / "tools" / "validate_research_sources.py",
                        research_manifest,
                        "--report",
                        assets / "research_source_validation.json",
                    ],
                    "validate-research-sources",
                    log,
                )
                if code != 0:
                    return finish(
                        "failed",
                        code,
                        "Repair research_sources.json and resume with --from-stage validate.",
                    )
            code = _run([PYTHON, CODE_ROOT / "coursepack_cli.py", "validate", args.course_slug, "--content", content], stage, log)
        elif stage == "gap_review":
            command=[PYTHON, CODE_ROOT/'tools/gap_review.py', 'prepare', content, '--out', assets/'gap-review']
            if args.research_authorization.strip():command.extend(['--research-authorization',args.research_authorization])
            code=_run(command,stage,log)
            if code==0 and args.require_model_gap_review:
                return finish('waiting-for-model-gap-review',3,
                    'Have the authorized authoring host read gap-review-prompt.md and its request, return a proposal, validate it, review/implement justified changes, then rerun validation. This is not automatic truth certification.')
        elif stage == "build":
            # `course build` writes the HTML guide by default; this pipeline's qa
            # (render --scan-only, unified_quality --render) and publish stages read
            # Study_Guide.docx, so ask for the DOCX export explicitly.
            command = [PYTHON, CODE_ROOT / "coursepack_cli.py", "build", args.course_slug]
            if args.doc_type:
                command.extend(args.doc_type)
            command.extend(["--format", "docx", "--content", content])
            code = _run(command, stage, log)
        elif stage == "qa":
            code = _run([PYTHON, CODE_ROOT / "coursepack_cli.py", "render", args.course_slug, "--scan-only"], "qa-scan", log)
            unified = content.is_file() and json.loads(content.read_text(encoding="utf-8")).get("content_profile") == "unified-visual-v1"
            if code == 0 and unified:
                code = _run([PYTHON, CODE_ROOT / "tools" / "unified_quality.py", args.course_slug, "--render"], "qa-render-and-audit", log)
            elif code == 0 and args.full_render:
                code = _run([PYTHON, CODE_ROOT / "coursepack_cli.py", "render", args.course_slug], "qa-full-render", log)
        elif stage == "roadmap":
            code = _run([PYTHON, CODE_ROOT / "coursepack_cli.py", "roadmap", args.course_slug], stage, log)
        elif stage == "publish":
            if not args.workspace:
                return finish("blocked", 2, "Provide --workspace for the publish stage, or stop at --to-stage roadmap.")
            command = [
                PYTHON,
                CODE_ROOT / "scripts" / "publish_course.py",
                args.course_slug,
                "--workspace",
                args.workspace,
                "--content",
                content,
            ]
            if args.book_skill_dir:
                command.extend(["--book-skill-dir", args.book_skill_dir])
            if args.no_artifact_copy:
                command.append("--no-artifacts")
            code = _run(command, stage, log)
        else:  # pragma: no cover
            raise AssertionError(stage)

        if code != 0:
            return finish("failed", code, f"Repair the {stage} stage and resume with --from-stage {stage}.")

    return finish(
        "complete",
        0,
        "Open the generated roadmap, run diagnostic placement, and begin the first evidence-gated lesson.",
    )


if __name__ == "__main__":
    raise SystemExit(main())
