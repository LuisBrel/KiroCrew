#!/usr/bin/env python3
"""Local, non-destructive retirement preparation; never deletes a repository.

Preserves all supplied Git refs, restore-tests a self-contained bundle, accounts
for LFS and submodules, prepares exact source imports, and reports unresolved gates.
No network, credentials, package installation, workflow enabling or candidate
execution is performed. A local mirror must first be synchronized by its owner.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile
import time
from typing import Any

REPOS = {'AI-Venture', 'AirMLX', 'neural-rule-packing-lab'}
HEX = re.compile(r'[0-9a-f]{40}\Z')
MAX_OUTPUT = 64 * 1024 * 1024
MAX_OBJECT = 1024 * 1024
MAX_FILES = 100_000
LFS = re.compile(rb'version https://git-lfs.github.com/spec/v1\noid sha256:([0-9a-f]{64})\nsize ([0-9]+)\n?\Z')

class RetirementError(ValueError):
    pass


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def oid(kind: str, raw: bytes) -> str:
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def exact_path(path: Path | str) -> Path:
    p = Path(path).expanduser().absolute()
    if p.resolve() != p:
        raise RetirementError('Symlink or ambiguous filesystem path')
    return p


def read(path: Path, limit: int = MAX_OUTPUT) -> bytes:
    p = exact_path(path)
    if not p.is_file() or p.stat().st_nlink != 1:
        raise RetirementError('Input is not an unlinked regular file')
    with p.open('rb') as f:
        raw = f.read(limit + 1)
    if len(raw) > limit:
        raise RetirementError('Read exceeds declared bound')
    return raw


def file_info(path: Path, limit: int) -> dict:
    p=exact_path(path)
    before=p.stat()
    if not p.is_file() or before.st_nlink != 1 or before.st_size > limit:
        raise RetirementError('Unbounded, linked or invalid preserved file')
    h=hashlib.sha256();total=0
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            total+=len(block)
            if total>limit:raise RetirementError('File grew beyond copy budget')
            h.update(block)
    after=p.stat()
    if (before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns):
        raise RetirementError('Preserved file changed during verification')
    return {'sha256':h.hexdigest(),'bytes':total}


def copy_verified(source: Path, destination: Path, expected: dict, limit: int) -> None:
    if file_info(source,limit)!=expected:raise RetirementError('Source copy identity mismatch')
    source=exact_path(source);destination=exact_path(destination)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with source.open('rb') as src, destination.open('xb') as dst:
        count=0
        for block in iter(lambda:src.read(1024*1024),b''):
            count+=len(block)
            if count>limit:raise RetirementError('Copy budget exceeded')
            dst.write(block)
        dst.flush();os.fsync(dst.fileno())
    if file_info(destination,limit)!=expected:raise RetirementError('Copied bytes differ')


def write(path: Path, raw: bytes) -> None:
    path = exact_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())


def git(root: Path | None, *args: str, data: bytes | None = None,
        timeout: int = 120, cap: int = MAX_OUTPUT) -> bytes:
    command = ['git', '-c', 'core.hooksPath=/dev/null', '-c', 'core.fsmonitor=false',
               '-c', 'protocol.file.allow=always', '-c', 'gc.auto=0']
    if root is not None:
        command += ['-C', str(exact_path(root))]
    command += list(args)
    env = {k: os.environ[k] for k in ('PATH','SYSTEMROOT') if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT='0', GIT_LFS_SKIP_SMUDGE='1', GIT_NO_REPLACE_OBJECTS='1')
    # Bound captured output while the process runs, rather than allocating an
    # arbitrarily large PIPE result and checking it only after completion.
    with tempfile.TemporaryFile() as stdin, tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        if data is not None:
            if len(data) > cap: raise RetirementError('Git input exceeds bound')
            stdin.write(data); stdin.seek(0)
        process = subprocess.Popen(command, stdin=stdin, stdout=stdout, stderr=stderr,
                                   env=env, start_new_session=os.name == 'posix')
        started = time.monotonic()
        try:
            while process.poll() is None:
                if (os.fstat(stdout.fileno()).st_size > cap or
                    os.fstat(stderr.fileno()).st_size > cap):
                    raise RetirementError('Git output exceeds bound')
                if time.monotonic() - started > timeout:
                    raise RetirementError('Git operation timed out')
                time.sleep(0.01)
        except BaseException:
            if os.name == 'posix':
                import signal
                try: os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError: pass
            else: process.kill()
            process.wait()
            raise
        if process.returncode:
            raise RetirementError('Local Git operation failed: ' + args[0])
        stdout.seek(0); raw = stdout.read(cap + 1)
        if len(raw) > cap or os.fstat(stderr.fileno()).st_size > cap:
            raise RetirementError('Git output exceeds bound')
        return raw



def refs(root: Path) -> dict[str, str]:
    output = git(root, 'for-each-ref', '--format=%(refname) %(objectname)').decode()
    result = {}
    for line in output.splitlines():
        name, sha = line.split(' ', 1)
        if not name.startswith('refs/') or not HEX.fullmatch(sha):
            raise RetirementError('Unexpected reference format')
        result[name] = sha
    if not result:
        raise RetirementError('No refs to preserve')
    return result


def inventory_objects(root: Path) -> dict:
    rows = git(root, 'rev-list', '--objects', '--all', '--no-object-names').decode().splitlines()
    ids = sorted(set(rows))
    if not ids or len(ids) > MAX_FILES or any(not HEX.fullmatch(x) for x in ids):
        raise RetirementError('Object inventory is absent, unsupported or exceeds limit')
    check = git(root, 'cat-file', '--batch-check=%(objectname) %(objecttype) %(objectsize)',
                data=('\n'.join(ids)+'\n').encode()).decode().splitlines()
    lfs = {}; submodules = set(); total = 0; counts = {}
    for line in check:
        sha, kind, size_text = line.split(); size = int(size_text)
        total += size; counts[kind] = counts.get(kind, 0) + 1
        if kind == 'blob' and size <= 1024:
            content = git(root, 'cat-file', 'blob', sha, cap=1024)
            match = LFS.fullmatch(content)
            if match:
                ident = match[1].decode(); expected = int(match[2])
                if ident in lfs and lfs[ident] != expected:
                    raise RetirementError('Conflicting LFS pointer size')
                lfs[ident] = expected
            elif content.startswith(b'version https://git-lfs.github.com/spec/'):
                raise RetirementError('Unsupported or malformed LFS pointer')
        elif kind == 'tree':
            raw = git(root, 'cat-file', 'tree', sha)
            cursor = 0
            while cursor < len(raw):
                end = raw.index(b'\0', cursor)
                mode, _name = raw[cursor:end].split(b' ', 1)
                child = raw[end+1:end+21]
                if len(child) != 20:
                    raise RetirementError('Invalid raw tree')
                if mode == b'160000':
                    submodules.add(child.hex())
                cursor = end + 21
    return {'objects': len(ids), 'object_types': counts, 'uncompressed_object_bytes': total,
            'lfs_objects': lfs, 'submodule_commits': sorted(submodules)}


def backup_local(source: Path, destination: Path, repository: str,
                 expected_refs: dict[str, str], max_bytes: int = 2 * 1024**3) -> dict:
    """Backup exact all-ref local mirror. Remote freshness is never inferred."""
    if repository not in REPOS or type(max_bytes) is not int or max_bytes < 1024**2:
        raise RetirementError('Unknown repository or invalid capacity')
    source = exact_path(source); destination = exact_path(destination)
    if destination.exists() or destination.is_relative_to(source) or source.is_relative_to(destination):
        raise RetirementError('Use a fresh, external backup destination')
    if any((p/'.git').exists() for p in (destination, *destination.parents)):
        raise RetirementError('Backups cannot enter a source checkout')
    if git(source, 'rev-parse', '--is-bare-repository').strip() != b'true':
        raise RetirementError('Supply a bare mirror, not a working checkout')
    if git(source, 'rev-parse', '--is-shallow-repository').strip() != b'false':
        raise RetirementError('A shallow repository is not complete history')
    if (source/'objects/info/alternates').exists() or (source/'info/grafts').exists():
        raise RetirementError('External object stores or grafts are not an independent backup')
    if list((source/'objects/pack').glob('*.promisor')):
        raise RetirementError('Partial/promisor repositories are not accepted')
    before = refs(source)
    head = read(source/'HEAD',1024)
    if before != expected_refs:
        raise RetirementError('Mirror refs differ from the explicitly supplied snapshot')
    git(source, 'fsck', '--full', '--no-reflogs')
    objects = inventory_objects(source)
    estimated = objects['uncompressed_object_bytes'] + sum(objects['lfs_objects'].values())
    # Two independent copies for the restore test plus conservative overhead.
    destination.parent.mkdir(parents=True, exist_ok=True)
    if estimated * 2 > max_bytes or shutil.disk_usage(destination.parent).free < max_bytes + 128*1024**2:
        raise RetirementError('Backup/restore size budget or free-space headroom insufficient')
    destination.mkdir(mode=0o700, exist_ok=False)
    write(destination/'.incomplete', b'Backup not yet restore-verified.\n')
    bundle = destination/'history.bundle'
    git(source, 'bundle', 'create', str(bundle), '--all', timeout=300)
    git(source, 'bundle', 'verify', str(bundle), timeout=120)
    restore = destination/'restore-test.git'
    git(None, 'clone', '--mirror', '--no-hardlinks', str(bundle), str(restore), timeout=300)
    # Preserve the exact symbolic/detached HEAD too; clone heuristics are not evidence.
    if head.startswith(b'ref: refs/'):
        git(restore,'symbolic-ref','HEAD',head.decode().strip()[5:])
    elif HEX.fullmatch(head.decode().strip()):
        (restore/'HEAD').write_bytes(head)
    else: raise RetirementError('Unsupported HEAD format')
    git(restore, 'fsck', '--full', '--no-reflogs', timeout=300)
    if refs(restore) != before or inventory_objects(restore) != objects:
        raise RetirementError('Restored refs or object inventory differ')
    # No sparse LFS pointers are mistaken for backed-up tensor/data content.
    retained_lfs = []
    for ident, size in objects['lfs_objects'].items():
        origin = source/'lfs/objects'/ident[:2]/ident[2:4]/ident
        expected={'sha256':ident,'bytes':size}
        copy_verified(origin,destination/'lfs/objects'/ident[:2]/ident[2:4]/ident,expected,max_bytes)
        copy_verified(origin,restore/'lfs/objects'/ident[:2]/ident[2:4]/ident,expected,max_bytes)
        retained_lfs.append({'sha256': ident, 'bytes': size})
    if refs(source) != before or read(source/'HEAD',1024) != head:
        raise RetirementError('Source refs moved during backup')
    files = {p.relative_to(destination).as_posix(): file_info(p,max_bytes)
             for p in [bundle, *((destination/'lfs').rglob('*') if (destination/'lfs').exists() else [])] if p.is_file()}
    report = {'schema':'venture.git-preservation.v1','repository':'nibelung-vault/'+repository,
              'refs':before,'head':head.decode().strip(),'inventory':objects,'bundle':files['history.bundle'],
              'lfs_copied':retained_lfs,'restored_refs_match':True,'restored_objects_match':True,
              'source_mutated':False,'network_used':False,'remote_freshness_verified':False,
              'metadata_assets_verified':False,'submodule_content_verified':not objects['submodule_commits'],
              'repository_deletion_authorized':False,'files':files}
    write(destination/'preservation.json',canonical(report))
    (destination/'.incomplete').unlink()
    return report


def verify_backup(backup: Path, restore_to: Path) -> dict:
    """Recheck a retained backup and restore without referring to its old repository."""
    backup=exact_path(backup);restore_to=exact_path(restore_to)
    if restore_to.exists() or restore_to.is_relative_to(backup) or backup.is_relative_to(restore_to):
        raise RetirementError('Use a fresh disjoint restore destination')
    if (backup/'.incomplete').exists():raise RetirementError('Backup is incomplete')
    result=json.loads(read(backup/'preservation.json'))
    if result.get('schema')!='venture.git-preservation.v1':raise RetirementError('Unknown preservation receipt')
    for rel,entry in result['files'].items():
        p=PurePosixPath(rel)
        if p.is_absolute() or '..' in p.parts or str(p)!=rel or '\\' in rel:
            raise RetirementError('Invalid archived path')
        if file_info(backup/rel,max(entry['bytes'],1))!=entry:
            raise RetirementError('Preserved file differs from its digest')
    git(None,'clone','--mirror','--no-hardlinks',str(backup/'history.bundle'),str(restore_to),timeout=300)
    head=result['head']
    if head.startswith('ref: refs/'):
        git(restore_to,'symbolic-ref','HEAD',head[5:])
    elif HEX.fullmatch(head):(restore_to/'HEAD').write_text(head+'\n')
    else:raise RetirementError('Invalid preserved HEAD')
    git(restore_to,'fsck','--full','--no-reflogs',timeout=300)
    if refs(restore_to)!=result['refs'] or inventory_objects(restore_to)!=result['inventory']:
        raise RetirementError('Standalone restoration differs')
    for obj in result['lfs_copied']:
        ident=obj['sha256']
        if not re.fullmatch('[0-9a-f]{64}',ident):raise RetirementError('Invalid LFS identity')
        rel=Path('lfs/objects')/ident[:2]/ident[2:4]/ident
        copy_verified(backup/rel,restore_to/rel,{'sha256':ident,'bytes':obj['bytes']},max(obj['bytes'],1))
    return {'status':'standalone-restore-verified','refs':refs(restore_to),
            'bundle_sha256':result['bundle']['sha256'],'source_repository_accessed':False,
            'metadata_restored':False,'repository_deletion_authorized':False}


def restore_placeholder(recipe: dict, destination: Path) -> dict:
    """Reconstruct only the exact three-object AI-Venture history; verify all hashes."""
    if set(recipe) != {'schema','repository','ref','commit_sha','tree_sha','blob_sha','path','blob_text','commit_text'}:
        raise RetirementError('Unexpected recovery recipe fields')
    if recipe['schema'] != 'venture.placeholder-recovery.v1' or recipe['repository'] != 'nibelung-vault/AI-Venture':
        raise RetirementError('Not the reviewed placeholder recipe')
    if recipe['path'] != '.gitattributes' or recipe['ref'] != 'refs/heads/main':
        raise RetirementError('Unexpected placeholder path or ref')
    blob = recipe['blob_text'].encode(); commit = recipe['commit_text'].encode()
    tree = b'100644 .gitattributes\0' + bytes.fromhex(recipe['blob_sha'])
    for kind, raw in [('blob',blob),('tree',tree),('commit',commit)]:
        if oid(kind,raw) != recipe[kind+'_sha']:
            raise RetirementError('Recovery object hash mismatch')
    dest = exact_path(destination)
    if dest.exists(): raise RetirementError('Do not overwrite an existing directory')
    dest.mkdir(parents=True, mode=0o700)
    git(None,'init','--bare','-q',str(dest))
    for kind,raw in [('blob',blob),('tree',tree),('commit',commit)]:
        actual=git(dest,'hash-object','-t',kind,'-w','--stdin',data=raw).decode().strip()
        if actual != recipe[kind+'_sha']:raise RetirementError('Git rejected object identity')
    git(dest,'update-ref',recipe['ref'],recipe['commit_sha'])
    git(dest,'symbolic-ref','HEAD',recipe['ref'])
    git(dest,'fsck','--full')
    if refs(dest)!={recipe['ref']:recipe['commit_sha']} or inventory_objects(dest)['objects']!=3:
        raise RetirementError('Reconstructed history differs')
    return {'restored':True,'exact_commit':recipe['commit_sha'],'objects':3,'network_used':False}


def assess(preservation: dict, migration: dict) -> dict:
    """Administrative checklist, not authenticated proof or native authority."""
    if not isinstance(preservation,dict) or not isinstance(migration,dict):
        raise RetirementError('Expected preservation and migration records')
    blockers = []
    if preservation.get('schema') != 'venture.git-preservation.v1':
        blockers.append('preservation-receipt-missing')
    for flag in ('restored_refs_match','restored_objects_match','remote_freshness_verified',
                 'metadata_assets_verified','submodule_content_verified'):
        if preservation.get(flag) is not True: blockers.append(flag)
    required = ('source_disposition_complete','destination_source_verified','destination_tests_passed',
                'runtime_dependencies_removed','local_unpushed_work_reviewed','external_references_reviewed',
                'backup_in_owner_custody','licenses_and_notices_preserved')
    for flag in required:
        if migration.get(flag) is not True: blockers.append(flag)
    return {'status':'ready-for-owner-retirement-decision' if not blockers else 'blocked',
            'blockers':blockers,'repository_deletion_authorized':False,
            'notice':'The owner makes the final retirement decision; no delete command exists here.'}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    backup=sub.add_parser('backup-local');backup.add_argument('--source',type=Path,required=True)
    backup.add_argument('--destination',type=Path,required=True);backup.add_argument('--repository',choices=sorted(REPOS),required=True)
    backup.add_argument('--refs-json',type=Path,required=True);backup.add_argument('--max-bytes',type=int,default=2*1024**3)
    rec=sub.add_parser('restore-placeholder');rec.add_argument('--recipe',type=Path,required=True);rec.add_argument('--destination',type=Path,required=True)
    verify=sub.add_parser('verify-backup');verify.add_argument('--backup',type=Path,required=True);verify.add_argument('--restore-to',type=Path,required=True)
    check=sub.add_parser('assess');check.add_argument('--preservation',type=Path,required=True);check.add_argument('--migration',type=Path,required=True)
    a=parser.parse_args(argv)
    try:
        if a.command=='backup-local':r=backup_local(a.source,a.destination,a.repository,json.loads(read(a.refs_json)),a.max_bytes)
        elif a.command=='verify-backup':r=verify_backup(a.backup,a.restore_to)
        elif a.command=='restore-placeholder':r=restore_placeholder(json.loads(read(a.recipe)),a.destination)
        else:r=assess(json.loads(read(a.preservation)),json.loads(read(a.migration)))
    except (RetirementError,OSError,ValueError,subprocess.SubprocessError) as exc:
        print(json.dumps({'status':'blocked','reason':type(exc).__name__,'detail':str(exc) if isinstance(exc,RetirementError) else 'Local preparation failed; inspect retained inputs/output.'}));return 1
    print(json.dumps(r,indent=2));return 1 if r.get('status')=='blocked' else 0

if __name__=='__main__':raise SystemExit(main())
