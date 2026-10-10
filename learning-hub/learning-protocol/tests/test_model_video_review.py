import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_model_video_review as player

class ModelReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        variants = []
        for i in range(2):
            clip = self.root / (str(i) + ".mp4"); clip.write_bytes(b"unit-fixture-" + bytes([i]))
            prompt = self.root / (str(i) + ".txt"); prompt.write_text("fixture prompt")
            variants.append(dict(label=str(i), video=clip.name, sha256=player.digest(clip),
                                 prompt=prompt.name, prompt_sha256=player.digest(prompt),
                                 raw_video=clip.name, raw_sha256=player.digest(clip), edit="none",
                                 review="candidate", review_note="Synthetic unit fixture"))
        self.data = dict(schema_version=1, production_accepted=False, method="video-generation-model",
                         model_id="fixture", model_revision="fixture",
                         topics=[dict(title="A", question="Q", explanation="Why", text_alternative="Text",
                                      source_note="Fixture", variants=variants,
                                      quiz=dict(question="Q", choices=["a", "b"], answer=0, why="Reason"))])

    def valid(self):
        with patch.object(player, "probe_video"):
            return player.validate(self.data, self.root)

    def test_tampered_clip_rejected(self):
        (self.root / "0.mp4").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "hash"): self.valid()

    def test_tampered_prompt_rejected(self):
        (self.root / "0.txt").write_text("changed")
        with self.assertRaisesRegex(ValueError, "Prompt hash"): self.valid()

    def test_escape_rejected(self):
        self.data["topics"][0]["variants"][0]["video"] = "../outside.mp4"
        with self.assertRaises(ValueError): self.valid()

    def test_duplicate_outcome_rejected(self):
        self.data["topics"][0]["variants"][1] = copy.deepcopy(self.data["topics"][0]["variants"][0])
        with self.assertRaisesRegex(ValueError, "Distinct"): self.valid()

    def test_false_approval_rejected(self):
        self.data["production_accepted"] = True
        with self.assertRaises(ValueError): self.valid()

    def test_drawing_provenance_rejected(self):
        self.data["method"] = "canvas"
        with self.assertRaises(ValueError): self.valid()

    def test_missing_answer_reason_rejected(self):
        self.data["topics"][0]["quiz"]["why"] = ""
        with self.assertRaises(ValueError): self.valid()

    def test_payload_cannot_close_script(self):
        self.data["topics"][0]["title"] = "</script><script>alert(1)</script>"
        path = self.root / "bundle.json"; path.write_text(json.dumps(self.data))
        with patch.object(player, "probe_video"):
            result = player.build(path).read_text()
        self.assertNotIn("</script><script>alert(1)", result)
        self.assertIn("\\u003c/script>", result)
        with patch.object(player, "probe_video"), self.assertRaisesRegex(ValueError, "overwrite"):
            player.build(path)

if __name__ == "__main__":
    unittest.main()
