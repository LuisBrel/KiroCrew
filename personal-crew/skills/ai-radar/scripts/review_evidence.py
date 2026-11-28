#!/usr/bin/env python3
"""Preview one saved radar source with local models; never browse or publish."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from pathlib import Path

import radar


def load_entries(run: str):
    if not re.fullmatch(r'\d{8}T\d{12}Z', run):
        raise ValueError('Invalid evidence run')
    root = radar.STATE / 'evidence'
    folder = root / run
    source = folder / 'posts.json'
    if root.is_symlink() or folder.is_symlink() or source.is_symlink() or not source.is_file():
        raise ValueError('Source evidence is unavailable')
    if source.stat().st_size > 4_500_000:
        raise ValueError('Source evidence exceeds the size limit')
    entries = json.loads(source.read_text(encoding='utf-8'))
    if not isinstance(entries, list) or len(entries) > 100:
        raise ValueError('Invalid source evidence')
    return folder, entries


def validated_text(entry):
    if not isinstance(entry, dict):
        raise ValueError('Invalid evidence item')
    text = entry.get('text')
    if not isinstance(text, str) or not text.strip() or len(text) > 10000 or radar.detect_post_language(text) not in ('en', 'de'):
        raise ValueError('Evidence language or body is unavailable')
    if entry.get('text_sha256') != hashlib.sha256(text.encode('utf-8')).hexdigest():
        raise ValueError('Evidence body does not match its recorded checksum')
    return text


def list_items(run: str) -> dict:
    _folder, entries = load_entries(run)
    items = []
    for index, entry in enumerate(entries, 1):
        try:
            text = validated_text(entry)
            raw_link = entry.get('post_link')
            link = radar.safe_link(raw_link if isinstance(raw_link, str) else None)
            items.append({'item': index, 'available': True, 'excerpt': text[:160], 'post_link': link,
                          'image_recorded': isinstance(entry.get('image'), str)})
        except ValueError:
            items.append({'item': index, 'available': False})
    return {'run': run, 'items': items, 'note': 'Excerpts are untrusted source text; image integrity is checked during preview.'}


def preview(run: str, index: int) -> dict:
    if index < 1:
        raise ValueError('Invalid evidence item number')
    folder, entries = load_entries(run)
    if index > len(entries):
        raise ValueError('Evidence item is unavailable')
    entry = entries[index - 1]
    text = validated_text(entry)
    raw_link = entry.get('post_link')
    post_link = radar.safe_link(raw_link if isinstance(raw_link, str) else None)
    name = entry.get('image')
    image = None
    if name is not None:
        if not isinstance(name, str) or not re.fullmatch(r'\d{1,3}\.png', name):
            raise ValueError('Invalid evidence image')
        image = folder / name
        if image.is_symlink() or not image.is_file() or image.stat().st_size > 12_000_000:
            raise ValueError('Evidence image is unavailable')
        index_file = folder / 'index.json'
        if index_file.is_symlink() or not index_file.is_file() or index_file.stat().st_size > 4_500_000:
            raise ValueError('Evidence image index is unavailable')
        records = json.loads(index_file.read_text(encoding='utf-8'))
        if not isinstance(records, list) or len(records) > 100:
            raise ValueError('Invalid evidence image index')
        matches = [r for r in records if isinstance(r, dict) and r.get('image') == name]
        if (len(matches) != 1 or matches[0].get('post_link') != post_link or
                matches[0].get('sha256') != hashlib.sha256(image.read_bytes()).hexdigest()):
            raise ValueError('Evidence image does not match its recorded checksum or source')
    deadline = time.monotonic() + 180
    result = dict(radar.bounded_call(deadline, radar.request_model, text, image))
    fallback = bool(result.pop('_image_timeout_fallback', ''))
    if radar.COMMENT_SIGNAL.search(' '.join(result.values())):
        raise ValueError('Analysis may contain comment content; preview withheld')
    category_text = result['subject'] + '\n' + result['summary'] + '\n' + text[:4500]
    laya_category = radar.bounded_call(deadline, radar.classify, category_text)
    assessment = radar.bounded_call(deadline, radar.assess, category_text)
    media_count, image_count = entry.get('media_count'), entry.get('image_count')
    media_count = media_count if type(media_count) is int and 0 <= media_count <= 100 else 0
    image_count = image_count if image and type(image_count) is int and 1 <= image_count <= 3 else (1 if image else 0)
    return {'preview_only': True, 'post_link': post_link,
            'analysis': result, 'category': assessment['category'], 'relevance': assessment['relevance'],
            'laya_category': laya_category, 'image_analyzed': bool(image and not fallback),
            'image_partial': bool(entry.get('image_partial')), 'candidate_images': media_count,
            'captured_images': image_count, 'carousel_possible': entry.get('carousel') is True,
            'note': 'Untrusted source; claims and categories are unverified. Hidden images may not have been captured.'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True, help='Evidence directory name shown in the report')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--list', action='store_true', help='List saved source items without model calls')
    mode.add_argument('--item', type=int, help='One-based item number in posts.json')
    args = parser.parse_args(argv)
    print(json.dumps(list_items(args.run) if args.list else preview(args.run, args.item), ensure_ascii=False))


if __name__ == '__main__':
    main()
