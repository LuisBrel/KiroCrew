from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_ROOT.parents[1]
CLI = SKILL_ROOT / "runtime" / "cli.py"
FIXTURE = Path(__file__).parent / "fixtures" / "path-first-course"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = {
        **__import__("os").environ,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
    }
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=REPO_ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


class PathFirstLearningProtocolE2E(unittest.TestCase):
    def test_arbitrary_path_intake_build_and_render(self):
        with tempfile.TemporaryDirectory(prefix="learning protocol ") as raw:
            course = Path(raw) / "course folder with spaces"
            shutil.copytree(FIXTURE, course)
            source_hashes = {
                name: sha256(course / name)
                for name in ("COURSE_PROJECT.md", "Course_Book.md", "study_package.json")
            }

            intake = run_cli("intake", "--input-dir", str(course))
            self.assertEqual(intake.returncode, 0, intake.stderr + intake.stdout)
            pack = course / "study_pack"
            manifest_path = pack / "assets" / "intake" / "manifest.json"
            corpus_path = pack / "assets" / "intake" / "corpus.md"
            self.assertTrue(manifest_path.is_file())
            self.assertTrue(corpus_path.is_file())
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            paths = {entry["path"] for entry in manifest["sources"]}
            self.assertIn("Course_Book.md", paths)
            self.assertIn("COURSE_PROJECT.md", paths)
            self.assertNotIn("study_package.json", paths)
            self.assertFalse(any(path.startswith("study_pack/") for path in paths))
            self.assertFalse(any(path.startswith("output/") for path in paths))

            validate = run_cli("validate", "--input-dir", str(course))
            self.assertEqual(validate.returncode, 0, validate.stderr + validate.stdout)
            validation_report = pack / "assets" / "validation_report.json"
            self.assertTrue(validation_report.is_file())
            self.assertTrue(json.loads(validation_report.read_text(encoding="utf-8"))["valid"])

            build = run_cli("build", "--input-dir", str(course))
            self.assertEqual(build.returncode, 0, build.stderr + build.stdout)
            for filename in (
                "Study_Guide.docx",
            ):
                self.assertTrue((pack / filename).is_file(), filename)
            for filename in (
                "study_package.json",
                "validation_report.json",
                "build_report.json",
                "visual_manifest.json",
                "tutor_index.json",
                "source_manifest.json",
            ):
                self.assertTrue((pack / "assets" / filename).is_file(), filename)

            second_build = run_cli("build", "--input-dir", str(course))
            self.assertNotEqual(second_build.returncode, 0)
            self.assertIn("already contains a generated run", second_build.stderr)

            render = run_cli(
                "render",
                "--input-dir",
                str(pack),
                "--output-dir",
                str(pack / "assets" / "render"),
                "--scan-only",
            )
            self.assertEqual(render.returncode, 0, render.stderr + render.stdout)
            self.assertIn('"ok": true', render.stdout)

            for name, digest in source_hashes.items():
                self.assertEqual(sha256(course / name), digest, name)

    def test_missing_arbitrary_path_fails_clearly(self):
        missing = Path(tempfile.gettempdir()) / "study-pack-path-that-does-not-exist"
        result = run_cli("intake", "--input-dir", str(missing))
        self.assertEqual(result.returncode, 2)
        self.assertIn("Course folder not found", result.stderr)


if __name__ == "__main__":
    unittest.main()
