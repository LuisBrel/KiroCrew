import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import learning_media_assets as a
import learning_media_render as render
from tests.host_caps import symlink_to

VALID=b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 710 235"><rect x="2" y="2" width="80" height="40" fill="#C8613A"/><text x="5" y="30" font-size="22">One group</text></svg>'

class AssetTests(unittest.TestCase):
    def setUp(self):
        # Resolve the temp root: macOS /var is a symlink and load_states() correctly
        # refuses any SVG path with a symlink component.
        self.temp=tempfile.TemporaryDirectory(prefix="_asset-test-")
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve();(self.root/"assets/learning-media").mkdir(parents=True)
        self.path=self.root/"assets/learning-media/one.svg";self.path.write_bytes(VALID)
        self.row={"path":"assets/learning-media/one.svg","sha256":hashlib.sha256(VALID).hexdigest(),"at":0,"alt":"A single orange group."}
    def test_safe_svg_rasterizes_and_states_switch_without_tween(self):
        states=a.load_states(self.root,{"visual_assets":[self.row,{**self.row,"at":.5,"alt":"Second explanation."}]})
        self.assertEqual(a.state_at(states,.49)["alt"],self.row["alt"])
        self.assertEqual(a.state_at(states,.5)["alt"],"Second explanation.")
        self.assertTrue(render.png(states[0]["svg"]).startswith(b"\x89PNG"))
    def test_script_external_content_and_entities_refused(self):
        for raw in [VALID.replace(b"<rect",b'<script>bad</script><rect'),VALID.replace(b'<rect',b'<image href="https://example.com/x"/><rect'),VALID.replace(b'fill="#C8613A"',b'fill="url(file:///secret)"'),b'<!DOCTYPE svg>'+VALID,VALID.replace(b'width="80"',b'width="nan"'),VALID.replace(b'<rect',b'<foreignObject/><rect'),VALID.replace(b'<rect',b'<path d="M 1e999 0 L 1 2"/><rect')]:
            with self.subTest(raw=raw),self.assertRaises(ValueError):a.safe_svg(raw)
    def test_hash_path_and_symlink_refused(self):
        for path in ["../outside.svg","/tmp/x.svg","knowledge/note.svg"]:
            with self.assertRaises(ValueError):a.load_states(self.root,{"visual_assets":[{**self.row,"path":path}]})
        with self.assertRaisesRegex(ValueError,"hash"):a.load_states(self.root,{"visual_assets":[{**self.row,"sha256":"0"*64}]})
        link=self.path.with_name("link.svg");symlink_to(link, self.path)
        with self.assertRaisesRegex(ValueError,"symlink"):a.load_states(self.root,{"visual_assets":[{**self.row,"path":"assets/learning-media/link.svg"}]})
    def test_missing_or_ambiguous_state_timing_refused(self):
        for rows in [[],[{**self.row,"at":.1}],[self.row,{**self.row,"at":0}],[self.row,{**self.row,"at":1}],[{**self.row,"at":float("nan")}],[{**self.row,"alt":""}]]:
            with self.assertRaises(ValueError):a.load_states(self.root,{"visual_assets":rows})

if __name__=="__main__":unittest.main()
