-- Bind every approval decision to the registered user who made it.
-- Existing decisions predate this invariant and remain NULL as legacy evidence.

ALTER TABLE approvals ADD COLUMN decided_by_user_id INTEGER
    REFERENCES users(id) ON DELETE SET NULL;

CREATE INDEX idx_approvals_decided_by_user ON approvals(decided_by_user_id);
