BEGIN;
SELECT pg_advisory_xact_lock(hashtext('atlas-migrations'));
DROP TABLE IF EXISTS idempotency_records;
DROP TABLE IF EXISTS tasks;
DROP TABLE IF EXISTS projects;
DROP TABLE IF EXISTS accounts;
COMMIT;
