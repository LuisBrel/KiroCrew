import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class PythonMasterGuideTests(unittest.TestCase):
    def test_program_matrix_projects_and_guidance_align(self):
        knowledge = ROOT / "knowledge/python-zero-to-ai"
        program = json.loads((knowledge / "program.json").read_text(encoding="utf-8"))
        matrix = json.loads((knowledge / "competency-matrix.json").read_text(encoding="utf-8"))
        projects = json.loads((knowledge / "project-ladder.json").read_text(encoding="utf-8"))["projects"]
        program_ids = [phase["id"] for phase in program["phases"]]
        self.assertEqual(program_ids, [f"P{i:02d}" for i in range(15)])
        self.assertEqual([phase["phase_id"] for phase in matrix["phases"]], program_ids)
        self.assertEqual([project["phase"] for project in projects], program_ids)

        spec = importlib.util.spec_from_file_location("python_master", ROOT / "tools/build_python_master_guide.py")
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        self.assertEqual(set(module.PHASE_GUIDANCE), set(program_ids))

    def test_research_refresh_is_retained(self):
        path = ROOT / "knowledge/python-zero-to-ai/research-update-2026-08-26.md"
        text = path.read_text(encoding="utf-8")
        self.assertIn("Python concurrency", text)
        self.assertIn("NIST AI RMF", text)
        self.assertIn("Curriculum inference boundary", text)


if __name__ == "__main__":
    unittest.main()
