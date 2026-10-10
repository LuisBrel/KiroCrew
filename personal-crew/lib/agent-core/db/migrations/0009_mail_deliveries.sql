-- Authoritative outbound-mail delivery evidence. Bodies and credentials never
-- enter this table; only the approval binding, payload hash, transport, and
-- delivery outcome are retained.

CREATE TABLE mail_deliveries (
    delivery_id     TEXT PRIMARY KEY,
    approval_id     INTEGER REFERENCES approvals(id) ON DELETE SET NULL,
    owner_user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    payload_sha256  TEXT NOT NULL,
    transport       TEXT NOT NULL,
    message_id      TEXT NOT NULL DEFAULT '',
    outcome         TEXT NOT NULL CHECK (outcome IN ('sent', 'failed', 'ambiguous', 'dry_run')),
    detail          TEXT NOT NULL DEFAULT '',
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE UNIQUE INDEX idx_mail_deliveries_approval
    ON mail_deliveries(approval_id)
    WHERE approval_id IS NOT NULL;
CREATE INDEX idx_mail_deliveries_owner_created
    ON mail_deliveries(owner_user_id, created_at);
