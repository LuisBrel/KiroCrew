"""Shared helpers for stack MCP servers (no product branding).

Servers add ``lib/agent-core`` to ``sys.path`` and use these to build the
SQLite connection, apply migrations, seed the owner, and resolve settings.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from core.config import Settings, get_settings
from core.db import apply_migrations, connect
from core.seed import seed
from core.runtime_paths import RuntimeRootError, runtime_state_file

AGENTS_ROOT = Path(__file__).resolve().parents[2]  # the source tree: personal-crew (lib/agent-core/stack.py)
DB_PATH = runtime_state_file(AGENTS_ROOT, "agent-core", "venture.sqlite")


def open_db(rel: str | None = None) -> sqlite3.Connection:
    """Open the external shared stack DB with migrations and owner seed.

    The historical relative default is accepted as an alias for the external
    runtime path so old callers cannot recreate ``agents/data``. New custom
    locations must be absolute and are intended for disposable tests.
    """
    explicit = os.environ.get("AGENT_CORE_DB_PATH")
    if explicit:
        path = Path(explicit)
        if not path.is_absolute():
            raise ValueError("AGENT_CORE_DB_PATH must be absolute")
    elif rel is None or rel == "data/agent-core.sqlite":
        path = DB_PATH
    elif Path(rel).is_absolute():
        path = Path(rel)
    else:
        raise ValueError("relative database paths are not allowed; use AGENT_CORE_DB_PATH")
    path = path.expanduser().resolve()
    try:
        path.relative_to(AGENTS_ROOT.resolve())
    except ValueError:
        pass
    else:
        raise RuntimeRootError(f"database path must be outside agent source: {path}")
    conn = connect(path)
    apply_migrations(conn)
    settings = get_settings()
    seed(conn, owner_name="Luis", owner_handles=tuple(settings.owner_handle_list))
    return conn


def owner_user_id(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT id FROM users WHERE name = 'Luis' ORDER BY id LIMIT 1").fetchone()
    return int(row["id"]) if row else 1


def settings() -> Settings:
    return get_settings()
