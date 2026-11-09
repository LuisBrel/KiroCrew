"""Refresh the offline mockup's embedded catalog; never loads live or private state."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parent
PATTERN = re.compile(r'(<script id="workspace-data" type="application/json">).*?(</script>)', re.S)


def bounded(path: Path, maximum: int) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError('Preview inputs must be regular source files, not symlinks')
    with path.open('rb') as stream:
        raw = stream.read(maximum + 1)
    if len(raw) > maximum:
        raise ValueError('Preview source exceeds its byte bound')
    return raw


def build(*, check: bool = False) -> None:
    files = {name: bounded(WORKSPACE / (name + '.v1.json'), 1024 * 1024)
             for name in ('layout', 'coverage')}
    layout, catalog = json.loads(files['layout']), json.loads(files['coverage'])
    data = {'layout': layout, 'catalog': catalog, 'source': {
        'repository': 'nibelung-vault/kirocrew_apps', 'ref': 'main',
        'catalog_revision': catalog['revision'],
        'layout_sha256': hashlib.sha256(files['layout']).hexdigest(),
        'catalog_sha256': hashlib.sha256(files['coverage']).hexdigest(),
        'runtime_verified': False,
    }}
    path = ROOT / 'index.html'
    html = bounded(path, 256 * 1024).decode('utf-8')
    if len(PATTERN.findall(html)) != 1:
        raise ValueError('Expected one preview data block')
    payload = json.dumps(data, separators=(',', ':'), ensure_ascii=True,
                         allow_nan=False).replace('<', '\\u003c')
    result = PATTERN.sub(lambda match: match[1] + payload + match[2], html)
    if check:
        if result != html:
            raise ValueError('Embedded preview data differs from workspace source; rebuild')
        print('Preview data matches canonical workspace files')
        return
    if result != html:
        descriptor, name = tempfile.mkstemp(dir=ROOT, prefix='.preview-', suffix='.tmp')
        try:
            # newline='': write LF on every OS (text mode would emit CRLF on Windows).
            with os.fdopen(descriptor, 'w', encoding='utf-8', newline='') as stream:
                stream.write(result)
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(name, path.stat().st_mode & 0o777)
            os.replace(name, path)
        finally:
            if os.path.exists(name):
                os.unlink(name)
    print('Built offline preview:', len(result.encode('utf-8')), 'bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Report drift without writing')
    build(check=parser.parse_args().check)
