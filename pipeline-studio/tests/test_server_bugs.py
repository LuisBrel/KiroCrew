"""Backend bugs found in the 1.2.0 sweep, each pinned by a test written before its fix.

No socket is opened: handlers run against a fixture repository through aiohttp's
mocked requests, as in test_server_routes.py. The proxy signature check and the
repo-escape refusal are not touched by these fixes; test_server_routes.py proves both.
"""
from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_server_routes import Base, link_dir, request  # noqa: E402


def strict_json(text: str):
    """Parse as a browser would: NaN / Infinity are not JSON."""
    def refuse(token):
        raise ValueError(f"not JSON: {token}")
    return json.loads(text, parse_constant=refuse)


class Loopback(Base):
    def call(self, handler, path):
        with mock.patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": ""}):
            return self.run_handler(handler, request(path))


class CanaryListing(Loopback):
    def setUp(self):
        super().setUp()
        self.root = self.repo / "experiments" / "runtime-canaries-20260827"
        self.root.mkdir(parents=True)

    def test_top_level_audio_and_image_files_are_listed(self):
        # /api/file serves wav, mp3, jpg and svg, so the listing must offer them.
        for name in ("voice.wav", "theme.mp3", "still.jpg", "plate.svg", "clip.mp4", "notes.txt"):
            (self.root / name).write_bytes(b"x")
        names = {c["name"] for c in self.server._canaries()}
        self.assertEqual(names, {"voice.wav", "theme.mp3", "still.jpg", "plate.svg", "clip.mp4"})

    def test_a_preview_after_twelve_other_files_is_not_dropped(self):
        run = self.root / "run-01"
        run.mkdir()
        for i in range(13):
            (run / f"log-{i:02d}.txt").write_text("log", encoding="utf-8")
        (run / "z-final.mp4").write_bytes(b"x")
        entry = next(c for c in self.server._canaries() if c["name"] == "run-01")
        self.assertIn("z-final.mp4", entry["artifacts"])

    def test_listings_name_their_repository_folder(self):
        body = strict_json(self.call(self.server.canaries_handler, "/api/canaries").text)
        self.assertEqual(body["root"], "experiments/runtime-canaries-20260827")
        source = strict_json(self.call(self.server.source_work_handler, "/api/source-work").text)
        self.assertEqual(source["root"], "production/mica-silent-beacon/assets/source_work")


class SourceWorkFiles(Loopback):
    def test_every_previewable_file_is_offered(self):
        item = self.repo / "production/mica-silent-beacon/assets/source_work/sw-01"
        item.mkdir(parents=True)
        for name in ("a.png", "b.svg", "c.jpg", "d.webm", "e.wav", "notes.md"):
            (item / name).write_bytes(b"x")
        entry = self.server._source_work()[0]
        self.assertEqual(entry["files"], ["a.png", "b.svg", "c.jpg", "d.webm", "e.wav"])
        self.assertEqual((entry["pngs"], entry["svgs"]), (["a.png"], ["b.svg"]))  # unchanged fields


class WorkflowEdges(Loopback):
    def write(self, name, text):
        (self.repo / "pipeline/workflows" / f"{name}.json").write_text(text, encoding="utf-8")

    def test_prose_that_starts_with_a_node_number_is_not_a_link(self):
        self.write("workflow_prompt", json.dumps({
            "1": {"class_type": "CheckpointLoader", "inputs": {"ckpt_name": "model.safetensors"}},
            "2": {"class_type": "CLIPTextEncode", "inputs": {"text": "1. Wide shot, dusk", "clip": ["1", 1]}},
            "3": {"class_type": "SaveImage", "inputs": {"images": "2.IMAGE"}},
        }))
        graph = self.server._workflow_summary(self.repo / "pipeline/workflows/workflow_prompt.json")
        pairs = sorted((e["from"], e["to"], e["input"]) for e in graph["edges"])
        self.assertEqual(pairs, [("1", "2", "clip"), ("2", "3", "images")])

    def test_non_finite_numbers_still_answer_valid_json(self):
        self.write("workflow_nan", '{"1": {"class_type": "CreateVideo", "inputs": {"fps": Infinity, "cfg": NaN, "length": 49}}}')
        listing = strict_json(self.call(self.server.workflows_handler, "/api/workflows").text)
        entry = {w["id"]: w for w in listing["workflows"]}["workflow_nan"]
        self.assertEqual((entry["num_frames"], entry["frame_rate"], entry["duration_seconds"]), (49, None, None))
        detail = strict_json(self.call(self.server.workflows_handler, "/api/workflows?id=workflow_nan").text)
        self.assertEqual(detail["node_count"], 1)

    def test_a_file_the_detail_route_refuses_is_listed_as_an_error(self):
        self.write("my workflow", json.dumps({"1": {"class_type": "Load"}}))
        listing = {w["id"]: w for w in self.server._workflows()}
        self.assertIsNone(self.server.workflow_path("my workflow"))
        self.assertTrue(listing["my workflow"].get("error"))


class ReviewFindings(Loopback):
    """Found by the 1.2.0 read-only review (S/review-findings.md), each written before its fix."""

    def ledger(self, text):
        (self.repo / "configs/programs/youtube-studio-program-v1.json").write_text(text, encoding="utf-8")

    def write(self, name, text):
        (self.repo / "pipeline/workflows" / f"{name}.json").write_text(text, encoding="utf-8")

    def test_null_ledger_lists_answer_200_not_500(self):
        self.ledger(json.dumps({"status": "active", "immediate_tranche": None, "milestones": 5,
                                "workstreams": [None, {"id": "w1"}]}))
        resp = self.call(self.server.status_handler, "/api/status")
        self.assertEqual(resp.status, 200)
        body = strict_json(resp.text)
        self.assertEqual((body["tranche_total"], body["milestones"], [w["id"] for w in body["workstreams"]]), (0, [], ["w1"]))

    def test_a_lone_surrogate_in_a_workflow_still_answers_json(self):
        self.write("workflow_surrogate", '{"1": {"class_type": "CLIPTextEncode", "inputs": {"text": "bad \\ud800 text"}}}')
        resp = self.call(self.server.workflows_handler, "/api/workflows?id=workflow_surrogate")
        self.assertEqual(resp.status, 200)
        strict_json(resp.text)

    def test_an_overflowing_number_does_not_blank_the_listing(self):
        self.write("workflow_huge", '{"1": {"class_type": "CreateVideo", "inputs": {"fps": 1e400, "length": 1%s}}}' % ("0" * 400))
        resp = self.call(self.server.workflows_handler, "/api/workflows")
        self.assertEqual(resp.status, 200)
        entry = {w["id"]: w for w in strict_json(resp.text)["workflows"]}["workflow_huge"]
        self.assertEqual((entry["frame_rate"], entry["duration_seconds"]), (None, None))

    def test_a_file_name_input_is_not_a_link(self):
        self.write("workflow_files", json.dumps({
            "1": {"class_type": "LoadImage", "inputs": {"image": "keyframe.png"}},
            "2": {"class_type": "LoadImage", "inputs": {"image": "1.png", "mask": "1.PNG"}},
            "3": {"class_type": "SaveImage", "inputs": {"images": "2.IMAGE", "other": "1.0"}},
        }))
        graph = self.server._workflow_summary(self.repo / "pipeline/workflows/workflow_files.json")
        self.assertEqual(sorted((e["from"], e["to"], e["input"]) for e in graph["edges"]),
                         [("1", "3", "other"), ("2", "3", "images")])

    def test_deeply_nested_workflow_is_an_error_entry_not_a_500(self):
        self.write("workflow_deep", "[" * 100000 + "]" * 100000)
        resp = self.call(self.server.workflows_handler, "/api/workflows")
        self.assertEqual(resp.status, 200)
        self.assertTrue({w["id"]: w for w in strict_json(resp.text)["workflows"]}["workflow_deep"]["error"])

    def test_a_nul_byte_in_a_preview_path_is_a_400(self):
        resp = self.call(self.server.file_handler, "/api/file?path=a%00.png")
        self.assertEqual(resp.status, 400)

    def test_a_malformed_completion_file_does_not_hide_the_ledger(self):
        (self.repo / "configs/programs/youtube-studio-completion-v1.json").write_text("[1, 2]", encoding="utf-8")
        resp = self.call(self.server.status_handler, "/api/status")
        self.assertEqual((resp.status, strict_json(resp.text)["completion"]), (200, ""))

    def test_a_folder_named_like_a_workflow_is_not_listed(self):
        (self.repo / "pipeline/workflows/notes.json").mkdir()
        self.assertNotIn("notes", {w["id"] for w in self.server._workflows()})

    def test_a_workflow_link_leading_outside_the_repo_is_not_read(self):
        # Like /api/file, a workflow reached through a link that leads out of the
        # checkout is refused. A directory junction needs no privilege on Windows.
        outside = Path(self.tmp.name) / "outside-workflows"
        outside.mkdir()
        (outside / "workflow_secret.json").write_text(json.dumps({"1": {"class_type": "Secret"}}), encoding="utf-8")
        wf = self.repo / "pipeline/workflows"
        for f in wf.iterdir():
            f.unlink()
        wf.rmdir()
        link_dir(outside, wf)
        try:
            self.assertIsNone(self.server.workflow_path("workflow_secret"))
            self.assertNotIn("Secret", self.call(self.server.workflows_handler, "/api/workflows?id=workflow_secret").text)
        finally:
            if sys.platform == "win32":
                os.rmdir(wf)


class PreviewHeaders(Loopback):
    def setUp(self):
        super().setUp()
        art = self.repo / "experiments" / "runtime-canaries-20260827"
        art.mkdir(parents=True)
        (art / "plate.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
                                       encoding="utf-8")
        (art / "frame.png").write_bytes(b"\x89PNG fixture")

    def test_an_svg_opened_on_its_own_cannot_run_script(self):
        resp = self.call(self.server.file_handler, "/api/file?path=experiments/runtime-canaries-20260827/plate.svg")
        self.assertEqual(resp.headers["Content-Type"], "image/svg+xml")
        csp = resp.headers.get("Content-Security-Policy", "")
        self.assertIn("sandbox", csp)
        self.assertIn("default-src 'none'", csp)
        self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")

    def test_every_preview_is_served_nosniff(self):
        resp = self.call(self.server.file_handler, "/api/file?path=experiments/runtime-canaries-20260827/frame.png")
        self.assertEqual((resp.headers["Content-Type"], resp.headers.get("X-Content-Type-Options")),
                         ("image/png", "nosniff"))


if __name__ == "__main__":
    unittest.main()
