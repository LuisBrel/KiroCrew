# Local PostgreSQL 17 behind database

Division of labor: database owns the *standards* — read-only posture,
bounded queries, schema/relation scope approval, safety guards. The local
PostgreSQL 17 server is the *engine*: a Homebrew-managed cluster on this
machine.

Engine status (installed 2026-07-31):
- PostgreSQL 17.10 (Homebrew, keg-only) — `psql` symlinked at
  `$(brew --prefix)/bin/psql` (`/opt/homebrew` on Apple silicon)
- Cluster: `$(brew --prefix)/var/postgresql@17` (initdb UTF-8, locale en_US.UTF-8)
- Service: `homebrew.mxcl.postgresql@17` — start at login via
  `brew services start postgresql@17` (already started)
- The initdb bootstrap role (the macOS account) is a SUPERUSER. Never use it
  for this desk. Connect only as `<app>_readonly`, provisioned once by the owner
  with the block in `references/postgresql-safety.md`. Databases `postgres`,
  `template0`, `template1` exist.

## Adapter rung ladder

- **Rung 1 — Local engine via psql.** This machine's own cluster is the
  preferred adapter when DBHub is not configured. Verify the role and the
  read-only posture in one session, as the dedicated role (this engine is not
  read-only by default, and each `psql -c` is a new session):

  ```sh
  psql -X -U <app>_readonly -d <db> -v ON_ERROR_STOP=1 -c "SELECT current_user, r.rolsuper, r.rolbypassrls, r.rolcreaterole, r.rolcreatedb, r.rolreplication, (SELECT count(*) FROM pg_catalog.pg_auth_members m WHERE m.member = r.oid) AS member_of_roles, current_setting('transaction_read_only') AS transaction_read_only, current_setting('statement_timeout') AS statement_timeout, current_setting('lock_timeout') AS lock_timeout FROM pg_catalog.pg_roles r WHERE r.rolname = current_user LIMIT 1;"
  ```

  If `rolsuper`, `rolbypassrls`, `rolcreaterole`, `rolcreatedb` or
  `rolreplication` is true, or `member_of_roles` is not 0, stop: the desk does
  not run. If `transaction_read_only` is `off` for the dedicated role, its
  default is missing; ask the owner to run
  `ALTER ROLE <app>_readonly SET default_transaction_read_only = on;`.
  Do not fix it with `SET SESSION CHARACTERISTICS`: it lasts one session, any
  role can reverse it, and it is no boundary for a superuser.
  `postgres_guard.py` validates the plan regardless.
- **Rung 2 — Existing DBHub / other MCP.** Only when already configured by the
  user (never set up or edit DBHub config).
- **Rung 3 — Local export.** Analyze CSV/JSON exports without connecting;
  preserve as-of date.
- **Rung 4 — Manual.** Produce the validated query plan + SQL for the user to
  run with the read-only controls.

## Wiring commands

- Health: `pg_isready` (or `brew services list | grep postgres`)
- Start/stop: `brew services start|stop postgresql@17`
- Data dir: `$(brew --prefix)/var/postgresql@17` — never edit directly.
- Guard self-test: `python scripts/postgres_guard.py --self-test` (run from the skill folder)

## Failure modes

- **Read-only posture not verified.** The desk refuses the query. The local
  engine defaults to read-write; the desk must connect as the dedicated
  NOSUPERUSER read-only role, whose own default is read-only. A read-only
  transaction is defense in depth, never the boundary.
- **Wrong engine.** Only PostgreSQL 14+ is accepted. If `psql` is not the
  Homebrew 17.10 (`psql --version`), resolve the PATH before proceeding.
- **No approval.** Bounded query + approved relation scope are mandatory even
  on the local engine — the engine being local does not relax the desk's gates.
