"""Private evidence previews must not browse, publish, or follow unsafe paths."""
from pathlib import Path
from unittest.mock import patch
import importlib.util
import hashlib
import json
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location('review_evidence', SCRIPTS / 'review_evidence.py')
review = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(review)
RUN = '20261126T155236186702Z'


def entry(text, **values):
    return {'text': text, 'text_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(), **values}


class ReviewTests(unittest.TestCase):
    def test_list_identifies_sources_without_model_calls(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(review.radar, 'STATE', Path(tmp)), \
             patch.object(review.radar, 'detect_post_language', return_value='en'), \
             patch.object(review.radar, 'request_model') as model:
            folder = Path(tmp) / 'evidence' / RUN; folder.mkdir(parents=True)
            bad = entry('original'); bad['text'] = 'changed'
            (folder / 'posts.json').write_text(json.dumps([entry('English model news', post_link='javascript:bad', image=None), bad]))
            result = review.list_items(RUN)
            self.assertEqual(result['items'][0]['item'], 1)
            self.assertEqual(result['items'][0]['excerpt'], 'English model news')
            self.assertIsNone(result['items'][0]['post_link'])
            self.assertEqual(result['items'][1], {'item': 2, 'available': False})
            model.assert_not_called()

    def test_preview_is_read_only_and_marks_image_fallback(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(review.radar, 'STATE', Path(tmp)), \
             patch.object(review.radar, 'detect_post_language', return_value='en'), \
             patch.object(review.radar, 'request_model', return_value={'subject': 'Model', 'summary': 'Summary', 'why_interesting': 'Reason', '_image_timeout_fallback': 'yes'}) as model, \
             patch.object(review.radar, 'classify', return_value='AI model release'), \
             patch.object(review.radar, 'assess', return_value={'category': 'AI model release', 'relevance': 'relevant'}), \
             patch.object(review.radar, 'publish_artifact') as publisher, patch.object(review.radar, 'capture') as capture:
            folder = Path(tmp) / 'evidence' / RUN; folder.mkdir(parents=True)
            (folder / '0.png').write_bytes(b'fixture')
            (folder / 'posts.json').write_text(json.dumps([entry('English model news', post_link='javascript:bad', image='0.png')]))
            (folder / 'index.json').write_text(json.dumps([{'image': '0.png', 'post_link': None, 'sha256': hashlib.sha256(b'fixture').hexdigest()}]))
            before = {p.name: p.read_bytes() for p in folder.iterdir()}
            result = review.preview(RUN, 1)
            self.assertTrue(result['preview_only'])
            self.assertIsNone(result['post_link'])
            self.assertFalse(result['image_analyzed'])
            self.assertEqual(model.call_args.args[1], folder / '0.png')
            self.assertEqual({p.name: p.read_bytes() for p in folder.iterdir()}, before)
            publisher.assert_not_called(); capture.assert_not_called()

    def test_rejects_changed_image_before_model_call(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(review.radar, 'STATE', Path(tmp)), \
             patch.object(review.radar, 'detect_post_language', return_value='en'), \
             patch.object(review.radar, 'request_model') as model:
            folder = Path(tmp) / 'evidence' / RUN; folder.mkdir(parents=True)
            (folder / '0.png').write_bytes(b'changed image')
            (folder / 'posts.json').write_text(json.dumps([entry('English model news', post_link=None, image='0.png')]))
            (folder / 'index.json').write_text(json.dumps([{'image': '0.png', 'post_link': None, 'sha256': hashlib.sha256(b'original').hexdigest()}]))
            with self.assertRaisesRegex(ValueError, 'checksum'): review.preview(RUN, 1)
            model.assert_not_called()

    def test_rejects_traversal_symlinks_and_disallowed_language(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(review.radar, 'STATE', Path(tmp)):
            folder = Path(tmp) / 'evidence' / RUN; folder.mkdir(parents=True)
            source = folder / 'posts.json'
            source.write_text(json.dumps([entry('fixture', image='../private.png')]))
            with self.assertRaises(ValueError): review.preview('../outside', 1)
            with patch.object(review.radar, 'detect_post_language', return_value=None):
                with self.assertRaisesRegex(ValueError, 'language'): review.preview(RUN, 1)
            with patch.object(review.radar, 'detect_post_language', return_value='en'):
                with self.assertRaisesRegex(ValueError, 'image'): review.preview(RUN, 1)
            source.unlink(); source.symlink_to(Path(tmp) / 'outside.json')
            with self.assertRaisesRegex(ValueError, 'unavailable'): review.preview(RUN, 1)

    def test_withholds_possible_comment_output(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(review.radar, 'STATE', Path(tmp)), \
             patch.object(review.radar, 'detect_post_language', return_value='en'), \
             patch.object(review.radar, 'request_model', return_value={'subject': 'A commenter says secret', 'summary': 'Summary', 'why_interesting': 'Reason'}):
            folder = Path(tmp) / 'evidence' / RUN; folder.mkdir(parents=True)
            (folder / 'posts.json').write_text(json.dumps([entry('English model news', image=None)]))
            with self.assertRaisesRegex(ValueError, 'withheld'): review.preview(RUN, 1)

    def test_rejects_changed_body_before_model_call(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(review.radar, 'STATE', Path(tmp)), \
             patch.object(review.radar, 'detect_post_language', return_value='en'), \
             patch.object(review.radar, 'request_model') as model:
            folder = Path(tmp) / 'evidence' / RUN; folder.mkdir(parents=True)
            changed = entry('original text', image=None); changed['text'] = 'changed text'
            (folder / 'posts.json').write_text(json.dumps([changed]))
            with self.assertRaisesRegex(ValueError, 'body.*checksum'): review.preview(RUN, 1)
            model.assert_not_called()


if __name__ == '__main__':
    unittest.main()
