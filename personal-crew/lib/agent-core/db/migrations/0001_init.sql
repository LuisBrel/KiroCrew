-- 0001_init.sql — legacy agent data model v1 (PLAN §6).
-- user_id / space_id exist from day one so family mode is a config change, not a retrofit.

CREATE TABLE users (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL,
    role         TEXT NOT NULL DEFAULT 'member' CHECK (role IN ('admin', 'member')),
    handles_json TEXT NOT NULL DEFAULT '[]',
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE spaces (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL CHECK (kind IN ('private', 'shared')),
    name TEXT NOT NULL
);

CREATE TABLE space_members (
    space_id INTEGER NOT NULL REFERENCES spaces(id) ON DELETE CASCADE,
    user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    PRIMARY KEY (space_id, user_id)
);

CREATE TABLE memory_items (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    space_id      INTEGER NOT NULL REFERENCES spaces(id) ON DELETE CASCADE,
    owner_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    key           TEXT NOT NULL,
    value         TEXT NOT NULL,
    visibility    TEXT NOT NULL DEFAULT 'space'
                  CHECK (visibility IN ('owner_only', 'space')),
    embedding     BLOB,                 -- raw vector bytes; sqlite-vec index added at P2.S3 (D-005)
    updated_at    TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX idx_memory_space ON memory_items(space_id);
CREATE INDEX idx_memory_owner ON memory_items(owner_user_id);

CREATE TABLE conversations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    gateway    TEXT NOT NULL,           -- imessage | voice | ...
    thread_ref TEXT NOT NULL,
    user_id    INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (gateway, thread_ref)
);

CREATE TABLE messages_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    user_id         INTEGER REFERENCES users(id) ON DELETE SET NULL,
    role            TEXT NOT NULL,      -- owner | agent | system | tool
    content         TEXT NOT NULL,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX idx_messages_conv ON messages_log(conversation_id);

CREATE TABLE quarantine_cards (
    id              TEXT PRIMARY KEY,   -- qc_...
    source_type     TEXT NOT NULL
                    CHECK (source_type IN ('web', 'email', 'rss', 'image', 'message')),
    source_ref      TEXT,
    card_json       TEXT NOT NULL,
    risk_flags_json TEXT NOT NULL DEFAULT '[]',
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Append-only (SI-4): enforced by the triggers below.
CREATE TABLE audit_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT NOT NULL DEFAULT (datetime('now')),
    actor       TEXT NOT NULL,
    tool        TEXT NOT NULL,
    args_json   TEXT NOT NULL,
    result_hash TEXT NOT NULL,
    conv_id     TEXT
);
CREATE TRIGGER audit_log_no_update BEFORE UPDATE ON audit_log
BEGIN
    SELECT RAISE(ABORT, 'audit_log is append-only (SI-4)');
END;
CREATE TRIGGER audit_log_no_delete BEFORE DELETE ON audit_log
BEGIN
    SELECT RAISE(ABORT, 'audit_log is append-only (SI-4)');
END;

CREATE TABLE approvals (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    action_type   TEXT NOT NULL,
    payload_json  TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending', 'approved', 'denied', 'expired')),
    requested_via TEXT,
    requested_at  TEXT NOT NULL DEFAULT (datetime('now')),
    decided_at    TEXT
);
CREATE INDEX idx_approvals_status ON approvals(status);

CREATE TABLE watchers (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    space_id           INTEGER NOT NULL REFERENCES spaces(id) ON DELETE CASCADE,
    name               TEXT NOT NULL,
    url                TEXT NOT NULL,
    interval_s         INTEGER NOT NULL,
    condition_text     TEXT NOT NULL,
    subscribers_json   TEXT NOT NULL DEFAULT '[]',
    last_snapshot_hash TEXT,
    last_fired_at      TEXT,
    enabled            INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE follow_ups (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    counterpart TEXT NOT NULL,
    thread_ref  TEXT,
    sent_at     TEXT,
    expected_by TEXT,
    status      TEXT NOT NULL DEFAULT 'awaiting'
                CHECK (status IN ('awaiting', 'received', 'nudged', 'closed'))
);

CREATE TABLE briefs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    date         TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    delivered_at TEXT,
    UNIQUE (user_id, date)
);

CREATE TABLE schedules (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    launchd_label TEXT NOT NULL UNIQUE,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);
