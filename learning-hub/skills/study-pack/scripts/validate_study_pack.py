#!/usr/bin/env python3
"""Validate the portable study-pack skill package.

This checker intentionally uses only Python's standard library so it can run before
the runtime's optional document dependencies are installed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


REQUIRED_FILES = (
    "SKILL.md",
    "agents/openai.yaml",
    "references/content-contract.md",
    "references/path-first.md",
    "references/quality-gates.md",
    "references/runtime-adapter.md",
    "references/stem-procedural-mode.md",
    "runtime/cli.py",
    "runtime/requirements.txt",
    "runtime/tools/bootstrap_course.py",
    "runtime/tools/build_docs.py",
    "runtime/tools/course_intake.py",
    "runtime/tools/gen_utils.py",
    "runtime/tools/labels.py",
    "runtime/tools/math_omml.py",
    "runtime/tools/render_docs.py",
    "runtime/tools/study_package_template.json",
    "runtime/tools/transcribe_media.py",
    "runtime/tools/validate_study_package.py",
    "runtime/tools/schemas/study_package.schema.json",
    "tests/test_path_first_e2e.py",
    "tests/fixtures/path-first-course/COURSE_PROJECT.md",
    "tests/fixtures/path-first-course/Course_Book.md",
    "tests/fixtures/path-first-course/study_package.json",
)


def validate(root: Path) -> list[str]:
    """Return actionable errors for a skill package rooted at *root*."""

    errors: list[str] = []
    root = root.resolve()
    for relative in REQUIRED_FILES:
        if not (root / relative).is_file():
            errors.append(f"missing required file: {relative}")

    skill_path = root / "SKILL.md"
    if skill_path.is_file():
        text = skill_path.read_text(encoding="utf-8")
        if not re.search(r"^---\s*\n", text):
            errors.append("SKILL.md is missing YAML frontmatter")
        if not re.search(r"^name:\s*study-pack\s*$", text, re.MULTILINE):
            errors.append("SKILL.md frontmatter must set name: study-pack")
        if not re.search(r"^description:\s*\S", text, re.MULTILINE):
            errors.append("SKILL.md frontmatter must contain a non-empty description")
        for token in ("$SKILL_ROOT/runtime/cli.py", "--input-dir", "--output-dir"):
            if token not in text:
                errors.append(f"SKILL.md is missing required path-first token: {token}")

    manifest = root / "agents/openai.yaml"
    if manifest.is_file():
        manifest_text = manifest.read_text(encoding="utf-8")
        for key in ("display_name:", "short_description:", "default_prompt:"):
            if key not in manifest_text:
                errors.append(f"agents/openai.yaml is missing {key}")

    for relative in ("runtime/tools/study_package_template.json", "runtime/tools/schemas/study_package.schema.json"):
        path = root / relative
        if path.is_file():
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"invalid JSON in {relative}: {exc.msg}")

    cli = root / "runtime/cli.py"
    if cli.is_file():
        cli_text = cli.read_text(encoding="utf-8")
        for token in ("input-dir", "output-dir", "course_slug"):
            if token not in cli_text:
                errors.append(f"runtime/cli.py is missing CLI token: {token}")
        for script in re.findall(r'_run\("([^"\\n]+\.py)"', cli_text):
            if not (root / "runtime" / "tools" / script).is_file():
                errors.append(f"runtime/cli.py references missing tool: {script}")

    return errors


def self_test() -> list[str]:
    """Exercise the checker against a tiny synthetic package."""

    with TemporaryDirectory(prefix="study-pack-validator-") as temp_dir:
        root = Path(temp_dir)
        (root / "SKILL.md").write_text(
            "---\nname: study-pack\ndescription: test\n---\n"
            "$SKILL_ROOT/runtime/cli.py --input-dir --output-dir\n",
            encoding="utf-8",
        )
        (root / "agents").mkdir()
        (root / "agents/openai.yaml").write_text(
            "display_name: Test\nshort_description: Test\ndefault_prompt: Test\n",
            encoding="utf-8",
        )
        for relative in REQUIRED_FILES:
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                path.write_text("{}\n" if path.suffix == ".json" else "placeholder\n", encoding="utf-8")
        (root / "runtime/cli.py").write_text(
            "input-dir output-dir course_slug\n", encoding="utf-8"
        )
        return validate(root)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_root", nargs="?", type=Path, help="skill directory (defaults to this package)")
    parser.add_argument("--self-test", action="store_true", help="run the validator's standard-library self-test")
    args = parser.parse_args(argv)

    if args.self_test:
        errors = self_test()
        label = "self-test"
    else:
        root = args.skill_root or Path(__file__).resolve().parents[1]
        errors = validate(root)
        label = str(root.resolve())

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {label}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
