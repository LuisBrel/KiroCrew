"""Small authored examples: content arithmetic and immutable asset bindings."""
import hashlib
import io
import json
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "assets/learning-media/course-starters"

class CourseStarterTests(unittest.TestCase):
    def test_six_source_bound_finite_lessons(self):
        files = list(BASE.glob("*/lesson.json"))
        self.assertEqual(len(files), 6)
        allowed = {"svg", "g", "rect", "circle", "ellipse", "line", "polyline", "polygon", "path", "text", "tspan"}
        for file in files:
            lesson = json.loads(file.read_text())
            self.assertEqual(len(lesson["scenes"]), 4)
            words = sum(len(s["narration"].split()) for s in lesson["scenes"])
            self.assertTrue(90 <= words <= 150, (file, words))
            for ref in lesson["source_refs"]:
                self.assertEqual(ref["scope"], "supplemental-authored")
                self.assertEqual(hashlib.sha256((ROOT/ref["path"]).read_bytes()).hexdigest(), ref["sha256"])
            for scene in lesson["scenes"]:
                self.assertEqual(scene["kind"], "asset")
                self.assertLessEqual(len(scene["lines"]), 2)
                self.assertEqual(scene["visual_assets"][0]["at"], 0)
                for asset in scene["visual_assets"]:
                    path = ROOT/asset["path"]
                    self.assertTrue(path.resolve().is_relative_to(BASE.resolve()))
                    self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), asset["sha256"])
                    tree = ET.fromstring(path.read_text())
                    self.assertEqual(tree.get("viewBox"), "0 0 710 235")
                    self.assertTrue(asset["alt"])
                    for node in tree.iter():
                        self.assertIn(node.tag.split("}")[-1], allowed)
                        self.assertFalse(any(k.startswith("on") or "href" in k for k in node.attrib))
                        if node.tag.endswith("text"):
                            self.assertGreaterEqual(float(node.get("font-size")), 20)

    def test_math_and_storage_examples(self):
        self.assertEqual(Fraction(2,5)*Fraction(5,2), 1)
        result = Fraction(3,4)/Fraction(2,5)
        self.assertEqual(result, Fraction(15,8))
        self.assertEqual(result*Fraction(2,5), Fraction(3,4))
        self.assertEqual(Fraction(3,7)*Fraction(7,3), 1)
        self.assertEqual(3*2*3*8//8, 18)
        self.assertEqual(4*2*1*8//8, 8)
        self.assertEqual(Fraction(sum([2,4,6]),3), 4)
        self.assertEqual(Fraction(sum([3,5,10]),3), 6)
        self.assertEqual(Fraction(sum([2,3]),2), Fraction(5,2))

    def test_authored_python_code(self):
        lesson = json.loads((BASE/"python/lesson.json").read_text())
        # Execute only these repository-authored exact examples, never imported source.
        for key in ("code", "practice_code"):
            out = io.StringIO()
            with redirect_stdout(out):
                exec(compile(lesson["teaching_code"][key], "<authored-loop-example>", "exec"), {"__builtins__": {"print": print}})
            self.assertEqual(out.getvalue(), "5\n")
        code = lesson["teaching_code"]["code"].replace("[2, 3]", "[]")
        out = io.StringIO()
        with redirect_stdout(out):
            exec(compile(code, "<authored-empty-loop>", "exec"), {"__builtins__": {"print": print}})
        self.assertEqual(out.getvalue(), "0\n")

if __name__ == "__main__":
    unittest.main()
