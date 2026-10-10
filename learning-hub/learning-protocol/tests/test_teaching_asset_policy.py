"""Verify policy reaches actual authoring output and external tutor prompts."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import prepare_synthesis_job as synthesis
import teaching_asset_policy as policy
import tutor_handoff as tutor


class TeachingAssetPolicyTests(unittest.TestCase):
    def setUp(self):
        # A plain temp root: every path below is rooted at self.root (synthesis.ROOT and policy.ROOT are
        # patched to it where needed), so nothing is created inside the real LP output/.
        self.temp=tempfile.TemporaryDirectory(prefix="_asset-policy-test-")
        self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)

    def test_generated_synthesis_job_contains_policy_and_retains_source_only_mode(self):
        course=self.root/"input/example";course.mkdir(parents=True)
        (course/"COURSE_PROJECT.md").write_text("Diagnostic test course")
        intake=self.root/"output/example/assets/intake";intake.mkdir(parents=True)
        (intake/"manifest.json").write_text(json.dumps({"sources":[{"path":"notes.md","type":"md","status":"accepted"}]}))
        with patch.object(synthesis,"ROOT",self.root),patch.object(sys,"argv",["prepare_synthesis_job.py","example"]),redirect_stdout(io.StringIO()):
            self.assertEqual(synthesis.main(),0)
        path=self.root/"output/example/assets/authoring/synthesis-job.md"
        self.assertIn(policy.asset_teaching_guidance(),path.read_text())
        job=json.loads(path.with_suffix(".json").read_text())
        self.assertEqual(job["asset_selection_policy"],policy.POLICY_PATH)
        self.assertEqual(job["grounding_mode"],"source_only")
        self.assertEqual(job["research_authorization"],"")

    def test_each_existing_program_handoff_receives_policy_without_progress_mutation(self):
        context={"roadmap_version":"test","exact_next_action":"One diagnostic","active_topics":[],"due_reviews":[],"active_misconceptions":[]}
        for program_id in ["german-a1-b2","python-zero-to-ai"]:
            with self.subTest(program=program_id),patch.object(tutor,"load_json",return_value={"learner_id":"fixture"}),patch.object(tutor,"status_context",return_value=context),patch.object(tutor,"atomic_write_json") as writes:
                prompt=tutor.start_prompt(self.root,program_id)
                self.assertIn(policy.asset_teaching_guidance(),prompt)
                self.assertIn("proposal until the learner confirms",prompt)
                self.assertIn(program_id,prompt)
                writes.assert_not_called()

    def test_missing_shared_policy_does_not_silently_omit_guidance(self):
        with patch.object(policy,"ROOT",self.root),self.assertRaises(FileNotFoundError):
            policy.asset_teaching_guidance()

if __name__ == "__main__":unittest.main()
