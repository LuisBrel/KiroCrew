"""Persist QuarantineCards to the ``quarantine_cards`` DB table.

The table is defined in migration 0001 (§6). Cards are the only sanitised
representation of untrusted content that enters the orchestrator (SI-1).

Owner-scoping (0007): cards from owner-private tools carry an owner_user_id.
Legacy NULL cards are treated as unowned and fail closed in owner-scoped
contexts.
"""

from __future__ import annotations

import json
import sqlite3

from quarantine.card import QuarantineCard


def save_card(
    conn: sqlite3.Connection,
    card: QuarantineCard,
    *,
    owner_user_id: int | None = None,
) -> None:
    """Insert a quarantine card (idempotent by id — REPLACE on conflict).

    *owner_user_id*, when provided, binds the card to a specific user for
    owner-scoped lookups (mail rules, preview, classification).
    """
    conn.execute(
        "INSERT OR REPLACE INTO quarantine_cards "
        "(id, source_type, source_ref, card_json, risk_flags_json, created_at, owner_user_id) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            card.id,
            card.source_type,
            card.source_ref,
            card.model_dump_json(),
            json.dumps(card.risk_flags),
            card.created_at,
            owner_user_id,
        ),
    )
    conn.commit()


def load_card(
    conn: sqlite3.Connection,
    card_id: str,
    *,
    owner_user_id: int | None = None,
) -> QuarantineCard | None:
    """Load a card from the DB by id.

    When *owner_user_id* is provided, the card is only returned if it is owned
    by that user or is unowned (legacy).  Callers for owner-scoped contexts
    should then further verify ownership themselves.
    """
    if owner_user_id is not None:
        row = conn.execute(
            "SELECT card_json, owner_user_id FROM quarantine_cards WHERE id = ?",
            (card_id,),
        ).fetchone()
        if row is None:
            return None
        # Fail closed: legacy card with no owner → withhold
        if row["owner_user_id"] is None:
            return None
        if int(row["owner_user_id"]) != owner_user_id:
            return None
        return QuarantineCard.model_validate_json(row["card_json"])

    row = conn.execute("SELECT card_json FROM quarantine_cards WHERE id = ?", (card_id,)).fetchone()
    if row is None:
        return None
    return QuarantineCard.model_validate_json(row["card_json"])


def load_flagged_cards(conn: sqlite3.Connection) -> list[QuarantineCard]:
    """Return all cards that have at least one risk flag."""
    rows = conn.execute(
        "SELECT card_json FROM quarantine_cards WHERE risk_flags_json != '[]' "
        "ORDER BY created_at DESC"
    ).fetchall()
    return [QuarantineCard.model_validate_json(r["card_json"]) for r in rows]


def load_all_cards(
    conn: sqlite3.Connection,
    *,
    owner_user_id: int | None = None,
) -> list[QuarantineCard]:
    """Return all cards, newest first, optionally scoped to *owner_user_id*.

    When *owner_user_id* is provided, only cards explicitly bound to that user
    are returned.  Legacy unowned cards (owner_user_id IS NULL) are excluded.
    """
    if owner_user_id is not None:
        rows = conn.execute(
            "SELECT card_json FROM quarantine_cards "
            "WHERE owner_user_id = ? "
            "ORDER BY created_at DESC",
            (owner_user_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT card_json FROM quarantine_cards ORDER BY created_at DESC"
        ).fetchall()
    return [QuarantineCard.model_validate_json(r["card_json"]) for r in rows]
