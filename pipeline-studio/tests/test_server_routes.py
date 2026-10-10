"""Offline route tests: proxy signature, path safety, workflow analysis, error shapes.

No socket is opened. Handlers run against a fixture repository through aiohttp's
mocked requests, exactly as test_server_config.py does.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import importlib.util
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

APP = Path(__file__).resolve().parents[1]
SERVER = APP / "backend" / "server.py"

try:
    from aiohttp import web
    from aiohttp.test_utils import make_mocked_request
except ImportError:  # pragma: no cover - the backend itself needs aiohttp
    web = None

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_server_config import fixture_repo, load_server  # noqa: E402


def request(path: str, headers: dict[str, str] | None = None, peer: str = "127.0.0.1"):
    transport = mock.Mock()
    transport.get_extra_info.return_value = (peer, 50000)
    return make_mocked_request("GET", path, headers=headers or {}, transport=transport)


def sign(secret: str, target: str, method: str = "GET", body: bytes = b"", ts: int | None = None) -> str:
    ts = int(time.time()) if ts is None else ts
    message = f"{ts}:{method}:{target}:{hashlib.sha256(body).hexdigest()}"
    return f"{ts}:{hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()}"


def link_dir(target: Path, link: Path) -> None:
    """A directory link: a junction on Windows (no privilege needed), else a symlink."""
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


@unittest.skipIf(web is None, "aiohttp is required by the backend")
class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = fixture_repo(Path(self.tmp.name) / "video-pipeline")
        self.server = load_server()
        self.server.configure(self.repo)

    def run_handler(self, handler, req):
        return asyncio.run(handler(req))


class ProxySignature(Base):
    SECRET = "s3cret"

    def test_signed_request_is_accepted_and_unsigned_loopback_is_refused(self):
        target = "/api/status"
        with mock.patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": self.SECRET}):
            ok = self.run_handler(self.server.status_handler,
                                  request(target, {"X-KiroCrew-Proxy": sign(self.SECRET, target)}))
            self.assertEqual(ok.status, 200)
            # A secret was injected, so a loopback caller without the signature is
            # just another local process: refused, not trusted.
            self.assertEqual(self.run_handler(self.server.status_handler, request(target)).status, 401)

    def test_old_header_name_and_stale_or_wrong_signatures_are_refused(self):
        target = "/api/status"
        with mock.patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": self.SECRET}):
            for headers in ({"X-Kirocrew-Proxy-Signature": sign(self.SECRET, target)},
                            {"X-KiroCrew-Proxy": sign("other", target)},
                            {"X-KiroCrew-Proxy": sign(self.SECRET, target, ts=int(time.time()) - 600)},
                            {"X-KiroCrew-Proxy": f"{int(time.time())}:\u00e9"}):
                with self.subTest(headers=headers):
                    resp = self.run_handler(self.server.status_handler, request(target, headers))
                    self.assertEqual(resp.status, 401)

    def test_signature_covers_the_raw_target_with_its_query(self):
        target = "/api/workflows?id=workflow_smoke"
        with mock.patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": self.SECRET}):
            good = self.run_handler(self.server.workflows_handler,
                                    request(target, {"X-KiroCrew-Proxy": sign(self.SECRET, target)}))
            self.assertEqual(good.status, 200)
            path_only = self.run_handler(self.server.workflows_handler,
                                         request(target, {"X-KiroCrew-Proxy": sign(self.SECRET, "/api/workflows")}))
            self.assertEqual(path_only.status, 401)

    def test_without_a_secret_only_loopback_is_served(self):
        with mock.patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": ""}):
            self.assertEqual(self.run_handler(self.server.status_handler, request("/api/status")).status, 200)
            remote = self.run_handler(self.server.status_handler, request("/api/status", peer="10.0.0.5"))
            self.assertEqual(remote.status, 401)


class WorkflowIds(Base):
    def test_only_a_plain_file_name_reaches_a_workflow(self):
        self.assertEqual(self.server.workflow_path("workflow_smoke"), self.repo / "pipeline/workflows/workflow_smoke.json")
        for bad in ("", "..", "../x", "..\\x", "a/b", "a\\b", "C:x", "/etc/passwd", ".hidden", "missing", "a..b"):
            with self.subTest(bad=bad):
                self.assertIsNone(self.server.workflow_path(bad))

    def test_handler_answers_404_for_a_bad_id(self):
        with mock.patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": ""}):
            resp = self.run_handler(self.server.workflows_handler, request("/api/workflows?id=..%5Cx"))
        self.assertEqual(resp.status, 404)


class Previews(Base):
    def setUp(self):
        super().setUp()
        art = self.repo / "experiments" / "runtime-canaries-20260827"
        art.mkdir(parents=True)
        (art / "frame.png").write_bytes(b"\x89PNG fixture")
        (art / "notes.txt").write_text("text", encoding="utf-8")

    def test_relative_path_inside_the_repo_is_served(self):
        path, status = self.server.preview_path("experiments/runtime-canaries-20260827/frame.png")
        self.assertEqual((status, path.name), (200, "frame.png"))

    def test_unsafe_paths_are_refused_before_any_read(self):
        for bad, code in (("", 400), ("../x.png", 400), ("a/../../x.png", 400), ("/etc/x.png", 400),
                          ("a\\b.png", 400), ("C:/x.png", 400), ("experiments/runtime-canaries-20260827/notes.txt", 415),
                          ("experiments/absent.png", 404)):
            with self.subTest(bad=bad):
                self.assertEqual(self.server.preview_path(bad), (None, code))

    def test_a_link_to_a_sibling_with_the_same_prefix_is_outside(self):
        # A string-prefix check would accept video-pipeline-old for video-pipeline.
        sibling = Path(self.tmp.name) / "video-pipeline-old"
        sibling.mkdir()
        (sibling / "secret.png").write_bytes(b"\x89PNG outside")
        link = self.repo / "linked"
        link_dir(sibling, link)
        try:
            self.assertEqual(self.server.preview_path("linked/secret.png"), (None, 403))
        finally:
            if sys.platform == "win32":
                os.rmdir(link)  # removes the junction, not its target

    def test_handler_streams_the_file_with_its_type(self):
        with mock.patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": ""}):
            resp = self.run_handler(self.server.file_handler,
                                    request("/api/file?path=experiments/runtime-canaries-20260827/frame.png"))
            self.assertIsInstance(resp, web.FileResponse)
            self.assertEqual(resp.headers["Content-Type"], "image/png")
            refused = self.run_handler(self.server.file_handler, request("/api/file?path=..%2Fx.png"))
            self.assertEqual(refused.status, 400)


class Analysis(Base):
    def write_workflow(self, name, graph):
        (self.repo / "pipeline/workflows" / f"{name}.json").write_text(json.dumps(graph), encoding="utf-8")

    def test_timing_figures_come_from_the_workflow_inputs(self):
        self.write_workflow("workflow_video", {
            "1": {"class_type": "EmptyHunyuanLatentVideo", "inputs": {"length": 121, "width": 832, "tiled": True}},
            "2": {"class_type": "KSampler", "inputs": {"steps": 30, "cfg": 6.5, "latent_image": ["1", 0]}},
            "3": {"class_type": "BasicScheduler", "inputs": {"steps": 8}},
            "4": {"class_type": "CreateVideo", "inputs": {"fps": 24.0, "images": ["2", 0]}},
            "5": {"class_type": "Note", "inputs": {"steps": 99}},
        })
        graph = self.server._workflow_summary(self.repo / "pipeline/workflows/workflow_video.json")
        analysis = graph["analysis"]
        self.assertEqual((analysis["num_frames"], analysis["frame_rate"], analysis["duration_seconds"],
                          analysis["total_sampler_steps"]), (121, 24, 5.04, 38))
        names = {(p["node"], p["name"]) for p in analysis["params"]}
        self.assertIn(("2", "cfg"), names)
        self.assertNotIn(("1", "tiled"), names)  # a boolean is not a numeric parameter
        listing = {w["id"]: w for w in self.server._workflows()}
        self.assertEqual(listing["workflow_video"]["duration_seconds"], 5.04)

    def test_a_workflow_without_timing_inputs_reports_none(self):
        analysis = self.server._workflow_summary(self.repo / "pipeline/workflows/workflow_smoke.json")["analysis"]
        self.assertEqual((analysis["num_frames"], analysis["frame_rate"], analysis["duration_seconds"],
                          analysis["total_sampler_steps"]), (None, None, None, None))

    def test_a_non_object_workflow_is_an_error_entry_not_a_crash(self):
        self.write_workflow("workflow_ui_format", [{"nodes": []}])
        listing = {w["id"]: w for w in self.server._workflows()}
        self.assertIn("error", listing["workflow_ui_format"])
        self.assertTrue(listing["workflow_ui_format"]["error"])


class Unavailable(Base):
    def test_a_missing_ledger_is_a_503_json_error(self):
        (self.repo / "configs/programs/youtube-studio-program-v1.json").unlink()
        with mock.patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": ""}):
            resp = self.run_handler(self.server.status_handler, request("/api/status"))
        self.assertEqual(resp.status, 503)
        self.assertIn("unavailable", json.loads(resp.text)["error"])

    def test_a_missing_completion_file_is_optional(self):
        (self.repo / "configs/programs/youtube-studio-completion-v1.json").unlink()
        with mock.patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": ""}):
            resp = self.run_handler(self.server.status_handler, request("/api/status"))
        self.assertEqual((resp.status, json.loads(resp.text)["completion"]), (200, ""))


if __name__ == "__main__":
    unittest.main()
