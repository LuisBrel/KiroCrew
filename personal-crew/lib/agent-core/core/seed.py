"""Seed the owner (Luis, admin) and his private + shared spaces (PLAN §9 P1.S1).

Also provides ``register_member`` for P8.S1 multi-user: adds a member user
with their own private space and access to the shared Household space.

Pure, idempotent DB logic. Its CLI wrapper (``scripts/seed.py`` in the agents
repository) did not move with Agent Core; ``stack.open_db`` seeds the owner itself.
"""

from __future__ import annotations

import json
import sqlite3

from core.db import apply_migrations


def _get_or_create_user(
    conn: sqlite3.Connection,
    name: str,
    handles: tuple[str, ...],
    *,
    role: str = "admin",
) -> int:
    """Return existing user by name, or create one with the given role.

    Re-seeding the same name+handles is idempotent. Changing the handles for
    an existing user updates ``handles_json`` in-place.
    """
    row = conn.execute(
        "SELECT id, role, handles_json FROM users WHERE name = ?", (name,)
    ).fetchone()
    if row is not None:
        existing_role = str(row["role"])
        # Re-seeding: update handles if they changed (e.g. adding a handle).
        existing_handles = json.loads(str(row["handles_json"]))
        new_handles = list(handles)
        if existing_handles != new_handles:
            conn.execute(
                "UPDATE users SET handles_json = ?, role = ? WHERE id = ?",
                (json.dumps(new_handles), existing_role, int(row["id"])),
            )
            conn.commit()
        return int(row["id"])
    cur = conn.execute(
        "INSERT INTO users (name, role, handles_json) VALUES (?, ?, ?)",
        (name, role, json.dumps(list(handles))),
    )
    conn.commit()
    new_id = cur.lastrowid
    assert new_id is not None
    return new_id


def _get_or_create_space(conn: sqlite3.Connection, kind: str, name: str) -> int:
    row = conn.execute("SELECT id FROM spaces WHERE kind = ? AND name = ?", (kind, name)).fetchone()
    if row is not None:
        return int(row["id"])
    cur = conn.execute("INSERT INTO spaces (kind, name) VALUES (?, ?)", (kind, name))
    conn.commit()
    new_id = cur.lastrowid
    assert new_id is not None
    return new_id


def seed(conn: sqlite3.Connection, *, owner_name: str, owner_handles: tuple[str, ...]) -> int:
    """Seed the admin user with private + shared Household spaces. Returns user_id."""
    apply_migrations(conn)
    user_id = _get_or_create_user(conn, owner_name, owner_handles, role="admin")
    for kind, space_name in (
        ("private", f"{owner_name} (private)"),
        ("shared", "Household"),
    ):
        space_id = _get_or_create_space(conn, kind, space_name)
        conn.execute(
            "INSERT OR IGNORE INTO space_members (space_id, user_id) VALUES (?, ?)",
            (space_id, user_id),
        )
    conn.commit()
    return user_id


def register_member(
    conn: sqlite3.Connection,
    *,
    name: str,
    handles: tuple[str, ...],
) -> int:
    """Register a new member user with their own private space + shared Household access.

    Idempotent: re-running with the same name is safe. Returns the user_id.
    """
    apply_migrations(conn)
    user_id = _get_or_create_user(conn, name, handles, role="member")

    # Private space for the member
    private_space_id = _get_or_create_space(conn, "private", f"{name} (private)")
    conn.execute(
        "INSERT OR IGNORE INTO space_members (space_id, user_id) VALUES (?, ?)",
        (private_space_id, user_id),
    )

    # Shared Household space
    shared_id = _get_or_create_space(conn, "shared", "Household")
    conn.execute(
        "INSERT OR IGNORE INTO space_members (space_id, user_id) VALUES (?, ?)",
        (shared_id, user_id),
    )

    conn.commit()
    return user_id
