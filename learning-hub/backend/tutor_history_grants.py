"""Short-lived grants to read earlier study during admitted native Tutor turns."""
from contextlib import closing
import hashlib
import re
import secrets
import sqlite3
import time

import study_timer

_GRANT_RE = re.compile(r"^[0-9a-f]{40}$")


def _path():
    return study_timer._app_data() / "tutor" / "history-grants.sqlite3"


def _digest(grant):
    return hashlib.sha256(grant.encode()).hexdigest()


def issue(course, session_id):
    grant = secrets.token_hex(20)
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    now = time.time()
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("CREATE TABLE IF NOT EXISTS grants (digest TEXT PRIMARY KEY, course TEXT, session TEXT, expires REAL)")
        conn.execute("DELETE FROM grants WHERE expires <= ?", (now,))
        conn.execute("INSERT INTO grants VALUES (?, ?, ?, ?)", (_digest(grant), course, session_id, now + 3600))
    return grant


def allowed(course, session_id, grant):
    path = _path()
    if not isinstance(grant, str) or not _GRANT_RE.fullmatch(grant) or not path.is_file():
        return False
    try:
        with closing(sqlite3.connect(path)) as conn:
            return bool(conn.execute("SELECT 1 FROM grants WHERE digest = ? AND course = ? AND session = ? AND expires > ?",
                                     (_digest(grant), course, session_id, time.time())).fetchone())
    except sqlite3.Error:
        return False


def revoke(grant):
    with closing(sqlite3.connect(_path())) as conn, conn:
        conn.execute("DELETE FROM grants WHERE digest = ?", (_digest(grant),))
