"""Shared helpers for KopfSprung scripts (standard library only)."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def expand(path: str | Path) -> Path:
    return Path(path).expanduser().resolve()


def load_json(path: str | Path) -> Any:
    p = Path(path)
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except FileNotFoundError as exc:
        raise SystemExit(f'Missing required file: {p}') from exc
    except json.JSONDecodeError as exc:
        raise SystemExit(f'Invalid JSON in {p}: {exc}') from exc


def atomic_write_json(path: str | Path, data: Any, *, backup: bool = True) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if backup and p.exists():
        backups = p.parents[1] / 'backups' if len(p.parents) > 1 else p.parent / 'backups'
        backups.mkdir(parents=True, exist_ok=True)
        # A unique suffix: the stamp alone is second-granular, so two writes inside
        # one second collided and the second silently overwrote the first recovery
        # copy. (The temp file below already uses mkstemp, so only the backup name
        # was shared.)
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        shutil.copy2(p, backups / f'{p.stem}-{stamp}-{uuid.uuid4().hex[:8]}{p.suffix}')
    fd, tmp_name = tempfile.mkstemp(prefix=p.name + '.', dir=p.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write('\n')
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, p)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open('rb') as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()



def safe_slug(value: str) -> str:
    """Validate an identifier before using it as a directory component."""
    import re
    slug = str(value).strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", slug):
        raise SystemExit(f"Unsafe slug: {value!r}")
    return slug

def slugify(text: str) -> str:
    import re
    value = text.strip().lower()
    value = re.sub(r'[^a-z0-9]+', '-', value)
    value = re.sub(r'-+', '-', value).strip('-')
    return value or 'item'


def require_workspace(workspace: str | Path) -> Path:
    ws = expand(workspace)
    required = [
        ws / 'configuration.json',
        ws / 'profile' / 'learner-profile.json',
        ws / 'progress' / 'progress.json',
        ws / 'reviews' / 'review-queue.json',
        ws / 'misconceptions' / 'misconception-log.json',
        ws / 'sources' / 'source-manifest.json',
    ]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        raise SystemExit('Not an initialized Aion Learning workspace. Missing:\n- ' + '\n- '.join(missing))
    return ws
