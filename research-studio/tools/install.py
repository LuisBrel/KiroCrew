#!/usr/bin/env python3
"""Preview an additive KiroCrew app install. Changes require explicit flags."""
from __future__ import annotations
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from doctor import ROOT, check_package


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='Actually invoke the host app install and enable commands.')
    parser.add_argument('--trust-in-process-hooks', action='store_true', help='Acknowledge that reviewed app Python runs with gateway privileges.')
    parser.add_argument('--allow-existing', action='store_true', help='Explicitly allow replacing an existing research-studio install after backup and review.')
    args = parser.parse_args()
    report = check_package()
    commands = [['kirocrew', 'app', 'install', str(ROOT)], ['kirocrew', 'app', 'enable', 'research-studio']]
    print(json.dumps({'mode': 'apply' if args.apply else 'preview only', 'commands': commands, 'diagnostics': report, 'data_preservation': 'Controller data lives outside apps/research-studio; existing projects and sessions are not migrated or deleted.'}, indent=2))
    if not args.apply:
        print('No changes made. Review START_HERE.md before using --apply --trust-in-process-hooks.')
        print('Next, after installing: if the install says it could not reach the running gateway, fully quit KiroCrew (tray icon included) and reopen it. Then open Apps -> Research Studio, take the guided tour, and follow docs/TUTORIAL.md for a first project.')
        return
    if not report['ok']:
        parser.error('Package validation failed; refusing installation.')
    if not args.trust_in_process_hooks:
        parser.error('In-process hooks require explicit acknowledgment; no security setting is changed by this flag.')
    binary = shutil.which('kirocrew')
    if not binary:
        parser.error('kirocrew is not on PATH. Use the correct installed KiroCrew environment.')
    if (ROOT / '.venv').exists() or (ROOT / 'node_modules').exists():
        parser.error('Keep development environments outside the app source directory before copying it into KiroCrew.')
    crew_home = Path(os.environ.get('KIROCREW_HOME', str(Path.home() / '.kiro/crew')))
    installed = crew_home / 'apps/research-studio'
    if os.path.lexists(installed) and not args.allow_existing:
        parser.error('An install already exists in the KiroCrew apps directory. Back it up and review it before passing --allow-existing. Nothing has been replaced.')
    # Each step is reported on its own: install and enable are independent host
    # commands, so a failure in the second leaves the first already applied. A raw
    # traceback (or a bare timeout) told the operator nothing about which step
    # reached the host.
    for step, command in zip(('install', 'enable'), commands):
        command[0] = binary
        try:
            done = subprocess.run(command, capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            parser.exit(1, f'{step} did not finish within 300 s and was stopped.\n'
                           f'  The host may already have applied the earlier steps; inspect {installed} and `kirocrew app list` before retrying.\n')
        if done.stdout:
            print(done.stdout.rstrip())
        if done.stderr:
            print(done.stderr.rstrip(), file=sys.stderr)
        if done.returncode != 0:
            parser.exit(1, f'{step} failed with exit {done.returncode}.\n'
                           f'  The host may already have applied the earlier steps; inspect {installed} and `kirocrew app list` before retrying.\n')
    print('Host install/enable commands returned successfully. No live model test was inferred.')
    print('Next, after installing: if the install says it could not reach the running gateway, fully quit KiroCrew (tray icon included) and reopen it. Then open Apps -> Research Studio, take the guided tour, and follow docs/TUTORIAL.md for a first project.')
    print('Before relying on model features, complete docs/HOST_SMOKE_TEST.md with a disposable project.')


if __name__ == '__main__':
    main()
