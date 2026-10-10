import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
spec = importlib.util.spec_from_file_location("learning_prepare_install_test", root / "prepare_install.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

class PrepareInstallTests(unittest.TestCase):
    def test_native_names_and_only_owned_course_grants_in_candidate(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "learning-hub"
            (source / "agents").mkdir(parents=True)
            (source / "backend").mkdir()
            (source / "backend/course_catalog.py").write_text("COURSES = ()\n")
            (source / "mcp").mkdir(parents=True)
            (source / "mcp/course.py").write_text("# course-bound MCP entry point (stub for prepare validation)\n")
            (source / "mcp/conductor.py").write_text("# app-level conductor MCP entry point (stub)\n")
            (source / "output").mkdir()
            (source / "output/cache-marker").write_text("do not package")
            (source / "app.json").write_text(json.dumps({"name": "learning-hub", "agents": ["agents/" + course + ".json" for course in m.COURSES] + ["agents/" + agent + ".json" for agent in m.APP_AGENTS]}))
            for course in m.COURSES:
                (source / "agents" / (course + ".json")).write_text(json.dumps({"name": course, "tools": ["@learning-hub:" + course], "allowedTools": ["@learning-hub:" + course]}))
            for agent, scope in m.APP_AGENTS.items():
                (source / "agents" / (agent + ".json")).write_text(json.dumps({"name": agent, "tools": list(scope["tools"]), "allowedTools": list(scope["allowedTools"])}))
            ambient = Path(directory) / "ambient.json"
            ambient.write_text(json.dumps({"mcpServers": {"global-graph": {"command": "foreign", "env": {"PRIVATE_VALUE": "must-not-copy"}}}}))
            original = ambient.read_bytes()
            target = source / "data/candidate"
            installed = Path(directory) / "installed"
            m.prepare(source, target, installed, ambient)
            self.assertEqual(ambient.read_bytes(), original)
            self.assertFalse((target / "output").exists())
            for course in m.COURSES:
                data = json.loads((target / "agents" / (course + ".json")).read_text())
                self.assertEqual(data["name"], "learning-hub--" + course)
                self.assertEqual(data["tools"], ["@learning-hub:" + course])
                self.assertTrue(all(entry["disabled"] is True for entry in data["mcpServers"].values()))
                self.assertNotIn("must-not-copy", json.dumps(data))
                self.assertNotIn("learning-hub:" + course, data["mcpServers"])
                self.assertTrue(data["mcpServers"]["learning-hub:conductor"]["disabled"])
            launches = json.loads((target / "app.json").read_text())["mcpServers"]
            self.assertEqual(launches["german"]["args"], [str(installed.resolve() / "mcp/course.py"), "--course", "german"])
            self.assertTrue((target / "backend/course_catalog.py").is_file())

    def test_missing_course_catalog_refuses_before_candidate_output(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "learning-hub"
            (source / "agents").mkdir(parents=True)
            (source / "mcp").mkdir()
            (source / "mcp/course.py").write_text("# course-bound MCP entry point (stub for prepare validation)\n")
            (source / "mcp/conductor.py").write_text("# app-level conductor MCP entry point (stub)\n")
            (source / "app.json").write_text(json.dumps({"name": "learning-hub", "agents": ["agents/" + course + ".json" for course in m.COURSES] + ["agents/" + agent + ".json" for agent in m.APP_AGENTS]}))
            for course in m.COURSES:
                (source / "agents" / (course + ".json")).write_text(json.dumps({"name": course, "tools": ["@learning-hub:" + course], "allowedTools": ["@learning-hub:" + course]}))
            for agent, scope in m.APP_AGENTS.items():
                (source / "agents" / (agent + ".json")).write_text(json.dumps({"name": agent, "tools": list(scope["tools"]), "allowedTools": list(scope["allowedTools"])}))
            ambient = Path(directory) / "ambient.json"
            ambient.write_text(json.dumps({"mcpServers": {}}))
            target = source / "data/candidate"
            with self.assertRaisesRegex(ValueError, "course catalog"):
                m.prepare(source, target, Path(directory) / "installed", ambient)
            self.assertFalse(target.exists())


def test_prepare_install_cli_names_its_refusal_instead_of_a_traceback(tmp_path):
    """The candidate preparer must name a refusal, not dump a traceback.

    Observed: an existing destination (and the missing-ambient, symlinked-
    destination, oversize-tree and wrong-parent refusals) escaped as raw
    ``ValueError`` tracebacks, so the operator saw a stack dump instead of the
    one-line reason ``configure.py`` already prints.
    """
    existing = tmp_path / "candidate"
    existing.mkdir()
    run = subprocess.run([sys.executable, str(root / "prepare_install.py"),
                          "--destination", str(existing),
                          "--installed-root", str(tmp_path / "installed"),
                          "--ambient", str(tmp_path / "ambient.json")],
                         cwd=str(root), capture_output=True, text=True, timeout=120)
    assert run.returncode == 1
    assert "Traceback" not in run.stderr
    assert run.stderr.strip() == "ValueError: Install candidate already exists; use a fresh destination"


if __name__ == "__main__": unittest.main()
