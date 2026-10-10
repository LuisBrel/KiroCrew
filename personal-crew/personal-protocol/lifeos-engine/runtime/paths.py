"""Package and external-state path resolution."""
from __future__ import annotations
import os
from pathlib import Path


def default_root(root: str | Path | None = None) -> Path:
    if root is not None:
        return Path(root).expanduser().resolve()
    explicit = os.environ.get("LIFEOS_ROOT")
    if explicit:
        return Path(explicit).expanduser().resolve()
    candidate = Path(__file__).resolve().parents[1]
    if (candidate / "schemas").is_dir() and (candidate / "config").is_dir():
        return candidate
    return Path(__file__).resolve().parent / "resources"


def default_data_dir(root: str | Path | None = None) -> Path:
    explicit = os.environ.get("LIFEOS_DATA_DIR") or os.environ.get("LIFEOS_HOME")
    if explicit:
        return Path(explicit).expanduser().resolve()
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "share"
    return (base / "lifeos").resolve()


def default_db_path(root: str | Path | None = None) -> Path:
    return default_data_dir(root) / "state" / "lifeos.db"


def ensure_private_dir(path: str | Path) -> Path:
    p = Path(path).expanduser().resolve()
    p.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(p, 0o700)
    except OSError:
        pass
    return p


def ensure_external_state(path: str | Path) -> Path:
    return ensure_private_dir(path)
