"""One source registry, with generated legacy and app-kit compatibility views."""
from __future__ import annotations
import copy
from datetime import date
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
import yaml
from .catalog import read_source
from .errors import PolicyViolationError
from .file_safety import atomic_text, bounded_bytes, contained

SOURCE_PATH = 'agent-system/registries/source-catalog.json'


def read_catalog(root: Path) -> dict[str, Any]:
    data = json.loads(bounded_bytes(root, SOURCE_PATH, 500_000))
    ids: set[str] = set()
    aliases: set[str] = set()
    urls: set[str] = set()
    for record in data['sources']:
        if record['id'] in ids or record['url'] in urls:
            raise PolicyViolationError('SOURCE_DUPLICATE', 'Source records must be unique by canonical ID and URL')
        ids.add(record['id']); urls.add(record['url'])
        if record['id'] not in record['aliases'] or len(record['aliases']) != len(set(record['aliases'])):
            raise PolicyViolationError('SOURCE_ALIAS', 'Source aliases must contain the canonical ID exactly once')
        if aliases.intersection(record['aliases']):
            raise PolicyViolationError('SOURCE_ALIAS', 'A source alias cannot identify multiple records')
        aliases.update(record['aliases'])
        u = urlsplit(record['url'])
        if u.scheme != 'https' or not u.hostname or u.username or u.password or u.port not in (None, 443):
            raise PolicyViolationError('SOURCE_URL', 'Sources require credential-free HTTPS')
        for kind, view in record['views'].items():
            if kind not in {'legacy', 'app_kit'} or view['id'] not in record['aliases']:
                raise PolicyViolationError('SOURCE_VIEW', 'Compatibility source view has an invalid alias')
        review = record.get('review') or {}
        if review.get('last_semantic_review'):
            if date.fromisoformat(review['last_semantic_review']) > date.today():
                raise PolicyViolationError('SOURCE_FUTURE', 'A source cannot have a future semantic review')
    return data


def source_views(root: Path, *, catalog: dict[str, Any] | None = None) -> dict[str, str]:
    data = read_catalog(root) if catalog is None else catalog
    legacy = copy.deepcopy(data['metadata']['legacy'])
    app = copy.deepcopy(data['metadata']['app_kit'])
    legacy['inherited_registry_date'] = legacy.get('generated_at')
    legacy['generated_at'] = data.get('catalog_revision_date')
    legacy['generation_semantics'] = 'Deterministic view of the canonical inventory; individual source-review dates are authoritative.'
    legacy['generated_from'] = SOURCE_PATH
    app['generated_from'] = '../' + SOURCE_PATH
    legacy['sources'] = []; app['sources'] = []
    for record in data['sources']:
        review = record.get('review') or {}
        for kind, original in record['views'].items():
            item = copy.deepcopy(original)
            item['url'] = record['url']
            if kind == 'legacy':
                item['canonical_location'] = record['url']
                if review.get('last_semantic_review'):
                    item.update(accessed=review['last_semantic_review'], access_date=review['last_semantic_review'])
                    item['review_origin'] = review.get('review_origin', 'inherited_review')
                    item['status'] = 'verified' if review.get('verification') in {'page_read', 'structured_primary_read'} else 'unverified'
                    if review.get('summary'): item['observed'] = review['summary']
                if record.get('retired'):
                    item['status'] = 'retired'; item['critical'] = False
                    item['observed'] = record['retired']['reason']
                legacy['sources'].append(item)
            else:
                for key in ('verification', 'last_semantic_review', 'last_retrieved_at', 'review_origin', 'baseline_sha256', 'baseline_content_profile', 'normalizer_version', 'semantic_review_scope', 'baseline_review_record', 'content_profile', 'fetch_url'):
                    if key in review: item[key] = review[key]
                if review.get('last_semantic_review'): item['accessed'] = review['last_semantic_review']
                if review.get('summary'): item['note'] = review['summary']
                if record.get('retired'):
                    item['verification'] = 'retired'; item['note'] = record['retired']['reason']
                app['sources'].append(item)
    return {'docs/sources/source-index.yaml': yaml.safe_dump(legacy, sort_keys=False, allow_unicode=True), 'app-kit/research/sources.json': json.dumps(app, indent=2, ensure_ascii=False) + '\n'}


def app_skill_view(root: Path) -> str:
    registry = yaml.safe_load(read_source(root, 'agent-system/registries/skills-index.yaml'))
    mapping = json.loads(read_source(root, 'agent-system/registries/app-kit-integration.json'))
    metadata = copy.deepcopy(mapping['app_kit_metadata'])
    metadata['generated_from'] = '../agent-system/registries/skills-index.yaml'
    metadata['skills'] = [copy.deepcopy(s['app_kit']) for s in registry['skills'] if s.get('discovery') == 'entry']
    return json.dumps(metadata, indent=2, ensure_ascii=False) + '\n'


def record_review(root: Path, source_id: str, result: dict[str, Any], record_relative: str) -> None:
    """Apply one reviewed observation with compare-and-swap and serialized updates.

    A local reviewer statement is not an authenticated human approval. The
    canonical inventory commits atomically; compatibility views are derived and
    can be regenerated after interruption. No network fetch occurs here.
    """
    import fcntl
    import os
    import re
    from datetime import datetime, timezone

    root = root.resolve(strict=True)
    required = ('source_id', 'previous_baseline', 'previous_semantic_review',
                'previous_review_record', 'baseline_sha256', 'baseline_content_profile',
                'normalizer_version', 'last_semantic_review', 'verification',
                'review_origin', 'reviewer', 'summary', 'retrieved_at')
    if not isinstance(result, dict) or not all(key in result for key in required):
        raise PolicyViolationError('SOURCE_REVIEW_INVALID', 'Complete reviewed observation and prior-state binding required')
    if result['source_id'] != source_id or not re.fullmatch(r'[0-9a-f]{64}', str(result['baseline_sha256'])):
        raise PolicyViolationError('SOURCE_REVIEW_INVALID', 'Source and observation identity are invalid')
    try:
        reviewed = date.fromisoformat(result['last_semantic_review'])
        retrieved = datetime.fromisoformat(result['retrieved_at'])
        invalid_date = reviewed > datetime.now(timezone.utc).date() or retrieved.tzinfo is None or not 0 <= (reviewed - retrieved.astimezone(timezone.utc).date()).days <= 2
    except (ValueError, TypeError) as error:
        raise PolicyViolationError('SOURCE_REVIEW_INVALID', 'Invalid observation/review dates') from error
    if invalid_date:
        raise PolicyViolationError('SOURCE_REVIEW_INVALID', 'Review and recent observation dates must be consistent')
    if (result['verification'] != 'page_read' or result['normalizer_version'] != 2
            or not isinstance(result['summary'], str) or len(result['summary'].strip()) < 30
            or not isinstance(result['reviewer'], str) or not result['reviewer'].strip()
            or result['baseline_content_profile'] not in {'default_v2', 'apple_docc_v1'}):
        raise PolicyViolationError('SOURCE_REVIEW_INVALID', 'Explicit reviewer, substantive scope and known normalization required')
    receipt_relative = 'app-kit/' + record_relative
    attestation = json.loads(bounded_bytes(root, receipt_relative, 500_000))
    if (not isinstance(attestation, dict) or attestation.get('schema_version') != 1
            or any(attestation.get(key) != result[key] for key in required)
            or not re.fullmatch(r'[0-9a-f]{64}', str(attestation.get('observation_sha256', '')))):
        raise PolicyViolationError('SOURCE_REVIEW_INVALID', 'Review record must match every critical observation field')

    directory = contained(root, '.local')
    directory.mkdir(exist_ok=True, mode=0o700)
    lock_path = contained(root, '.local/source-catalog.lock')
    descriptor = os.open(lock_path, os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise PolicyViolationError('SOURCE_REVIEW_BUSY', 'Another canonical review is in progress') from error
        data = read_catalog(root)
        matches = [item for item in data['sources'] if source_id in item['aliases']]
        if len(matches) != 1:
            raise PolicyViolationError('SOURCE_ALIAS', 'Reviewed source must resolve exactly once')
        selected = matches[0]
        previous = selected.get('review') or {}
        app_view = selected.get('views', {}).get('app_kit', {})
        if attestation.get('source_url') != selected['url']:
            raise PolicyViolationError('SOURCE_REVIEW_INVALID', 'Receipt URL differs from the canonical source')
        old_state = (previous.get('baseline_sha256', app_view.get('baseline_sha256')),
                     previous.get('last_semantic_review', app_view.get('last_semantic_review')),
                     previous.get('baseline_review_record', app_view.get('baseline_review_record')))
        expected_state = tuple(result[key] for key in ('previous_baseline', 'previous_semantic_review', 'previous_review_record'))
        if old_state != expected_state:
            raise PolicyViolationError('SOURCE_REVIEW_STALE', 'Source review changed since the proposal; regenerate and review again')
        profile = previous.get('content_profile', app_view.get('content_profile', 'default_v2'))
        if result['baseline_content_profile'] != profile:
            raise PolicyViolationError('SOURCE_REVIEW_INVALID', 'Observation uses a different normalization profile')
        review = copy.deepcopy(previous)
        for key in ('baseline_sha256', 'baseline_content_profile', 'normalizer_version',
                    'last_semantic_review', 'verification', 'review_origin', 'summary'):
            review[key] = result[key]
        review['last_retrieved_at'] = result['retrieved_at']
        review['baseline_review_record'] = record_relative
        selected['review'] = review
        data['catalog_revision_date'] = datetime.now(timezone.utc).date().isoformat()
        views = source_views(root, catalog=data)
        # Refuse unsafe output destinations before changing canonical state.
        for relative in [SOURCE_PATH, *views]:
            destination = contained(root, relative)
            if not destination.parent.is_dir():
                raise PolicyViolationError('SOURCE_VIEW_PATH', 'Canonical and generated-view directories must already exist')
        atomic_text(root, SOURCE_PATH, json.dumps(data, indent=2, ensure_ascii=False) + '\n')
        try:
            for name, text in views.items():
                atomic_text(root, name, text)
        except (OSError, PolicyViolationError) as error:
            raise PolicyViolationError('SOURCE_VIEW_REGENERATION_REQUIRED', 'Canonical review committed, but view writing failed; regenerate before proceeding') from error
    finally:
        os.close(descriptor)
