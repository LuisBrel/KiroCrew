"""Private, bounded recovery of transient radar-analysis failures.

The queue holds untrusted post data, never instructions. It has no browser or
model access and is only consumed by the existing fixed radar pipeline.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
from pathlib import Path

MAX_RECORDS = 50
MAX_IMAGE_BYTES = 12_000_000
MAX_TOTAL_IMAGE_BYTES = 60_000_000
MAX_ATTEMPTS = 3
MAX_PER_RUN = 2


class RetryQueue:
    def __init__(self, state: Path):
        path = state / 'retry.sqlite3'
        self.db = sqlite3.connect(path)
        os.chmod(path, 0o600)
        self.db.execute('''CREATE TABLE IF NOT EXISTS retry_posts (
            key TEXT PRIMARY KEY, text TEXT NOT NULL, link TEXT,
            image BLOB, image_partial INTEGER NOT NULL DEFAULT 0,
            reason TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
            created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            manual INTEGER NOT NULL DEFAULT 0, related_link TEXT,
            media_count INTEGER NOT NULL DEFAULT 0, image_count INTEGER NOT NULL DEFAULT 0,
            carousel INTEGER NOT NULL DEFAULT 0)''')
        columns = {row[1] for row in self.db.execute('PRAGMA table_info(retry_posts)')}
        if 'related_link' not in columns:
            self.db.execute('ALTER TABLE retry_posts ADD COLUMN related_link TEXT')
        if 'media_count' not in columns:
            self.db.execute('ALTER TABLE retry_posts ADD COLUMN media_count INTEGER NOT NULL DEFAULT 0')
        if 'image_count' not in columns:
            self.db.execute('ALTER TABLE retry_posts ADD COLUMN image_count INTEGER NOT NULL DEFAULT 0')
        if 'carousel' not in columns:
            self.db.execute('ALTER TABLE retry_posts ADD COLUMN carousel INTEGER NOT NULL DEFAULT 0')
        self.db.commit()

    def close(self):
        self.db.close()

    @staticmethod
    def key(text: str) -> str:
        return hashlib.sha256(' '.join(text.split()).casefold().encode()).hexdigest()

    def save(self, post: dict, image: Path | None, reason: str) -> bool:
        text = post.get('text')
        if not isinstance(text, str) or not text.strip() or len(text) > 10000:
            return False
        key = self.key(text)
        prior = self.db.execute('SELECT image, image_partial, media_count, image_count FROM retry_posts WHERE key=?', (key,)).fetchone()
        if prior is None and self.db.execute('SELECT COUNT(*) FROM retry_posts').fetchone()[0] >= MAX_RECORDS:
            return False
        blob = None
        if image is not None and image.is_file() and not image.is_symlink() and image.stat().st_size <= MAX_IMAGE_BYTES:
            raw = image.read_bytes()
            if raw.startswith(b'\x89PNG\r\n\x1a\n'):
                used = self.db.execute('SELECT COALESCE(SUM(length(image)), 0) FROM retry_posts').fetchone()[0]
                previous_size = len(prior[0]) if prior and prior[0] else 0
                if used - previous_size + len(raw) <= MAX_TOTAL_IMAGE_BYTES:
                    blob = raw
        # Keep an earlier full image when a later capture is partial or absent.
        partial = bool(post.get('image_partial'))
        image_count = post.get('image_count')
        image_count = image_count if type(image_count) is int and 1 <= image_count <= 3 else (1 if blob else 0)
        prior_count = (prior[3] or 1) if prior and prior[0] else 0
        if prior and prior[0] and (blob is None or prior_count > image_count or (prior_count == image_count and not prior[1] and partial)):
            blob, partial, image_count = prior[0], bool(prior[1]), prior_count
        # Do not claim that an image-analysis failure can be retried if its
        # image could not be retained within the bounded private queue.
        if (reason == 'image_timeout' or (image is not None and image.is_file())) and blob is None:
            return False
        count = post.get('media_count')
        count = count if type(count) is int and 0 <= count <= 100 else 0
        if prior:
            count = max(count, prior[2])
        self.db.execute('''INSERT INTO retry_posts(key,text,link,image,image_partial,reason,related_link,media_count,image_count,carousel)
            VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET
            text=excluded.text, link=COALESCE(excluded.link,retry_posts.link),
            image=excluded.image,image_partial=excluded.image_partial,
            reason=excluded.reason,related_link=COALESCE(excluded.related_link,retry_posts.related_link),
            media_count=excluded.media_count,image_count=excluded.image_count,
            carousel=MAX(retry_posts.carousel,excluded.carousel),updated=CURRENT_TIMESTAMP''',
            (key, text, post.get('link'), blob, int(partial), reason, post.get('_related_link'), count, image_count, int(post.get('carousel') is True)))
        self.db.commit()
        return True

    def pending(self):
        rows = self.db.execute('''SELECT key,text,link,image,image_partial,attempts,media_count,image_count,carousel FROM retry_posts
            WHERE manual=0 AND attempts<? ORDER BY updated,created,key LIMIT ?''',
            (MAX_ATTEMPTS, MAX_PER_RUN)).fetchall()
        return [{'key': k, 'text': text, 'link': link, 'image_bytes': image,
                 'image_partial': bool(partial), 'attempts': attempts, 'media_count': media_count,
                 'image_count': image_count or (1 if image else 0), 'carousel': bool(carousel)}
                for k, text, link, image, partial, attempts, media_count, image_count, carousel in rows]

    def mark_attempt(self, key: str):
        self.db.execute('''UPDATE retry_posts SET attempts=attempts+1, updated=CURRENT_TIMESTAMP,
            manual=CASE WHEN attempts+1>=? THEN 1 ELSE manual END WHERE key=?''', (MAX_ATTEMPTS, key))
        self.db.commit()

    def manual(self, key: str, reason: str | None = None):
        self.db.execute('UPDATE retry_posts SET manual=1, reason=COALESCE(?,reason), updated=CURRENT_TIMESTAMP WHERE key=?', (reason, key))
        self.db.commit()

    def resolve(self, keys):
        self.db.executemany('DELETE FROM retry_posts WHERE key=?', ((k,) for k in keys))
        self.db.commit()

    def counts(self):
        total, manual = self.db.execute('SELECT COUNT(*), COALESCE(SUM(manual),0) FROM retry_posts').fetchone()
        return {'pending': total - manual, 'manual': manual}

    def requeue(self, key: str):
        row = self.db.execute('SELECT reason,manual FROM retry_posts WHERE key=?', (key,)).fetchone()
        if not row or not row[1] or row[0] not in ('analysis', 'classification', 'image_timeout', 'deferred'):
            raise ValueError('Only an exhausted transient item can be requeued')
        self.db.execute('UPDATE retry_posts SET manual=0,attempts=0,updated=CURRENT_TIMESTAMP WHERE key=?', (key,))
        self.db.commit()

    def requeue_reviewed_comment(self, key: str):
        row = self.db.execute('SELECT reason,manual FROM retry_posts WHERE key=?', (key,)).fetchone()
        if not row or row != ('comment_review', 1):
            raise ValueError('Only a manually reviewed comment warning can be retried this way')
        self.db.execute('UPDATE retry_posts SET manual=0,attempts=0,updated=CURRENT_TIMESTAMP WHERE key=?', (key,))
        self.db.commit()


def main():
    parser = argparse.ArgumentParser(description='Inspect or explicitly manage private radar recovery items.')
    parser.add_argument('action', choices=('list', 'retry', 'retry-reviewed-comment', 'resolve'))
    parser.add_argument('key', nargs='?')
    parser.add_argument('--confirm', action='store_true', help='Confirm removal of a reviewed queue item')
    args = parser.parse_args()
    if args.action != 'list' and (not args.key or not re.fullmatch(r'[0-9a-f]{64}', args.key)):
        parser.error('retry and resolve require the full 64-character item key')
    if args.action in ('resolve', 'retry-reviewed-comment') and not args.confirm:
        parser.error(f'{args.action} requires --confirm')
    state = Path(__file__).resolve().parents[3] / 'data' / 'ai-radar'
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    import fcntl
    with (state / '.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        queue = RetryQueue(state)
        try:
            if args.action == 'list':
                rows = queue.db.execute('SELECT key,text,link,reason,attempts,manual,related_link FROM retry_posts ORDER BY created,key').fetchall()
                print(json.dumps({'counts': queue.counts(), 'items': [
                    {'key': key, 'excerpt': text[:280], 'link': link, 'reason': reason,
                     'attempts': attempts, 'manual': bool(manual), 'related_link': related}
                    for key, text, link, reason, attempts, manual, related in rows]}, ensure_ascii=False))
            elif args.action == 'retry':
                queue.requeue(args.key)
                print(json.dumps({'ok': True, 'action': 'retry', 'key': args.key}))
            elif args.action == 'retry-reviewed-comment':
                queue.requeue_reviewed_comment(args.key)
                print(json.dumps({'ok': True, 'action': args.action, 'key': args.key}))
            else:
                if not queue.db.execute('SELECT 1 FROM retry_posts WHERE key=?', (args.key,)).fetchone():
                    raise ValueError('Recovery item not found')
                queue.resolve([args.key])
                print(json.dumps({'ok': True, 'action': 'resolve', 'key': args.key}))
        finally:
            queue.close()


if __name__ == '__main__':
    main()
