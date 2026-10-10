"""Repository-local path discovery for Protocol policy and receipts.

These helpers are intentionally limited to repository paths. They do not
select executables, providers, credentials, or stores. The legacy path is
accepted only while existing Buzz rows are migrated.
"""

from __future__ import annotations

from pathlib import Path
import os


def repository_root() -> Path:
    configured = os.environ.get("AGENTS_ROOT") or os.environ.get("PROTOCOL_REPO")
    if configured:
        return Path(configured).expanduser().resolve()
    here = Path(__file__).resolve()
    for parent in (here, *here.parents):
        if (parent / "personal-protocol" / "protocol").is_dir():
            return parent
        if (parent / "personal" / "protocol").is_dir():
            return parent
    return here.parents[3]


def protocol_root() -> Path:
    configured = os.environ.get("PROTOCOL_ROOT")
    if configured:
        return Path(configured).expanduser().resolve()
    canonical = repository_root() / "personal-protocol" / "protocol"
    legacy = repository_root() / "personal" / "protocol"
    return canonical if canonical.is_dir() else legacy


def protocol_path(relative: str) -> Path:
    return protocol_root() / relative


def protocol_path_aliases(relative: str) -> frozenset[str]:
    return frozenset(
        {
            str(protocol_root() / relative),
            str(repository_root() / "personal" / "protocol" / relative),
        }
    )
