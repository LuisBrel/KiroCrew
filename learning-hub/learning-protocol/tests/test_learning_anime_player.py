import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from learning_anime_package import html_page, srt_to_vtt

class PlayerTests(unittest.TestCase):
    def lesson(self):
        return {"title":"Mira <script>alert(1)</script>", "scenes":[{"id":"one", "heading":"One <img>", "narration":"A & B </script>"}, {"id":"two", "heading":"Two", "narration":"Second"}]}

    def test_authored_text_cannot_become_html(self):
        page=html_page(self.lesson())
        self.assertNotIn("<img>",page)
        self.assertNotIn("<script>alert(1)",page)
        self.assertIn("A &amp; B &lt;/script&gt;",page)
        self.assertNotIn("autoplay",page)

    def test_chapters_use_measured_offsets_not_guessed_durations(self):
        page=html_page(self.lesson(), {"scenes":[{"id":"one","start":0},{"id":"two","start":12.375}]})
        self.assertIn('"start": 12.375',page)
        self.assertIn('02 · 0:12',page)
        self.assertIn('video.pause()',page)
        self.assertIn('aria-label="Lesson chapters"',page)
        self.assertIn('"start": null',html_page(self.lesson()))

    def test_invalid_times_fail(self):
        for stamp in [-1,float('nan'),True,"1"]:
            with self.assertRaises(ValueError):
                html_page(self.lesson(), {"scenes":[{"id":"one","start":stamp}]})

    def test_caption_conversion_and_markup_escape(self):
        text='1\n00:00:01,200 --> 00:00:03,400\nA <b>tile</b> & a box\n\n2\n00:00:04,000 --> 00:00:05,000\nSecond\n'
        out=srt_to_vtt(text)
        self.assertTrue(out.startswith('WEBVTT\n'))
        self.assertIn('00:00:01.200 --> 00:00:03.400',out)
        self.assertIn('&lt;b&gt;tile&lt;/b&gt; &amp;',out)
        self.assertNotIn('<b>',out)
        with self.assertRaises(ValueError):
            srt_to_vtt('1\n00:00:03,000 --> 00:00:02,000\nBad')

    def test_accessible_local_exercise_and_controls(self):
        page=html_page(self.lesson())
        self.assertIn('id="speed"',page)
        self.assertIn('answer===6',page)
        self.assertIn('18 ÷ 3 = 6',page)
        self.assertIn('6 × 3 = 18',page)
        self.assertIn('audio/narration.vtt',page)
        self.assertIn('aria-live="polite"',page)
        self.assertNotIn('fetch(',page)

if __name__=='__main__': unittest.main()
