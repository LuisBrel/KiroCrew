-- 0006_mail_rules.sql — P4.S1 mailbox rules for safe IMAP mutations.

CREATE TABLE IF NOT EXISTS mail_rules (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name               TEXT NOT NULL,
    enabled            INTEGER NOT NULL DEFAULT 0 CHECK (enabled IN (0, 1)),
    mailbox            TEXT NOT NULL,
    sender_match       TEXT,   -- nullable pattern
    subject_match      TEXT,   -- nullable pattern
    thread_match       TEXT,   -- nullable pattern
    action_type        TEXT NOT NULL CHECK (action_type IN ('read', 'archive', 'trash', 'categorize')),
    destination_mailbox TEXT,  -- required when action_type = archive or categorize
    created_at         TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at         TEXT NOT NULL DEFAULT (datetime('now')),
    CONSTRAINT ck_dest_mailbox CHECK (
        action_type NOT IN ('archive', 'categorize')
        OR destination_mailbox IS NOT NULL
    )
);

CREATE INDEX idx_mail_rules_owner ON mail_rules(owner_user_id);

CREATE TRIGGER mail_rules_updated_at AFTER UPDATE ON mail_rules
BEGIN
    UPDATE mail_rules SET updated_at = datetime('now') WHERE id = NEW.id;
END;
