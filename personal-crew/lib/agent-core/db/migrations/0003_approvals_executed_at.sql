-- 0003_approvals_executed_at.sql — make live approvals single-use.

ALTER TABLE approvals ADD COLUMN executed_at TEXT;
CREATE INDEX idx_approvals_executed_at ON approvals(executed_at);
