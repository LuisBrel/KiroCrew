"""Owner policy has no drawing fallback and no admission side effects."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import learning_media_jobs as jobs
import learning_media_render as render
import learning_anime_render as anime
import learning_anime_package as package
from . import test_register_learning_media as fixtures
import register_learning_media as media
from learning_video_policy import probe_video

class VideoPolicyTests(unittest.TestCase):
    def test_all_course_requests_stop_without_state_or_process(self):
        with tempfile.TemporaryDirectory() as directory:
            # Resolve the temp root (on macOS /var is a symlink and the job paths are
            # correctly rejected if any component is one) and give the fixture the
            # catalog the course set is derived from.
            root=Path(directory).resolve()
            (root/"knowledge/learning-hub").mkdir(parents=True)
            (root/"knowledge/learning-hub/catalog.json").write_text(json.dumps({"courses":
                [{"id": course} for course in ("math-analysis","computer-vision","statistics",
                                               "artificial-intelligence","german","python")], "policy":{}}))
            state=root/"learner-state";state.mkdir()
            config={"protocol_root":str(root),"state_root":str(state)}
            with patch("subprocess.Popen") as launch, patch("learning_hub.LearningHub") as hub:
                for course in jobs.course_ids(root):
                    with self.subTest(course=course),self.assertRaisesRegex(ValueError,"video-generation model"):
                        jobs.create_job(config,course,"artifact-example")
                launch.assert_not_called();hub.assert_not_called()
            self.assertEqual(sorted(p.name for p in root.iterdir()),["knowledge","learner-state"])
    def test_direct_and_worker_drawing_routes_are_retired(self):
        with tempfile.TemporaryDirectory() as directory:
            dest=Path(directory)/"output"
            with patch("subprocess.Popen") as launch,patch.object(render,"synthesize") as speech:
                operations=[
                    lambda:render.build("missing.json",dest,"Samantha","en"),
                    lambda:anime.build(dest),
                    lambda:package.package("missing",dest),
                    lambda:render.frame({}, {}, 0,0,0),
                    lambda:jobs.make_svg({"nodes":[]}),
                    lambda:jobs.materialize_lesson(Path(directory),dest,"statistics","video-test"),
                ]
                for operation in operations:
                    with self.assertRaisesRegex(ValueError,"video-generation model"):operation()
                launch.assert_not_called();speech.assert_not_called()
            self.assertFalse(dest.exists())

class ProvenancePolicyTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.RegistrationTests();self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
    def test_legacy_or_self_labelled_media_cannot_enter_catalog(self):
        bundle=self.fixture.bundle();path=bundle/"manifest.json";original=json.loads(path.read_text())
        for value in (None,{"method":"scripted"},{"method":"video-generation-model"}):
            manifest={**original,"visual_generation":value};path.write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):media.register(bundle,self.fixture.root)
            self.assertFalse((bundle.parent/"catalog.json").exists())
    def test_changed_prompt_or_raw_clip_refused_before_catalog(self):
        bundle=self.fixture.bundle();prompt=bundle/"generation-prompt.txt";original=prompt.read_bytes()
        prompt.write_text("Changed prompt")
        with self.assertRaisesRegex(ValueError,"Hash mismatch"):media.register(bundle,self.fixture.root)
        prompt.write_bytes(original)
        receipt=bundle/"generation-receipt.json";data=json.loads(receipt.read_text());data["clips"][0]["sha256"]="0"*64
        receipt.write_text(json.dumps(data))
        manifest=bundle/"manifest.json";value=json.loads(manifest.read_text());value["visual_generation"]["receipt_sha256"]=media.digest(receipt);manifest.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,"Hash mismatch"):media.register(bundle,self.fixture.root)
        self.assertFalse((bundle.parent/"catalog.json").exists())

class ProbeTests(unittest.TestCase):
    def test_probe_requires_positive_video_stream_and_bounded_process(self):
        import subprocess
        cases=[
            {"streams":[{"codec_type":"audio"}],"format":{"duration":"1"}},
            {"streams":[{"codec_type":"video","width":1280,"height":720}],"format":{"duration":"nan"}},
            {"streams":[{"codec_type":"video","width":0,"height":720}],"format":{"duration":"1"}},
        ]
        for data in cases:
            with patch("subprocess.run") as run:
                run.return_value.stdout=json.dumps(data)
                with self.assertRaises(ValueError):probe_video(Path("clip.mp4"))
                self.assertEqual(run.call_args.kwargs["timeout"],15)
        with patch("subprocess.run") as run:
            run.return_value.stdout=json.dumps({"streams":[{"codec_type":"video","width":1280,"height":720}],"format":{"duration":"1"}})
            probe_video(Path("clip.mp4"))
        with patch("subprocess.run",side_effect=subprocess.TimeoutExpired("ffprobe",15)):
            with self.assertRaises(ValueError):probe_video(Path("clip.mp4"))

    def test_arbitrary_prompt_file_cannot_satisfy_clip_requirement(self):
        fixture=fixtures.RegistrationTests();fixture.setUp()
        try:
            bundle=fixture.bundle();rp=bundle/"generation-receipt.json"
            receipt=json.loads(rp.read_text());receipt["clips"]=[{"path":"generation-prompt.txt","sha256":media.digest(bundle/"generation-prompt.txt")}]
            rp.write_text(json.dumps(receipt));mp=bundle/"manifest.json";manifest=json.loads(mp.read_text())
            manifest["visual_generation"]["receipt_sha256"]=media.digest(rp);mp.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError,"video files"):media.register(bundle,fixture.root)
            self.assertFalse((bundle.parent/"catalog.json").exists())
        finally:fixture.doCleanups()
