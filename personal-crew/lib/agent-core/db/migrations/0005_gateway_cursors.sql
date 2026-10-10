-- 0005_gateway_cursors.sql — durable gateway poll cursors.

CREATE TABLE gateway_cursors (
    name       TEXT PRIMARY KEY,
    rowid      INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
