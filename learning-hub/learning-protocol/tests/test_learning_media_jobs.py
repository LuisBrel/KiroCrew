import copy
import xml.etree.ElementTree as ET
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import learning_media_jobs as jobs
from learning_media_assets import safe_svg
from tests.host_caps import symlink_to

class JobTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        # Resolve the temp root: on macOS /var is a symlink to /private/var, and the
        # tool correctly refuses any symlink component, so an unresolved root failed
        # these tests while the guard was right.
        self.root=Path(self.temp.name).resolve()
        (self.root/"knowledge/learning-hub").mkdir(parents=True, exist_ok=True)
        self.state=self.root/"output/learner-workspaces/learning-hub"
        self.state.mkdir(parents=True, exist_ok=True)
        (self.root/"knowledge/learning-hub/catalog.json").write_text(json.dumps({"courses":
            [{"id": course} for course in ("math-analysis","computer-vision","statistics",
                                              "artificial-intelligence","german","python")], "policy":{}}))
        self.config={"protocol_root":str(self.root),"state_root":str(self.state)}
        self.node={"id":"whole","shape":"rect","x":80,"y":100,"width":250,"height":100,"color":"#C8613A","label":"One whole"}
    def test_authored_family_courses_are_accepted(self):
        """A hard-coded six-course set refused media jobs for the two authored families.

        Observed: COURSES listed only the six original ids, so a video explainer for
        Broad Interdisciplinary Knowledge or Communication & Business Practice, both of
        which the app exposes, was refused as "Unknown course".
        """
        for course in ("interdisciplinary-knowledge", "communication-business", "math-analysis"):
            root, state, media = jobs.roots(self.config, course)
            self.assertEqual(root, self.root)
        self.assertTrue({"interdisciplinary-knowledge", "communication-business"} <= set(jobs.course_ids(self.root)))
        with self.assertRaises(ValueError):
            jobs.roots(self.config, "not-a-course")

    def test_job_lookup_is_course_bound(self):
        identifier="video-"+"a"*24
        folder=self.state/"media-explainers/_jobs"/identifier;folder.mkdir(parents=True)
        jobs.write_json(folder/"status.json",{"course_id":"math-analysis","job_id":identifier,"status":"completed"})
        self.assertEqual(jobs.job_status(self.config,"math-analysis",identifier)["status"],"completed")
        with self.assertRaises(KeyError):jobs.job_status(self.config,"german",identifier)
        with self.assertRaises(ValueError):jobs.job_status(self.config,"math-analysis","../escape")
    def test_symlink_and_missing_state_root_refused(self):
        with self.assertRaises(ValueError):jobs.roots({**self.config,"state_root":str(self.root/"other")},"math-analysis")
        link=self.root/"link";symlink_to(link,self.root)
        with self.assertRaises(ValueError):jobs.checked(link/"output")



    def test_expired_queued_worker_never_renders_or_registers(self):
        identifier="video-"+"c"*24
        folder=self.state/"media-explainers/_jobs"/identifier;folder.mkdir(parents=True)
        jobs.write_json(folder/"status.json",{"course_id":"math-analysis","job_id":identifier,"status":"queued","deadline":0})
        jobs.write_json(folder/"request.json",{"config":self.config,"course_id":"math-analysis","job_id":identifier})
        fd=os.open(folder/"lock",os.O_CREAT|os.O_RDWR,0o600)
        with patch.dict(os.environ,{"LEARNING_MEDIA_LOCK_FD":str(fd)}),patch("register_learning_media.register") as register:
            jobs.run(folder/"request.json")
            register.assert_not_called()
        status=json.loads((folder/"status.json").read_text())
        self.assertEqual(status["status"],"failed")
        # No provider is wired, so the job fails closed without fabricating a video.
        self.assertIn("no video-generation route is connected",status["message"])
        self.assertEqual(sorted(p.name for p in (self.state/"media-explainers").iterdir()),["_jobs"])
        with self.assertRaises(OSError):os.fstat(fd)



    def test_elapsed_job_is_failure_not_completion(self):
        identifier="video-"+"b"*24
        folder=self.state/"media-explainers/_jobs"/identifier;folder.mkdir(parents=True)
        jobs.write_json(folder/"status.json",{"course_id":"math-analysis","job_id":identifier,"status":"running","deadline":0})
        self.assertEqual(jobs.job_status(self.config,"math-analysis",identifier)["status"],"failed")

if __name__=="__main__":unittest.main()
