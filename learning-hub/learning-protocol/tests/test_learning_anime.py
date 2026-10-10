import json
import math
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import learning_anime_render as a
import learning_anime_package as p

class AnimeCandidateTests(unittest.TestCase):



    def test_transcript_escapes_all_authored_text(self):
        page=p.html_page({"title":"<script>","scenes":[{"heading":"A & B","narration":"<img src=x>"}]})
        self.assertIn("&lt;script&gt;",page)
        self.assertIn("A &amp; B",page)
        self.assertIn("&lt;img src=x&gt;",page)
        self.assertNotIn("<img src=x>",page)

    def test_packaging_rejects_escape_before_write(self):
        with self.assertRaises(ValueError):
            p.package(ROOT/"output/nonexistent",ROOT/"output/media-explainers/../../../escape")
        with self.assertRaises(ValueError):
            p.package(ROOT/"output/nonexistent",ROOT/"output/media-explainers/nested/escape")

if __name__=="__main__":unittest.main()
