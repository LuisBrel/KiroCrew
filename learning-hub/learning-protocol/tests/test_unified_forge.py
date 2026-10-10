from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
# german_a1's intake sources (R17 K7's real intake): output/german_a1/assets/intake/manifest.json and the contract's
# meta.generated_from must both name exactly these.
GERMAN_A1_SOURCES = [
    "Annotated_Studios_20260906.md",
    "CEFR_A1_German_Reference.md",
    "COURSE_PROJECT.md",
    "Unified_Program_Notes.md",
    "Visual_Teaching_20260906.md",
    "evidence/IDS-SPATIAL-20260907.txt",
    "evidence/IDS-SPATIAL-R2-20260907-20260907.txt",
]
# math_analysis's intake sources (R24 Q's real intake) and the IU originals its contract still names but this PC lacks.
MATH_SOURCES = [
    "COURSE_PROJECT.md",
    "Visual_Teaching_20260906.md",
    "sources/active-calculus-1e-ch8.md",
    "sources/active-calculus-2e.md",
    "sources/active-calculus-multivariable-2e.md",
    "sources/active-prelude-to-calculus-2019.md",
    "sources/mit-ocw-1801-surface-area-of-revolution.md",
    "sources/trench-elementary-differential-equations-bvp-2013.md",
    "sources/trench-introduction-to-real-analysis-2013.md",
]
MATH_IU_MISSING = [
    "004-2025-0602_DLBDSMFC01_Course_Book copy.pdf",
    "Fundamental Mathematical Analysis.pdf",
    "Hard Exercises Math.docx",
]


class UnifiedForgeTests(unittest.TestCase):
    def run_cmd(self, *args: str, expected: int = 0, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [PYTHON, *map(str, args)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            env=env,
        )
        if result.returncode != expected:
            self.fail(
                f"command returned {result.returncode}, expected {expected}: {' '.join(map(str,args))}\n"
                f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
            )
        return result

    def test_unified_cli_lists_courses(self):
        result = self.run_cmd("aion.py", "course", "list")
        self.assertIn("math_analysis", result.stdout)
        self.assertIn("german_a1", result.stdout)

    def test_unified_cli_forwards_options(self):
        result = self.run_cmd("aion.py", "registry", "--json")
        records = json.loads(result.stdout)
        self.assertTrue(any(item["slug"] == "math_analysis" for item in records))
        with tempfile.TemporaryDirectory() as tmp:
            skills_root = Path(tmp) / "skills"
            self.run_cmd("aion.py", "skills", "install", "--skills-root", skills_root)
            self.assertTrue((skills_root / "learning-orchestrator" / "SKILL.md").is_file())

    def test_publish_course_creates_runtime_and_preserves_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "workspace"
            self.run_cmd("scripts/init_workspace.py", workspace, "--name", "Test Learner")
            self.run_cmd(
                "scripts/publish_course.py",
                "cloud_computing",
                "--workspace",
                workspace,
                "--no-artifacts",
            )
            curriculum = json.loads((workspace / "curricula" / "cloud_computing.json").read_text())
            roadmap = json.loads((workspace / "roadmaps" / "cloud_computing.json").read_text())
            manifest = json.loads((workspace / "courses" / "cloud_computing" / "course-manifest.json").read_text())
            progress_path = workspace / "progress" / "progress.json"
            progress = json.loads(progress_path.read_text())
            self.assertGreater(len(curriculum["topics"]), 0)
            self.assertEqual(len(roadmap["sequence"]), len(curriculum["topics"]))
            self.assertEqual(manifest["topic_count"], len(curriculum["topics"]))
            first = roadmap["sequence"][0]
            progress["evidence"].append({"id": "ev-preserve", "topic_id": first, "stage": "recognition", "result": "pass"})
            progress["topics"][first]["evidence_ids"].append("ev-preserve")
            progress_path.write_text(json.dumps(progress, indent=2) + "\n")
            self.run_cmd(
                "scripts/publish_course.py",
                "cloud_computing",
                "--workspace",
                workspace,
                "--no-artifacts",
            )
            republished = json.loads(progress_path.read_text())
            self.assertTrue(any(e["id"] == "ev-preserve" for e in republished["evidence"]))
            self.assertIn("ev-preserve", republished["topics"][first]["evidence_ids"])
            skill = workspace / "skills" / "course-cloud-computing" / "SKILL.md"
            self.assertTrue(skill.is_file())
            self.assertIn("name: course-cloud-computing", skill.read_text())

    def test_pipeline_stops_cleanly_when_contract_is_missing(self):
        slug = "forge-test-missing-contract"
        # The pipeline reads input/ and writes output/ under UNIVERSITY_ROOT, so point it at a temp root
        # instead of creating the course inside the real LP input/ and output/.
        data_root = Path(tempfile.mkdtemp(prefix="_forge-root-"))
        self.addCleanup(shutil.rmtree, data_root, True)
        env = {**os.environ, "UNIVERSITY_ROOT": str(data_root)}
        course = data_root / "input" / slug
        output = data_root / "output" / slug
        try:
            course.mkdir(parents=True, exist_ok=False)
            (course / "COURSE_PROJECT.md").write_text(
                "# Course Project\n\nCourse Name: Forge Test\nCourse Code: TEST\nCourse Type: conceptual\n"
                "Assessment Type: exam\n\n## Official Structure\n\n1. Test Unit\n1.1 Test Section\n",
                encoding="utf-8",
            )
            (course / "source.md").write_text("# Test Unit\n\n## Test Section\n\nA source-grounded test.", encoding="utf-8")
            result = self.run_cmd(
                "scripts/run_course_pipeline.py",
                slug,
                "--to-stage",
                "validate",
                expected=3,
                env=env,
            )
            self.assertIn("waiting-for-model-synthesis", result.stdout)
            self.assertTrue((output / "assets" / "authoring" / "synthesis-job.md").is_file())
            run = json.loads((output / "assets" / "pipeline-run.json").read_text())
            self.assertEqual(run["status"], "waiting-for-model-synthesis")
        finally:
            shutil.rmtree(course, ignore_errors=True)
            shutil.rmtree(output, ignore_errors=True)

    def test_pipeline_rejects_path_traversal_slug(self):
        result = self.run_cmd(
            "scripts/run_course_pipeline.py",
            "../outside",
            "--to-stage",
            "intake",
            expected=1,
        )
        self.assertIn("Unsafe slug", result.stderr)

    def test_courses_audit_validates_all_content_contracts(self):
        result = self.run_cmd("aion.py", "courses-audit", "--json")
        report = json.loads(result.stdout)
        self.assertEqual(report["summary"]["invalid"], 0)
        self.assertGreaterEqual(report["summary"]["valid"], 8)
        self.assertGreaterEqual(report["summary"]["reproducibly_grounded"], 4)
        # R24: cloud_computing, introduction_to_computer_vision, math_analysis and statistics (the last four without
        # sources) each gained a real intake manifest, so no audited course is contract-only any more.
        self.assertEqual(report["summary"]["contract_only"], 0)
        by_slug = {row["slug"]: row for row in report["courses"]}
        # german_a1 has the factory's own intake manifest (R17 K7), so the audit reports intake_manifest. Pin the
        # status, the exact 7 sources that both the manifest and the contract name, and each source's hash on disk.
        a1 = by_slug["german_a1"]
        self.assertEqual(a1["provenance_status"], "intake_manifest")
        self.assertTrue(a1["reproducibly_grounded"])
        self.assertEqual(a1["generated_source_count"], len(GERMAN_A1_SOURCES))
        self.assertEqual(a1["missing_generated_sources"], [])
        course = ROOT / "input" / "german_a1"
        package = json.loads((course / "study_package.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(package["meta"]["generated_from"]), GERMAN_A1_SOURCES)
        manifest = json.loads(
            (ROOT / "output" / "german_a1" / "assets" / "intake" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["course_slug"], "german_a1")
        self.assertEqual(sorted(source["path"] for source in manifest["sources"]), GERMAN_A1_SOURCES)
        self.assertEqual(manifest["summary"]["total_sources"], len(GERMAN_A1_SOURCES))
        for source in manifest["sources"]:
            self.assertEqual(source["status"], "extracted", source["path"])
            self.assertEqual(hashlib.sha256((course / source["path"]).read_bytes()).hexdigest(), source["sha256"],
                             source["path"])
        # math_analysis has the factory's own intake manifest (R24 Q): verified open-licence excerpts in sources/.
        # The three IU originals stay in meta.generated_from and are reported missing (not on this PC).
        ma = by_slug["math_analysis"]
        self.assertEqual(ma["provenance_status"], "intake_manifest")
        self.assertTrue(ma["reproducibly_grounded"])
        self.assertEqual(ma["missing_generated_sources"], MATH_IU_MISSING)
        course = ROOT / "input" / "math_analysis"
        manifest = json.loads(
            (ROOT / "output" / "math_analysis" / "assets" / "intake" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["course_slug"], "math_analysis")
        self.assertEqual(sorted(source["path"] for source in manifest["sources"]), MATH_SOURCES)
        for source in manifest["sources"]:
            self.assertEqual(source["status"], "extracted", source["path"])
            self.assertEqual(hashlib.sha256((course / source["path"]).read_bytes()).hexdigest(), source["sha256"],
                             source["path"])
        # R24 B8 built artificial_intelligence from verified public sources: no course is pending synthesis any more,
        # and the AI course is audited, valid, with the factory's own intake manifest and all 195 cited sources on disk.
        self.assertEqual(report["pending_synthesis"], [])
        ai = by_slug["artificial_intelligence"]
        self.assertTrue(ai["valid"])
        self.assertEqual(ai["provenance_status"], "intake_manifest")
        self.assertTrue(ai["reproducibly_grounded"])
        self.assertEqual(ai["generated_source_count"], 195)
        self.assertEqual(ai["missing_generated_sources"], [])

    def test_workspace_template_contains_unified_directories(self):
        for rel in ["courses", "artifacts", "skills", "compilation", "curricula"]:
            self.assertTrue((ROOT / "workspace-template" / rel / "README.md").is_file())


if __name__ == "__main__":
    unittest.main()
