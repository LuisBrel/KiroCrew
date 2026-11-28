"""Tests for bounded private retry state; no browser or model is used."""
import importlib.util
import io
import json
import sys
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest import mock

SPEC = importlib.util.spec_from_file_location('retry_queue_test', Path(__file__).parents[1] / 'scripts/retry_queue.py')
q = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(q)


class RetryQueueTests(unittest.TestCase):
    def test_existing_queue_schema_is_migrated_without_losing_items(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'retry.sqlite3'
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("""CREATE TABLE retry_posts (key TEXT PRIMARY KEY, text TEXT NOT NULL, link TEXT,
                    image BLOB, image_partial INTEGER NOT NULL DEFAULT 0, reason TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, manual INTEGER NOT NULL DEFAULT 0)""")
                db.execute("INSERT INTO retry_posts(key,text,reason) VALUES('old','saved text','analysis')")
            queue = q.RetryQueue(Path(tmp))
            try:
                self.assertEqual(queue.counts(), {'pending': 1, 'manual': 0})
                self.assertIn('related_link', {x[1] for x in queue.db.execute('PRAGMA table_info(retry_posts)')})
                self.assertEqual(queue.pending()[0]['text'], 'saved text')
                self.assertFalse(queue.pending()[0]['carousel'])
            finally:
                queue.close()

    def test_bound_attempts_and_private_storage(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(q, 'MAX_RECORDS', 2):
            queue = q.RetryQueue(Path(tmp))
            try:
                self.assertTrue(queue.save({'text': 'first item'}, None, 'analysis'))
                self.assertTrue(queue.save({'text': 'second item'}, None, 'analysis'))
                self.assertFalse(queue.save({'text': 'third item'}, None, 'analysis'))
                self.assertEqual((Path(tmp) / 'retry.sqlite3').stat().st_mode & 0o777, 0o600)
                key = queue.key('first item')
                for _ in range(q.MAX_ATTEMPTS):
                    queue.mark_attempt(key)
                self.assertEqual(queue.counts(), {'pending': 1, 'manual': 1})
                self.assertNotIn(key, [p['key'] for p in queue.pending()])
                queue.resolve([key])
                self.assertEqual(queue.counts(), {'pending': 1, 'manual': 0})
            finally:
                queue.close()

    def test_manual_cli_lists_requeues_and_requires_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); fake_script = root / 'skills/ai-radar/scripts/retry_queue.py'
            fake_script.parent.mkdir(parents=True)
            fake_script.touch()
            state = root / 'data/ai-radar'; state.mkdir(parents=True)
            queue = q.RetryQueue(state)
            try:
                queue.save({'text': 'fixture item'}, None, 'analysis')
                key = queue.key('fixture item')
                for _ in range(q.MAX_ATTEMPTS):
                    queue.mark_attempt(key)
            finally:
                queue.close()
            with mock.patch.object(q, '__file__', str(fake_script)), mock.patch.object(sys, 'argv', ['retry_queue.py', 'list']), redirect_stdout(io.StringIO()) as out:
                q.main()
                self.assertEqual(json.loads(out.getvalue())['items'][0]['key'], key)
            with mock.patch.object(q, '__file__', str(fake_script)), mock.patch.object(sys, 'argv', ['retry_queue.py', 'retry', key]), redirect_stdout(io.StringIO()):
                q.main()
            with mock.patch.object(q, '__file__', str(fake_script)), mock.patch.object(sys, 'argv', ['retry_queue.py', 'resolve', key]), \
                 mock.patch('sys.stderr', new_callable=io.StringIO):
                with self.assertRaises(SystemExit): q.main()
            with mock.patch.object(q, '__file__', str(fake_script)), mock.patch.object(sys, 'argv', ['retry_queue.py', 'resolve', key, '--confirm']), redirect_stdout(io.StringIO()):
                q.main()
            with closing(sqlite3.connect(state / 'retry.sqlite3')) as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM retry_posts').fetchone()[0], 0)

    def test_only_exhausted_transient_items_can_be_requeued(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = q.RetryQueue(Path(tmp))
            try:
                queue.save({'text': 'temporary failure'}, None, 'analysis')
                key = queue.key('temporary failure')
                for _ in range(q.MAX_ATTEMPTS):
                    queue.mark_attempt(key)
                queue.requeue(key)
                self.assertEqual(queue.counts(), {'pending': 1, 'manual': 0})
                self.assertEqual(queue.pending()[0]['attempts'], 0)
                queue.manual(key, 'comment_review')
                with self.assertRaises(ValueError):
                    queue.requeue(key)
                self.assertEqual(queue.counts(), {'pending': 0, 'manual': 1})
            finally:
                queue.close()

    def test_reviewed_comment_retry_requires_confirmation_and_keeps_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); script = root / 'skills/ai-radar/scripts/retry_queue.py'
            script.parent.mkdir(parents=True); script.touch()
            state = root / 'data/ai-radar'; state.mkdir(parents=True)
            queue = q.RetryQueue(state)
            try:
                queue.save({'text': 'reviewed post'}, None, 'comment_review')
                key = queue.key('reviewed post')
                with self.assertRaises(ValueError): queue.requeue_reviewed_comment(key)
                queue.manual(key, 'comment_review')
            finally:
                queue.close()
            with mock.patch.object(q, '__file__', str(script)), mock.patch.object(sys, 'argv', ['retry_queue.py', 'retry-reviewed-comment', key]), mock.patch('sys.stderr', new_callable=io.StringIO):
                with self.assertRaises(SystemExit): q.main()
            with mock.patch.object(q, '__file__', str(script)), mock.patch.object(sys, 'argv', ['retry_queue.py', 'retry-reviewed-comment', key, '--confirm']), redirect_stdout(io.StringIO()):
                q.main()
            queue = q.RetryQueue(state)
            try:
                self.assertEqual(queue.counts(), {'pending': 1, 'manual': 0})
                self.assertEqual(queue.pending()[0]['attempts'], 0)
                self.assertEqual(queue.db.execute('SELECT reason FROM retry_posts WHERE key=?', (key,)).fetchone()[0], 'comment_review')
                with self.assertRaises(ValueError): queue.requeue_reviewed_comment(key)
            finally:
                queue.close()

    def test_image_capacity_refuses_a_misleading_retry_entry(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(q, 'MAX_TOTAL_IMAGE_BYTES', 4):
            root = Path(tmp); image = root / '0.png'
            image.write_bytes(b'\x89PNG\r\n\x1a\nlarge')
            queue = q.RetryQueue(root)
            try:
                self.assertFalse(queue.save({'text': 'post'}, image, 'image_timeout'))
                self.assertEqual(queue.counts(), {'pending': 0, 'manual': 0})
            finally:
                queue.close()

    def test_recovery_keeps_the_capture_covering_more_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); image = root / '0.png'
            image.write_bytes(b'\x89PNG\r\n\x1a\ncombined')
            queue = q.RetryQueue(root)
            try:
                self.assertTrue(queue.save({'text':'post', 'media_count':3, 'image_count':2, 'image_partial':True, 'carousel':True}, image, 'analysis'))
                image.write_bytes(b'\x89PNG\r\n\x1a\nsingle')
                self.assertTrue(queue.save({'text':'post', 'media_count':3, 'image_count':1, 'image_partial':False}, image, 'analysis'))
                saved = queue.pending()[0]
                self.assertEqual(saved['image_count'], 2)
                self.assertEqual(saved['media_count'], 3)
                self.assertTrue(saved['carousel'])
                self.assertEqual(saved['image_bytes'], b'\x89PNG\r\n\x1a\ncombined')
            finally:
                queue.close()

    def test_later_partial_capture_does_not_replace_full_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); image = root / '0.png'
            image.write_bytes(b'\x89PNG\r\n\x1a\nfull')
            queue = q.RetryQueue(root)
            try:
                self.assertTrue(queue.save({'text':'post', 'image_partial':False, 'media_count':3}, image, 'analysis'))
                image.write_bytes(b'\x89PNG\r\n\x1a\npart')
                self.assertTrue(queue.save({'text':'post', 'image_partial':True}, image, 'analysis'))
                pending = queue.pending()[0]
                self.assertEqual(pending['image_bytes'], b'\x89PNG\r\n\x1a\nfull')
                self.assertFalse(pending['image_partial'])
                self.assertEqual(pending['media_count'], 3)
            finally:
                queue.close()


if __name__ == '__main__':
    unittest.main()
