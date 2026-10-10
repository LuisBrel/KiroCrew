"""A complete transactional task-store exercise using the Python standard library.

Parameterized SQL, per-tenant reads, idempotency keys, conflict rejection, atomic
writes and a deliberate rollback test. The demo is in memory, not a live service.
Authentication, HTTP, concurrent workers and distributed retries are out of scope.
"""

from __future__ import annotations
import json
import sqlite3
import uuid


class TaskStore:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, autocommit=True)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS tasks (
          id TEXT PRIMARY KEY, tenant TEXT NOT NULL, title TEXT NOT NULL,
          completed INTEGER NOT NULL CHECK(completed IN (0,1)));
        CREATE TABLE IF NOT EXISTS requests (
          tenant TEXT NOT NULL, request_key TEXT NOT NULL, payload TEXT NOT NULL,
          task_id TEXT NOT NULL REFERENCES tasks(id), PRIMARY KEY(tenant,request_key));
        """)

    @staticmethod
    def _text(value, field, limit=200):
        if (
            not isinstance(value, str)
            or not value.strip()
            or len(value) > limit
        ):
            raise ValueError("Invalid " + field)
        return value.strip()

    def create(
        self, tenant, request_key, title, *, fail_before_commit=False
    ):
        tenant = self._text(tenant, "tenant")
        request_key = self._text(request_key, "request key")
        title = self._text(title, "title")
        payload = json.dumps({"title": title}, sort_keys=True)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            old = self.db.execute(
                "SELECT payload,task_id FROM requests WHERE tenant=? AND request_key=?",
                (tenant, request_key),
            ).fetchone()
            if old:
                if old["payload"] != payload:
                    raise ValueError(
                        "Idempotency key reused for different data"
                    )
                result = self.get(tenant, old["task_id"])
            else:
                identifier = str(uuid.uuid4())
                self.db.execute(
                    "INSERT INTO tasks VALUES (?,?,?,0)",
                    (identifier, tenant, title),
                )
                self.db.execute(
                    "INSERT INTO requests VALUES (?,?,?,?)",
                    (tenant, request_key, payload, identifier),
                )
                result = self.get(tenant, identifier)
            if fail_before_commit:
                raise RuntimeError("Injected failure")
            self.db.execute("COMMIT")
            return result
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise

    def get(self, tenant, identifier):
        row = self.db.execute(
            "SELECT id,title,completed FROM tasks WHERE tenant=? AND id=?",
            (tenant, identifier),
        ).fetchone()
        return dict(row) if row else None

    def close(self):
        self.db.close()


def demo():
    store = TaskStore()
    try:
        first = store.create("A", "request-1", "Practise one gradient")
        again = store.create("A", "request-1", "Practise one gradient")
        assert first == again
        assert store.get("B", first["id"]) is None
        try:
            store.create("A", "request-1", "A conflicting title")
        except ValueError:
            pass
        else:
            raise AssertionError("Conflicting retry was not rejected")
        try:
            store.create(
                "A",
                "request-2",
                "Rollback example",
                fail_before_commit=True,
            )
        except RuntimeError:
            pass
        else:
            raise AssertionError("Injected failure was not propagated")
        count = store.db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        assert count == 1
        return {
            "idempotent_retry": True,
            "cross_tenant_read_denied": True,
            "conflicting_retry_rejected": True,
            "rollback_preserved_count": count,
            "scope": "In-memory repository semantics, not a production authentication service",
        }
    finally:
        store.close()


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
