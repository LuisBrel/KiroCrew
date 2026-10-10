-- 0004_watchers_check_state.sql — persistent P6.S1 watcher check bookkeeping.

ALTER TABLE watchers ADD COLUMN last_checked_at TEXT;
ALTER TABLE watchers ADD COLUMN consecutive_error_count INTEGER NOT NULL DEFAULT 0;
CREATE INDEX idx_watchers_enabled_interval ON watchers(enabled, last_checked_at);
