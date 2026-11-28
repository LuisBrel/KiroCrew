#!/usr/bin/env python3
"""Import summaries from explicitly named radar HTML reports into story history.

No browser or model calls. Existing post identities and reports are never changed.
"""
from __future__ import annotations
import argparse
from contextlib import closing
from datetime import datetime, timezone
import fcntl
import hashlib
from html.parser import HTMLParser
import sqlite3
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import story_dedupe
from radar import STATE, safe_link


class ReportReader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.section = False
        self.article = None
        self.tag = None
        self.text = ''
        self.category = ''
        self.items = []

    def handle_starttag(self, tag, attrs):
        if tag == 'section': self.section = True
        if tag == 'article': self.article = {'paragraphs': [], 'links': []}
        if tag in ('h2', 'h3', 'p'):
            self.tag, self.text = tag, ''
        if tag == 'a' and self.article is not None:
            link = safe_link(dict(attrs).get('href'))
            if link and link not in self.article['links']: self.article['links'].append(link)

    def handle_endtag(self, tag):
        if tag == self.tag:
            value = self.text.strip()
            self.tag = None
            if tag == 'h2' and self.section:
                self.category = re.sub(r'\s*\(\d+\)\s*$', '', value)
            elif tag == 'h3' and self.article is not None:
                self.article['subject'] = value
            elif tag == 'p' and self.article is not None:
                self.article['paragraphs'].append(value)
        if tag == 'article' and self.article is not None:
            self.article['category'] = self.category
            self.items.append(self.article)
            self.article = None
        if tag == 'section': self.section = False

    def handle_data(self, data):
        if self.tag: self.text += data


def seed(db, report_paths, stamp):
    story_dedupe.initialize(db)
    imported = skipped = 0
    for path in report_paths:
        if path.stat().st_size > 2_000_000: raise ValueError('report too large')
        reader = ReportReader(); reader.feed(path.read_text(encoding='utf-8'))
        if not reader.items: raise ValueError('report has no entries')
        for item in reader.items:
            ps = item['paragraphs']; subject = item.get('subject', '')
            if len(ps) < 2 or not subject or item['category'] == 'unclassified' or 'needs review' in ps[0]:
                skipped += 1; continue
            summary = ps[1]
            if len(subject) > 1200 or len(summary) > 5000:
                skipped += 1; continue
            digest = hashlib.sha256((subject + '\0' + summary).encode()).hexdigest()
            key = 'seed:' + digest
            already = db.execute('SELECT 1 FROM radar_story_sources WHERE text_hash=?', (key,)).fetchone()
            story_dedupe.new_story(db, subject, summary, item['category'], item['links'][0] if item['links'] else None, stamp, key)
            if not already: imported += 1
    return {'entries_processed': imported, 'entries_skipped': skipped}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reports', nargs='+', type=Path)
    args = parser.parse_args()
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE / '.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with closing(sqlite3.connect(STATE / 'history.sqlite3')) as db, db:
            result = seed(db, args.reports, datetime.now(timezone.utc).isoformat())
    print(result)


if __name__ == '__main__': main()
