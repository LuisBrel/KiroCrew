#!/usr/bin/env python3
"""Initialize an KopfSprung workspace from the bundled template."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from _common import atomic_write_json, expand, load_json, utc_now


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', help='Target workspace directory')
    parser.add_argument('--name', default='', help='Learner display name')
    parser.add_argument('--learner-id', default='default', help='Stable learner identifier')
    parser.add_argument('--skills-root', default='~/.agents/skills', help='Installed Agent Skills root')
    parser.add_argument('--merge', action='store_true', help='Create missing files in an existing workspace without overwriting state')
    args = parser.parse_args()

    package_root = Path(__file__).resolve().parents[1]
    template = package_root / 'workspace-template'
    target = expand(args.target)

    if target.exists() and any(target.iterdir()) and not args.merge:
        print(f'Refusing to overwrite non-empty directory: {target}', file=sys.stderr)
        print('Use --merge to add only missing template files.', file=sys.stderr)
        return 2

    target.mkdir(parents=True, exist_ok=True)
    for source in template.rglob('*'):
        rel = source.relative_to(template)
        dest = target / rel
        if source.is_dir():
            dest.mkdir(parents=True, exist_ok=True)
        elif not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, dest)

    now = utc_now()
    profile_path = target / 'profile' / 'learner-profile.json'
    profile = load_json(profile_path)
    profile['learner_id'] = args.learner_id
    profile['display_name'] = args.name
    profile['updated_at'] = now
    atomic_write_json(profile_path, profile, backup=False)

    for rel in ['progress/progress.json', 'reviews/review-queue.json', 'misconceptions/misconception-log.json']:
        p = target / rel
        data = load_json(p)
        data['learner_id'] = args.learner_id
        data['updated_at'] = now
        atomic_write_json(p, data, backup=False)

    config_path = target / 'configuration.json'
    config = load_json(config_path)
    config['learner_id'] = args.learner_id
    config['skills_root'] = args.skills_root
    config['created_at'] = config.get('created_at') or now
    config['updated_at'] = now
    atomic_write_json(config_path, config, backup=False)

    print(f'Initialized Aion Learning workspace: {target}')
    print(f'Learner: {args.name or args.learner_id}')
    print('Next: run W01 learner onboarding and save the first session receipt.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
