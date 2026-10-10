-- 0007_quarantine_owner.sql — Owner-scoped quarantine cards for email mailbox rules.
-- Adds an owner_user_id column so quarantine cards created by owner-private tools
-- (e.g. search_icloud_mail) are bound to the owning user. Legacy cards remain
-- NULL and are treated as unowned (fail-closed) by preview/classification.

ALTER TABLE quarantine_cards ADD COLUMN owner_user_id INTEGER REFERENCES users(id);

CREATE INDEX idx_qc_owner ON quarantine_cards(owner_user_id);
