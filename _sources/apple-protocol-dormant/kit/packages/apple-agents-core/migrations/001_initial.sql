-- Canonical migration source. Runtime embeds the same SQL for single-file use.
-- See apple_agents_core.db.MIGRATION_001 and tests/test_database.py.
CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
