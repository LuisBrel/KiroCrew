# PostgreSQL read-only safety

## Required database controls

Static SQL inspection is not a permission boundary. Use all controls together:

1. Dedicated login role that is `NOSUPERUSER NOBYPASSRLS NOCREATEROLE
   NOCREATEDB NOREPLICATION`, is a member of no other role, owns no objects, and
   holds only `CONNECT`, `USAGE` and `SELECT`. This is the boundary: a superuser
   ignores grants and RLS and can `SET default_transaction_read_only = off`;
   any role can do the same to its own session, so a read-only setting never
   replaces privileges.
2. That role's own default is read-only; the session setting is defense in depth.
3. Statement timeout no more than 30,000 ms.
4. Lock timeout no more than 5,000 ms.
5. Query result cap no more than 1,000 rows.
6. Approved schema/relation allowlist.

Provisioning, run once by the database owner, never by the agent:

```sql
CREATE ROLE <app>_readonly LOGIN
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS;
-- set the password or cert/peer auth out of band (psql: \password <app>_readonly)
ALTER ROLE <app>_readonly SET default_transaction_read_only = on;
ALTER ROLE <app>_readonly SET statement_timeout = '30s';
ALTER ROLE <app>_readonly SET lock_timeout = '5s';
GRANT CONNECT ON DATABASE <db> TO <app>_readonly;
GRANT USAGE ON SCHEMA <schema> TO <app>_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA <schema> TO <app>_readonly;
ALTER DEFAULT PRIVILEGES FOR ROLE <table_owner> IN SCHEMA <schema>
  GRANT SELECT ON TABLES TO <app>_readonly;
```

`NOINHERIT` alone does not stop `SET ROLE` into a granted role; the
`member_of_roles = 0` posture check in `references/workflow.md` does.

PostgreSQL 14+ is required by this skill. Do not reuse these guarantees for
another database engine.

## Allowed statement shapes

- `SELECT ... LIMIT n`
- `WITH ... SELECT ... LIMIT n`
- scalar aggregate with a limit, such as `SELECT count(*) ... LIMIT 1`
- `EXPLAIN SELECT ...` without `ANALYZE`

The guard permits a trailing semicolon but only one statement.

## Blocked classes

- DML: INSERT, UPDATE, DELETE, MERGE, COPY.
- DDL/admin: CREATE, ALTER, DROP, TRUNCATE, GRANT, REVOKE, VACUUM,
  ANALYZE, REINDEX, CLUSTER, REFRESH, COMMENT, SECURITY LABEL.
- transactions/session changes: BEGIN, COMMIT, ROLLBACK, SAVEPOINT, SET,
  RESET, DISCARD, PREPARE, EXECUTE, LISTEN, NOTIFY, LOCK.
- hidden writes: data-modifying CTEs and `SELECT INTO`.
- row locks: `FOR UPDATE`, `FOR SHARE`, `FOR NO KEY UPDATE`,
  `FOR KEY SHARE`.
- executing plans: `EXPLAIN ANALYZE`.
- unsafe functions: server-file reads, backend termination, sleep, dblink,
  large-object import/export, sequence mutation, config mutation, and advisory
  locks.
- sensitive catalogs: `pg_authid`, `pg_shadow`, and user-mapping secrets.

Read-only transactions do not make all extensions or external functions safe.
Manually inspect every unfamiliar function's definition and effects. Record an
exact, unique function name in the plan's `reviewed_functions` only after
confirming it cannot write, access files or networks, mutate session state, or
expand output without the SQL cap. If effects are unknown, do not run the
query. Review never overrides a function that the guard explicitly blocks.

## Bounded output

Require a numeric `LIMIT` or `FETCH FIRST n ROWS ONLY` for every `SELECT`,
including scalar aggregates. Non-ANALYZE `EXPLAIN` is the only exception. A
database cursor or UI pagination does not replace a SQL result cap unless the
adapter proves the server-side cap.

## Parameterization

Use adapter parameters. Never concatenate user input into SQL. Parameter values
stay outside the SQL text and out of logs when sensitive.

Good:

```sql
SELECT plan, count(*) AS subscriptions
FROM analytics.subscription_daily
WHERE snapshot_date >= :start_date
  AND snapshot_date < :end_date
GROUP BY plan
ORDER BY subscriptions DESC
LIMIT 50;
```

Bad:

```sql
WITH changed AS (
  DELETE FROM subscriptions WHERE status = 'test' RETURNING *
)
SELECT * FROM changed;
```

The outer SELECT does not make a data-modifying CTE read-only.
