"""Move explicitly selected Learning Protocol exports into their repository.

Dry-run first. No recursive Desktop sweep, deletion, overwrite, or archive
extraction. All bytes and empty directories are fingerprinted before/after rename.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
PREFIXES = ('Learning Guides - ', 'Learning_Guides_', 'Learning_Protocol_',
            'Python_Implementation_Labs_')


def inventory(path: Path) -> dict:
    path = Path(path)
    if path.is_symlink():
        raise ValueError('Symlinks are not relocated automatically.')
    nodes = [path] if path.is_file() else [path, *sorted(path.rglob('*'))]
    result = {}
    for node in nodes:
        info = node.lstat()
        name = '.' if node == path else str(node.relative_to(path))
        if stat.S_ISDIR(info.st_mode):
            result[name] = {'kind': 'directory'}
        elif stat.S_ISREG(info.st_mode):
            digest = hashlib.sha256()
            with node.open('rb') as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(block)
            if node.stat().st_size != info.st_size or node.stat().st_mtime_ns != info.st_mtime_ns:
                raise ValueError('A file changed during inspection: ' + str(node))
            result[name] = {'kind': 'file', 'bytes': info.st_size, 'sha256': digest.hexdigest()}
        else:
            raise ValueError('Special files or nested symlinks require manual handling: ' + str(node))
    return result


def plan_move(source, destination, *, root=ROOT, desktop=None):
    root = Path(root).resolve()
    desktop = Path(desktop or Path.home() / 'Desktop').resolve()
    source, destination = Path(source), Path(destination)
    if source.is_symlink() or source.parent.resolve() != desktop:
        raise ValueError('Choose a direct Desktop artifact, not a nested or symlink path.')
    if not source.name.startswith(PREFIXES) or not source.exists():
        raise ValueError('Not a known Learning Protocol export: ' + source.name)
    if (source / '.git').exists() or source.resolve() == root or source.resolve() in root.parents:
        raise ValueError('Repositories are not export-cleanup candidates.')
    destination = Path(os.path.abspath(destination))
    if not destination.resolve().is_relative_to(root / 'output' / 'exports'):
        raise ValueError('Relocation destination must stay in output/exports within the owner.')
    if destination.name != source.name:
        raise ValueError('Retain the exact artifact filename during relocation.')
    if destination.exists() or destination.is_symlink():
        raise FileExistsError('Existing destination will not be overwritten: ' + str(destination))
    state = inventory(source)
    return {'source': str(source.absolute()), 'destination': str(destination), 'owner': str(root),
            'inventory': state, 'status': 'planned',
            'files': sum(x['kind'] == 'file' for x in state.values()),
            'bytes': sum(x.get('bytes', 0) for x in state.values())}


def move_checked(plan):
    source, destination = Path(plan['source']), Path(plan['destination'])
    if not destination.resolve().is_relative_to(Path(plan['owner']) / 'output' / 'exports'):
        raise ValueError('Destination moved outside the owner after planning.')
    if inventory(source) != plan['inventory']:
        raise ValueError('Source changed after the plan; nothing moved.')
    if destination.exists() or destination.is_symlink():
        raise FileExistsError('Destination appeared after planning; nothing moved.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.stat().st_dev != destination.parent.stat().st_dev:
        raise ValueError('Cross-volume relocation requires a separate copy/review plan.')
    source.rename(destination)
    if inventory(destination) != plan['inventory']:
        raise RuntimeError('Post-move verification failed; the destination is preserved for recovery.')
    return {**plan, 'status': 'moved_and_hash_verified', 'source_removed': not source.exists(),
            'file_contents_changed': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('artifacts', nargs='+', type=Path)
    parser.add_argument('--destination', required=True, type=Path,
                        help='Owned output/exports folder containing the relocated artifacts')
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    plans = [plan_move(source, args.destination / source.name) for source in args.artifacts]
    if len({p['source'] for p in plans}) != len(plans):
        parser.error('Duplicate input artifact')
    record = {'created_at': datetime.now(timezone.utc).isoformat(), 'applied': args.apply,
              'deleted_unique_files': 0, 'learner_contents_changed': False, 'artifacts': plans}
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    receipts = ROOT / 'output' / '_cleanup'
    receipts.mkdir(parents=True, exist_ok=True)
    path = receipts / ('desktop-relocation-' + stamp + '.json')
    def save():
        temporary = path.with_suffix('.building')
        temporary.write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n')
        temporary.replace(path)
    save()
    if args.apply:
        for index, plan in enumerate(plans):
            record['artifacts'][index] = move_checked(plan)
            save()
    print(json.dumps({'applied': args.apply, 'artifacts': len(plans),
                      'files': sum(p['files'] for p in plans),
                      'bytes': sum(p['bytes'] for p in plans),
                      'receipt': str(path), 'contents_changed': False}, indent=2))


if __name__ == '__main__':
    main()
