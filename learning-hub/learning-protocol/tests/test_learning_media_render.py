import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import learning_media_render as m

class RendererTests(unittest.TestCase):
    def setUp(self):
        self.path=m.ROOT/"assets/learning-media/fraction-division.lesson.json"
        self.lesson=json.loads(self.path.read_text())
    def test_source_hash_change_refused(self):
        self.lesson['source_refs'][0]['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'Source changed'):m.validate(self.lesson)
    def test_unsupported_visual_and_duplicate_scene_refused(self):
        for mode in ('kind','duplicate'):
            l=copy.deepcopy(self.lesson)
            if mode=='kind':l['scenes'][0]['kind']='run-arbitrary-html'
            else:l['scenes'][1]['id']=l['scenes'][0]['id']
            with self.assertRaises(ValueError):m.validate(l)
    def test_retired_renderer_refused_before_audio_or_output(self):
        self.lesson['scenes'][0]['lines']=['W'*140]
        # build() refuses before touching its output, so a plain temp dir keeps the real output/ untouched.
        with tempfile.TemporaryDirectory(prefix='_render-test-') as d:
            p=Path(d)/'lesson.json';p.write_text(json.dumps(self.lesson));out=Path(d)/'render'
            with patch.object(m,'synthesize') as audio:
                with self.assertRaisesRegex(ValueError,'video-generation model'):m.build(p,out,'Samantha','en')
                audio.assert_not_called();self.assertFalse(out.exists())
    def test_unsafe_output_and_invalid_cadence_refused(self):
        with self.assertRaises(ValueError):m.build(self.path,'/tmp/learning-output','Samantha','en')
        with self.assertRaises(ValueError):m.build(self.path,m.ROOT/'output/x','Samantha','en',fps=0)

if __name__=='__main__':unittest.main()
