"""Filesystem checks for explicit local research outputs; not runtime admission."""
from pathlib import Path


def external_directory(path, *, must_exist=False):
    p = Path(path).expanduser().absolute()
    source_root = Path(__file__).resolve().parents[6]  # kirocrew_apps
    if p.resolve() != p or p.is_relative_to(source_root) or source_root.is_relative_to(p):
        raise ValueError('Research runtime data must be outside the complete app checkout')
    if any((d / '.git').exists() for d in (p, *p.parents)):
        raise ValueError('Runtime data must be outside every Git checkout')
    if must_exist and not p.is_dir():
        raise ValueError('The admitted external directory must already exist')
    return p
