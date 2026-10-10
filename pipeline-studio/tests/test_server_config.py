"""Offline smoke tests: pipeline-studio needs its video-pipeline repo configured.

No socket is opened: the backend is imported, its routes are built with
create_app(), and handlers run against a tiny fixture repository through
aiohttp's mocked requests. The unconfigured case runs the real entry point
in a subprocess and must exit 2 before binding a port.
"""
from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

APP = Path(__file__).resolve().parents[1]
SERVER = APP / "backend" / "server.py"

try:
    import aiohttp  # noqa: F401
    from aiohttp.test_utils import make_mocked_request
except ImportError:  # pragma: no cover - the backend itself needs aiohttp
    aiohttp = None


def load_server():
    spec = importlib.util.spec_from_file_location("pipeline_studio_server", SERVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fixture_repo(root: Path) -> Path:
    programs = root / "configs" / "programs"
    programs.mkdir(parents=True)
    (programs / "youtube-studio-program-v1.json").write_text(json.dumps({
        "status": "active",
        "production_ready": False,
        "immediate_tranche": [{"id": "t1", "task": "a", "done": True}, {"id": "t2", "task": "b"}],
        "milestones": [{"id": "m1", "name": "M1", "status": "open"}],
        "workstreams": [],
    }), encoding="utf-8")
    (programs / "youtube-studio-completion-v1.json").write_text(json.dumps({"scope": "smoke"}), encoding="utf-8")
    workflows = root / "pipeline" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "workflow_smoke.json").write_text(json.dumps({
        "1": {"class_type": "Load"},
        "2": {"class_type": "Save", "inputs": {"image": ["1", 0]}},
    }), encoding="utf-8")
    return root


def loopback_request(path: str):
    transport = mock.Mock()
    transport.get_extra_info.return_value = ("127.0.0.1", 50000)
    return make_mocked_request("GET", path, transport=transport)


@unittest.skipIf(aiohttp is None, "aiohttp is required by the backend")
class ConfiguredRepo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = fixture_repo(Path(self.tmp.name) / "video-pipeline")
        self.data = Path(self.tmp.name) / "data"
        self.data.mkdir()
        self.server = load_server()

    def test_env_var_configures_routes_and_handlers(self):
        with mock.patch.dict(os.environ, {"PIPELINE_STUDIO_REPO": str(self.repo), "KIROCREW_PROXY_SECRET": ""}):
            app = self.server.create_app()
            paths = {route.resource.canonical for route in app.router.routes()}
            self.assertTrue({"/health", "/api/status", "/api/workflows"} <= paths)
            status = asyncio.run(self.server.status_handler(loopback_request("/api/status")))
            body = json.loads(status.text)
            self.assertEqual((body["tranche_total"], body["tranche_done"]), (2, 1))
            self.assertEqual(body["completion"], "smoke")
            listing = json.loads(asyncio.run(self.server.workflows_handler(loopback_request("/api/workflows"))).text)
            self.assertEqual([w["edge_count"] for w in listing["workflows"]], [1])

    def test_config_file_is_used_when_env_is_unset(self):
        config = self.data / "config.json"
        config.write_text(json.dumps({"repo": str(self.repo)}), encoding="utf-8")
        self.assertEqual(self.server.resolve_repo(environ={}, config_path=config), self.repo)

    def test_config_file_wins_over_env_var(self):
        # The installed app's data/config.json is the configuration; the env var
        # is only the fallback for a host where the file is not written yet.
        config = self.data / "config.json"
        config.write_text(json.dumps({"repo": str(self.repo)}), encoding="utf-8")
        found = self.server.resolve_repo(environ={"PIPELINE_STUDIO_REPO": str(self.data)}, config_path=config)
        self.assertEqual(found, self.repo)

    def test_env_var_is_the_fallback_when_the_file_names_no_repo(self):
        config = self.data / "config.json"
        for body in ({}, {"repo": ""}, {"repo": "   "}):
            with self.subTest(body=body):
                config.write_text(json.dumps(body), encoding="utf-8")
                found = self.server.resolve_repo(environ={"PIPELINE_STUDIO_REPO": str(self.repo)}, config_path=config)
                self.assertEqual(found, self.repo)
        config.unlink()
        self.assertEqual(self.server.resolve_repo(environ={"PIPELINE_STUDIO_REPO": str(self.repo)},
                                                  config_path=config), self.repo)

    def test_home_shorthand_is_expanded(self):
        with mock.patch.dict(os.environ, {"HOME": self.tmp.name, "USERPROFILE": self.tmp.name}):
            found = self.server.resolve_repo(environ={"PIPELINE_STUDIO_REPO": "~/video-pipeline"},
                                             config_path=self.data / "absent.json")
        self.assertEqual(found, self.repo)


@unittest.skipIf(aiohttp is None, "aiohttp is required by the backend")
class UnconfiguredRepo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.server = load_server()

    def test_unset_is_a_clear_config_error(self):
        with self.assertRaises(self.server.ConfigError) as caught:
            # 2.2.0: an absent bundle too, or the app's own engine/ would answer.
            self.server.resolve_repo(environ={}, config_path=Path(self.tmp.name) / "config.json",
                                     bundled=Path(self.tmp.name) / "engine")
        self.assertIn("PIPELINE_STUDIO_REPO", str(caught.exception))

    def test_missing_directory_is_a_clear_config_error(self):
        missing = Path(self.tmp.name) / "nowhere"
        with self.assertRaises(self.server.ConfigError) as caught:
            self.server.resolve_repo(environ={"PIPELINE_STUDIO_REPO": str(missing)},
                                     config_path=Path(self.tmp.name) / "config.json")
        self.assertIn("not a directory", str(caught.exception))

    def test_unreadable_config_is_a_clear_config_error(self):
        config = Path(self.tmp.name) / "config.json"
        for body in ("[not json", "[]", '{"repo": 7}'):
            with self.subTest(body=body):
                config.write_text(body, encoding="utf-8")
                with self.assertRaises(self.server.ConfigError) as caught:
                    # A broken file is reported, never silently skipped for the env var.
                    self.server.resolve_repo(environ={"PIPELINE_STUDIO_REPO": self.tmp.name}, config_path=config)
                self.assertIn("cannot read", str(caught.exception))

    def test_a_config_path_that_is_not_a_directory_is_named(self):
        config = Path(self.tmp.name) / "config.json"
        config.write_text(json.dumps({"repo": str(Path(self.tmp.name) / "absent")}), encoding="utf-8")
        with self.assertRaises(self.server.ConfigError) as caught:
            self.server.resolve_repo(environ={}, config_path=config)
        self.assertIn(str(config), str(caught.exception))

    def test_entry_point_exits_2_before_binding(self):
        # 2.2.0: run a copy of the backend with no engine/ beside it; this app's own
        # bundled engine would otherwise configure it (tests/test_bundled_engine.py).
        copy = Path(self.tmp.name) / "app"
        shutil.copytree(APP / "backend", copy / "backend", ignore=shutil.ignore_patterns("__pycache__"))
        env = {k: v for k, v in os.environ.items() if k != "PIPELINE_STUDIO_REPO"}
        env["PIPELINE_STUDIO_DATA_DIR"] = self.tmp.name
        proc = subprocess.run([sys.executable, "-B", str(copy / "backend" / "server.py")], env=env,
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("not configured", proc.stderr)
        self.assertIn("PIPELINE_STUDIO_REPO", proc.stderr)


if __name__ == "__main__":
    unittest.main()
