"""Append-only audit log (SI-4): one row per tool call.

Never store secrets or raw untrusted content here — callers pass already-safe
args, and untrusted payloads are referenced by quarantine-card id (PLAN §8).
Append-only is enforced in the schema by triggers (see migration 0001).
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from typing import Any


def _canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str)


def result_hash(result: Any) -> str:
    """Stable SHA-256 of a tool result, for tamper-evidence without storing it."""
    return hashlib.sha256(_canonical(result).encode("utf-8")).hexdigest()


def record(
    conn: sqlite3.Connection,
    *,
    actor: str,
    tool: str,
    args: Any,
    result: Any,
    conv_id: str | None = None,
) -> int:
    """Insert an audit row and return its id."""
    cur = conn.execute(
        "INSERT INTO audit_log (actor, tool, args_json, result_hash, conv_id) "
        "VALUES (?, ?, ?, ?, ?)",
        (actor, tool, _canonical(args), result_hash(result), conv_id),
    )
    conn.commit()
    row_id = cur.lastrowid
    assert row_id is not None
    return row_id
