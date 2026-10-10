"""Registration binds existing candidate bytes without changing acceptance or progress."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import register_learning_media as media
from tests.host_caps import symlink_or_reason


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        probe=patch("learning_video_policy.probe_video")
        probe.start();self.addCleanup(probe.stop)
        # Every register() call passes self.root explicitly, so a plain temp root suffices.
        self.temp = tempfile.TemporaryDirectory(prefix="_register-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "knowledge").mkdir()
        self.source = self.root / "knowledge/unit.txt"
        self.source.write_text("Reviewed concept source.")

    def bundle(self, identifier="lesson-one"):
        bundle = self.root / "output/media-explainers" / identifier
        (bundle / "audio").mkdir(parents=True)
        (bundle / "explanation.mp4").write_bytes(b"candidate-video-bytes")
        (bundle / "renderer_source.py").write_text("# Retained renderer")
        (bundle / "audio/narration.wav").write_bytes(b"retained-audio")
        (bundle / "audio/narration.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nA concept.\n")
        refs = [{"path":"knowledge/unit.txt", "sha256":media.digest(self.source)}]
        lesson = {"course_id":"math-analysis", "title":"Fractions", "source_refs":refs}
        (bundle / "lesson.json").write_text(json.dumps(lesson))
        manifest = {"status":"candidate", "production_accepted":False, "source_refs":refs,
            "video_sha256":media.digest(bundle / "explanation.mp4"), "lesson_sha256":media.digest(bundle / "lesson.json"),
            "renderer_sha256":media.digest(bundle / "renderer_source.py"), "narration_sha256":media.digest(bundle / "audio/narration.wav")}
        prompt=bundle/"generation-prompt.txt";prompt.write_text("Synthetic fixture only; not a model run.")
        receipt={"schema_version":1,"method":"video-generation-model","model_id":"fixture-only","model_revision":"fixture-v1","prompt_sha256":media.digest(prompt),"final_video_sha256":manifest["video_sha256"],"clips":[{"path":"explanation.mp4","sha256":manifest["video_sha256"]}]}
        receipt_path=bundle/"generation-receipt.json";receipt_path.write_text(json.dumps(receipt))
        manifest["visual_generation"]={"method":"video-generation-model","receipt_path":"generation-receipt.json","receipt_sha256":media.digest(receipt_path)}
        (bundle / "manifest.json").write_text(json.dumps(manifest))
        return bundle

    def test_register_and_identical_retry_are_idempotent_and_do_not_promote(self):
        bundle = self.bundle()
        result = media.register(bundle, self.root)
        self.assertTrue(result["registered"])
        catalog_path = bundle.parent / "catalog.json"
        previous = catalog_path.read_bytes()
        self.assertTrue(media.register(bundle, self.root)["idempotent"])
        self.assertEqual(catalog_path.read_bytes(), previous)
        catalog=json.loads(previous)
        self.assertEqual(catalog["version"], 1)
        self.assertEqual(catalog["items"][0]["sha256"], media.digest(bundle / "explanation.mp4"))
        self.assertEqual(catalog["items"][0]["status"], "candidate")
        self.assertFalse(catalog["items"][0]["production_accepted"])
        self.assertFalse((self.root / ".learning-state").exists())

    def test_changed_duplicate_is_refused_even_with_updated_manifest(self):
        bundle = self.bundle(); media.register(bundle, self.root)
        before = (bundle.parent / "catalog.json").read_bytes()
        (bundle / "explanation.mp4").write_bytes(b"replacement")
        manifest=json.loads((bundle / "manifest.json").read_text());manifest["video_sha256"]=media.digest(bundle / "explanation.mp4")
        rp=bundle/"generation-receipt.json";receipt=json.loads(rp.read_text())
        receipt["final_video_sha256"]=manifest["video_sha256"];receipt["clips"][0]["sha256"]=manifest["video_sha256"]
        rp.write_text(json.dumps(receipt));manifest["visual_generation"]["receipt_sha256"]=media.digest(rp)
        (bundle / "manifest.json").write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError,"different content"): media.register(bundle, self.root)
        self.assertEqual((bundle.parent / "catalog.json").read_bytes(), before)

    def test_changed_source_and_missing_captions_fail(self):
        bundle = self.bundle(); self.source.write_text("Changed")
        with self.assertRaisesRegex(ValueError,"Hash mismatch"): media.register(bundle,self.root)
        self.source.write_text("Reviewed concept source.")
        (bundle / "audio/narration.srt").unlink()
        with self.assertRaisesRegex(ValueError,"missing"): media.register(bundle,self.root)
        self.assertFalse((bundle.parent / "catalog.json").exists())

    def test_path_escape_symlink_and_video_budget_fail(self):
        bundle=self.bundle()
        for bad in ["../escape", "bad_id", "bad-", "-bad", "bad--id"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError): media.register("output/media-explainers/"+bad,self.root)
        no_symlink = symlink_or_reason(bundle / "unused-link", self.source)
        if not no_symlink:
            with self.assertRaisesRegex(ValueError,"symlink"): media.register(bundle,self.root)
            (bundle / "unused-link").unlink()
        with (bundle / "explanation.mp4").open("wb") as stream: stream.truncate(25*1024*1024+1)
        with self.assertRaisesRegex(ValueError,"25 MiB"): media.register(bundle,self.root)
        if no_symlink: self.skipTest(no_symlink)  # the budget check above still ran

    def test_unknown_course_and_promoted_manifest_fail(self):
        bundle=self.bundle()
        lesson=json.loads((bundle / "lesson.json").read_text());lesson["course_id"]="other-project"
        (bundle / "lesson.json").write_text(json.dumps(lesson))
        with self.assertRaisesRegex(ValueError,"six"): media.register(bundle,self.root)
        manifest=json.loads((bundle / "manifest.json").read_text());manifest["production_accepted"]=True
        (bundle / "manifest.json").write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError,"unpromoted"): media.register(bundle,self.root)

    def test_catalog_item_and_byte_limits_preserve_existing_bytes(self):
        bundle=self.bundle();catalog=bundle.parent / "catalog.json"
        catalog.write_text(json.dumps({"version":1,"items":[{"id":f"prior-{i}"} for i in range(100)]}))
        before=catalog.read_bytes()
        with self.assertRaisesRegex(ValueError,"100 items"):media.register(bundle,self.root)
        self.assertEqual(catalog.read_bytes(),before)
        catalog.write_text(json.dumps({"version":1,"items":[{"id":"prior","title":"x"*(128*1024-150)}]}))
        before=catalog.read_bytes()
        self.assertLess(len(before),128*1024)
        with self.assertRaisesRegex(ValueError,"128 KiB"):media.register(bundle,self.root)
        self.assertEqual(catalog.read_bytes(),before)

    def test_concurrent_appends_preserve_both_records(self):
        one=self.bundle("lesson-one");two=self.bundle("lesson-two")
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda p:media.register(p,self.root), [one,two]))
        catalog=json.loads((one.parent / "catalog.json").read_text())
        self.assertEqual({item["id"] for item in catalog["items"]},{"lesson-one","lesson-two"})
        self.assertFalse(list(one.parent.glob(".catalog-*.tmp")))

if __name__ == "__main__": unittest.main()
