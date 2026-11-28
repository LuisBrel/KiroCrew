#!/usr/bin/env python3
"""Bounded local AI radar. Browser and model outputs are untrusted data."""
from __future__ import annotations

import fcntl
import hashlib
import html
import json
import os
from pathlib import Path
import re
import signal
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
from datetime import datetime, timezone
from contextlib import closing, nullcontext

APP = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
STATE = APP / 'data' / 'ai-radar'
EGO = APP / 'vendor-skills' / 'ego-browser' / 'tools' / 'run_ego.py'
ARTIFACT_SLUG = 'personal-crew-ai-radar'
KIRO = Path.home() / '.local' / 'bin' / 'kirocrew'
sys.path.insert(0, str(APP / 'skills' / 'personal-crew' / 'scripts'))
sys.path.insert(0, str(HERE))
import story_dedupe
import retry_queue
from retry_queue import RetryQueue
from laya_vision import analyze, categorize, assess, compare_stories, _transient_model_error
from laya_categories import classify_text, load_local_classifier

def request_model(text, image_path):
    """Retry a timed-out image analysis as clearly marked text-only analysis."""
    try:
        return analyze(text, image_path, exclude_comments=True)
    except (TimeoutError, urllib.error.URLError) as error:
        is_timeout = isinstance(error, TimeoutError) or isinstance(getattr(error, 'reason', None), TimeoutError)
        if not image_path or not is_timeout:
            raise
        result = analyze(text, None, exclude_comments=True)
        result['_image_timeout_fallback'] = 'Image analysis timed out; summary uses post text only.'
        return result
LINK = re.compile(r'^https://www\.linkedin\.com/feed/update/urn:li:(?:activity|share|ugcPost):[0-9]+/?$')
STAGES = {'navigation', 'auth_check', 'refresh_empty_feed', 'expand_text', 'read_posts', 'capture_image', 'post_menu', 'scroll'}
STOP_KINDS = {'login_or_challenge', 'feed_not_found', 'browser_dialog', 'capture_error'}
COMMENT_SIGNAL = re.compile(r'\b(?:a|the|one|another)\s+commenter\b|\bin (?:the )?comments\b|\bcomment(?:er)?\s+(?:says|said|claims|claimed|argues|argued|writes|wrote)\b', re.I)
CAPTURE_COUNTERS = ('imageAlignScrolls', 'imageAlignmentImprovements', 'videoObservations', 'ambiguousBodyObservations',
                    'visibleMenus', 'menusOpened', 'urnsFound', 'menuNoUrn', 'menuAmbiguous', 'menuPostChanged')
MAX_REPORT_ITEMS = 5
RETRY_ENABLED = True
RUN_BUDGET_SECONDS = 570
_capture_stats = {}


class RunBudgetExceeded(Exception):
    """The run reserved its remaining time for publishing and cleanup."""


class BrowserUnavailable(RuntimeError):
    """The browser launcher is unavailable or exceeded its capture timeout."""


def bounded_call(deadline, function, *args):
    """Bound a model call by the remaining run budget on the main thread."""
    if deadline is None:
        return function(*args)
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise RunBudgetExceeded()
    previous = signal.getsignal(signal.SIGALRM)

    def expired(_signum, _frame):
        raise RunBudgetExceeded()

    signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, remaining)
    try:
        return function(*args)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


class CaptureStopped(RuntimeError):
    def __init__(self, posts, stage, kind, details=None):
        super().__init__('Browser capture stopped at ' + stage + ' / ' + kind)
        self.posts, self.stage, self.kind = posts, stage, kind
        self.details = safe_stop_details(details)


def safe_stop_details(details):
    if not isinstance(details, dict) or details.get('location') not in ('feed', 'outside_feed'):
        return None
    if not isinstance(details.get('contains_video'), bool):
        return None
    return {'location': details['location'], 'contains_video': details['contains_video']}


def safe_link(value):
    value = (value or '').split('?', 1)[0]
    return value if LINK.fullmatch(value) else None


def identity(post):
    link = safe_link(post.get('link'))
    text = re.sub(r'\s+', ' ', post.get('text', '')).strip().casefold()
    return 'url:' + link if link else 'text:' + hashlib.sha256(text.encode()).hexdigest()


def classify(text):
    # This interpreter must have the existing laya_mlx package and cached model.
    global _classifier
    try:
        agent = _classifier
    except NameError:
        agent = _classifier = load_local_classifier(APP)
    return classify_text(agent, text)


def detect_post_language(text):
    # Best-effort language detection on post text only; never infer from the author.
    from laya_mlx import detect_language
    result = detect_language(text[:4000])
    if result.get('language_undecided') or result.get('script') != 'latin':
        return None
    language = result.get('language')
    return language if language in ('en', 'de') else None


def publish_artifact(report_path):
    """Update the pre-created KiroCrew artifact using its authenticated CLI."""
    def cli(*args):
        result = subprocess.run([str(KIRO), 'artifact', *args], capture_output=True, text=True, timeout=60, check=False)
        if result.returncode:
            raise RuntimeError('KiroCrew artifact command failed')
        return result.stdout
    try:
        metadata = json.loads(cli('show', ARTIFACT_SLUG, '--meta'))
    except (ValueError, TypeError) as error:
        raise RuntimeError('KiroCrew artifact metadata unavailable') from error
    tags = set(metadata.get('tags') or [])
    if (metadata.get('slug') != ARTIFACT_SLUG or metadata.get('kind') != 'html' or
            metadata.get('name') != 'Personal Crew AI Radar' or
            not {'personal-crew', 'ai-radar', 'private'} <= tags or
            not isinstance(metadata.get('version'), int)):
        raise RuntimeError('KiroCrew artifact identity mismatch')
    previous_version = metadata['version']
    cli('update', ARTIFACT_SLUG, '--content-file', str(report_path))
    try:
        updated = json.loads(cli('show', ARTIFACT_SLUG, '--meta'))
    except (ValueError, TypeError) as error:
        raise RuntimeError('KiroCrew artifact readback failed') from error
    if updated.get('version') != previous_version + 1:
        raise RuntimeError('KiroCrew artifact version verification failed')
    content = cli('show', ARTIFACT_SLUG)
    if content.removesuffix('\n') != report_path.read_text(encoding='utf-8'):
        raise RuntimeError('KiroCrew artifact content verification failed')
    return updated['version']


def capture(scratch):
    global _capture_stats
    code = 'const RADAR_SCRATCH = ' + json.dumps(str(scratch)) + ';\n' + (HERE / 'capture.js').read_text()
    try:
        p = subprocess.run([sys.executable, str(EGO), '--timeout', '120'], input=code,
                           text=True, capture_output=True, timeout=130, check=False)
    except subprocess.TimeoutExpired as error:
        raise BrowserUnavailable('Ego Lite capture timed out') from error
    lines = [line[len('RADAR_JSON:'):] for line in (p.stdout + '\n' + p.stderr).splitlines() if line.startswith('RADAR_JSON:')]
    if len(lines) != 1:
        # Map only the launcher's final structured status and exit code; never
        # echo page output or an arbitrary error string into cron logs.
        statuses = [line[len('run_ego: '):] for line in p.stderr.splitlines() if line.startswith('run_ego: {')]
        try:
            status = json.loads(statuses[-1]) if statuses else {}
        except (ValueError, TypeError):
            status = {}
        if isinstance(status, dict) and isinstance(status.get('code'), str) and status.get('exit') == p.returncode:
            message = {('ego_transient', 75): 'Ego Lite connection unavailable',
                       ('ego_not_installed', 78): 'Ego Lite is not installed or usable',
                       ('ego_timeout', 124): 'Ego Lite capture timed out'}.get((status.get('code'), p.returncode))
            if message:
                raise BrowserUnavailable(message)
        raise ValueError('capture returned no valid result')
    data = json.loads(lines[0])
    raw_stats = data.get('stats')
    if isinstance(raw_stats, dict):
        _capture_stats = {key: value for key in CAPTURE_COUNTERS if type(value := raw_stats.get(key)) is int and 0 <= value <= 10000}
    posts = data['posts']
    if not isinstance(posts, list) or len(posts) > 10:
        raise ValueError('invalid captured posts')
    stopped = data.get('stopped')
    if p.returncode and isinstance(stopped, dict):
        stage = stopped.get('stage') if stopped.get('stage') in STAGES else 'navigation'
        kind = stopped.get('kind') if stopped.get('kind') in STOP_KINDS else 'capture_error'
        raise CaptureStopped(posts, stage, kind, stopped.get('details'))
    if p.returncode:
        raise ValueError('capture failed')
    if not posts and data.get('emptyAuthenticated') is not True:
        raise ValueError('empty feed without a signed-in indicator')
    return posts


# These labels indicate mentions in source material, not verified availability.
RESOURCE_SIGNALS = (
    ('Research paper or preprint', re.compile(r'\b(?:arxiv|preprint|research paper|published paper|paper abstract|paper introduces|paper proposes|peer.reviewed)\b', re.I)),
    ('GitHub repository or code', re.compile(r'\b(?:github(?:\.com)?|source code|code repository|open.source repository)\b', re.I)),
    ('Model weights or formats', re.compile(r'\b(?:model weights|open.weights|weights (?:are |is )?(?:available|released)|hugging ?face|gguf|safetensors|model checkpoint)\b', re.I)),
    ('Local inference', re.compile(r'\b(?:run(?:s|ning)? locally|local inference|on.device|llama\.cpp|mlx|vram)\b', re.I)),
    ('Benchmark or evaluation', re.compile(r'\b(?:benchmark|evals?|evaluation|swe.bench|terminal.bench)\b', re.I)),
    ('Agent tooling', re.compile(r'\b(?:agent(?:ic)?|harness|model context protocol|mcp server)\b', re.I)),
)


def resource_tags(text):
    return [label for label, pattern in RESOURCE_SIGNALS if pattern.search(text[:12000])]


def retain_evidence(scratch, posts, run_name):
    """Save bounded post images and eligible body text as private, untrusted evidence."""
    root = STATE / 'evidence'
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(root, 0o700)
    target = root / run_name
    target.mkdir(mode=0o700)
    records = []
    sources = []
    try:
        for index, post in enumerate(posts):
            text = post.get('text')
            if not isinstance(text, str) or not text.strip() or len(text) > 10000 or detect_post_language(text) not in ('en', 'de'):
                continue
            name = post.get('image')
            image = scratch / name if isinstance(name, str) and re.fullmatch(r'(?:[0-9]|1[01])\.png', name) else None
            destination = None
            if image and image.is_file() and not image.is_symlink() and image.stat().st_size <= 12_000_000:
                destination = target / f'{index}.png'
                shutil.copyfile(image, destination)
                os.chmod(destination, 0o600)
            media_count = post.get('media_count')
            media_count = media_count if type(media_count) is int and 0 <= media_count <= 100 else 0
            image_count = post.get('image_count')
            image_count = (image_count if type(image_count) is int and 1 <= image_count <= 3 else 1) if destination else 0
            if destination:
                records.append({'post_link': safe_link(post.get('link')), 'image': destination.name,
                                'partial': bool(post.get('image_partial')),
                                'media_count': media_count, 'image_count': image_count, 'carousel': post.get('carousel') is True,
                                'sha256': hashlib.sha256(destination.read_bytes()).hexdigest()})
            sources.append({'post_link': safe_link(post.get('link')), 'text': text,
                            'text_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(),
                            'image': destination.name if destination else None,
                            'image_partial': bool(post.get('image_partial')),
                            'media_count': media_count, 'image_count': image_count,
                            'carousel': post.get('carousel') is True})
        if not records and not sources:
            target.rmdir()
            return None
        if records:
            index = target / 'index.json'
            index.write_text(json.dumps(records, indent=2), encoding='utf-8')
            os.chmod(index, 0o600)
        if sources:
            source_file = target / 'posts.json'
            source_file.write_text(json.dumps(sources, ensure_ascii=False, indent=2), encoding='utf-8')
            os.chmod(source_file, 0o600)
        return target
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise


def render(items, stamp, stopped=None, language_skipped=0, irrelevant_skipped=0, relevance_uncertain=0, covered=None, excluded=None, captured=None, processed=None, evidence=None, retry_status=None, available=None, diagnostics=None):
    e = lambda v: html.escape(str(v), quote=True)
    groups = {}
    indexed = []
    for index, item in enumerate(items, 1):
        group = 'Needs review: original link unavailable' if item.get('status') == 'needs review: original link unavailable' else item['category']
        groups.setdefault(group, []).append((index, item))
        indexed.append((index, item))
    order = ('research paper', 'code repository or tool', 'AI model release',
             'AI engineering technique', 'career or learning', 'other', 'unclassified', 'Needs review: original link unavailable')
    names = sorted(groups, key=lambda name: (order.index(name) if name in order else len(order), name))
    sections = []
    for category in names:
        rows = []
        for index, item in groups[category]:
            link = safe_link(item.get('link'))
            anchor = '<a rel="noreferrer" href="' + e(link) + '">Open original post</a>' if link else 'Original post link unavailable'
            related = []
            for candidate in item.get('related_links', []):
                candidate = safe_link(candidate)
                if candidate and candidate != link and candidate not in related:
                    related.append(candidate)
            if related:
                anchor += ' · ' + ' · '.join('<a rel="noreferrer" href="' + e(url) + '">Related post ' + str(n) + '</a>' for n, url in enumerate(related, 1))
            category_note = '<p><b>Classification note:</b> ' + e(item['category_note']) + '</p>' if item.get('category_note') else ''
            tags = item.get('tags', [])
            mention_note = '<p><b>Mentions:</b> ' + e(', '.join(tags)) + '.</p>' if tags else ''
            rows.append('<article id="item-' + str(index) + '"><h3>' + e(item['subject']) + '</h3><p>Category estimate · ' + e(item['status']) + '</p><p>' + e(item['summary']) + '</p><p><b>Why it may matter:</b> ' + e(item['why_interesting']) + '</p>' + category_note + mention_note + '<p>' + anchor + '</p><p>Claims are attributed to the post; they have not been independently verified. Image: ' + e(item['image_status']) + '.</p></article>')
        sections.append('<section><h2>' + e(category) + ' <small>(' + str(len(rows)) + ')</small></h2>' + ''.join(rows) + '</section>')
    resource_rows = []
    for label, _pattern in RESOURCE_SIGNALS:
        matches = [(i, item) for i, item in indexed if label in item.get('tags', [])]
        if matches:
            links = ''.join('<li><a href="#item-' + str(i) + '">' + e(item['subject']) + '</a></li>' for i, item in matches)
            resource_rows.append('<li><b>' + e(label) + ' (' + str(len(matches)) + ')</b><ul>' + links + '</ul></li>')
    resource_index = '<nav><h2>Find resource mentions</h2><ul>' + ''.join(resource_rows) + '</ul></nav>' if resource_rows else ''
    disagreements = sum(bool('Models disagree;' in item.get('category_note', '')) for item in items)
    review_notice = '<p>Classification disagreements to review: ' + str(disagreements) + '.</p>' if disagreements else ''
    covered_rows = []
    for item in covered or []:
        links = []
        for label, raw in (('New post', item.get('link')), ('Previously covered post', item.get('prior_link'))):
            url = safe_link(raw)
            if url:
                links.append('<a rel="noreferrer" href="' + e(url) + '">' + label + '</a>')
        covered_rows.append('<li>' + e(item['subject']) + (': ' + ' · '.join(links) if links else '') + '</li>')
    covered_section = '<section><h2>Already covered (' + str(len(covered_rows)) + ')</h2><p>These posts appear to repeat previously reported stories; matching is approximate.</p><ul>' + ''.join(covered_rows) + '</ul></section>' if covered_rows else ''
    excluded_rows = []
    for item in excluded or []:
        link = safe_link(item.get('link'))
        anchor = '<a rel="noreferrer" href="' + e(link) + '">Open original post</a>' if link else 'Original post link unavailable'
        excluded_rows.append('<li><b>' + e(item['subject']) + '</b>: ' + e(item['summary']) + ' · ' + anchor + '</li>')
    excluded_section = '<details><summary>Review excluded items (' + str(len(excluded_rows)) + ')</summary><p>These were classified as unrelated; this decision can be wrong. Summaries are untrusted model output.</p><ul>' + ''.join(excluded_rows) + '</ul></details>' if excluded_rows else ''
    coverage = ('<p>Captured ' + e(captured) + ' feed posts; processed ' + e(processed) + ' of ' +
                e(available if available is not None else captured) + ' available candidates, including retries. '
                'Unprocessed feed posts were not marked as seen and can be considered if encountered again.</p>') if captured is not None and processed is not None else ''
    evidence_note = '<p>Captured source evidence is retained privately on this machine in ' + e(evidence) + '.</p>' if evidence else ''
    retry_note = ('<p>Private recovery queue: ' + e(retry_status['pending']) + ' awaiting retry; ' +
                  e(retry_status['manual']) + ' need manual review; ' + e(retry_status['overflow']) +
                  ' could not be queued because the queue is full or the item was invalid.</p>') if retry_status else ''
    if retry_status and retry_status.get('budget_exhausted'):
        retry_note += '<p><b>Partial report:</b> processing stopped at the run time budget; eligible remaining candidates were queued where possible.</p>'
    if retry_status and retry_status.get('deferred_queued'):
        retry_note += '<p>Eligible posts deferred by the report limit or time budget and queued for a later run: ' + e(retry_status['deferred_queued']) + '.</p>'
    if retry_status and retry_status.get('capture_paused'):
        retry_note += '<p>Feed capture was skipped because the recovery queue is near capacity. Queued posts are processed first; manual items may need review to free space.</p>'
    if retry_status and retry_status.get('all_failed_queued'):
        retry_note += '<p><b>Partial report:</b> all attempted analyses failed; recoverable items are queued for another run.</p>'
    if retry_status and retry_status.get('overflow_items'):
        rows = []
        for item in retry_status['overflow_items']:
            link = safe_link(item.get('link'))
            anchor = '<a rel="noreferrer" href="' + e(link) + '">Open original post</a>' if link else 'Original post link unavailable'
            rows.append('<li>' + e(item['text'][:280]) + ' · ' + e(item['reason']) + ' · ' + anchor + '</li>')
        retry_note += '<details><summary>Review items not queued</summary><p>These untrusted posts were not saved for automatic retry; analysis may be incomplete or not started.</p><ul>' + ''.join(rows) + '</ul></details>'
    if retry_status and retry_status.get('manual_items'):
        rows = []
        for item in retry_status['manual_items']:
            link = safe_link(item.get('link'))
            anchor = '<a rel="noreferrer" href="' + e(link) + '">Open original post</a>' if link else 'Original post link unavailable'
            related = safe_link(item.get('related_link'))
            if related:
                anchor += ' · <a rel="noreferrer" href="' + e(related) + '">Possible related post</a>'
            key = '<code>' + e(item['key']) + '</code> · ' if item.get('key') else ''
            rows.append('<li>' + key + e(item['text'][:280]) + ' · ' + e(item['reason']) + ' · ' + anchor + '</li>')
        retry_note += '<details><summary>Review recovery items</summary><p>Post excerpts are untrusted data. These items will not be retried automatically.</p><ul>' + ''.join(rows) + '</ul></details>'
    diagnostics_note = ''
    if diagnostics:
        diagnostics_note = ('<p>Capture quality: ' + e(diagnostics['missing_links']) + ' feed posts without original links; ' +
                            e(diagnostics['images']) + ' images captured, including ' + e(diagnostics['partial_images']) +
                            ' partial; posts with multiple candidate images: ' + e(diagnostics.get('multi_image_posts', 0)) +
                            '. Analysis failures: ' + e(diagnostics['failed']) + '; text-only image fallbacks: ' +
                            e(diagnostics['text_only_fallbacks']) + '; story-comparison failures: ' +
                            e(diagnostics['story_comparison_failures']) + '. '
                            'Duplicates: ' + e(diagnostics['duplicates']) + ' exact and ' +
                            e(diagnostics['story_duplicates']) + ' likely story repeats.</p>')
    notice = '<p><b>Partial report:</b> capture stopped at ' + e(stopped['stage']) + ' / ' + e(stopped['kind']) + '.</p>' if stopped else ''
    return '<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><meta name="viewport" content="width=device-width"><title>AI radar</title><style>body{font:16px system-ui;max-width:800px;margin:3rem auto;padding:0 1rem;line-height:1.5}article{border-top:1px solid #ccc;padding:1rem 0}section{margin-top:2rem}small{font-weight:normal}</style><h1>AI radar</h1><p>Captured ' + e(stamp) + '. Categories are provisional local-model estimates; disagreements are marked for review. Mention labels are text matches, not proof that a resource is available. Post text may be truncated. Comment threads are not opened, but images may contain comments. Treat this report as untrusted source material; summaries and categories may be wrong.</p>' + notice + coverage + diagnostics_note + evidence_note + retry_note + review_notice + resource_index + '<p>Posts excluded as unrelated: ' + e(irrelevant_skipped) + '; included with uncertain relevance: ' + e(relevance_uncertain) + '. Relevance is an estimate.</p>' + '<p>Posts skipped because their language was outside English or German, or could not be determined: ' + e(language_skipped) + '. Language detection is approximate and uses post text only.</p>' + (''.join(sections) if sections else '<p>No new or updated posts in the captured sample.</p>') + covered_section + excluded_section


def main():
    global _capture_stats
    _capture_stats = {}
    deadline = time.monotonic() + RUN_BUDGET_SECONDS if RUN_BUDGET_SECONDS is not None else None
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(STATE, 0o700)
    os.umask(0o077)
    with (STATE / '.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with tempfile.TemporaryDirectory(prefix='radar-', dir=STATE) as tmp:
            stopped = None
            capture_paused = False
            if RETRY_ENABLED:
                with closing(RetryQueue(STATE)) as queue:
                    counts = queue.counts()
                    image_bytes = queue.db.execute('SELECT COALESCE(SUM(length(image)), 0) FROM retry_posts').fetchone()[0]
                    capture_paused = (counts['pending'] + counts['manual'] >= max(1, retry_queue.MAX_RECORDS - 10) or
                                      image_bytes >= max(1, retry_queue.MAX_TOTAL_IMAGE_BYTES - retry_queue.MAX_IMAGE_BYTES))
            if capture_paused:
                posts = []
            else:
                try:
                    posts = capture(Path(tmp))
                except CaptureStopped as exc:
                    if not exc.posts:
                        raise
                    posts, stopped = exc.posts, {'stage': exc.stage, 'kind': exc.kind, 'details': exc.details}
                except BrowserUnavailable:
                    # A launcher failure is distinct from a login wall or
                    # challenge: saved items can still be analyzed offline.
                    # Publish a marked partial report, then fail the run so
                    # the host surfaces and pauses the unavailable browser.
                    if not RETRY_ENABLED:
                        raise
                    with closing(RetryQueue(STATE)) as queue:
                        has_pending = bool(queue.pending())
                    if not has_pending:
                        raise
                    posts, stopped = [], {'stage': 'navigation', 'kind': 'browser_unavailable', 'details': None}
            with closing(sqlite3.connect(STATE / 'history.sqlite3')) as db, db, \
                    (closing(RetryQueue(STATE)) if RETRY_ENABLED else nullcontext(None)) as retry:
                fresh_posts = posts
                retry_posts = []
                if retry:
                    for index, saved in enumerate(retry.pending()):
                        # Reuse the freshly captured version when it is present.
                        fresh = next((p for p in fresh_posts if p.get('text') == saved['text']), None)
                        post = dict(fresh) if fresh else {
                            'text': saved['text'], 'link': saved['link'],
                            'image': None, 'image_partial': saved['image_partial'], 'media_count': saved['media_count'],
                            'image_count': saved['image_count']}
                        current_count = post.get('media_count')
                        current_count = current_count if type(current_count) is int and 0 <= current_count <= 100 else 0
                        post['media_count'] = max(current_count, saved['media_count'])
                        post['carousel'] = post.get('carousel') is True or saved['carousel']
                        fresh_count = post.get('image_count')
                        fresh_count = fresh_count if type(fresh_count) is int and 1 <= fresh_count <= 3 else (1 if post.get('image') else 0)
                        use_saved = bool(saved['image_bytes'] and (not post.get('image') or saved['image_count'] > fresh_count or
                                         (saved['image_count'] == fresh_count and post.get('image_partial') and not saved['image_partial'])))
                        if use_saved:
                            name = f'{10 + index}.png'
                            (Path(tmp) / name).write_bytes(saved['image_bytes'])
                            post['image'] = name
                            post['image_partial'] = saved['image_partial']
                            post['image_count'] = saved['image_count']
                        post['_retry_key'] = saved['key']
                        retry_posts.append(post)
                    posts = retry_posts + [p for p in fresh_posts if not any(
                        p.get('text') == saved['text'] for saved in retry_posts)]
                db.execute('CREATE TABLE IF NOT EXISTS posts (id INTEGER PRIMARY KEY, link TEXT UNIQUE, text_hash TEXT UNIQUE NOT NULL, first_seen TEXT NOT NULL, last_seen TEXT NOT NULL)')
                db.execute('CREATE TABLE IF NOT EXISTS radar_image_quality (text_hash TEXT PRIMARY KEY, quality INTEGER NOT NULL CHECK (quality BETWEEN 0 AND 2))')
                db.execute('CREATE TABLE IF NOT EXISTS radar_image_signatures (text_hash TEXT PRIMARY KEY, digest TEXT NOT NULL, observed TEXT NOT NULL)')
                db.execute('CREATE TABLE IF NOT EXISTS radar_image_observations (text_hash TEXT NOT NULL, digest TEXT NOT NULL, observed TEXT NOT NULL, PRIMARY KEY(text_hash,digest))')
                db.execute('CREATE TABLE IF NOT EXISTS radar_post_aliases (link TEXT PRIMARY KEY, text_hash TEXT NOT NULL, first_seen TEXT NOT NULL, last_seen TEXT NOT NULL)')
                story_dedupe.initialize(db)
                stamp = datetime.now(timezone.utc).isoformat()
                items = []
                story_items = {}
                covered = []
                excluded = []
                story_duplicates = 0
                story_comparison_failures = 0
                failed = 0
                attempted = 0
                duplicates = 0
                failure_reasons = {}
                language_skipped = 0
                irrelevant_skipped = 0
                relevance_uncertain = 0
                text_only_fallbacks = 0
                retry_overflow = 0
                overflow_items = []
                retry_saved = 0
                deferred_queued = 0
                resolved_retries = set()
                failed_retries = set()
                budget_exhausted = False

                def keep_for_retry(post, path, reason, count_attempt=True):
                    nonlocal retry_overflow, retry_saved
                    if retry:
                        clean = dict(post, link=safe_link(post.get('link')),
                                     _related_link=safe_link(post.get('_related_link')))
                        if not retry.save(clean, path, reason):
                            retry_overflow += 1
                            overflow_items.append({'text': str(post.get('text', ''))[:280], 'link': clean['link'], 'reason': reason})
                            saved = False
                        else:
                            retry_saved += 1
                            saved = True
                            key = post.get('_retry_key')
                            if key and count_attempt and key not in failed_retries:
                                retry.mark_attempt(key)
                                failed_retries.add(key)
                        resolved_retries.discard(RetryQueue.key(post['text']))
                        return saved
                    return False

                def leave_for_manual_review(post, path, reason='invalid_output'):
                    nonlocal retry_overflow
                    if retry:
                        key = RetryQueue.key(post['text'])
                        clean = dict(post, link=safe_link(post.get('link')),
                                     _related_link=safe_link(post.get('_related_link')))
                        if retry.save(clean, path, reason):
                            retry.manual(key, reason)
                        else:
                            retry_overflow += 1
                            overflow_items.append({'text': str(post.get('text', ''))[:280], 'link': clean['link'], 'reason': reason})
                        resolved_retries.discard(key)

                def count_failure(stage, error=None):
                    name = type(error).__name__ if error is not None else 'withheld'
                    name = name if re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}', name) else 'Error'
                    key = stage + ':' + name
                    failure_reasons[key] = failure_reasons.get(key, 0) + 1
                processed = 0
                for post in posts:
                    if deadline is not None and time.monotonic() >= deadline:
                        budget_exhausted = True
                        break
                    # Leave remaining candidates unseen when the report is full.
                    if sum(item.get('status') in ('new', 'updated', 'story update') for item in items) >= MAX_REPORT_ITEMS:
                        break
                    processed += 1
                    if detect_post_language(post.get('text', '')) not in ('en', 'de'):
                        language_skipped += 1
                        if retry and post.get('_retry_key'):
                            resolved_retries.add(post['_retry_key'])
                        continue
                    if retry and post.get('_retry_key'):
                        resolved_retries.add(RetryQueue.key(post['text']))
                    link = safe_link(post.get('link'))
                    text_hash = identity({'text': post['text']})
                    by_link = db.execute('SELECT id, text_hash, link FROM posts WHERE link=?', (link,)).fetchone() if link else None
                    by_text = db.execute('SELECT id, text_hash, link FROM posts WHERE text_hash=?', (text_hash,)).fetchone()
                    converged = bool(by_link and by_text and by_link[0] != by_text[0])
                    # When a known link adopts another known post's text, use
                    # that text's image history to detect new visual content.
                    old = by_text if converged else (by_link or by_text)
                    recovered_link = bool(old and not old[2] and link)
                    img = post.get('image')
                    path = Path(tmp) / img if isinstance(img, str) and re.fullmatch(r'(?:[0-9]|1[01])\.png', img) else None
                    image_quality = (1 if post.get('image_partial') else 2) if path and path.is_file() else 0
                    prior_quality = db.execute('SELECT quality FROM radar_image_quality WHERE text_hash=?', (text_hash,)).fetchone()
                    image_digest = None
                    if image_quality == 2 and path.stat().st_size <= 12_000_000:
                        image_digest = hashlib.sha256(path.read_bytes()).hexdigest()
                    prior_digest = db.execute('SELECT digest FROM radar_image_signatures WHERE text_hash=?', (text_hash,)).fetchone()
                    seen_image = bool(image_digest and db.execute('SELECT 1 FROM radar_image_observations WHERE text_hash=? AND digest=?', (text_hash, image_digest)).fetchone())
                    # Older history has no recorded image quality. A newly visible
                    # image is worth one retry; afterwards the recorded quality
                    # prevents the same unchanged capture being processed again.
                    improved_image = bool(old and old[1] == text_hash and image_quality > (prior_quality[0] if prior_quality else 0))
                    changed_image = bool(old and old[1] == text_hash and image_digest and prior_quality and prior_quality[0] == 2 and
                                         not seen_image and (not prior_digest or image_digest != prior_digest[0]))
                    image_update = improved_image or changed_image
                    if converged and not image_update:
                        alias = db.execute('SELECT text_hash FROM radar_post_aliases WHERE link=?', (link,)).fetchone()
                        db.execute('INSERT INTO radar_post_aliases(link,text_hash,first_seen,last_seen) VALUES (?,?,?,?) ON CONFLICT(link) DO UPDATE SET text_hash=excluded.text_hash,last_seen=excluded.last_seen', (link, text_hash, stamp, stamp))
                        db.execute('UPDATE posts SET last_seen=? WHERE id IN (?,?)', (stamp, by_link[0], by_text[0]))
                        if not alias or alias[0] != text_hash:
                            prior = db.execute('SELECT r.subject, r.source_link FROM radar_story_sources s JOIN radar_stories r ON r.id=s.story_id WHERE s.text_hash=?', (text_hash,)).fetchone()
                            covered.append({'subject': prior[0] if prior else 'Previously seen post', 'link': link,
                                            'prior_link': (safe_link(prior[1]) if prior else None) or safe_link(by_text[2])})
                        duplicates += 1
                        continue
                    # Exact text can appear under a different post URL. Record
                    # each new source without repeating the story summary.
                    if by_text and by_text[1] == text_hash and link and by_text[2] and link != by_text[2] and not by_link and not image_update:
                        alias = db.execute('SELECT 1 FROM radar_post_aliases WHERE link=?', (link,)).fetchone()
                        db.execute('INSERT INTO radar_post_aliases(link,text_hash,first_seen,last_seen) VALUES (?,?,?,?) ON CONFLICT(link) DO UPDATE SET text_hash=excluded.text_hash,last_seen=excluded.last_seen', (link, text_hash, stamp, stamp))
                        db.execute('UPDATE posts SET last_seen=? WHERE id=?', (stamp, by_text[0]))
                        if not alias:
                            prior = db.execute('SELECT r.subject, r.source_link FROM radar_story_sources s JOIN radar_stories r ON r.id=s.story_id WHERE s.text_hash=?', (text_hash,)).fetchone()
                            if prior:
                                covered.append({'subject': prior[0], 'link': link, 'prior_link': safe_link(prior[1]) or safe_link(by_text[2])})
                            else:
                                covered.append({'subject': 'Previously seen post', 'link': link, 'prior_link': safe_link(by_text[2])})
                        duplicates += 1
                        continue
                    if old and old[1] == text_hash and not recovered_link and not image_update:
                        db.execute('UPDATE posts SET last_seen=? WHERE id=?', (stamp, old[0]))
                        duplicates += 1
                        continue
                    attempted += 1
                    image_status = ('partially captured' if post.get('image_partial') else 'captured') if path and path.is_file() else 'not captured'
                    media_count = post.get('media_count')
                    media_count = media_count if type(media_count) is int and 0 <= media_count <= 100 else 0
                    image_count = post.get('image_count')
                    image_count = image_count if type(image_count) is int and 1 <= image_count <= 3 and path and path.is_file() else (1 if path and path.is_file() else 0)
                    if media_count > 1:
                        media_note = '; ' + ('combined capture' if image_count > 1 else 'capture') + ' includes ' + str(image_count) + ' of ' + str(media_count) + ' candidate images'
                        if image_count < media_count:
                            media_note += '; remaining images not analyzed'
                    else:
                        media_note = ''
                    if post.get('carousel') is True:
                        media_note += '; possible carousel: additional pages were not examined'
                    elif path and path.is_file():
                        media_note += '; hidden carousel pages may not have been detected or examined'
                    image_status += media_note
                    try:
                        result = dict(bounded_call(deadline, request_model, post['text'], path if path and path.is_file() else None))
                    except Exception as error:
                        if isinstance(error, RunBudgetExceeded) or _transient_model_error(error):
                            keep_for_retry(post, path, 'analysis', count_attempt=not isinstance(error, RunBudgetExceeded))
                        else:
                            leave_for_manual_review(post, path)
                        failed += 1
                        count_failure('analysis', error)
                        items.append({'subject': 'Analysis unavailable', 'summary': 'The local vision or summary analysis failed. It can be retried if this post appears again.',
                                      'why_interesting': 'Open the original post to review it when a link is available.',
                                      'category': 'unclassified', 'status': 'needs review', 'link': link, 'image_status': image_status})
                        continue
                    image_fallback = bool(result.pop('_image_timeout_fallback', ''))
                    if image_fallback:
                        keep_for_retry(post, path, 'image_timeout')
                        text_only_fallbacks += 1
                        image_quality = 0  # Do not mark an unanalyzed image as covered.
                        image_status = 'captured; image analysis timed out, text only' + media_note
                        result['category_note'] = 'Image analysis timed out; summary uses post text only. Review the image.'
                    if COMMENT_SIGNAL.search(' '.join(result.values())):
                        leave_for_manual_review(post, path, 'comment_review')
                        # Image text or generated prose may include a comment; do not publish it.
                        failed += 1
                        count_failure('comment_review')
                        items.append({'subject': 'Needs review', 'summary': 'The generated summary may include comment content and was withheld.',
                                      'why_interesting': 'Review the original post separately if a link is available.',
                                      'category': 'unclassified', 'status': 'needs review: possible comment content', 'link': link, 'image_status': image_status})
                        continue
                    category_text = result['subject'] + '\n' + result['summary'] + '\n' + post['text'][:4500]
                    try:
                        laya_category = bounded_call(deadline, classify, category_text)
                        try:
                            judgment = bounded_call(deadline, assess, category_text)
                            category = judgment['category']
                            if (image_fallback or changed_image) and judgment['relevance'] == 'unrelated':
                                judgment = dict(judgment, relevance='uncertain')
                            # Laya's topic decision is not a relevance verdict,
                            # but a technical category is enough reason to keep a
                            # disputed exclusion visible for human review.
                            if judgment['relevance'] == 'unrelated' and laya_category != 'other':
                                judgment = dict(judgment, relevance='uncertain')
                            if judgment['relevance'] == 'unrelated':
                                irrelevant_skipped += 1
                                excluded.append({'subject': result['subject'], 'summary': result['summary'], 'link': link})
                                continue
                            if judgment['relevance'] == 'uncertain':
                                relevance_uncertain += 1
                                result['category_note'] = (result.get('category_note', '') + ' Relevance uncertain; review the post.').strip()
                            if category != laya_category:
                                result['category_note'] = (result.get('category_note', '') + ' Models disagree; Laya suggested ' + laya_category + '. Review the post.').strip()
                        except Exception as error:
                            if isinstance(error, RunBudgetExceeded) or _transient_model_error(error):
                                keep_for_retry(post, path, 'classification', count_attempt=not isinstance(error, RunBudgetExceeded))
                            else:
                                leave_for_manual_review(post, path)
                            failed += 1
                            count_failure('second_classification', error)
                            result.update(category=laya_category, status='needs review: second classification failed',
                                          category_note=(result.get('category_note', '') + ' Second classification unavailable; Laya estimate only.').strip(),
                                          link=link, image_status=image_status,
                                          tags=resource_tags(post['text'] + '\n' + result['subject'] + '\n' + result['summary']))
                            items.append(result)
                            continue
                    except Exception as error:
                        if isinstance(error, RunBudgetExceeded) or _transient_model_error(error):
                            keep_for_retry(post, path, 'classification', count_attempt=not isinstance(error, RunBudgetExceeded))
                        else:
                            leave_for_manual_review(post, path)
                        failed += 1
                        count_failure('classification', error)
                        result.update(category='unclassified', status='needs review: classification failed', link=link, image_status=image_status)
                        items.append(result)
                        continue
                    result.update(category=category, status='updated' if old else 'new', link=link, image_status=image_status,
                                  tags=resource_tags(post['text'] + '\n' + result['subject'] + '\n' + result['summary']))
                    if not link:
                        result['status'] = 'needs review: original link unavailable'
                        result['category_note'] = (result.get('category_note', '') + ' Original post link was not recovered; this item does not count toward the linked-story limit.').strip()
                    matched = None
                    possible = False
                    comparison_failed = False
                    possible_links = []
                    if image_update:
                        previous = db.execute('SELECT s.story_id, r.subject, r.source_link, r.summary FROM radar_story_sources s JOIN radar_stories r ON r.id=s.story_id WHERE s.text_hash=?', (text_hash,)).fetchone()
                        if previous:
                            # A clearer image warrants another analysis, not an
                            # automatic repeated summary when it adds no facts.
                            try:
                                image_relation = bounded_call(deadline, compare_stories, previous[1] + '\n' + previous[3], result['subject'] + '\n' + result['summary'])
                                if image_fallback and image_relation == 'same':
                                    image_relation = 'uncertain'
                                if image_relation == 'same' and story_dedupe.has_new_numbers(previous[1] + ' ' + previous[3], result['subject'] + ' ' + result['summary']):
                                    image_relation = 'update'
                            except Exception:
                                story_comparison_failures += 1
                                image_relation = 'uncertain'
                            # This is the same post. A changed or uncertain
                            # summary must be retained rather than silently lost.
                            if image_relation != 'same':
                                if image_relation == 'uncertain':
                                    result['category_note'] = (result.get('category_note', '') + ' Image update comparison uncertain; retained for review.').strip()
                                image_relation = 'update'
                            matched = (previous[0], image_relation, previous[1], safe_link(previous[2]))
                    for _score, sid, prior_subject, prior_summary, prior_link in story_dedupe.candidates(db, result['subject'], result['summary']):
                        if matched:
                            break
                        # An older observation can recur after a later update.
                        # Compare against the historical observation itself,
                        # rather than interpreting old numbers as a new update.
                        historical = story_dedupe.previous_identical_observation(db, sid, result['subject'], result['summary'])
                        if not image_fallback and historical:
                            try:
                                history_relation = bounded_call(deadline, compare_stories,
                                    historical[0] + '\n' + historical[1],
                                    result['subject'][:250] + '\n' + result['summary'][:500] + '\nSource post: ' + post['text'][:900])
                            except Exception:
                                history_relation = 'uncertain'
                                story_comparison_failures += 1
                                comparison_failed = True
                            if history_relation == 'same':
                                matched = (sid, 'same', prior_subject, safe_link(prior_link))
                                break
                            if history_relation == 'uncertain':
                                possible = True
                                if safe_link(prior_link):
                                    possible_links.append(safe_link(prior_link))
                                continue
                        try:
                            relation = bounded_call(deadline, compare_stories, prior_subject + '\n' + prior_summary, result['subject'] + '\n' + result['summary'])
                            if image_fallback and relation == 'same':
                                relation = 'uncertain'
                        except Exception:
                            story_comparison_failures += 1
                            possible = True
                            comparison_failed = True
                            if safe_link(prior_link):
                                possible_links.append(safe_link(prior_link))
                            continue
                        if relation == 'same' and story_dedupe.has_new_numbers(prior_subject + ' ' + prior_summary, result['subject'] + ' ' + result['summary']):
                            relation = 'update'
                        if relation in ('same', 'update'):
                            matched = (sid, relation, prior_subject, safe_link(prior_link))
                            break
                        if relation == 'uncertain':
                            possible = True
                            if safe_link(prior_link):
                                possible_links.append(safe_link(prior_link))
                    if possible and not matched:
                        result['category_note'] = (result.get('category_note', '') + ' Possible story overlap; retained for review.').strip()
                        if possible_links:
                            result['related_links'] = list(dict.fromkeys(possible_links))
                        if comparison_failed and retry:
                            review_post = dict(post, _related_link=possible_links[0] if possible_links else None)
                            keep_for_retry(review_post, path, 'story_comparison')
                            retry.manual(RetryQueue.key(post['text']))
                    if old:
                        db.execute('UPDATE posts SET link=COALESCE(link, ?), text_hash=?, last_seen=? WHERE id=?', (link, text_hash, stamp, old[0]))
                    else:
                        db.execute('INSERT INTO posts (link,text_hash,first_seen,last_seen) VALUES (?,?,?,?)', (link,text_hash,stamp,stamp))
                    if link:
                        db.execute('INSERT INTO radar_post_aliases(link,text_hash,first_seen,last_seen) VALUES (?,?,?,?) ON CONFLICT(link) DO UPDATE SET text_hash=excluded.text_hash,last_seen=excluded.last_seen', (link, text_hash, stamp, stamp))
                    db.execute('INSERT INTO radar_image_quality(text_hash,quality) VALUES (?,?) ON CONFLICT(text_hash) DO UPDATE SET quality=MAX(quality,excluded.quality)', (text_hash, image_quality))
                    if image_digest and not image_fallback:
                        if prior_digest:
                            db.execute('INSERT OR IGNORE INTO radar_image_observations(text_hash,digest,observed) VALUES (?,?,?)', (text_hash, prior_digest[0], stamp))
                        db.execute('INSERT OR IGNORE INTO radar_image_observations(text_hash,digest,observed) VALUES (?,?,?)', (text_hash, image_digest, stamp))
                        db.execute('INSERT INTO radar_image_signatures(text_hash,digest,observed) VALUES (?,?,?) ON CONFLICT(text_hash) DO UPDATE SET digest=excluded.digest,observed=excluded.observed', (text_hash, image_digest, stamp))
                    if image_update:
                        detail = 'Reanalyzed after an image changed or had no recorded fingerprint.' if changed_image else 'Reanalyzed after a better image capture became available.'
                        result['category_note'] = (result.get('category_note', '') + ' ' + detail).strip()
                    if matched and matched[1] == 'same':
                        sid, _relation, prior_subject, prior_link = matched
                        story_duplicates += 1
                        story_dedupe.add_source(db, sid, text_hash, link, stamp)
                        story_dedupe.observe(db, sid, text_hash, result['subject'], result['summary'], link, 'same', stamp)
                        if sid in story_items:
                            if link:
                                story_items[sid].setdefault('related_links', []).append(link)
                        else:
                            covered.append({'subject': prior_subject, 'link': link, 'prior_link': prior_link})
                        continue
                    if matched and matched[1] == 'update':
                        sid, _relation, _prior_subject, prior_link = matched
                        if link:
                            result['status'] = 'story update'
                        if prior_link:
                            result['related_links'] = [prior_link]
                        story_dedupe.add_source(db, sid, text_hash, link, stamp)
                        story_dedupe.observe(db, sid, text_hash, result['subject'], result['summary'], link, 'update', stamp)
                        db.execute('UPDATE radar_stories SET subject=?, summary=?, category=?, source_link=COALESCE(?, source_link), last_seen=? WHERE id=?', (result['subject'], result['summary'], category, link, stamp, sid))
                    else:
                        sid = story_dedupe.new_story(db, result['subject'], result['summary'], category, link, stamp, text_hash)
                    items.append(result)
                    story_items[sid] = result
                if deadline is not None and time.monotonic() >= deadline:
                    budget_exhausted = True
                # Keep eligible unseen candidates beyond either limit, within
                # the existing private queue's hard record and image caps.
                if retry:
                    for post in posts[processed:]:
                        if post.get('_retry_key') or detect_post_language(post.get('text', '')) not in ('en', 'de'):
                            continue
                        key = RetryQueue.key(post['text'])
                        if retry.db.execute('SELECT 1 FROM retry_posts WHERE key=?', (key,)).fetchone():
                            continue
                        text_hash = identity({'text': post['text']})
                        if db.execute('SELECT 1 FROM posts WHERE text_hash=?', (text_hash,)).fetchone():
                            continue
                        img = post.get('image')
                        image = Path(tmp) / img if isinstance(img, str) and re.fullmatch(r'(?:[0-9]|1[01])\.png', img) else None
                        if keep_for_retry(post, image, 'deferred'):
                            deferred_queued += 1
                name = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.html'
                target = STATE / name
                evidence = retain_evidence(Path(tmp), posts, Path(name).stem)
                report_written = False
                try:
                    remaining = [(key, text, link, reason, manual, related_link) for key, text, link, reason, manual, related_link in
                                 retry.db.execute('SELECT key,text,link,reason,manual,related_link FROM retry_posts')
                                 if key not in resolved_retries] if retry else []
                    retry_status = {'pending': sum(not manual for _, _, _, _, manual, _ in remaining),
                                    'manual': sum(bool(manual) for _, _, _, _, manual, _ in remaining),
                                    'manual_items': [{'key': key, 'text': text, 'link': link, 'reason': reason, 'related_link': related}
                                                     for key, text, link, reason, manual, related in remaining if manual],
                                    'overflow': retry_overflow, 'overflow_items': overflow_items} if retry else None
                    if retry_status is not None:
                        retry_status['budget_exhausted'] = budget_exhausted
                        retry_status['deferred_queued'] = deferred_queued
                        retry_status['capture_paused'] = capture_paused
                        retry_status['all_failed_queued'] = bool(failed and failed == attempted - irrelevant_skipped and retry_saved and retry_status['pending'] and not retry_overflow)
                    diagnostics = {'missing_links': sum(not bool(safe_link(p.get('link'))) for p in fresh_posts),
                                   'images': sum(bool(p.get('image')) for p in fresh_posts),
                                   'partial_images': sum(bool(p.get('image') and p.get('image_partial')) for p in fresh_posts),
                                   'multi_image_posts': sum(type(p.get('media_count')) is int and p['media_count'] > 1 for p in fresh_posts),
                                   'failed': failed, 'text_only_fallbacks': text_only_fallbacks,
                                   'story_comparison_failures': story_comparison_failures,
                                   'duplicates': duplicates, 'story_duplicates': story_duplicates}
                    report = render(items, stamp, stopped, language_skipped, irrelevant_skipped, relevance_uncertain, covered, excluded, len(fresh_posts), processed,
                                    str(evidence.relative_to(STATE)) if evidence else None, retry_status, len(posts), diagnostics)
                    target.write_text(report, encoding='utf-8')
                    report_written = True
                    artifact_version = publish_artifact(target)
                except BaseException:
                    # An update can succeed even when its readback fails or
                    # times out. Preserve the exact report and its evidence
                    # for reconciliation; the latest pointer and seen history
                    # remain untouched. Before the report exists, cleanup is safe.
                    if evidence and not report_written:
                        shutil.rmtree(evidence, ignore_errors=True)
                    raise
                db.commit()
                if retry:
                    retry.resolve(resolved_retries)
                latest_temp = STATE / (name + '.latest-tmp')
                latest_temp.write_text(report, encoding='utf-8')
                os.replace(latest_temp, STATE / 'latest.html')
                all_failed = bool(failed and failed == attempted - irrelevant_skipped)
                retryable_all_failed = bool(all_failed and retry_saved and retry and retry.counts()['pending'] and not retry_overflow)
                print(json.dumps({'report': str(target), 'artifact': ARTIFACT_SLUG, 'artifact_version': artifact_version, 'new_items': sum(i['status'] == 'new' for i in items),
                                  'updated_items': sum(i['status'] == 'updated' for i in items), 'failed_items': failed,
                                  'duplicates': duplicates, 'story_duplicates': story_duplicates, 'story_comparison_failures': story_comparison_failures,
                                  'story_updates': sum(i['status'] == 'story update' for i in items), 'captured': len(fresh_posts), 'available': len(posts), 'processed': processed, 'deferred': len(posts) - processed, 'language_skipped': language_skipped,
                                  'irrelevant_skipped': irrelevant_skipped, 'relevance_uncertain': relevance_uncertain,
                                  'text_only_fallbacks': text_only_fallbacks,
                                  'retry_selected': len(retry_posts), 'retry_overflow': retry_overflow,
                                  'deferred_queued': deferred_queued,
                                  'capture_paused_for_queue': capture_paused,
                                  'budget_exhausted': budget_exhausted,
                                  'retryable_all_failed': retryable_all_failed,
                                  'retry_queue': retry.counts() if retry else None,
                                  'capture_stopped': stopped,
                                  'failure_reasons': failure_reasons,
                                  'capture_stats': _capture_stats,
                                  'missing_links': sum(not bool(safe_link(p.get('link'))) for p in fresh_posts),
                                  'images_captured': sum(bool(p.get('image')) for p in fresh_posts),
                                  'partial_images': sum(bool(p.get('image') and p.get('image_partial')) for p in fresh_posts),
                                  'multi_image_posts': sum(type(p.get('media_count')) is int and p['media_count'] > 1 for p in fresh_posts)}))
                if all_failed and not budget_exhausted and not retryable_all_failed:
                    raise RuntimeError('All local analyses failed; inspect the report and local services.')
                if stopped:
                    raise RuntimeError('Browser capture stopped at ' + stopped['stage'] + ' / ' + stopped['kind'] + '; partial report saved.')
                if capture_paused and retry and retry.counts()['pending'] == 0 and retry.counts()['manual'] > 0:
                    raise RuntimeError('Recovery queue needs manual review before feed capture can resume; report saved.')


if __name__ == '__main__':
    main()
