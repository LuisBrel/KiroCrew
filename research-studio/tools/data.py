#!/usr/bin/env python3
"""Stopped-controller private backups and fresh-directory restores.

The database backup API provides a consistent database image. Stop the controller
and external editors first: ordinary filesystem copying is not an OS snapshot.
Backups contain private sources, assessments and workspace files; protect them.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import stat
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.common import require, dumps, StudioError
from backend.store import Store, verify_connection, SCHEMA_VERSION
from backend.jobs import ProcessLock

MAX_FILES = 10000
MAX_FILE = 200_000_000
MAX_TOTAL = 2_000_000_000


def digest_file(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def backup(home: Path, output: Path):
    home = home.expanduser().absolute()
    output = output.expanduser().absolute()
    require((home / 'studio.sqlite3').is_file(), 'missing_database', 'No existing database was found. Refusing an empty backup.')
    require(not output.exists() and not output.is_symlink(), 'backup_exists', 'Backup path already exists.')
    require(not output.is_relative_to(home), 'unsafe_output', 'Write the backup outside the data directory.')
    require(not home.is_symlink() and not (home/'projects').is_symlink(), 'unsafe_home', 'Backup home and workspace root cannot be symlinks.')
    require(not any(Path(str(home/'studio.sqlite3')+suffix).is_symlink() for suffix in ('','-wal','-shm')), 'unsafe_database', 'Database and journal paths cannot be symlinks.')
    home=home.resolve()
    require(not output.resolve().is_relative_to(home), 'unsafe_output', 'Write backups outside the resolved data directory.')
    lock = ProcessLock(home)
    created = False
    try:
        candidates = [p for p in (home / 'projects').rglob('*')] if (home / 'projects').exists() else []
        require(not any(p.is_symlink() for p in candidates), 'workspace_link', 'A workspace contains a symlink. Review and remove or separately back up the link; no link is followed.')
        files = [p for p in candidates if p.is_file()]
        require(len(files) <= MAX_FILES, 'backup_limit', 'Too many workspace files for this backup tool.')
        sizes = [p.stat().st_size for p in files]
        require(all(n <= MAX_FILE for n in sizes) and sum(sizes) <= MAX_TOTAL, 'backup_limit', 'Workspace exceeds the documented backup size limit. Use a reviewed filesystem backup.')
        with tempfile.TemporaryDirectory(prefix='research-studio-backup-') as temp:
            database = Path(temp) / 'studio.sqlite3'
            # Read-only source: backing up a v1 home must NOT migrate it before
            # capturing the rollback copy. The source schema and project authority
            # remain unchanged; only the advisory lock file is opened in the home.
            source=sqlite3.connect((home/'studio.sqlite3').as_uri()+'?mode=ro',uri=True)
            target=None
            try:
                source.execute('PRAGMA query_only=ON')
                version=source.execute('PRAGMA user_version').fetchone()[0]
                require(1<=version<=SCHEMA_VERSION,'unsupported_database','Unsupported source database schema; no migration or backup was attempted.',409)
                verify_connection(source)
                target=sqlite3.connect(database);source.backup(target)
                verify_connection(target)
            finally:
                if target is not None:target.close()
                source.close()
            if os.name!='nt':database.chmod(0o600)
            names = {'studio.sqlite3': database, **{p.relative_to(home).as_posix(): p for p in files}}
            manifest = {'format': 'research-studio-private-backup', 'version': 1, 'files': {}, 'notice': 'Private backup, not encrypted or externally signed. Restore only a trusted archive.'}
            with output.open('xb') as raw:
                created = True
                if os.name != 'nt': output.chmod(0o600)
                with zipfile.ZipFile(raw, 'w', zipfile.ZIP_DEFLATED) as z:
                    for name, path in names.items():
                        require(not path.is_symlink(), 'workspace_changed', 'A workspace file became a symlink during backup.')
                        before = path.stat()
                        h = hashlib.sha256()
                        count = 0
                        flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0)
                        with os.fdopen(os.open(path, flags), 'rb') as source, z.open(name, 'w') as target:
                            require(stat.S_ISREG(os.fstat(source.fileno()).st_mode), 'not_regular', 'Only regular files can be backed up.')
                            for chunk in iter(lambda: source.read(65536), b''):
                                count += len(chunk)
                                require(count <= MAX_FILE, 'backup_limit', 'A file grew past the backup limit.')
                                h.update(chunk); target.write(chunk)
                        after = path.stat()
                        require(before.st_size == after.st_size == count and before.st_mtime_ns == after.st_mtime_ns, 'workspace_changed', 'A file changed during backup. Stop editors and retry.')
                        manifest['files'][name] = h.hexdigest()
                    z.writestr('backup-manifest.json', dumps(manifest))
        return {'files': len(names), 'archive': str(output), 'sha256': digest_file(output), 'private': True}
    except BaseException:
        if created: output.unlink(missing_ok=True)
        raise
    finally:
        lock.close()


def valid_name(name: str) -> bool:
    p = PurePosixPath(name)
    reserved = {'con', 'prn', 'aux', 'nul', *(f'com{i}' for i in range(1, 10)), *(f'lpt{i}' for i in range(1, 10))}
    if any(part.endswith((' ', '.')) or part.split('.')[0].lower() in reserved or any(ord(c) < 32 or c in '<>"|?*' for c in part) for part in p.parts):
        return False
    return bool(name) and not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name and '\x00' not in name and str(p) == name and (name == 'studio.sqlite3' or name.startswith('projects/'))


def restore(archive: Path, home: Path):
    archive = archive.expanduser().absolute()
    home = home.expanduser().absolute()
    require(not home.exists() and not home.is_symlink(), 'restore_exists', 'Restore requires a new, nonexistent data directory; nothing is overwritten.')
    home.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.research-studio-restore-', dir=home.parent) as temp:
        staging = Path(temp)
        with zipfile.ZipFile(archive) as z:
            info = z.infolist()
            require(len(info) <= MAX_FILES + 2 and len({i.filename for i in info}) == len(info), 'invalid_backup', 'Too many or duplicate archive entries.')
            require(all(i.file_size <= MAX_FILE for i in info) and sum(i.file_size for i in info) <= MAX_TOTAL, 'backup_limit', 'Archive exceeds size limits.')
            manifest_entry = z.getinfo('backup-manifest.json')
            require(manifest_entry.file_size <= 2_000_000, 'backup_limit', 'Manifest is too large.')
            manifest = json.loads(z.read(manifest_entry))
            require(manifest.get('format') == 'research-studio-private-backup' and manifest.get('version') == 1, 'invalid_backup', 'Unsupported backup format.')
            files = manifest.get('files')
            require(isinstance(files, dict) and set(files) == {i.filename for i in info} - {'backup-manifest.json'}, 'invalid_backup', 'Manifest does not match the archive.')
            require('studio.sqlite3' in files, 'invalid_backup', 'Backup has no database.')
            for name, expected in files.items():
                entry = z.getinfo(name)
                kind = stat.S_IFMT(entry.external_attr >> 16)
                require(valid_name(name) and kind in (0, stat.S_IFREG), 'unsafe_archive_path', 'Only regular files in the known backup layout may be restored.')
                target = staging / name
                target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                h = hashlib.sha256(); count = 0
                with z.open(entry) as source, target.open('xb') as out:
                    for chunk in iter(lambda: source.read(65536), b''):
                        count += len(chunk)
                        require(count <= MAX_FILE, 'backup_limit', 'Expanded archive entry exceeds the limit.')
                        h.update(chunk); out.write(chunk)
                require(h.hexdigest() == expected and count == entry.file_size, 'backup_hash_mismatch', 'A restored file does not match its checksum.')
                if os.name != 'nt': target.chmod(0o600)
        store = Store(staging)
        for p in store.projects():
            def sanitize(tx):
                current = tx.project()
                current['workspace'] = str(home / 'projects' / current['id'])
                current['binding'] = {}
                current['active_policy'] = None
                current['canary_remaining'] = 0
                current['scope_revision'] += 1
                current['gates'] = {}
                current['phase'] = 0
                tx.set_project(current)
                for r in tx.list('plan'):
                    if r['status'] == 'awaiting_approval': r['status'] = 'invalidated_by_restore'; tx.update(r['id'], r)
                for r in tx.list('job'):
                    if r['status'] in ('queued', 'running', 'pausing', 'cancelling', 'paused'):
                        r['status'] = 'interrupted'
                        r['error'] = {'code': 'restored_record', 'message': 'Historical restored work; no remote execution was reattached or replayed.'}
                        tx.update(r['id'], r)
                return {'bindings_cleared': True, 'promoted_prompt_reset': True, 'prior_practice_preserved': True}
            store.mutate(p['id'], 'backup.restored', {}, sanitize, actor='operator')
        with store.connection() as c:
            c.execute('DELETE FROM requests')
            c.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        # TemporaryDirectory is moved only after validation/sanitization succeeded.
        os.rename(staging, home)
    return {'home': str(home), 'notice': 'No jobs replayed. Native bindings cleared and prompt baseline restored. Re-link and review new plans explicitly.'}


def encrypted_backup(home: Path, output: Path, passphrase: str):
    from backend.backup_crypto import seal, MAX_BYTES
    output=output.expanduser().absolute()
    require(not output.exists() and not output.is_symlink(),'backup_exists','Output already exists.')
    # A temporary private ZIP is removed on both success and error. The source
    # database remains plaintext; use host disk encryption as appropriate.
    with tempfile.TemporaryDirectory(prefix='rs-encrypt-') as tmp:
        plain=Path(tmp)/'private.zip'
        result=backup(home,plain)
        require(plain.stat().st_size<=MAX_BYTES,'backup_limit','Encrypted format supports at most 128 MiB.')
        encrypted=seal(plain.read_bytes(),passphrase)
        created=False
        try:
            with output.open('xb') as f:
                created=True
                if os.name!='nt': output.chmod(0o600)
                f.write(encrypted); f.flush(); os.fsync(f.fileno())
        except BaseException:
            if created:output.unlink(missing_ok=True)
            raise
    return {'archive':str(output),'sha256':digest_file(output),'encrypted':True,'files':result['files']}


def encrypted_restore(archive: Path, home: Path, passphrase: str):
    from backend.backup_crypto import unseal, MAX_BYTES, HEADER_SIZE
    require(not home.exists(),'restore_exists','Restore requires a new directory.')
    require(archive.stat().st_size<=MAX_BYTES+HEADER_SIZE+16,'backup_limit','Encrypted archive is too large.')
    raw=unseal(archive.read_bytes(),passphrase)
    with tempfile.TemporaryDirectory(prefix='rs-decrypt-') as tmp:
        plain=Path(tmp)/'private.zip'
        with plain.open('xb') as f:
            if os.name!='nt': plain.chmod(0o600)
            f.write(raw)
        return restore(plain,home)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='operation', required=True)
    b = sub.add_parser('backup'); b.add_argument('--home', type=Path, required=True); b.add_argument('--output', type=Path, required=True)
    r = sub.add_parser('restore'); r.add_argument('--archive', type=Path, required=True); r.add_argument('--home', type=Path, required=True)
    b.add_argument('--encrypted',action='store_true',help='Prompt for a passphrase; authenticated encryption, no plaintext fallback.')
    r.add_argument('--encrypted',action='store_true',help='Prompt for the encrypted archive passphrase.')
    clean=sub.add_parser('recover-erasure'); clean.add_argument('--home',type=Path,required=True)
    retire=sub.add_parser('retire-legacy-receipts');retire.add_argument('--home',type=Path,required=True);retire.add_argument('--confirm',action='store_true')
    args = parser.parse_args()
    try:
        if args.operation=='retire-legacy-receipts':
            from backend.lifecycle import retire_unattributed_receipts
            store=Store(args.home);lock=ProcessLock(store.root)
            try:report=retire_unattributed_receipts(store,args.confirm)
            finally:lock.close()
        elif args.operation=='recover-erasure':
            from backend.lifecycle import recover_erasure
            store=Store(args.home); lock=ProcessLock(store.root)
            try: report=recover_erasure(store)
            finally: lock.close()
        elif args.encrypted:
            import getpass
            from backend.backup_crypto import require_available
            # Refuse before the prompt when the optional dependency is missing, so the
            # operator is not asked for a passphrase the run cannot use.
            require_available()
            try:
                phrase=getpass.getpass('Backup passphrase (not stored): ')
                if args.operation=='backup':
                    require(phrase==getpass.getpass('Repeat passphrase: '),'passphrase_mismatch','Passphrases did not match.')
            except EOFError:
                # No terminal (cron, pipe, CI): the bare EOFError explained nothing.
                # No passphrase is taken from the command line and there is no
                # plaintext fallback, so name the requirement instead.
                raise StudioError('passphrase_required','Encrypted backup/restore needs an interactive terminal for its passphrase prompt. Run it in a terminal; the passphrase is never taken from the command line and there is no plaintext fallback.')
            if args.operation=='backup':
                report=encrypted_backup(args.home,args.output,phrase)
            else: report=encrypted_restore(args.archive,args.home,phrase)
        else:
            report = backup(args.home, args.output) if args.operation == 'backup' else restore(args.archive, args.home)
        print(json.dumps(report, indent=2))
    except sqlite3.Error as error:
        # sqlite3.Error is neither OSError nor ValueError, so an unreadable or
        # foreign studio.sqlite3 used to escape as a traceback instead of a
        # refusal. Nothing outside the tool's staging area is replaced: a backup
        # removes its partial archive on failure and a restore renames only after
        # the archive is verified.
        parser.exit(1, 'unreadable_database: ' + str(error) + '\n'
                       '  The data directory database could not be read or written; inspect the home before retrying.\n')
    except (StudioError, OSError, ValueError, zipfile.BadZipFile, KeyError) as error:
        parser.exit(1, type(error).__name__ + ': ' + str(error) + '\n')


if __name__ == '__main__':
    main()
