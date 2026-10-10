"""Repository-owned artifact destinations; external placement requires explicit opt-in.

This guard controls our export commands, not user-chosen browser downloads or
system-managed package caches. It performs no writes or cleanup by itself.
"""
from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]


def export_destination(destination=None, *, root=None, allow_external=False, suffix='') -> Path:
    root = Path(root or ROOT).expanduser().resolve()
    home = root / 'output' / 'exports'
    if destination is None:
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        destination = home / ('Learning_Guides_' + stamp + suffix)
    else:
        destination = Path(destination).expanduser()
        if not destination.is_absolute():
            destination = root / destination
    lexical = Path(os.path.abspath(destination))
    resolved = lexical.resolve()
    if not allow_external and not resolved.is_relative_to(home.resolve()):
        raise ValueError('Exports belong in learning-protocol/output/exports/. '
                         'Use --allow-external-output only for a user-requested outside destination.')
    if not allow_external and not home.resolve().is_relative_to(root):
        raise ValueError('The exports directory resolves outside the owning repository.')
    if resolved == home.resolve():
        raise ValueError('Choose a named versioned export, not the exports root.')
    if lexical.is_symlink():
        raise ValueError('An export destination must not be a symlink.')
    return lexical
