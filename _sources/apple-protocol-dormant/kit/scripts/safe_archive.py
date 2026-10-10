"""Deterministic source delivery; no runtime checks or approvals are fabricated."""
from __future__ import annotations
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import zipfile

MAX_FILES = 20000
MAX_FILE_BYTES = 100 * 1024 * 1024
MAX_TOTAL_BYTES = 512 * 1024 * 1024
IGNORED = {'.git', '.build', 'node_modules', 'dist', '__pycache__', '.pytest_cache', '.apple-agents', '.local', '.venv', 'venv', 'runtime', '.ruff_cache'}
MANIFEST = 'apple-protocol-dormant/PACKAGE_MANIFEST.json'
EPOCH = (2020, 1, 1, 0, 0, 0)


def excluded(name: str) -> bool:
    name = name.casefold()
    return name in IGNORED or name.endswith(('.xcodeproj', '.xcresult', '.egg-info')) or name.startswith('.generated-')


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(name: str) -> PurePosixPath:
    path = PurePosixPath(name)
    if not name or '\\' in name or '\0' in name or path.is_absolute() or path.as_posix() != name or '..' in path.parts:
        raise ValueError('Unsafe archive path')
    protected = {'.ssh', '.aws', '.azure', '.kube', '.npmrc', '.netrc'}
    for part in path.parts:
        value = part.casefold()
        environment = value.startswith('.env') and value != '.env.example'
        private_material = value.endswith(('.env', '.p8', '.p12', '.pfx', '.key', '.pem', '.mobileprovision', '.keystore', '.bundle', '.zip'))
        if value in protected or environment or private_material:
            raise ValueError('Credential material and nested delivery archives are not source content')
    if path.parts[0] != 'apple-protocol-dormant' or len(path.parts) < 2:
        raise ValueError('Archive member is outside apple-protocol-dormant')
    if any(excluded(part) or ':' in part for part in path.parts):
        raise ValueError('Runtime or generated output is not source delivery')
    return path


def source_files(root: Path) -> dict[str, tuple[bytes, int]]:
    root = root.resolve()
    payload: dict[str, tuple[bytes, int]] = {}
    folded: set[str] = set()
    total = 0
    for directory, directories, filenames in os.walk(root, followlinks=False):
        parent = Path(directory)
        kept = []
        for name in sorted(directories):
            entry = parent / name
            if excluded(name):
                continue
            if entry.is_symlink():
                rel = entry.relative_to(root)
                expected = root / 'kit/app-kit/skills' / name
                allowed = len(rel.parts) == 4 and rel.parts[:3] == ('kit', '.agents', 'skills')
                if not allowed or entry.resolve() != expected.resolve() or not (expected / 'SKILL.md').is_file():
                    raise ValueError(f'Unapproved source symlink: {rel}')
                continue  # Canonical aliases are regenerated on installation.
            kept.append(name)
        directories[:] = kept
        for name in sorted(filenames):
            if excluded(name):
                continue
            entry = parent / name
            rel = entry.relative_to(root).as_posix()
            archive_name = f'apple-protocol-dormant/{rel}'
            canonical(archive_name)
            if entry.is_symlink() or not entry.is_file() or archive_name == MANIFEST:
                raise ValueError(f'Unsafe or reserved source member: {rel}')
            if archive_name.casefold() in folded:
                raise ValueError(f'Case-fold collision: {rel}')
            size = entry.stat().st_size
            if size > MAX_FILE_BYTES or total + size > MAX_TOTAL_BYTES or len(payload) >= MAX_FILES:
                raise ValueError('Source exceeds the package resource budget')
            with entry.open('rb') as stream:
                data = stream.read(size + 1)
            if len(data) != size:
                raise ValueError('Source changed while packaging; retry from a stable snapshot')
            mode = 0o755 if entry.stat().st_mode & 0o111 else 0o644
            payload[archive_name] = (data, mode)
            folded.add(archive_name.casefold())
            total += size
    if not payload:
        raise ValueError('Cannot deliver an empty source tree')
    return payload


def encoded(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode('utf-8')


def verify(archive: Path) -> dict[str, object]:
    records: dict[str, zipfile.ZipInfo] = {}
    folded: set[str] = set()
    total = 0
    with zipfile.ZipFile(archive) as handle:
        for member in handle.infolist():
            canonical(member.filename)
            mode = member.external_attr >> 16
            if member.is_dir() or stat.S_ISLNK(mode) or stat.S_IFMT(mode) not in (0, stat.S_IFREG):
                raise ValueError('Only regular source files are permitted')
            if '\0' in member.orig_filename or member.filename.casefold() in folded:
                raise ValueError('Duplicate, ambiguous or NUL-containing member')
            if member.file_size > MAX_FILE_BYTES:
                raise ValueError('Archive member exceeds the read budget')
            total += member.file_size
            if total > MAX_TOTAL_BYTES or len(records) >= MAX_FILES + 1:
                raise ValueError('Archive exceeds the aggregate read budget')
            records[member.filename] = member
            folded.add(member.filename.casefold())
        if MANIFEST not in records or len(records) < 2 or records[MANIFEST].file_size > 8_000_000:
            raise ValueError('A nonempty source payload and bounded manifest are required')
        manifest = json.loads(handle.read(MANIFEST))
        if not isinstance(manifest, dict) or manifest.get('format') != 'apple-protocol-dormant-source-v1':
            raise ValueError('Unrecognized source delivery format')
        if manifest.get('runtime_verification') != 'NOT_RUN_BY_PACKAGER':
            raise ValueError('Packaging must not claim runtime verification')
        files = manifest.get('files')
        if not isinstance(files, list) or not files:
            raise ValueError('Manifest must enumerate source files')
        seen: set[str] = set()
        for record in files:
            if not isinstance(record, dict) or not {'path', 'sha256', 'size', 'mode'} <= record.keys():
                raise ValueError('Invalid manifest record')
            name = record['path']
            canonical(name)
            if name == MANIFEST or name not in records or name in seen:
                raise ValueError('Missing, duplicate or self-referential manifest entry')
            data = handle.read(name)
            if len(data) != record['size'] or digest(data) != record['sha256']:
                raise ValueError(f'Payload checksum mismatch: {name}')
            if record['mode'] not in (0o644, 0o755) or (records[name].external_attr >> 16) & 0o777 != record['mode']:
                raise ValueError('Executable mode does not match the manifest')
            seen.add(name)
        if seen != set(records) - {MANIFEST}:
            raise ValueError('Unlisted archive content')
        if digest(encoded(files)) != manifest.get('source_sha256'):
            raise ValueError('Source identity does not match its manifest')
    sha = hashlib.sha256()
    with archive.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            sha.update(block)
    return {'status': 'PASS', 'scope': 'source_archive_integrity_only', 'files': len(seen), 'source_sha256': manifest['source_sha256'], 'archive_sha256': sha.hexdigest()}


def build(root: Path, output: Path) -> dict[str, object]:
    root = root.resolve()
    if output.is_symlink():
        raise ValueError('Output directory may not be a symlink')
    output = output.resolve()
    if output.is_relative_to(root) and not output.is_relative_to(root / 'dist'):
        raise ValueError('In-tree package output must be under apple-protocol-dormant/dist')
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError('Refusing to overwrite a nonempty output directory')
    payload = source_files(root)
    files = [{'path': name, 'sha256': digest(data), 'size': len(data), 'mode': mode} for name, (data, mode) in sorted(payload.items())]
    identity = digest(encoded(files))
    manifest = {'format': 'apple-protocol-dormant-source-v1', 'source_sha256': identity, 'files': files, 'runtime_verification': 'NOT_RUN_BY_PACKAGER', 'skill_aliases': 'Regenerate using kit/scripts/generate_catalog.py after extraction.'}
    payload[MANIFEST] = (encoded(manifest), 0o644)
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f'apple-protocol-dormant-source-{identity[:12]}.zip'
    with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as handle:
        for name, (data, mode) in sorted(payload.items()):
            info = zipfile.ZipInfo(name, EPOCH)
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | mode) << 16
            handle.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    report = {**verify(archive), 'archive': archive.name, 'generated_at': datetime.now(UTC).isoformat(), 'runtime_verification': 'NOT_RUN_BY_PACKAGER'}
    with (output / 'PACKAGING_REPORT.json').open('x', encoding='utf-8') as stream:
        stream.write(encoded(report).decode('utf-8'))
    return report
