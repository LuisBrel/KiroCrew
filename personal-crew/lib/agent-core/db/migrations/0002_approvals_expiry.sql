-- 0002_approvals_expiry.sql — add expiry support for SI-3 approval objects.

ALTER TABLE approvals ADD COLUMN expires_at TEXT;
CREATE INDEX idx_approvals_expires_at ON approvals(expires_at);
